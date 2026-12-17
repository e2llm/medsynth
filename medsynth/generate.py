#!/usr/bin/env python3
"""Generate synthetic medical records with facility and narrative variance."""

import argparse
import hashlib
import json
from importlib.util import find_spec
from pathlib import Path
import random
from tempfile import NamedTemporaryFile
from datetime import timedelta
from uuid import NAMESPACE_URL, uuid5

from . import config
from .locales import REGISTRY, load_locale
from .patients import generate_patients
from .schemas import build_structured_fields, index_name
from .distortions import (
    apply_field_distortions,
    apply_ocr_noise,
    apply_digital_typos,
    inject_garbage,
    pick_contradiction,
)
from .narrative import describe_narrative, plan_narrative
from .narrative_profiles import PRESETS, resolve_profiles, sample_profile


def _random_doc_date(rng: random.Random) -> str:
    delta = (config.DOC_DATE_END - config.DOC_DATE_START).days
    return (config.DOC_DATE_START + timedelta(days=rng.randint(0, delta))).isoformat()


def _freetext_mode(mode, skip, model, api_base, api_key):
    if mode not in (None, "template", "llm"):
        raise ValueError(f"Unknown freetext_mode {mode!r}")
    if skip:
        return "skipped"
    return mode or ("llm" if model or api_base or api_key else "template")


def _prepare_llm(api_base, api_key):
    from .freetext import connection_settings, generate_clinical_text
    if find_spec("openai") is None:
        raise ValueError('LLM mode requires pip install "e2llm-medsynth[llm]"')
    connection_settings(api_base, api_key)
    return generate_clinical_text


def _dirs(output_dir, ground_truth_dir, force):
    output = Path(output_dir).resolve()
    private = Path(ground_truth_dir).resolve() if ground_truth_dir is not None else None
    if private is not None and (output == private or output in private.parents or private in output.parents):
        raise ValueError("Ground truth and indexed output must use disjoint directories")
    existing = {path.name for path in output.glob("*.ndjson")}
    if existing and not force:
        raise FileExistsError(f"{output} contains .ndjson files. Use --force to overwrite.")
    if private is not None and private.exists():
        contents = set(private.iterdir())
        allowed = {private / name for name in ("patients.ndjson", "documents.ndjson", "manifest.json")}
        if contents - allowed or (contents and not force):
            raise FileExistsError(f"{private} must be empty or contain only prior ground truth with --force.")
        if any(not path.is_file() or path.is_symlink() for path in contents):
            raise ValueError(f"{private} must contain regular ground-truth files")
    return output, private, existing


def _write_rows(path, rows, private=False):
    """Replace a complete NDJSON file without following a destination symlink."""
    staging = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                prefix=f".{path.name}.", delete=False) as output:
            staging = Path(output.name)
            for row in rows:
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
        if not private:
            staging.chmod(0o644)
        staging.replace(path)
    finally:
        if staging is not None:
            staging.unlink(missing_ok=True)


def _changed_fields(before, after, stage):
    return [
        {"stage": stage, "field": field, "before": value, "after": after[field]}
        for field, value in before.items()
        if type(value) is not type(after[field]) or value != after[field]  # noqa: E721
    ]


def _schema_omissions(patient, fields):
    concepts = {
        "address": "address", "smoking": "smoking", "blood_type": "blood_type",
        "occupation": "occupation", "conditions": "conditions",
        "medications": "medications", "icd10": "icd10_codes",
    }
    return [
        {"scope": "structured", "concept": concept, "reason": "facility_schema"}
        for concept, key in concepts.items() if patient.get(key) is not None and not fields.get(concept)
    ]


def generate_documents(
    num_patients: int,
    seed: int,
    output_dir: str,
    model: str | None = None,
    api_base: str | None = None,
    api_key: str | None = None,
    locale_code: str | None = None,
    skip_freetext: bool = False,
    verbose: bool = False,
    force: bool = False,
    openai_model: str | None = None,
    *,
    freetext_mode: str | None = None,
    narrative_preset: str = "balanced",
    narrative_config: dict | None = None,
    ground_truth_dir: str | None = None,
) -> dict[str, int]:
    """Write index NDJSON and optionally export separate private evaluation labels."""
    if num_patients < 0:
        raise ValueError("num_patients must be nonnegative")
    model = model or openai_model
    locale = load_locale(locale_code or config.DEFAULT_LOCALE)
    mode = _freetext_mode(freetext_mode, skip_freetext, model, api_base, api_key)
    profiles = resolve_profiles(locale, narrative_preset, narrative_config)
    output, private, existing = _dirs(output_dir, ground_truth_dir, force)
    llm = _prepare_llm(api_base, api_key) if mode == "llm" else None
    # Preserve the established structured RNG sequence independently of every narrative control.
    rng = random.Random(seed + 1)
    patients = generate_patients(num_patients, seed, locale)
    index_docs = {}
    ground_patients = []
    ground_docs = []
    failures = 0
    if verbose:
        print(f"Generating {num_patients} patients (seed={seed}, locale={locale.code}, text={mode})")
    for p_idx, patient in enumerate(patients):
        patient_ref = None
        if private is not None:
            patient_ref = str(uuid5(NAMESPACE_URL, f"medsynth:{locale.code}:{seed}:{p_idx}"))
            ground_patients.append({"patient_ref": patient_ref, **patient})
        num_facilities = rng.randint(config.MIN_FACILITIES_PER_PATIENT, config.MAX_FACILITIES_PER_PATIENT)
        facilities = rng.sample(locale.facilities, min(num_facilities, len(locale.facilities)))
        for facility in facilities:
            facility_id = facility["id"]
            fields = locale.field_names[facility_id]
            text_field = fields.get("free_text", "clinical_notes")
            num_docs = rng.randint(config.MIN_DOCS_PER_VISIT, config.MAX_DOCS_PER_VISIT)
            doc_types = rng.sample(facility["doc_types"], min(num_docs, len(facility["doc_types"])))
            for doc_type in doc_types:
                doc_date = _random_doc_date(rng)
                index = index_name(facility_id, doc_type)
                clean = build_structured_fields(patient, facility_id, doc_type, doc_date, rng, locale)
                contradiction = pick_contradiction(patient, clean, rng, locale)
                distorted = apply_field_distortions(clean, facility_id, doc_type, rng, locale)
                doc = inject_garbage(distorted, rng, locale).copy()
                docs = index_docs.setdefault(index, [])
                docs.append(doc)
                source = facility["source"].get(doc_type, "digital")
                distortions = []
                omissions = []
                if private is not None:
                    distortions = _changed_fields(clean, distorted, "field_noise")
                    distortions.extend(_changed_fields(distorted, doc, "garbage"))
                    omissions = _schema_omissions(patient, fields)

                narrative = {"mode": mode}
                contradictions = []
                if mode == "skipped":
                    doc[text_field] = "[free text generation skipped]"
                    omissions.append({"scope": "narrative", "concept": "free_text", "reason": "skipped"})
                else:
                    doc_seed = f"{locale.code}:{seed}:{p_idx}:{facility_id}:{doc_type}"
                    profile = sample_profile(profiles[facility_id, doc_type], doc_seed)
                    clean_text, clauses, omitted = plan_narrative(
                        patient, clean, doc, fields, doc_date, doc_type, locale,
                        contradiction, profile, doc_seed,
                    )
                    if llm:
                        try:
                            generated = llm(
                                patient, facility_id, doc_type, locale,
                                model=model, api_base=api_base, api_key=api_key,
                                profile=profile, example=clean_text,
                                fact_clauses=[clause for _, clause in clauses],
                            )
                            if not generated or not generated.strip():
                                raise ValueError("Provider returned empty text")
                            clean_text = generated
                        except Exception as exc:
                            narrative["mode"] = "template_fallback"
                            narrative["llm_error"] = type(exc).__name__
                            failures += 1
                    noise_rng = random.Random(f"{doc_seed}:text_noise")
                    if source == "ocr":
                        patterns = locale.ocr_patterns
                        if locale.language == "Arabic" and profile["language"] in ("standard", "dialect"):
                            patterns = [p for p in patterns
                                        if not any(c.isascii() and c.isalpha() for c in p.target)]
                        text = apply_ocr_noise(clean_text, noise_rng, patterns)
                    else:
                        text = apply_digital_typos(clean_text, noise_rng)
                    doc[text_field] = text
                    if private is not None:
                        omissions.extend(omitted)
                        metrics, contradictions = describe_narrative(text, clean_text, clauses, omissions)
                        narrative.update(profile)
                        narrative.update(metrics)
                        if text != clean_text:
                            distortions.append({"stage": "text_noise", "field": text_field, "kind": source,
                                                "before": clean_text, "after": text})
                if private is not None:
                    ground_docs.append({
                        "index": index,
                        "line": len(docs),
                        "patient_ref": patient_ref,
                        "facility_id": facility_id,
                        "doc_type": doc_type,
                        "source": source,
                        "document_date": doc_date,
                        "distortions": distortions,
                        "contradictions": contradictions,
                        "omissions": omissions,
                        "narrative": narrative,
                    })
        if verbose and (p_idx + 1) % 50 == 0:
            print(f"  Processed {p_idx + 1}/{num_patients} patients")
    if failures:
        print(f"Used template text for {failures} documents after LLM errors.")

    expected = {f"{index}.ndjson" for index in index_docs}
    if private is not None and existing - expected:
        raise FileExistsError(f"{output} contains NDJSON outside this run. Use a fresh output directory.")
    if private is not None:
        private.mkdir(mode=0o700, parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    sources = {}
    for index, docs in index_docs.items():
        path = output / f"{index}.ndjson"
        _write_rows(path, docs)
        if private is not None:
            with path.open("rb") as source:
                digest = hashlib.file_digest(source, "sha256").hexdigest()
            sources[index] = {"file": path.name, "sha256": digest, "lines": len(docs)}
    if private is not None:
        _write_rows(private / "patients.ndjson", ground_patients, private=True)
        _write_rows(private / "documents.ndjson", ground_docs, private=True)
        _write_rows(private / "manifest.json", [{
            "version": 1, "locale": locale.code, "seed": seed, "indices": sources,
        }], private=True)
    return {index: len(docs) for index, docs in index_docs.items()}


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic medical records")
    parser.add_argument("--num-patients", type=int, default=config.DEFAULT_NUM_PATIENTS)
    parser.add_argument("--seed", type=int, default=config.DEFAULT_SEED)
    parser.add_argument("--output-dir", default=config.DEFAULT_OUTPUT_DIR)
    parser.add_argument("--locale", choices=sorted(REGISTRY), default=config.DEFAULT_LOCALE,
                        help=f"Locale code (default: {config.DEFAULT_LOCALE})")
    parser.add_argument("--freetext-mode", choices=("template", "llm"),
                        help="Narrative generator (default: offline template)")
    parser.add_argument("--skip-freetext", action="store_true",
                        help="Write structured output with a placeholder in the narrative field")
    parser.add_argument("--narrative-preset", choices=tuple(PRESETS), default="balanced")
    parser.add_argument("--narrative-config", type=Path, help="JSON file containing narrative weights")
    parser.add_argument("--ground-truth-dir", type=Path, help="Separate directory for private evaluation labels")
    parser.add_argument("--model", help=f"LLM model name (default: {config.DEFAULT_MODEL})")
    parser.add_argument("--api-base", help=f"LLM API base URL (default: {config.DEFAULT_API_BASE})")
    parser.add_argument("--api-key", help="LLM API key (or use LLM_API_KEY / OPENAI_API_KEY)")
    parser.add_argument("--force", action="store_true", help="Overwrite existing output files")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()

    try:
        mode = _freetext_mode(args.freetext_mode, args.skip_freetext, args.model, args.api_base, args.api_key)
        if mode == "llm":
            try:
                from dotenv import load_dotenv
            except ImportError:
                pass
            else:
                load_dotenv()
        settings = None
        if args.narrative_config is not None:
            with args.narrative_config.open(encoding="utf-8") as source:
                settings = json.load(source)
            if settings is None:
                raise ValueError("narrative_config must be an object")
        counts = generate_documents(
            num_patients=args.num_patients, seed=args.seed, output_dir=args.output_dir,
            model=args.model, api_base=args.api_base, api_key=args.api_key, locale_code=args.locale,
            skip_freetext=args.skip_freetext, verbose=args.verbose, force=args.force,
            freetext_mode=args.freetext_mode, narrative_preset=args.narrative_preset,
            narrative_config=settings, ground_truth_dir=args.ground_truth_dir,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    print(f"\nDone. {sum(counts.values())} documents across {len(counts)} indices.")
    for name, count in sorted(counts.items()):
        print(f"  {name}: {count}")


if __name__ == "__main__":
    main()

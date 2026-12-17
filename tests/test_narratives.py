"""Exercise narrative controls and the private export through normal entry points."""

import hashlib
import json
import os
from statistics import mean
import subprocess
import sys

import pytest

from medsynth import REGISTRY, generate_documents, load_locale
from medsynth.narrative_profiles import resolve_profiles


def _rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _generate(directory, *, settings=None, locale="ar_SA", **options):
    source = directory / "source"
    truth = directory / "truth"
    counts = generate_documents(
        28, 42, source, locale_code=locale, narrative_config=settings,
        ground_truth_dir=truth, **options,
    )
    return source, truth, counts, _rows(truth / "documents.ndjson")


def _texts(source, docs, locale):
    indexes = {row["index"]: _rows(source / f"{row['index']}.ndjson") for row in docs}
    for row in docs:
        text_field = locale.field_names[row["facility_id"]]["free_text"]
        yield indexes[row["index"]][row["line"] - 1][text_field]


@pytest.mark.parametrize("code", REGISTRY)
def test_all_locales_have_offline_notes(tmp_path, code):
    source, _, _, docs = _generate(tmp_path, locale=code)
    texts = list(_texts(source, docs, load_locale(code)))
    assert len(set(texts)) > len(texts) * 0.9
    assert all(text.strip() and ".." not in text for text in texts)
    assert {d["narrative"]["mode"] for d in docs} == {"template"}


@pytest.mark.parametrize("language", ["standard", "english", "mixed", "dialect"])
def test_saudi_language_modes_change_source_text(tmp_path, language):
    source, _, _, docs = _generate(tmp_path, settings={"defaults": {"language": language}})
    assert {row["narrative"]["language"] for row in docs} == {language}
    scripts = [row["narrative"]["letter_counts"] for row in docs]
    if language == "mixed":
        assert all({"arabic", "latin"} <= counts.keys() for counts in scripts)
    elif language == "english":
        assert all(set(counts) == {"latin"} for counts in scripts)
    else:
        assert all(set(counts) == {"arabic"} for counts in scripts)
    if language == "dialect":
        assert any("ورقة تحويل" in text or "اللي فهمته" in text or "ما آخذ" in text
                   for text in _texts(source, docs, load_locale("ar_SA")))


@pytest.mark.parametrize(("dimension", "low", "high", "measure"), [
    ("length", "short", "long", "word_count"),
    ("density", "sparse", "dense", "fact_count"),
    ("completeness", "partial", "complete", "sections"),
    ("coherence", "ordered", "fragmented", "line_count"),
])
def test_narrative_controls_move_measured_output(tmp_path, dimension, low, high, measure):
    first = _generate(tmp_path / "low", settings={"defaults": {dimension: low}})[-1]
    second = _generate(tmp_path / "high", settings={"defaults": {dimension: high}})[-1]

    def score(doc):
        result = doc["narrative"][measure]
        return len(result) if isinstance(result, list) else result

    assert mean(map(score, second)) > mean(map(score, first))
    for before, after in zip(first, second, strict=True):
        assert (before["index"], before["line"]) == (after["index"], after["line"])
        for unrelated in ("language", "length", "density", "style", "coherence", "completeness"):
            if unrelated != dimension:
                assert before["narrative"][unrelated] == after["narrative"][unrelated]


def test_terse_fragments_and_long_patient_stories(tmp_path):
    short = _generate(tmp_path / "short", settings={"defaults": {
        "language": "english", "length": "short", "style": "terse", "density": "sparse",
    }})
    counts = [row["narrative"] for row in short[-1]]
    assert any(2 <= row["word_count"] <= 8 and row["planned_fact_count"] == 0 for row in counts)
    assert any(2 <= row["word_count"] <= 8 and row["fact_count"] > 0 for row in counts)
    source, _, _, docs = _generate(
        tmp_path / "story", narrative_preset="patient_story",
        settings={"defaults": {"language": "english", "length": "long"}},
    )
    texts = list(_texts(source, docs, load_locale("ar_SA")))
    assert all(" I " in f" {text} " and "my history of none" not in text for text in texts)
    assert mean(row["narrative"]["word_count"] for row in docs) > 70


def test_profile_defaults_and_precedence():
    saudi = load_locale("ar_SA")
    defaults = resolve_profiles(saudi, "balanced", None)
    egypt_defaults = resolve_profiles(load_locale("ar_EG"), "balanced", None)
    assert defaults["riyadh", "discharge"]["language"] != defaults["phc", "visit"]["language"]
    assert defaults["hayat", "lab"]["style"]["terse"] > defaults["riyadh", "discharge"]["style"]["terse"]
    assert defaults["riyadh", "discharge"]["language"] != egypt_defaults["delta", "visit"]["language"]
    profiles = resolve_profiles(saudi, "balanced", {
        "defaults": {"style": "terse", "length": {"medium": 3, "short": 1}},
        "facilities": {"riyadh": {"style": "patient_story"}},
        "doc_types": {"lab": {"style": "clinical"}},
        "facility_doc_types": {"riyadh": {"lab": {"style": "terse"}}},
    })
    assert profiles["riyadh", "discharge"]["style"] == {"patient_story": 1}
    assert profiles["hayat", "lab"]["style"] == {"clinical": 1}
    assert profiles["riyadh", "lab"]["style"] == {"terse": 1}
    assert profiles["riyadh", "lab"]["length"] == {"short": 1, "medium": 3}


@pytest.mark.parametrize("settings", [
    {"defaults": {"bogus": "short"}},
    {"defaults": {"length": {"short": 0}}},
    {"defaults": {"language": {"english": float("inf")}}},
    {"defaults": {"density": {"sparse": True}}},
    {"facilities": {"nile": {"style": "terse"}}},
    {"facility_doc_types": {"hayat": {"discharge": {"style": "terse"}}}},
])
def test_invalid_profile_fails_before_writing(tmp_path, settings):
    with pytest.raises(ValueError):
        generate_documents(1, 42, tmp_path / "source", narrative_config=settings)
    assert not (tmp_path / "source").exists()


def test_private_truth_links_exact_sources(tmp_path):
    source, truth, counts, docs = _generate(tmp_path)
    patients = _rows(truth / "patients.ndjson")
    refs = {patient["patient_ref"] for patient in patients}
    assert len(refs) == len(patients) == 28
    assert len(docs) == sum(counts.values())
    manifest = json.loads((truth / "manifest.json").read_text())
    assert manifest["version"] == 1 and manifest["locale"] == "ar_SA"
    indexes = {}
    for index, data in manifest["indices"].items():
        file = source / data["file"]
        assert hashlib.sha256(file.read_bytes()).hexdigest() == data["sha256"]
        indexes[index] = _rows(file)
        assert len(indexes[index]) == data["lines"]
    assert set(indexes) == set(counts)
    assert {p.name for p in source.iterdir()} == {f"{index}.ndjson" for index in counts}
    assert all(path.stat().st_mode & 0o077 == 0 for path in truth.iterdir())
    assert {(row["index"], row["line"]) for row in docs} == {
        (index, i) for index, rows in indexes.items() for i in range(1, len(rows) + 1)
    }
    locale = load_locale("ar_SA")
    for row in docs:
        assert row["patient_ref"] in refs
        native = indexes[row["index"]][row["line"] - 1]
        assert row["doc_type"] == native["doc_type"]
        assert not {"patient_ref", "narrative", "distortions", "contradictions", "omissions"} & native.keys()
        by_field = {event["field"]: event for event in row["distortions"]}
        for event in by_field.values():
            assert native[event["field"]] == event["after"]
        for contradiction in row["contradictions"]:
            text = native[locale.field_names[row["facility_id"]]["free_text"]]
            assert contradiction["evidence"].casefold() in text.casefold()
            assert native[contradiction["field"]] == contradiction["structured_value"]
    assert any(row["distortions"] for row in docs)
    assert any(row["contradictions"] for row in docs)
    assert any(row["omissions"] for row in docs)


def test_truth_cannot_share_source_directory(tmp_path):
    source = tmp_path / "source"
    shortcut = tmp_path / "shortcut"
    source.mkdir()
    shortcut.symlink_to(source, target_is_directory=True)
    for nested in (source, source / "labels", tmp_path, shortcut / "labels"):
        with pytest.raises(ValueError, match="disjoint"):
            generate_documents(1, 42, source, ground_truth_dir=nested)
    assert not list(source.iterdir())


def test_mode_and_preset_leave_structured_output_and_references_stable(tmp_path):
    locale = load_locale("ar_SA")
    source, truth, _, docs = _generate(tmp_path / "baseline")
    styled, styled_truth, _, _ = _generate(tmp_path / "styled", narrative_preset="patient_story")
    skipped, skipped_truth, _, skips = _generate(tmp_path / "skip", skip_freetext=True)
    assert {tuple(d["narrative"].values()) for d in skips} == {("skipped",)}
    assert all(not row["contradictions"] for row in skips)
    assert (truth / "patients.ndjson").read_bytes() == (styled_truth / "patients.ndjson").read_bytes()
    assert (truth / "patients.ndjson").read_bytes() == (skipped_truth / "patients.ndjson").read_bytes()
    for index, facility_id in {(d["index"], d["facility_id"]) for d in docs}:
        text_field = locale.field_names[facility_id]["free_text"]
        records = [
            [{k: v for k, v in row.items() if k != text_field}
             for row in _rows(dir_path / f"{index}.ndjson")]
            for dir_path in (source, styled, skipped)
        ]
        assert records[0] == records[1] == records[2]


def test_cli_is_reproducible_across_python_hash_seeds(tmp_path):
    roots = [tmp_path / "first", tmp_path / "second"]
    settings = tmp_path / "profile.json"
    settings.write_text('{"defaults": {"language": "dialect", "length": "short"}}')
    for root, hash_seed in zip(roots, ["17", "89"], strict=True):
        subprocess.run([
            sys.executable, "-m", "medsynth.generate", "--num-patients", "4",
            "--output-dir", str(root / "source"), "--ground-truth-dir", str(root / "truth"),
            "--narrative-config", str(settings),
        ], check=True, env={**os.environ, "PYTHONHASHSEED": hash_seed}, capture_output=True)
    files = sorted(path.relative_to(roots[0]) for path in roots[0].glob("*/*"))
    assert files
    assert all((roots[0] / path).read_bytes() == (roots[1] / path).read_bytes() for path in files)


def test_llm_uses_profile_and_can_fall_back(tmp_path, monkeypatch):
    calls = []

    def stub(*args, **kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise TimeoutError()
        return kwargs["example"]

    monkeypatch.setattr("medsynth.generate._prepare_llm", lambda *args: stub)
    _, _, _, docs = _generate(
        tmp_path, freetext_mode="llm", settings={"defaults": {"style": "patient_story"}},
    )
    assert len(calls) == len(docs)
    assert len(calls[0]["fact_clauses"]) == docs[0]["narrative"]["planned_fact_count"]
    assert all(call["profile"]["style"] == "patient_story" for call in calls)
    assert docs[0]["narrative"]["mode"] == "template_fallback"
    assert all(doc["narrative"]["mode"] == "llm" for doc in docs[1:])


def test_llm_credentials_are_scoped_to_configured_origin(monkeypatch):
    from medsynth.freetext import connection_settings

    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai")
    monkeypatch.setenv("MOONSHOT_API_KEY", "test-moonshot")
    assert connection_settings("https://api.openai.com/v1")[1] == "test-openai"
    assert connection_settings("https://api.moonshot.ai:443/v1")[1] == "test-moonshot"
    assert connection_settings("http://localhost:11434/v1")[1] == "ollama"
    for url in ("https://api.openai.com.example.test/v1", "https://api.openai.com:9876/v1",
                "http://api.moonshot.ai/v1", "https://custom.test/v1"):
        with pytest.raises(ValueError, match="Supply an API key"):
            connection_settings(url)
    with pytest.raises(ValueError, match="without credentials"):
        connection_settings("https://api.openai.com@custom.test/v1")
    monkeypatch.setenv("LLM_API_KEY", "test-generic")
    assert connection_settings("https://custom.test/v1")[1] == "test-generic"
    assert connection_settings("https://custom.test/v1", "test-explicit")[1] == "test-explicit"


def test_llm_http_client_disables_redirects(monkeypatch):
    pytest.importorskip("openai")
    pytest.importorskip("httpx")
    from medsynth import freetext

    monkeypatch.setenv("LLM_API_KEY", "test-generic")
    freetext.reset_client()
    client = freetext._get_client("https://custom.test/v1")
    try:
        assert not client._client.follow_redirects
        assert client.max_retries == 0
    finally:
        client.close()
        freetext.reset_client()


@pytest.mark.parametrize("model", ["gpt-6.1-terra", "gpt-6-sol", "gpt-5.6-terra", "o4-mini", "llama4:maverick"])
def test_llm_sends_model_appropriate_chat_parameters(monkeypatch, model):
    pytest.importorskip("openai")
    from types import SimpleNamespace
    from unittest.mock import Mock

    from medsynth import freetext
    completions = Mock()
    completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="Synthetic note"))],
    )
    monkeypatch.setattr(freetext, "_get_client", lambda *args: SimpleNamespace(
        chat=SimpleNamespace(completions=completions),
    ))
    profile = {
        "language": "mixed", "style": "patient_story", "length": "long",
        "completeness": "selective", "coherence": "loose",
    }
    assert freetext.generate_clinical_text(
        {}, "riyadh", "discharge", load_locale("ar_SA"), model=model,
        profile=profile, example="Example", fact_clauses=["Age: 40"],
    ) == "Synthetic note"
    payload = completions.create.call_args.kwargs
    assert "Age: 40" in payload["messages"][1]["content"]
    if model == "llama4:maverick":
        assert "temperature" in payload and "max_tokens" in payload
        assert "max_completion_tokens" not in payload
        assert payload["messages"][0]["role"] == "system"
    else:
        assert "temperature" not in payload and "max_tokens" not in payload
        assert payload["max_completion_tokens"] > 800
        assert payload["messages"][0]["role"] == "developer"


@pytest.mark.parametrize(("locale", "everyday_terms"), [
    ("ar_SA", ("العيال", "الشنطة", "المفاتيح", "البقالة", "جارنا", "جوال", "المطبخ", "خبز")),
    ("es_MX", ("niños", "bolsa", "llaves", "carro")),
])
def test_long_patient_stories_use_local_everyday_context(tmp_path, locale, everyday_terms):
    source, _, _, docs = _generate(tmp_path, locale=locale, settings={"defaults": {
        "language": "dialect", "style": "patient_story", "length": "long",
    }})
    text = list(_texts(source, docs, load_locale(locale)))
    assert sum(any(term in note for term in everyday_terms) for note in text) > len(text) * 0.8
    assert sum(row["narrative"]["fact_count"] > 0 for row in docs) > len(docs) * 0.8


def test_long_terse_keeps_shorthand_at_low_density(tmp_path):
    source, _, _, docs = _generate(tmp_path, settings={"defaults": {
        "language": "english", "style": "terse", "length": "long", "density": "sparse",
        "coherence": "ordered",
    }})
    text = list(_texts(source, docs, load_locale("ar_SA")))
    assert mean(row["narrative"]["word_count"] for row in docs) < 20
    assert all("|" in note and "encounter" not in note for note in text)


def test_blank_provider_response_keeps_the_original_template(tmp_path, monkeypatch):
    monkeypatch.setattr("medsynth.generate._prepare_llm", lambda *args: lambda *a, **k: " ")
    template, _, _, _ = _generate(tmp_path / "offline", freetext_mode="template")
    fallback, _, _, docs = _generate(tmp_path / "provider", freetext_mode="llm")
    assert all(doc["narrative"]["mode"] == "template_fallback" for doc in docs)
    for path in template.glob("*.ndjson"):
        assert (fallback / path.name).read_bytes() == path.read_bytes()


def test_injected_noise_preserves_indexable_values(tmp_path):
    # These larger seeded datasets reach cases absent from the 50-patient samples.
    for code in ("ar_SA", "es_MX", "he_IL", "ar_EG", "es_ES", "es_AR"):
        from medsynth.schemas import all_index_configs
        directory = tmp_path / code
        generate_documents(500, 42, directory, locale_code=code, skip_freetext=True)
        for index, _, mapping in all_index_configs(load_locale(code)):
            for doc in _rows(directory / f"{index}.ndjson"):
                for field, spec in mapping["mappings"]["properties"].items():
                    if field not in doc:
                        continue
                    value = doc[field]
                    if spec["type"] == "nested":
                        assert isinstance(value, list)
                    if spec["type"] == "boolean":
                        assert isinstance(value, bool) or value in ("true", "false", "")


@pytest.mark.parametrize("code", sorted(set(REGISTRY) - {"he_IL"}))
def test_panel_flags_match_displayed_numbers(code):
    import random
    from medsynth.patients import generate_patients
    from medsynth.schemas import build_structured_fields

    locale = load_locale(code)
    tests = {t["name"]: t["normal_range"] for t in locale.lab_tests}
    rng = random.Random(43)
    for facility in locale.facilities:
        if "lab" not in facility["doc_types"]:
            continue
        fields = locale.field_names[facility["id"]]
        for patient in generate_patients(12, 42, locale):
            doc = build_structured_fields(patient, facility["id"], "lab", "2025-05-01", rng, locale)
            for test in doc["lab_results"]:
                low, high = tests[test[fields["lab_test_name"]]]
                value = test[fields["lab_value"]]
                assert test[fields["lab_flag"]] == ("L" if value < low else "H" if value > high else "N")

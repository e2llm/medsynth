# MedSynth

[![PyPI](https://img.shields.io/pypi/v/e2llm-medsynth)](https://pypi.org/project/e2llm-medsynth/)
[![Tests](https://github.com/e2llm/medsynth/actions/workflows/test.yml/badge.svg)](https://github.com/e2llm/medsynth/actions/workflows/test.yml)

MedSynth generates synthetic medical records for search, extraction, OCR, and patient cohort evaluation. It writes one NDJSON file per facility and document type, with local field names, varied date and ID formats, and a mix of digital and scanned records. Version 0.2 defaults to Saudi Arabia and runs offline with seeded clinical text.

## Quick start

Use Python 3.11 or newer. You can start with a local dataset in an empty directory. No API key or model server is needed for the default generator.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install e2llm-medsynth==0.2.0
medsynth --num-patients 50 --seed 42 --output-dir output
head -n 1 output/medical_malaki_visit.ndjson
```

Expect 188 records across ten files. Each line contains one JSON document. Choose a new output directory for another run, or use `--force` to replace the same files. For development from a clone use `python3 -m pip install -e '.[dev]'`.

The default `ar_SA` run uses fictional Riyadh, military, laboratory, and primary care facilities. It includes Arabic notes, English notes, Arabic–English code-switching, and colloquial Saudi Arabic. For example, Riyadh discharge records have fields such as `patient_age` and `clinical_notes`. Primary care records use `العمر` and `النص`, bucket age into ranges, and record dates to the month. MedSynth also generates script-specific OCR artifacts and injects selected conflicts between structured data and notes.

```bash
# Compare short notes and patient stories for the same set of encounters
medsynth --num-patients 50 --seed 42 --narrative-preset terse --output-dir output/brief
medsynth --num-patients 50 --seed 42 --narrative-preset patient_story --output-dir output/stories

# The historic structured Israeli format
medsynth --locale he_IL --num-patients 10 --seed 42 --skip-freetext --output-dir output/he-il

# Saudi source records plus separate private evaluation labels
medsynth --locale ar_SA --num-patients 50 --output-dir output/ar-sa-eval --ground-truth-dir private-truth
```

| Setting | Values or default |
|---|---|
| `--locale` | `ar_SA`, `ar_EG`, `he_IL`, `es_MX`, `es_ES`, `es_AR` |
| `--num-patients` | `500` |
| `--seed` | `42` |
| `--output-dir` | `output` |
| `--freetext-mode` | `template` or `llm` |
| `--skip-freetext` | Keeps the legacy placeholder in each note field and takes precedence over the mode |
| `--narrative-preset` | `balanced` (default), `clinical`, `patient_story`, or `terse` |
| `--narrative-config` | JSON file with weights and overrides |
| `--ground-truth-dir` | Opt-in path for private labels |
| `--force` | Overwrite existing files for this run |
| `--verbose`, `-v` | Print progress |

## What the variation looks like

Two excerpts from the packaged Saudi notes illustrate the range of writing in one corpus.

> Dx dementia | العمر 78 | تدخين لا يدخن

> مررت لشراء الخبز في طريقي ووضعت الأوراق على مقعد السيارة. I don't see a diagnosis written on the sheet. اسم القسم الذي راجعته كما في الورقة هو urology.

In the 50-patient Saudi sample, 67 of 188 notes contain at most 15 whitespace-separated words. The median is 21. The generator selected 65 mixed, 56 standard Arabic, 40 English and 27 dialect profiles. These are design choices for testing. They have not been calibrated against clinical prevalence, real hospitals or national writing practices.

## Narrative profiles

Each document samples the six controls independently. A value can be a string for a deterministic choice or an object with relative nonnegative weights. With the balanced preset, built-in defaults vary by locale and document type. Saudi facilities further distinguish Riyadh's more bilingual digital notes, Al Hayat's terse lab notes, and the primary care center's more colloquial and loosely ordered notes.

| Control | Values | Effect |
|---|---|---|
| `language` | `standard`, `english`, `mixed`, `dialect` | Standard local language, English, English–local code-switching, or the local colloquial register |
| `length` | `short`, `medium`, `long` | Controls how much prose is used around the selected facts |
| `density` | `sparse`, `moderate`, `dense` | Targets up to 3, 6, or 10 note facts |
| `style` | `terse`, `clinical`, `patient_story` | Shorthand, charting language, or a first-person account that can digress |
| `coherence` | `ordered`, `loose`, `fragmented` | Changes the organization, sequencing, and line breaks of the note |
| `completeness` | `partial`, `selective`, `complete` | Controls which groups of facts are eligible and prioritized across event details, patient context, and history |

The number of available facts and the length limit affect the final number of facts. Short sparse notes can be 2–8 words with zero or one fact. Longer clinical notes express the selected findings more fully. Terse charting stays compact when there are few findings to report. Long patient accounts can mix clinical details with fictional everyday interruptions, family logistics, and uncertain recollection. These details provide narrative context and have no canonical patient fields. Complete notes cover available sections within the selected fact budget. OCR and digital noise are applied after the note is written.

Save the following as `profile.json` for Arabic-only Saudi notes by default, with mixed-language exceptions for Riyadh discharges and shorter lab notes.

```json
{
  "defaults": {
    "language": "standard",
    "style": {"clinical": 4, "terse": 2, "patient_story": 1}
  },
  "facilities": {
    "phc": {"style": {"terse": 2, "patient_story": 3}}
  },
  "doc_types": {
    "lab": {"length": {"short": 8, "medium": 2}}
  },
  "facility_doc_types": {
    "riyadh": {
      "discharge": {"language": "mixed", "density": "dense"}
    }
  }
}
```

Generate with your profile using `medsynth --locale ar_SA --num-patients 50 --narrative-config profile.json --output-dir output/custom`.

Precedence from lowest to highest is preset and built-in defaults, `defaults`, `facilities`, `doc_types`, then `facility_doc_types`. An override replaces the weights for the named control. Other controls keep their configured distributions. With a fixed locale and seed, template runs reproduce the same output across Python hash seeds, and profile changes leave structured source fields and the private patient references stable.

## Python API

```python
from medsynth import generate_documents, load_locale

counts = generate_documents(
    num_patients=50,
    seed=42,
    output_dir="output/ar-sa-api",
    locale_code="ar_SA",
    freetext_mode="template",
    narrative_preset="clinical",
    narrative_config={"defaults": {"language": {"standard": 3, "english": 1}}},
    ground_truth_dir="private-api-truth",
)
print(counts)  # index name to number of records
print(load_locale("ar_SA").facility_by_id.keys())
```

## Reading lab panels

The numeric reference interval applies to the displayed value. `L` indicates a value below the interval, `H` above and `N` inside. The historic `he_IL` schema keeps its original two-state marker for regression tests. There `H` means a sample drawn from the abnormal range, regardless of direction. Compare numbers with the bounds for the actual direction.

## Private evaluation labels

Point the indexer at the source output directory. The optional private output directory must be disjoint from it. The export is an evaluation input and is excluded from packaged samples.

| File | Contents |
|---|---|
| `manifest.json` | Export version, locale, seed, and an `indices` map with source file names, SHA-256 hashes, and line counts |
| `patients.ndjson` | Clean canonical synthetic profiles with `patient_ref` references stable within a seeded cohort |
| `documents.ndjson` | One row per source record with `index`, one-based `line`, `patient_ref`, `facility_id`, `doc_type`, `source`, and ISO `document_date` |

Verify each source hash against the manifest before joining `(index, line)` to `documents.ndjson`. Join its `patient_ref` to `patients.ndjson` to recover the canonical profile even when the source ID is corrupted. The private document labels include these evaluation fields.

- `distortions` records the fields and text that changed, with before and after values.
- `contradictions` records source-field conflicts with a matching clause in the written text. Text noise or LLM rewriting can make a planned conflict impossible to confirm.
- `omissions` records facility schema omissions, excluded narrative facts, and fact clauses that could not be verified after rendering or noise. The `reason` distinguishes these cases.
- `narrative` records the mode, sampled controls, and measurements such as word count, letter counts by script, section order, and exact-clause fact count. `planned_fact_count` is the number of selected facts. `rendered_fact_count` counts those clauses before text noise. `fact_count` counts surviving clauses conservatively.

## Optional LLM text

```bash
python3 -m pip install 'e2llm-medsynth[llm]==0.2.0'
# After starting a local OpenAI-compatible provider
medsynth --freetext-mode llm --num-patients 10 --output-dir output/llm
```

LLM mode defaults to Ollama at `http://localhost:11434/v1` with `llama4:maverick`. Use `--api-base` and `--model` or the `LLM_API_BASE` and `LLM_MODEL` environment variables to select another provider. Set `LLM_API_KEY` or pass an explicit API key for a custom endpoint. `OPENAI_API_KEY` and `MOONSHOT_API_KEY` are scoped to the corresponding official HTTPS API origins. Local providers without configured credentials receive a placeholder key. Provider flags select LLM mode when the mode is omitted. For example, with `OPENAI_API_KEY` configured, run `medsynth --num-patients 1 --freetext-mode llm --api-base https://api.openai.com/v1 --model gpt-6.1-terra --output-dir output/terra`. GPT-6.1 Terra is the default for the official OpenAI API base. GPT-6 and GPT-5 family models and recent OpenAI reasoning models use a completion-token budget that includes reasoning. Local Ollama and other standard chat models use the usual chat parameters. LLM outputs vary by provider and are not guaranteed to repeat with a fixed seed. When a request fails, the generator writes template text and records `template_fallback` in the optional labels.

## Packaged examples

Version 0.2 includes deterministic offline examples for 50 patients per locale at seed 42. The original structured `he_IL` regression fixture remains under `tests/fixtures`.

| Locale | Region | Source documents |
|---|---|---:|
| `ar_SA` | Saudi Arabia | 188 |
| `ar_EG` | Egypt | 195 |
| `he_IL` | Israel | 203 |
| `es_MX` | Mexico | 203 |
| `es_ES` | Spain | 208 |
| `es_AR` | Argentina | 205 |

```python
from importlib.resources import files

saudi = files("medsynth") / "sample_data" / "ar_SA"
print([item.name for item in saudi.iterdir()])
```

See [CONTRIBUTING.md](https://github.com/e2llm/medsynth/blob/main/CONTRIBUTING.md) for development and sample regeneration. MedSynth is an independent project by [e2llm](https://github.com/e2llm). Records and facilities are synthetic and intended for software testing, demonstrations, and research.

## Safety and reuse

These fictional records are intended for software testing and demonstrations. They have no clinical validation and must never guide medical care. Do not send real patient data. Synthetic identifiers can resemble or coincide with actual IDs. Country-specific generators simulate formats, and some check digits and demographic associations are approximate. Ground truth describes the generator's choices. A language model may add or omit details, and its output should be reviewed. Remote generation sends prompts to the selected provider and can incur charges.

MedSynth is an independent open-source project by e2llm and is unaffiliated with similarly named organizations. See the [Medical Cohort Agent](https://github.com/e2llm/medical-cohort-agent) for an example consumer. Contact [info@e2llm.com](mailto:info@e2llm.com) about custom locales, integrations or offline deployment.

## License

[MIT](https://github.com/e2llm/medsynth/blob/main/LICENSE)

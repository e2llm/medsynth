# Contributing to MedSynth

```bash
python3 -m pip install -e '.[dev]'
python3 -m pytest -q
```

The default generator and tests run offline. Install `.[llm]` when working on the optional OpenAI-compatible provider integration. Tests for LLM behavior use a stub or mock, so development and CI can run without API credentials.

## Adding a locale

1. Add a package under `medsynth/locales/`. Existing locale packages include `demographics.py`, `medical.py`, `national_id.py`, `facilities.py`, and `freetext.py`. Build the `LocaleConfig` in the package's `__init__.py`.
2. Register the locale in `medsynth/locales/__init__.py`. Add culturally appropriate naming and ID formatting. Use multiple facility schemas with different field names, date conventions, ID storage types, and digital or OCR sources.
3. Add OCR patterns for the relevant script and test them against the locale's sample documents.
4. Add language weights in `medsynth/narrative_profiles.py` and regional wording in `medsynth/narrative_language.py`. The English and Arabic terminology in the renderer follows the shared medical inventory. Keep inventory ordering aligned with the terminology tables, or update those tables alongside locale changes.
5. Regenerate the new locale's packaged examples and run the test suite. The locale registry drives the parameterized coverage for names, IDs, and offline narratives.

## Regenerating packaged examples

```bash
for locale in ar_SA ar_EG he_IL es_ES es_MX es_AR; do
  python3 -m medsynth.generate --locale "$locale" --num-patients 50 --seed 42 \
    --freetext-mode template --output-dir "medsynth/sample_data/$locale" --force
done
```

The example directories hold source NDJSON. Keep private evaluation exports outside those directories. The structured Hebrew fixture under `tests/fixtures/pre_refactor_seed42` is used to verify compatibility with the original structured generator and has its own seed and patient count.

## Checking changes

- For narrative controls, compare measurements in the private ground truth and inspect the generated notes. Verify structured records with multiple profiles against the same seed.
- For distortions, preserve the order and number of structured RNG draws where the legacy Hebrew fixture depends on them. Keep narrative randomness independent.
- For private exports, verify document rows against the exact file and line in the SHA-256 manifest, including source fields affected by OCR.
- Run the tests and package build before submitting.

```bash
python3 -m pytest -q
python3 -m pip install build
python3 -m build
```

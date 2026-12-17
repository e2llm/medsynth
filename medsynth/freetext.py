"""LLM-powered clinical free text generation.

Default: Ollama + Llama 4 Maverick (local, no API key).
Any OpenAI-compatible endpoint works — set --api-base and --model.
"""

import os
import re
import time
from urllib.parse import urlparse
from . import config
from .locales.base import LocaleConfig

_MAX_RETRIES = 3

_client = None
_client_key = None


def connection_settings(api_base: str | None = None, api_key: str | None = None):
    """Resolve credentials scoped to the configured API origin."""
    base = api_base or os.environ.get("LLM_API_BASE", config.DEFAULT_API_BASE)
    endpoint = urlparse(base)
    host = endpoint.hostname
    if (endpoint.scheme not in ("http", "https") or not host
            or endpoint.username is not None or endpoint.password is not None
            or endpoint.query or endpoint.fragment):
        raise ValueError("The LLM API base must be an HTTP(S) URL without credentials, query, or fragment")
    port = endpoint.port
    provider_keys = {"api.openai.com": "OPENAI_API_KEY", "api.moonshot.ai": "MOONSHOT_API_KEY"}
    key = api_key or os.environ.get("LLM_API_KEY")
    if not key and endpoint.scheme == "https" and port in (None, 443) and host in provider_keys:
        key = os.environ.get(provider_keys[host])
    if not key:
        local = host in ("localhost", "127.0.0.1", "::1", "0.0.0.0") or host.endswith(".local")
        if not local:
            raise ValueError("Supply an API key for the remote LLM provider")
        key = "ollama"
    return base, key


def _get_client(api_base: str | None = None, api_key: str | None = None):
    import httpx
    from openai import OpenAI

    global _client, _client_key
    base, key = connection_settings(api_base, api_key)
    cache_key = (base, key)
    if _client is None or _client_key != cache_key:
        _client = OpenAI(
            base_url=base, api_key=key, max_retries=0,
            http_client=httpx.Client(follow_redirects=False, timeout=60),
        )
        _client_key = cache_key
    return _client


def reset_client():
    """Reset cached client (useful when switching providers in tests)."""
    global _client, _client_key
    _client = None
    _client_key = None


def generate_clinical_text(
    patient: dict,
    facility_id: str,
    doc_type: str,
    locale: LocaleConfig,
    contradiction: dict | None = None,
    model: str | None = None,
    api_base: str | None = None,
    api_key: str | None = None,
    *,
    profile: dict | None = None,
    example: str | None = None,
    fact_clauses: list[str] | None = None,
) -> str:
    """Generate clinical narrative via any OpenAI-compatible API.

    Retries transient errors up to 3 times.
    """
    from openai import APIConnectionError, APITimeoutError, RateLimitError

    endpoint = urlparse(api_base or os.environ.get("LLM_API_BASE", config.DEFAULT_API_BASE))
    default_model = (config.OPENAI_MODEL if endpoint.hostname == "api.openai.com"
                     else config.DEFAULT_MODEL)
    model = model or os.environ.get("LLM_MODEL") or default_model
    client = _get_client(api_base, api_key)
    if profile is None:
        system = locale.system_prompt
        prompt = locale.format_clinical_prompt(
            patient=patient, facility_id=facility_id, doc_type=doc_type,
            contradiction=contradiction,
        )
    else:
        style = {
            "terse": "terse shorthand", "clinical": "clinical chart note",
            "patient_story": "first-person patient account with digressions",
        }[profile["style"]]
        language = {
            "standard": f"standard {locale.language} throughout",
            "english": "English throughout",
            "mixed": f"{locale.language} with English code-switching",
            "dialect": f"colloquial {locale.language} as used in {locale.country}",
        }[profile["language"]]
        coherence = {
            "ordered": "keep a logical sequence",
            "loose": "allow occasional jumps across topics",
            "fragmented": "use disconnected fragments and topic changes",
        }[profile["coherence"]]
        length_instruction = {
            "short": "Use a brief observation or a few short fragments.",
            "medium": "Use a few sentences or short lines.",
            "long": "Develop the account where the details warrant it and keep shorthand compact.",
        }[profile["length"]]
        system = (
            "Write a synthetic note and return the note text alone. "
            "Keep each supplied clinical fact clause verbatim. "
            "Do not invent clinical facts, symptoms, observations, or treatments. "
            "In a patient story you may add ordinary non-medical details about family, travel, "
            "work or imperfect recollection, as the example does. "
            "In charting, avoid routine filler and leave sparse notes brief."
        )
        prompt = (
            f"Document type: {doc_type} at {locale.facility_by_id[facility_id]['name']}. "
            f"Write in {language} as a {style}. For coherence, {coherence}. "
            f"{length_instruction} "
            f"Coverage is {profile['completeness']}, limited to the facts listed below.\n"
            + "\n".join(f"- {clause}" for clause in fact_clauses or [])
            + f"\n\nExample of the target structure:\n{example}"
        )
    retryable = (APIConnectionError, APITimeoutError, RateLimitError)
    reasoning_model = re.match(r"^(gpt-[56]|o[134])([.-]|$)", model.lower()) is not None
    if reasoning_model:
        # Reasoning tokens share the completion budget with the visible note.
        options = {"max_completion_tokens": config.LLM_MAX_TOKENS * 3}
    else:
        options = {"temperature": config.LLM_TEMPERATURE, "max_tokens": config.LLM_MAX_TOKENS}

    for attempt in range(_MAX_RETRIES):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "developer" if reasoning_model else "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                **options,
            )
            return (response.choices[0].message.content or "").strip()
        except retryable:
            if attempt == _MAX_RETRIES - 1:
                raise
            time.sleep(2 ** attempt)


def generate_clinical_text_batch(
    items: list[dict],
    locale: LocaleConfig,
    model: str | None = None,
    api_base: str | None = None,
    api_key: str | None = None,
) -> list[str]:
    """Generate multiple clinical texts sequentially."""
    results = []
    for item in items:
        text = generate_clinical_text(
            patient=item["patient"],
            facility_id=item["facility_id"],
            doc_type=item["doc_type"],
            locale=locale,
            contradiction=item.get("contradiction"),
            model=model,
            api_base=api_base,
            api_key=api_key,
        )
        results.append(text)
    return results

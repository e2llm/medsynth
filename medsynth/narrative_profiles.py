"""Validate and sample the independent narrative controls."""

from collections.abc import Mapping
from math import isfinite
from random import Random

OPTIONS = {
    "language": ("standard", "english", "mixed", "dialect"),
    "length": ("short", "medium", "long"),
    "density": ("sparse", "moderate", "dense"),
    "style": ("terse", "clinical", "patient_story"),
    "coherence": ("ordered", "loose", "fragmented"),
    "completeness": ("partial", "selective", "complete"),
}

_BALANCED = {
    "language": {"standard": 4, "english": 2, "mixed": 3, "dialect": 2},
    "length": {"short": 2, "medium": 5, "long": 2},
    "density": {"sparse": 2, "moderate": 5, "dense": 3},
    "style": {"terse": 2, "clinical": 5, "patient_story": 2},
    "coherence": {"ordered": 6, "loose": 3, "fragmented": 1},
    "completeness": {"partial": 2, "selective": 4, "complete": 4},
}

PRESETS = {
    "balanced": _BALANCED,
    "clinical": {
        **_BALANCED, "style": {"clinical": 1},
        "coherence": {"ordered": 1}, "completeness": {"complete": 1},
        "density": {"moderate": 2, "dense": 3},
    },
    "patient_story": {
        **_BALANCED, "style": {"patient_story": 1},
        "language": {"dialect": 3, "standard": 2, "mixed": 1},
        "length": {"long": 3, "medium": 1}, "coherence": {"loose": 3, "fragmented": 1},
        "completeness": {"partial": 3, "selective": 2},
    },
    "terse": {
        **_BALANCED, "style": {"terse": 1},
        "length": {"short": 1}, "density": {"sparse": 3, "moderate": 1},
    },
}


_LOCALE_LANGUAGE = {
    "ar_SA": {"standard": 4, "mixed": 4, "english": 2, "dialect": 2},
    "ar_EG": {"standard": 6, "mixed": 3, "english": 1, "dialect": 3},
    "he_IL": {"standard": 6, "mixed": 3, "english": 1, "dialect": 2},
    "es_ES": {"standard": 8, "mixed": 1, "english": 1, "dialect": 2},
    "es_MX": {"standard": 6, "mixed": 2, "english": 1, "dialect": 3},
    "es_AR": {"standard": 7, "mixed": 1, "english": 1, "dialect": 3},
}
_TYPE_DEFAULTS = {
    "lab": {"length": {"short": 6, "medium": 3, "long": 1},
            "style": {"terse": 7, "clinical": 3},
            "density": {"sparse": 4, "moderate": 5, "dense": 1}},
    "discharge": {"length": {"short": 1, "medium": 5, "long": 4},
                  "style": {"terse": 1, "clinical": 8, "patient_story": 1}},
    "referral": {"style": {"terse": 2, "clinical": 7, "patient_story": 1},
                 "length": {"short": 3, "medium": 5, "long": 1}},
}
_FACILITY_DEFAULTS = {
    "ar_SA": {
        "riyadh": {"language": {"mixed": 4, "english": 4, "standard": 3, "dialect": 1}},
        "malaki": {"language": {"mixed": 6, "standard": 3, "english": 1, "dialect": 1}},
        "hayat": {"style": {"terse": 9, "clinical": 1},
                  "length": {"short": 8, "medium": 2, "long": 1}},
        "phc": {"language": {"standard": 4, "dialect": 4, "mixed": 2, "english": 1},
                "style": {"terse": 3, "clinical": 3, "patient_story": 4},
                "coherence": {"ordered": 3, "loose": 5, "fragmented": 2}},
    },
    "ar_EG": {"tahrir": {"style": {"terse": 3, "clinical": 4, "patient_story": 3}}},
    "es_MX": {"centro_salud": {"style": {"terse": 3, "clinical": 4, "patient_story": 3}}},
}


def _mapping(value, name):
    if not isinstance(value, Mapping):
        raise ValueError(f"{name} must be an object")
    return value


def _profile(value, name):
    profile = {}
    for dimension, weights in _mapping(value, name).items():
        if dimension not in OPTIONS:
            raise ValueError(f"Unknown narrative dimension {name}.{dimension}")
        if isinstance(weights, str):
            weights = {weights: 1}
        weights = _mapping(weights, f"{name}.{dimension}")
        for option, weight in weights.items():
            if option not in OPTIONS[dimension]:
                raise ValueError(f"Unknown value {option!r} for {name}.{dimension}")
            if (type(weight) not in (int, float) or not isfinite(weight)
                    or weight < 0):
                raise ValueError(f"{name}.{dimension}.{option} must be a finite nonnegative weight")
        total = sum(weights.values())
        if not isfinite(total) or total <= 0:
            raise ValueError(f"{name}.{dimension} needs a finite positive total weight")
        # Use the declared order for stable draws even if config keys are reordered.
        profile[dimension] = {option: weights[option] for option in OPTIONS[dimension]
                              if option in weights}
    return profile


def _overrides(value, keys, name):
    value = _mapping(value, name)
    result = {}
    for key, profile in value.items():
        _require_key(key, keys, name)
        result[key] = _profile(profile, f"{name}.{key}")
    return result


def _require_key(key, keys, name):
    if key not in keys:
        raise ValueError(f"Unknown key {key!r} in {name}")


def resolve_profiles(locale, preset, settings):
    """Return effective profiles keyed by facility and document type."""
    if preset not in PRESETS:
        raise ValueError(f"Unknown narrative preset {preset!r}")
    settings = _mapping({} if settings is None else settings, "narrative_config")
    facilities = {f["id"]: f["doc_types"] for f in locale.facilities}
    doc_types = {doc_type for types in facilities.values() for doc_type in types}
    sections = {"defaults", "facilities", "doc_types", "facility_doc_types"}
    for key in settings:
        _require_key(key, sections, "narrative_config")
    by_facility = _overrides(settings.get("facilities", {}), facilities, "facilities")
    by_type = _overrides(settings.get("doc_types", {}), doc_types, "doc_types")
    combined = {}
    for key, values in _mapping(settings.get("facility_doc_types", {}),
                                "facility_doc_types").items():
        _require_key(key, facilities, "facility_doc_types")
        combined[key] = _overrides(values, facilities[key], f"facility_doc_types.{key}")
    defaults = _profile(settings.get("defaults", {}), "defaults")
    country_defaults = {"language": _LOCALE_LANGUAGE[locale.code]}
    facility_defaults = _FACILITY_DEFAULTS.get(locale.code, {})
    builtin_defaults = {
        (facility, kind): {
            **PRESETS[preset], **country_defaults, **_TYPE_DEFAULTS.get(kind, {}),
            **facility_defaults.get(facility, {}),
        } if preset == "balanced" else PRESETS[preset]
        for facility, types in facilities.items()
        for kind in types
    }
    return {
        (facility, kind): {
            **builtin_defaults[facility, kind], **defaults,
            **by_facility.get(facility, {}), **by_type.get(kind, {}),
            **combined.get(facility, {}).get(kind, {}),
        }
        for facility, types in facilities.items()
        for kind in types
    }


def sample_profile(profile, seed):
    return {
        dimension: Random(f"{seed}:{dimension}").choices(
            list(weights), weights=list(weights.values()),
        )[0]
        for dimension, weights in profile.items()
    }

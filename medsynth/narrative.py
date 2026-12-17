"""Plan factual narratives, render offline, and evaluate evidence in the source text."""

from collections import Counter
from dataclasses import dataclass, replace
from datetime import date
import re
from random import Random
import unicodedata

from .narrative_language import brief_note, clinical_sentence, fact_value, get_register, terse_label

FACT_BUDGETS = {"sparse": 3, "moderate": 6, "dense": 10}


@dataclass(frozen=True)
class Fact:
    key: str
    concept: str
    section: str
    value: object
    source_field: str | None = None
    contradiction: dict | None = None


def _facts(patient, clean, fields, document_date, doc_type):
    event_fields = {
        "discharge": ("diagnosis", "department"),
        "visit": ("diagnosis", "department"),
        "referral": ("referral_reason", "referral_to", "urgency"),
        "lab": (),
    }
    facts = [
        Fact(concept, concept, "event", clean[fields[concept]], fields[concept])
        for concept in event_fields[doc_type] if fields.get(concept) in clean
    ]
    lab_keys = [
        fields.get("lab_test_name", "test_name"), fields.get("lab_value", "result"),
        fields.get("lab_unit", "units"),
    ]
    for i, result in enumerate(clean.get("lab_results", [])):
        facts.append(Fact(f"lab.{i}", "lab", "event", tuple(result[key] for key in lab_keys),
                          "lab_results"))
    if doc_type == "lab" and facts:
        # Lead with an out-of-range result where the panel supplies one.
        flag = fields.get("lab_flag", "flag")
        facts.sort(key=lambda fact: clean["lab_results"][int(fact.key.split(".")[1])][flag] == "N")
    age = (date.fromisoformat(document_date) - date.fromisoformat(patient["date_of_birth"])).days // 365
    facts.extend((
        Fact("age", "age", "context", age, fields.get("age")),
        Fact("gender", "gender", "context", patient["gender"], fields.get("gender")),
        Fact("smoking", "smoking", "history", patient["smoking"], fields.get("smoking")),
        Fact("blood_type", "blood_type", "context", patient["blood_type"], fields.get("blood_type")),
        Fact("date", "date", "context", document_date, fields.get("date")),
    ))
    described = {fact.value for fact in facts if fact.concept in ("diagnosis", "referral_reason")}
    for concept, values in (("condition", patient["conditions"]), ("medication", patient["medications"])):
        # Negative statements are also facts, but a repeated primary diagnosis is already covered.
        for i, value in enumerate(values or [None]):
            if value not in described:
                facts.append(Fact(f"{concept}.{i}", concept, "history", value,
                                  fields.get(f"{concept}s")))
    return facts


def _apply_contradiction(facts, contradiction, clean, source):
    if contradiction is None:
        return
    for i, fact in enumerate(facts):
        field = fact.source_field
        if fact.concept != contradiction["type"] or field not in source:
            continue
        # Only seed a conflict when the matching source field survives with the clean value.
        if type(clean[field]) is not type(source[field]) or clean[field] != source[field]:  # noqa: E721
            continue
        updated = replace(fact, value=contradiction["narrative_value"], contradiction={
            "type": fact.concept,
            "field": field,
            "structured_value": source[field],
            "narrative_value": contradiction["narrative_value"],
        })
        facts[i] = updated
        return


def _select_facts(facts, profile, seed):
    completeness = profile["completeness"]
    if completeness == "partial":
        pool = [fact for fact in facts if fact.section != "context"]
    elif completeness == "selective":
        pool = [fact for fact in facts if fact.concept not in ("gender", "blood_type", "date")]
    else:
        pool = list(facts)

    coverage = ("event", "history", "context") if completeness == "complete" else ("event", "history")
    conflict = next((fact for fact in pool if fact.contradiction), None)
    chosen = []
    for section in coverage:
        first = next((fact for fact in pool if fact.section == section), None)
        if first is not None:
            chosen.append(conflict if conflict and conflict.section == section else first)
    if conflict and conflict not in chosen:
        chosen.append(conflict)

    remaining = [fact for fact in pool if fact not in chosen]
    Random(f"{seed}:facts").shuffle(remaining)
    budget = FACT_BUDGETS[profile["density"]]
    chosen.extend(remaining[:max(0, budget - len(chosen))])
    length_omissions = []
    if profile["length"] == "short":
        rng = Random(f"{seed}:short")
        maximum = {"sparse": 2, "moderate": 3, "dense": 5}[profile["density"]]
        if profile["style"] == "terse" and profile["density"] == "sparse" and rng.random() < 0.4:
            maximum = rng.randrange(0, 2)
        length_omissions = chosen[maximum:]
        chosen = chosen[:maximum]
    omitted = [
        {"scope": "narrative", "concept": fact.key, "reason": (
            "length" if fact in length_omissions else "density" if fact in pool else "completeness"
        )}
        for fact in facts if fact not in chosen
    ]
    return chosen, omitted


def _order(facts, coherence, rng):
    if coherence == "fragmented":
        rng.shuffle(facts)
    elif coherence == "loose" and len(facts) > 2:
        facts.insert(1, facts.pop())
    else:
        order = {"event": 0, "context": 1, "history": 2}
        facts.sort(key=lambda fact: order[fact.section])


def _word_count(text):
    return len(re.findall(r"[^\W_]+(?:['’+-][^\W_]+)*", text))


def _clause(fact, locale, register, value_register, style, long, occurrence):
    value = fact_value(fact.concept, fact.value, locale, value_register)
    label = register.labels[fact.concept]
    no_diagnosis = (fact.concept == "diagnosis"
                    and fact.value == locale.fallback_strings.get("no_diagnosis"))
    if style == "patient_story":
        if no_diagnosis:
            return register.story["no_diagnosis"]
        if fact.value is None and fact.concept in ("condition", "medication"):
            return register.story[f"no_{fact.concept}"]
        template = register.story.get(fact.concept, register.story["default"])
        if isinstance(template, tuple):
            template = template[occurrence % len(template)]
        return template.format(label=label, value=value)
    if style == "terse":
        return f"{terse_label(register, fact.concept)} {value}"
    if long and fact.value is not None and not no_diagnosis and occurrence == 0:
        return clinical_sentence(fact.concept, value, locale, register)
    return f"{label}: {value}"


def _patient_story(parts, register, length, coherence, rng):
    """Weave a non-medical scene around the selected facts without padding to a word count."""
    if length == "short":
        return parts
    opening, detour, interruption, return_to_story = rng.choice(register.scenes)
    middle = max(1, len(parts) // 2)
    if length == "medium":
        aside = interruption if coherence != "ordered" else detour
        return [opening, *parts[:middle], aside, *parts[middle:]]
    if coherence == "fragmented":
        return [interruption, *parts[:middle], opening, detour, *parts[middle:], return_to_story]
    if coherence == "loose":
        interruption = f"{rng.choice(register.transitions)} {interruption}"
    return [opening, *parts[:middle], detour, interruption, *parts[middle:], return_to_story]


def plan_narrative(patient, clean, source, fields, document_date, doc_type, locale,
                   contradiction, profile, seed):
    """Return the template text, fact clauses and intentional omissions."""
    facts = _facts(patient, clean, fields, document_date, doc_type)
    _apply_contradiction(facts, contradiction, clean, source)
    selected, omissions = _select_facts(facts, profile, seed)
    rng = Random(f"{seed}:wording")
    _order(selected, profile["coherence"], rng)

    language = profile["language"]
    style = profile["style"]
    length = profile["length"]
    coherence = profile["coherence"]
    register = get_register(locale, language)
    english = get_register(locale, "english")
    if not selected:
        text = brief_note(register, doc_type)
        if language == "mixed":
            text = f"{text}. {brief_note(english, doc_type)}"
        return text, [], omissions
    clauses = []
    rendered = Counter()
    for i, fact in enumerate(selected):
        # Alternate whole English clauses with local clauses containing English medical terms.
        clause_register = english if language == "mixed" and i % 3 == 0 else register
        value_register = english if language == "mixed" and i % 3 != 2 else register
        key = (id(clause_register), fact.concept)
        clauses.append((fact, _clause(fact, locale, clause_register, value_register, style,
                                     length == "long", rendered[key])))
        rendered[key] += 1
    parts = [clause for _, clause in clauses]
    if style == "patient_story":
        parts = _patient_story(parts, register, length, coherence, rng)
    if style == "clinical" or (language == "mixed" and len(clauses) == 1):
        parts.insert(0, rng.choice(register.openers[doc_type]))
    if coherence == "fragmented":
        joiner = "\n"
    else:
        joiner = " | " if style == "terse" else ". "
    end = "." if joiner == ". " else ""
    return joiner.join(part.rstrip(".") for part in parts) + end, clauses, omissions


def describe_narrative(text, clean_text, clauses, omissions):
    """Measure emitted text and report the surviving source spans."""
    rendered = []
    evidence = []
    for fact, clause in clauses:
        # OCR may alter whitespace without obscuring the fact. Save the original span.
        phrase = r"\s+".join(re.escape(word) for word in clause.split())
        pattern = re.compile(r"(?<!\w)" + phrase + r"(?!\w)", re.IGNORECASE)
        if pattern.search(clean_text):
            rendered.append(fact.key)
        match = pattern.search(text)
        if match:
            evidence.append((fact, match))
    found = {fact.key for fact, _ in evidence}
    contradictions = [{**fact.contradiction, "evidence": match.group()}
                      for fact, match in evidence if fact.contradiction]
    omissions.extend({
        "scope": "narrative", "concept": fact.key,
        "reason": "text_noise" if fact.key in rendered else "unverified",
    } for fact, _ in clauses if fact.key not in found)
    scripts = {}
    for char in text:
        script = unicodedata.name(char, "").split(" ", 1)[0].lower()
        if char.isalpha() and script in ("latin", "arabic", "hebrew"):
            scripts[script] = scripts.get(script, 0) + 1
    return {
        "word_count": _word_count(text),
        "character_count": len(text),
        "line_count": len(text.splitlines()),
        "sentence_count": len(re.findall(r"[.!?؟](?=\s|$)", text)),
        "planned_fact_count": len(clauses),
        "rendered_fact_count": len(rendered),
        "fact_count": len(evidence),
        "facts": [fact.key for fact, _ in evidence],
        "sections": sorted({fact.section for fact, _ in evidence}),
        "section_order": [
            fact.section for fact, _ in sorted(evidence, key=lambda pair: pair[1].start())
        ],
        "letter_counts": scripts,
    }, contradictions

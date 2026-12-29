"""Check that every penalty, duration, and amount in an answer comes from the cited evidence.

A number the user wrote in their own story ("umur 16 tahun", "HP seharga 300 ribu") is a fact, not a
legal claim, so repeating it is fine as long as the answer does not present it as the punishment.
"""

from __future__ import annotations

import re

from .legal_basis import FINE_CATEGORY_RE


DURATION_RE = re.compile(
    r"\b(\d+)\s*(?:\(\s*[a-z]+(?:\s+[a-z]+)*\s*\)\s*)?(tahun|bulan|hari)\b(?!\s+20\d{2}\b)",
    re.IGNORECASE,
)
_SCALES = {
    "ribu": 10**3, "rb": 10**3, "juta": 10**6, "jt": 10**6,
    "miliar": 10**9, "milyar": 10**9, "triliun": 10**12,
}
_SCALE = "|".join(_SCALES)
AMOUNT_RE = re.compile(
    rf"\bRp\.?\s*(\d[\d.,]*)(?:\s*({_SCALE})\b)?|\b(\d[\d.,]*)\s*({_SCALE})\b",
    re.IGNORECASE,
)
FRACTION_RE = re.compile(r"\b(1/3|1/2|2/3|sepertiga|satu\s+per\s+tiga|setengah|dua\s+per\s+tiga)\b", re.IGNORECASE)
_FRACTIONS = {
    "1/3": "1/3", "sepertiga": "1/3", "satu per tiga": "1/3",
    "1/2": "1/2", "setengah": "1/2",
    "2/3": "2/3", "dua per tiga": "2/3",
}
EXTREME_PENALTY_RE = re.compile(r"\b(seumur\s+hidup|(?:pidana|hukuman|dihukum|dipidana)\s+mati)\b", re.IGNORECASE)
PENALTY_CONTEXT_RE = re.compile(
    r"\b(?:pidana|dipidana|penjara|dipenjara|kurungan|denda|didenda|hukuman|dihukum|ancaman|diancam|sanksi)",
    re.IGNORECASE,
)
NEGATION_RE = re.compile(r"\b(?:bukan|tidak|bukanlah)\s+(?:\w+\s+){0,3}$", re.IGNORECASE)
SENTENCE_START_RE = re.compile(r"[.;!?]\s")


def _rupiah(number: str, scale: str | None) -> int:
    number = number.rstrip(".,")
    if scale:
        decimal = number if re.fullmatch(r"\d+\.\d{1,2}", number) else number.replace(".", "").replace(",", ".")
        return round(float(decimal) * _SCALES[scale.casefold()])
    return int(re.sub(r"\D", "", re.sub(r",\d{2}$", "", number)) or 0)


def _amount(match: re.Match[str]) -> int:
    return _rupiah(match.group(1) or match.group(3), match.group(2) or match.group(4))


def _duration(match: re.Match[str]) -> tuple[int, str]:
    return int(match.group(1)), match.group(2).casefold()


def _fraction(match: re.Match[str]) -> str:
    return _FRACTIONS[re.sub(r"\s+", " ", match.group(1)).casefold()]


def _extreme(match: re.Match[str]) -> str:
    return "seumur hidup" if "hidup" in match.group(1).casefold() else "pidana mati"


def _sentence_before(text: str, position: int, width: int = 90) -> str:
    before = text[max(0, position - width) : position]
    starts = list(SENTENCE_START_RE.finditer(before))
    return before[starts[-1].end() :] if starts else before


# (pattern, how to read a match, may the user's own number appear outside a penalty)
_CHECKS = (
    (DURATION_RE, _duration, True),
    (AMOUNT_RE, _amount, True),
    (FINE_CATEGORY_RE, lambda match: match.group(1), False),
    (FRACTION_RE, _fraction, False),
    (EXTREME_PENALTY_RE, _extreme, False),
)


def unsupported_claims(prose: str, cited_text: str, question: str) -> list[str]:
    """Return the measures in `prose` that neither the cited evidence nor the user's story supports."""
    prose, cited_text, question = (re.sub(r"\s+", " ", text) for text in (prose, cited_text, question))
    problems: list[str] = []
    for pattern, read, story_value in _CHECKS:
        in_evidence = {read(match) for match in pattern.finditer(cited_text)}
        in_question = {read(match) for match in pattern.finditer(question)}
        for match in pattern.finditer(prose):
            value = read(match)
            if value in in_evidence:
                continue
            if value in in_question:
                before = _sentence_before(prose, match.start())
                # "bukan 5 tahun" corrects the user; "umur 16 tahun" repeats a fact of the story.
                if NEGATION_RE.search(before) or (story_value and not PENALTY_CONTEXT_RE.search(before)):
                    continue
            problems.append(match.group(0).strip(" .,"))
    return list(dict.fromkeys(problems))

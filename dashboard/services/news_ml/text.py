import math
import re
from .config import _NEGATION_TOKENS, _TOPIC_PHRASE_MAP
from .lexicon import COMMODITY_BEARISH_GROUPS, COMMODITY_BULLISH_GROUPS, FX_IDR_DOWN_GROUPS, FX_IDR_UP_GROUPS


def _normalize_topic_text(text: str) -> str:
    result = text
    for pattern, replacement in _TOPIC_PHRASE_MAP:
        result = pattern.sub(replacement, result)
    return result


def _build_polarity_matcher(
    pos_groups: dict[str, tuple[str, ...]],
    neg_groups: dict[str, tuple[str, ...]],
) -> tuple[re.Pattern, dict[str, tuple[int, str]]]:
    lookup: dict[str, tuple[int, str]] = {}
    for canonical, phrases in pos_groups.items():
        for phrase in phrases:
            key = " ".join(re.split(r"[\s-]+", phrase.strip().lower()))
            lookup[key] = (1, canonical)
    for canonical, phrases in neg_groups.items():
        for phrase in phrases:
            key = " ".join(re.split(r"[\s-]+", phrase.strip().lower()))
            lookup[key] = (-1, canonical)

    ordered_terms = sorted(lookup.keys(), key=len, reverse=True)
    pattern = re.compile(
        "|".join(
            r"\b" + r"[\s-]+".join(re.escape(part) for part in term.split()) + r"\b"
            for term in ordered_terms
        )
    )
    return pattern, lookup


_COMMODITY_POLARITY_PATTERN, _COMMODITY_POLARITY_LOOKUP = _build_polarity_matcher(
    COMMODITY_BULLISH_GROUPS,
    COMMODITY_BEARISH_GROUPS,
)


_FX_POLARITY_PATTERN, _FX_POLARITY_LOOKUP = _build_polarity_matcher(
    FX_IDR_UP_GROUPS,
    FX_IDR_DOWN_GROUPS,
)


def _is_negated(text: str, start_idx: int) -> bool:
    prefix = text[max(0, start_idx - 36):start_idx]
    clause_tail = re.split(r"[.,;:!?]|\b(?:but|however|while|although|yet)\b", prefix)[-1]
    tokens = re.findall(r"[a-z]+", clause_tail)
    return any(tok in _NEGATION_TOKENS for tok in tokens[-3:])


def _polarity_score(text: str, is_fx: bool = False) -> float:
    lowered = text.lower()
    pattern, lookup = (
        (_FX_POLARITY_PATTERN, _FX_POLARITY_LOOKUP)
        if is_fx
        else (_COMMODITY_POLARITY_PATTERN, _COMMODITY_POLARITY_LOOKUP)
    )
    matched_pos = set()
    matched_neg = set()

    for match in pattern.finditer(lowered):
        normalized = " ".join(re.split(r"[\s-]+", match.group(0)))
        entry = lookup.get(normalized)
        if entry is None:
            continue
        direction, canonical = entry
        if _is_negated(lowered, match.start()):
            direction = -direction
        if direction > 0:
            matched_pos.add(canonical)
        else:
            matched_neg.add(canonical)

    pos = len(matched_pos)
    neg = len(matched_neg)
    if pos == 0 and neg == 0:
        return 0.0
    return (pos - neg) / (pos + neg)


def _allocate_percentages(items: list[tuple[str, float]]) -> list[int]:
    total = sum(v for _, v in items)
    if total <= 0:
        return [0 for _ in items]
    exact = [(v / total) * 100.0 for _, v in items]
    floors = [int(math.floor(x)) for x in exact]
    remainder = 100 - sum(floors)
    order = sorted(
        range(len(items)),
        key=lambda i: (exact[i] - floors[i], exact[i]),
        reverse=True,
    )
    for idx in order[:remainder]:
        floors[idx] += 1
    return floors

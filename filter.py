# filter.py
# Applies pre-LLM filters to raw scraped signals.
# Drops signals related to saturated categories, high budgets,
# excluded expertise areas, and coastal/tourist Goa.

from config import (
    SATURATED_CATEGORIES,
    HIGH_BUDGET_SIGNALS,
    EXCLUDED_IDEA_SIGNALS,
    COASTAL_SIGNALS,
)


def _contains_any(text: str, keywords: list[str]) -> bool:
    text_lower = text.lower()
    return any(keyword.lower() in text_lower for keyword in keywords)


def filter_signals(raw_signals: list[str]) -> list[str]:
    filtered = []
    for signal in raw_signals:
        if not signal or len(signal.strip()) < 20:
            continue
        if _contains_any(signal, SATURATED_CATEGORIES):
            continue
        if _contains_any(signal, HIGH_BUDGET_SIGNALS):
            continue
        if _contains_any(signal, EXCLUDED_IDEA_SIGNALS):
            continue
        if _contains_any(signal, COASTAL_SIGNALS):
            continue
        filtered.append(signal.strip())
    return filtered


def deduplicate_signals(signals: list[str]) -> list[str]:
    seen = set()
    unique = []
    for signal in signals:
        normalised = signal.lower().strip()
        if normalised not in seen:
            seen.add(normalised)
            unique.append(signal)
    return unique


def prepare_signals(raw_signals: list[str]) -> list[str]:
    filtered = filter_signals(raw_signals)
    unique = deduplicate_signals(filtered)
    # Cap at 100 signals to keep the LLM prompt within a reasonable size
    return unique[:100]
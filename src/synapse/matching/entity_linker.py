"""Resolve exact aliases and suggest likely spellings for human review."""

from difflib import SequenceMatcher
from ..ingest.skill_extractor import vocabulary


def resolve(term):
    text = " ".join(term.split())
    for name, matched in vocabulary().find(text).items():
        if matched == text:
            return name
    return None


def suggest(term, threshold=.85):
    if not 0 <= threshold <= 1:
        raise ValueError("Threshold must be between zero and one.")
    term = term.strip()
    exact = resolve(term)
    if exact:
        return exact, 1.0
    if len(term) < 4:
        return None, 0.
    best, name = max((SequenceMatcher(None, term.casefold(), alias).ratio(), name)
                     for alias, name in vocabulary().terms.items())
    return (name if best >= threshold else None), best

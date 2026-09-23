"""List the spellings accepted for each canonical skill."""

from collections import defaultdict
from ..ingest.skill_extractor import vocabulary


def by_skill():
    groups = defaultdict(list)
    for term, name in vocabulary().terms.items():
        if term != name.casefold():
            groups[name].append(term)
    return {name: sorted(terms) for name, terms in sorted(groups.items())}

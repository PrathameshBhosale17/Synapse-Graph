"""Local evidence with the same aliases as the web interface."""

from functools import lru_cache

from synapse_graph.documents import Vocabulary
from synapse_graph.graph import load


@lru_cache(maxsize=1)
def vocabulary():
    return Vocabulary(load()[0]["skills"])


def evidence(text):
    return vocabulary().find(text)

"""Provide a score and the literal words found in each input."""

from synapse_graph.graph import load
from synapse_graph.scoring import Rules, rank, score
from ..ingest.skill_extractor import evidence


def compare_text(job, resume, rules=Rules()):
    required, held = evidence(job), evidence(resume)
    result = score(load()[1], required, held, rules)
    return dict(required=required, held=held, **result)

"""Select the evidence provider for a single passage."""

from synapse_graph.assistant import cloud_skills
from .skill_extractor import evidence, vocabulary


def extract(text, *, hosted=False):
    if not text.strip() or len(text) > 80000:
        raise ValueError("Supply a nonempty document up to 80,000 characters.")
    if hosted and len(text.split()) > 620:
        raise ValueError("Use the checkpointed ingestion pipeline for long passages.")
    return cloud_skills(text, vocabulary()) if hosted else evidence(text)

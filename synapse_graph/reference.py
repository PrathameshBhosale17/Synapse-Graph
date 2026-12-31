"""Optional weighted ranking with the pinned sparse research graph."""

import hashlib
import json
import math
import os
from pathlib import Path

import networkx as nx


DIGEST = "a74b358908177b993818fde72983a8a591577099492c8120cbb1ebf51c52ac59"


def location():
    return Path(os.getenv("SYNAPSE_STATE") or "private") / "reference-sparse.json"


def network(skills, edges):
    graph = nx.Graph()
    graph.add_nodes_from(skills)
    # Keep full precision until the final score, as in the published experiment.
    graph.add_weighted_edges_from(((a, b, 1 - w) for a, b, w in edges), weight="cost")
    return graph


def load_reference(skills):
    path = location()
    if not path.is_file():
        return None
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Reference graph checksum mismatch. Rebuild with python -m synapse.eval.history.")
    return network(skills, json.loads(raw))


def weighted_score(graph, demand, held):
    """Return the normalized research score plus its per-requirement evidence."""
    if not demand or any(not math.isfinite(w) or w <= 0 for w in demand.values()):
        raise ValueError("Use positive, finite requirement weights.")
    held = set(held)
    direct = related = 0.
    details = []
    for skill, weight in demand.items():
        if skill in held:
            status, points, path, distance, hops = "direct", weight, [skill], 0., 0
            direct += points
        else:
            status, points, path, distance, hops = "missing", 0., [], None, None
            nearby = nx.single_source_shortest_path_length(graph, skill, cutoff=2)
            hops = min((nearby[s] for s in held if s in nearby), default=None)
            if hops is not None:
                costs, paths = nx.single_source_dijkstra(graph, skill, cutoff=.70, weight="cost")
                best = min(((costs[s], s) for s in held if s in costs), default=None)
                if best is not None:
                    distance, source = best
                    path = list(reversed(paths[source]))
                    status, points = "related", weight * 2 * (1 - distance)
                    related += points
        details.append(dict(skill=skill, status=status, weight=weight, credit=round(points, 6),
                            distance=distance, min_hops=hops, path=path))
    total = sum(demand.values())
    return dict(score=round((direct + related) / total, 3), details=details,
                scoring="reference", total_weight=total)

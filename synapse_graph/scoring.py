"""Score explicit job requirements against the skills in one profile."""

from dataclasses import dataclass
from typing import Iterable

import networkx as nx

from .reference import weighted_score


@dataclass(frozen=True)
class Rules:
    max_distance: float = 0.30
    max_hops: int = 2
    credit_scale: float = 2.0
    credit_limit: float = 0.90


def build_network(skills, links):
    network = nx.Graph()
    network.add_nodes_from(sorted(skills))
    for left, right, similarity in sorted(links):
        if left not in network or right not in network or left == right:
            raise ValueError("Invalid skill pair")
        if not 0 <= similarity <= 1:
            raise ValueError("Similarity must be between zero and one")
        network.add_edge(left, right, cost=round(1 - similarity, 6))
    return network


def score(network: nx.Graph, required: Iterable[str], held: Iterable[str],
          rules: Rules = Rules()) -> dict:
    """Return the exact contribution and supporting path of each requirement."""
    needs = sorted(set(required))
    if not needs:
        raise ValueError("Specify at least one known job skill.")
    starts = sorted(set(held).intersection(network))
    costs, routes, hops = {}, {}, {}
    if starts:
        costs, routes = nx.multi_source_dijkstra(network, starts, weight="cost")
        # A longer path can cost less. Check the minimum hop count separately.
        hops = nx.multi_source_dijkstra_path_length(network, starts, weight=None)

    rows = []
    for skill in needs:
        cost = round(costs[skill], 6) if skill in costs else None
        steps = hops.get(skill)
        if skill in starts:
            status, credit = "direct", 1.0
        elif cost is None or cost > rules.max_distance or steps > rules.max_hops:
            status, credit = "missing", 0.0
        else:
            status = "related"
            credit = min(rules.credit_limit, (1 - cost) * rules.credit_scale)
        rows.append(dict(skill=skill, status=status, credit=round(credit, 6),
                         distance=cost, min_hops=steps, path=routes.get(skill, [])))

    points = sum(row["credit"] for row in rows)
    return {"score": round(points / len(needs), 3), "details": rows}


def rank(network, required, profiles, *, reference=False):
    if reference:
        needs = required if isinstance(required, dict) else dict.fromkeys(required, 1.)
        evaluate = weighted_score
    else:
        needs = tuple(required)
        evaluate = score
    if not needs:
        raise ValueError("Specify at least one known job skill.")
    results = [dict(id=p["id"], name=p["name"], **evaluate(network, needs, p["skills"]))
               for p in profiles]
    return sorted(results, key=lambda r: (-r["score"], r["name"].casefold(), r["id"]))

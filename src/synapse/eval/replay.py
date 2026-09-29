"""Evaluate seven fixed methods on the upstream synthetic v2 fixture, without training."""

import argparse
from functools import lru_cache
from collections import Counter
from hashlib import sha256
from itertools import groupby
import json
from math import log, log2, sqrt
from pathlib import Path

import networkx as nx
import numpy as np

from synapse_graph.graph import load
from synapse_graph.scoring import score
from .density import measure, similarities, write
from .history import ARCHIVES, read_edges
from .metrics import summarize

SOURCE = "https://github.com/subhrajit36/Synapse/blob/8a5c0a58eceea7590ea83bd4d2743cedc952e29b/data/eval/v2/dataset.json"
DIGEST = "5a09aad8ffdfe2138968c892270452319bd1acbf6b9edd2ce3a0c2ee1ac5cb1b"


def read_jobs(path, skills):
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Expected the pinned upstream v2 dataset. See the replay guide.")
    jobs = json.loads(raw)["jds"]
    if Counter(job["split"] for job in jobs) != {"train": 15, "heldout": 15}:
        raise ValueError("Invalid split.")
    if sum(len(j["candidates"]) for j in jobs) != 540:
        raise ValueError("Unexpected number of candidate and job pairs.")
    for job in jobs:
        people = job["candidates"]
        counts = Counter(p["grade"] for p in people)
        if counts[1] != 6 or counts[2] != 6 or not set(job["jd_skills"]) <= skills:
            raise ValueError("Unexpected reference job.")
        if any(not set(p["skills"]) <= skills for p in people):
            raise ValueError("Candidate uses an unknown skill.")
    return jobs


def quality(grades, values):
    """Grade-2 versus grade-1 preference and tie-averaged linear-gain nDCG."""
    if len(grades) != len(values) or not np.isfinite(values).all():
        raise ValueError("Expected one finite score per candidate.")
    v, g = np.asarray(values), np.asarray(grades)
    if not (np.any(g == 2) and np.any(g == 1)):
        raise ValueError("Each job needs bridgeable and weak profiles.")
    diff = v[g == 2, None] - v[g == 1]
    win = float(((diff > 0) + .5 * (diff == 0)).mean())
    discounts = [1 / log2(i + 2) for i in range(min(10, len(grades)))]
    best = sum(d * grade for d, grade in zip(discounts, sorted(grades, reverse=True)))
    dcg, start = 0., 0
    for _, group in groupby(sorted(zip(values, grades), reverse=True), key=lambda pair: pair[0]):
        tied = [grade for _, grade in group]
        dcg += sum(tied) / len(tied) * sum(discounts[start:start + len(tied)])
        start += len(tied)
    return win, dcg / best


def term_cosine(documents):
    freq = Counter(skill for doc in documents for skill in set(doc))
    weights = {k: (1 + log((1 + len(documents)) / (1 + n))) ** 2 for k,n in freq.items()}

    def mass(items):
        return sum(weights[k] for k in sorted(items))

    target = set(documents[0])
    return [round(mass(target.intersection(doc)) / sqrt(mass(target) * mass(doc)), 10)
            for doc in documents[1:]]


def historical_ranker(graph):
    """Research-only scoring with weighted demand, no credit cap and a separate hop test."""
    @lru_cache(maxsize=256)
    def paths(skill):
        costs = nx.single_source_dijkstra_path_length(graph, skill, cutoff=.70, weight="cost")
        within_two = nx.single_source_shortest_path_length(graph, skill, cutoff=2)
        return costs, within_two

    def evaluate(demand, held):
        direct, related = 0., 0.
        for skill, weight in demand.items():
            if skill in held:
                direct += weight
                continue
            distances, nearby = paths(skill)
            if any(name in nearby for name in held):
                distance = min((distances.get(name, 1.) for name in held), default=1.)
                if distance <= .70:
                    related += weight * 2 * (1 - distance)
        return round((direct + related) / sum(demand.values()), 3)
    return evaluate


def methods(job, graph, historical, encoder):
    demand = job["jd_skills"]
    people = [p["skills"] for p in job["candidates"]]
    documents = [list(demand), *people]
    encoded = list(encoder.embed([", ".join(doc) for doc in documents]))
    scores = {"BGE cosine": similarities(encoded)[0, 1:].tolist(),
              "TF-IDF": term_cosine(documents), "Direct only": [], "Active graph": []}
    for held in people:
        result = score(graph, demand, held)
        scores["Active graph"].append(result["score"])
        scores["Direct only"].append(len(set(held).intersection(demand)) / len(demand))
    for name, ranker in historical.items():
        scores[name] = [ranker(demand, held) for held in people]
    return scores


def run(path, reference):
    catalog, graph = load()
    jobs = read_jobs(path, set(graph))
    historical = {"Sparse weighted": historical_ranker(graph)}
    archives = {}
    for label, (revision, digest) in ARCHIVES.items():
        edges = read_edges(reference, revision, digest, set(graph))
        network = nx.Graph()
        network.add_nodes_from(graph)
        network.add_weighted_edges_from(((a,b,1-w) for a,b,w in edges), weight="cost")
        historical[label] = historical_ranker(network)
        archives[label] = dict(revision=revision, sha256=digest, links=len(edges),
                               density=round(nx.density(network), 8))
    audit, model, _ = measure(catalog)
    write(audit)
    report = dict(source=SOURCE, sha256=DIGEST, jobs=len(jobs), profiles=0, bootstrap=1000,
                  seed=123, synthetic=True, reference_graphs=archives, splits={})
    for split in ("train", "heldout"):
        group = [job for job in jobs if job["split"] == split]
        rows = {}
        for job in group:
            grades = [p["grade"] for p in job["candidates"]]
            result = methods(job, graph, historical, model)
            rows[job["jd_id"]] = {name: quality(grades, v) for name, v in result.items()}
            report["profiles"] += len(grades)
        stats = {}
        for name in next(iter(rows.values())):
            scores = np.array([r[name] for r in rows.values()])
            baseline = np.array([r["BGE cosine"] for r in rows.values()])
            stats[name] = dict(metrics=summarize(scores), delta_vs_cosine=summarize(scores-baseline))
        report["splits"][split] = dict(jobs=len(group), profiles=sum(len(j["candidates"]) for j in group),
                                       methods=stats, per_job=rows)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--reference-repo", required=True, type=Path)
    args = parser.parse_args()
    report = run(args.dataset, args.reference_repo)
    Path("reports/replay.json").write_text(json.dumps(report, indent=2) + "\n",
                                          encoding="utf-8", newline="\n")
    for name, row in report["splits"]["heldout"]["methods"].items():
        print(name, row["metrics"], row["delta_vs_cosine"]["pair_preference"]["mean"])

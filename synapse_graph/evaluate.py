"""Compare scoring rules on synthetic examples using occupation membership as a proxy."""

from collections import Counter, defaultdict
from itertools import combinations, groupby
import json
from math import log, log2, sqrt
from pathlib import Path
from statistics import mean

import numpy as np

from .assistant import MODEL
from .benchmark import examples
from .graph import load
from .relationships import network
from .scoring import Rules, build_network, score


def dcg(values):
    return sum((2**value - 1) / log2(i + 2) for i, value in enumerate(values[:10]))


def metrics(job, scores):
    # Tied pairs earn half credit. Compute expected DCG across all tie orders.
    wins = mean((1 if a > b else .5 if a == b else 0)
                for a, b in zip(scores[1:17:2], scores[2:17:2]))
    relevance = [len(set(p["skills"]) & set(job["required"])) + .5*(p["tier"] == "same role")
                 for p in job["profiles"]]
    ranked = sorted(zip(scores, relevance), reverse=True)
    expected = 0
    offset = 0
    for _, tied in groupby(ranked, key=lambda x: x[0]):
        gains = [2**v - 1 for _, v in tied]
        expected += mean(gains) * sum(1/log2(i+2) for i in range(offset, min(10, offset+len(gains))))
        offset += len(gains)
    return wins, expected / dcg(sorted(relevance, reverse=True))


def compare(catalog, graph, labels=None):
    groups = defaultdict(list)
    for name, category in catalog["skills"].items():
        groups[category].append(name)
    links = [(a,b,.8) for group in groups.values() for a,b in combinations(group, 2)]
    models = {"embedding": (graph, Rules()),
              "category": (build_network(catalog["skills"], links), Rules())}
    if labels is not None:
        if (labels["model"] != MODEL or
                [(r["left"], r["right"]) for r in labels["rows"]] !=
                [(a,b) for a,b,_ in catalog["links"]]):
            raise ValueError("Finish labeling the current catalog before comparing typed graphs.")
        for include in (False, True):
            name = "substitutes + prerequisites" if include else "substitutes"
            models[name] = (network(catalog["skills"], labels["rows"], include),
                            Rules(max_distance=.6 if include else .3))
    results = defaultdict(list)
    for job in examples(catalog):
        target = set(job["required"])
        profiles = [set(p["skills"]) for p in job["profiles"]]
        for name, (net, rules) in models.items():
            scores = [score(net, target, skills, rules)["score"] for skills in profiles]
            results[name].append(metrics(job, scores))
        direct = [len(target & s) / len(target) for s in profiles]
        results["direct only"].append(metrics(job, direct))
        results["flat gap credit"].append(metrics(job, [round(.9+.1*v, 8) for v in direct]))
        freq = Counter(s for profile in profiles for s in profile)
        weights = {s:(1+log((1+len(profiles))/(1+freq[s])))**2 for s in target.union(*profiles)}

        def mass(terms):
            return sum(weights[s] for s in sorted(terms))

        cosine = [round(mass(target & s)/sqrt(mass(target)*mass(s)), 8) for s in profiles]
        results["TF-IDF cosine"].append(metrics(job, cosine))
    return results


def interval(pairs):
    sample = np.array(pairs)
    rng = np.random.default_rng(123)
    bootstrap = sample[rng.integers(len(sample), size=(1000, len(sample)))].mean(axis=1)
    low, high = np.quantile(bootstrap, [.025, .975], axis=0)
    return "   ".join(f"{v:.3f} [{a:.3f}, {b:.3f}]" for v,a,b in zip(sample.mean(axis=0), low, high))


if __name__ == "__main__":
    path = Path("private/relationships.json")
    labels = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    if labels is None:
        print("No typed labels. Skipping the two optional relationship graphs.")
    print("Synthetic proxy only            Pair preference       nDCG@10")
    for name, rows in compare(*load(), labels).items():
        print(f"{name:30}", interval(rows))

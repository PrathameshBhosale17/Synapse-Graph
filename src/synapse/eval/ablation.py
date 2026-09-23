"""Measure how the related-skill cutoff affects scores."""

from synapse_graph.graph import load
from synapse_graph.benchmark import examples
from synapse_graph.scoring import Rules, score
from .metrics import metrics, summarize


def sweep():
    catalog, graph = load()
    jobs = examples(catalog)
    for cutoff in (0, .20, .30, .40):
        rule = Rules(max_distance=cutoff, max_hops=2 if cutoff else 0)
        rows = []
        for job in jobs:
            scores = [score(graph, job["required"], p["skills"], rule)["score"]
                      for p in job["profiles"]]
            rows.append(metrics(job, scores))
        yield cutoff, summarize(rows)


if __name__ == "__main__":
    for cutoff, results in sweep():
        print(cutoff, results)

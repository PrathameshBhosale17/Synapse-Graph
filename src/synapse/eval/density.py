"""Measure the effect of swapping embedders while keeping all input phrases fixed."""

from importlib.metadata import version
import json
from pathlib import Path

import numpy as np

from synapse_graph.graph import ANCHORS, MODEL, load, nearest

MINI = "sentence-transformers/all-MiniLM-L6-v2"
FLOOR = .60


def unit(vectors):
    matrix = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or (norms == 0).any():
        raise ValueError("Invalid embedding.")
    return matrix / norms


def similarities(vectors):
    x = unit(vectors)
    return np.clip(x @ x.T, -1., 1.)


def threshold_pairs(names, matrix):
    i, j = np.triu_indices(len(names), 1)
    return [(names[a], names[b], float(matrix[a, b]))
            for a,b in zip(i, j) if matrix[a, b] >= FLOOR]


def audit(catalog, embeddings):
    names = list(catalog["skills"])
    capacity = len(names) * (len(names) - 1) // 2
    summary = {"skills": len(names), "possible_pairs": capacity, "threshold": FLOOR,
               "versions": {pkg: version(pkg) for pkg in ("fastembed", "onnxruntime", "numpy")}}
    for model, vectors in embeddings.items():
        sims = similarities(vectors)
        if len(sims) != len(names):
            raise ValueError("Expected one embedding for each skill.")
        count = len(threshold_pairs(names, sims))
        median = np.median(sims[np.triu_indices(len(names), 1)])
        summary[model] = {"median_cosine": round(float(median), 6), "pairs": count,
                          "density": round(count / capacity, 8)}
    # Verify that a fresh build agrees with the shipped network. Never overwrite it.
    edges = nearest(names, embeddings[MODEL])
    for a,b,w in ANCHORS:
        edges.setdefault((a,b), w)
    live = {(a,b): weight for a,b,weight in catalog["links"]}
    summary["active"] = {
        "pairs": len(live), "density": round(len(live) / capacity, 8),
        "rebuilt_pairs": len(edges), "common_pairs": len(edges.keys() & live.keys()),
        "unchanged_weights": len(edges.items() & live.items()),
    }
    if len(live) > 6 * len(names) or len(edges) > 6 * len(names):
        raise ValueError("Skill graph exceeds the sparse build budget.")
    return summary


def measure(catalog):
    from fastembed import TextEmbedding

    texts = [f"{skill} ({category})" for skill, category in catalog["skills"].items()]
    vectors = {}
    for name in (MINI, MODEL):
        model = TextEmbedding(model_name=name, threads=2)
        vectors[name] = list(model.embed(texts, batch_size=256))
    return audit(catalog, vectors), model, similarities(vectors[MODEL])


def write(summary):
    path = Path("reports/density.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    data, _ = load()
    result, _, _ = measure(data)
    write(result)
    print(json.dumps(result, indent=2))

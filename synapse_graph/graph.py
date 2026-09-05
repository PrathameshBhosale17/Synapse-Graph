"""Build a portable graph. Serving needs no model download."""

import json
from pathlib import Path

from .scoring import build_network

ARTIFACT = Path(__file__).with_name("catalog.json")
MODEL = "BAAI/bge-small-en-v1.5"
ANCHORS = [
    ("Django", "FastAPI", .72),
    ("BERT", "Hugging Face", .70),
    ("Hugging Face", "PyTorch", .70),
    ("Hugging Face", "LangChain", .68),
]


def nearest(names, vectors, k=5):
    import numpy as np

    matrix = np.array(vectors, dtype=np.float32)
    norm = np.linalg.norm(matrix, axis=1, keepdims=True)
    if len(matrix) != len(names) or (norm == 0).any() or not np.isfinite(norm).all():
        raise ValueError("Expected a nonzero vector per skill")
    unit = matrix / norm
    sims = unit @ unit.T
    np.fill_diagonal(sims, -1)
    edges = {}
    for i, row in enumerate(sims):
        for j in np.argsort(-row, kind="stable")[:k]:
            if row[j] >= .3:
                pair = tuple(sorted([names[i], names[j]]))
                edges[pair] = round(float(row[j]), 3)
    return edges


def generate():
    from fastembed import TextEmbedding
    from .taxonomy import taxonomy

    data = taxonomy()
    names = list(data["skills"])
    texts = [f"{name} ({data['skills'][name]})" for name in names]
    vectors = list(TextEmbedding(model_name=MODEL).embed(texts, batch_size=256))
    edges = nearest(names, vectors)
    for a, b, value in ANCHORS:
        edges.setdefault((a, b), value)
    if len(edges) > len(names) * 6:
        raise ValueError("Unexpected graph density")
    data["links"] = [(a, b, value) for (a, b), value in sorted(edges.items())]
    data["model"] = MODEL
    ARTIFACT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8", newline="\n")
    print(len(names), "skills and", len(edges), "similarity pairs")


def load():
    data = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    return data, build_network(data["skills"], data["links"])


if __name__ == "__main__":
    generate()

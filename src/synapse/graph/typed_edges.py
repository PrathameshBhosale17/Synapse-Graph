"""Inspect curated relationships independently of paid classification runs."""

import json
from collections import Counter
from pathlib import Path

from synapse_graph.graph import load
from synapse_graph.relationships import Relation, classify, label_catalog, network


def read_examples(path=Path("data/eval/typed_edge_cache.jsonl")):
    names = load()[0]["skills"]
    result = []
    seen = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        pair = frozenset((row["left"], row["right"]))
        if len(pair) != 2 or not pair.issubset(names) or pair in seen:
            raise ValueError("Duplicate or invalid skill pair.")
        kind = Relation(index=len(result), kind=row["kind"], direction=row["direction"])
        if kind.kind != "prerequisite" and kind.direction != "both":
            raise ValueError("Only prerequisites may be directional.")
        seen.add(pair)
        result.append(row)
    return result


if __name__ == "__main__":
    print(Counter(r["kind"] for r in read_examples()))

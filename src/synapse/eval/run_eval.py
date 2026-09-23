"""Verify the saved inputs and the first-ranked profile for each example."""

import hashlib
import json
from pathlib import Path

from synapse_graph.benchmark import ranked_example
from synapse_graph.graph import load
from .dataset import dataset


def check_saved(version, root=Path("data/eval")):
    folder = root / version
    manifest = json.loads((folder / "manifest.json").read_bytes())
    raw = (folder / "dataset.json").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != manifest["sha256"]:
        raise ValueError("Dataset checksum mismatch.")
    jobs = json.loads(raw)
    if jobs != dataset(version) or len(jobs) != manifest["jobs"]:
        raise ValueError("Saved examples differ from the current generator.")
    _, graph = load()
    for job in jobs:
        results = ranked_example(graph, job)
        if results[0]["score"] != 1 or results[0]["id"] != "0":
            raise ValueError("Unexpected top profile for " + job["code"])
    return sum(len(job["profiles"]) for job in jobs)


if __name__ == "__main__":
    for version in ("v1", "v2"):
        print(version, check_saved(version), "comparisons verified")

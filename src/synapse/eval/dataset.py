"""Reproduce the simple overlap examples and the newer paired cases."""

import hashlib
import json
from pathlib import Path
import random

from synapse_graph.benchmark import examples
from synapse_graph.graph import load


def dataset(version):
    if version not in ("v1", "v2"):
        raise ValueError("Unknown dataset version.")
    catalog, _ = load()
    jobs = examples(catalog)
    if version == "v1":
        for job in jobs:
            rng = random.Random("v1/" + job["code"])
            needed = job["required"]
            pool = sorted(set(catalog["skills"]) - set(needed))
            for i, profile in enumerate(job["profiles"]):
                count = 6 - (i + 2) // 3
                profile.update(skills=rng.sample(needed, count) + rng.sample(pool, 6-count),
                               tier=f"{count} direct")
    return jobs


def publish(version, root=Path("data/eval")):
    directory = root / version
    directory.mkdir(parents=True, exist_ok=True)
    jobs = dataset(version)
    raw = json.dumps(jobs, indent=2, ensure_ascii=False) + "\n"
    (directory / "dataset.json").write_bytes(raw.encode())
    manifest = dict(version=version, synthetic=True, source="Modified O*NET 30.3, see DATA.md",
                    jobs=len(jobs), profiles=sum(len(j["profiles"]) for j in jobs),
                    design="matched pairs" if version == "v2" else "direct overlap ladder",
                    sha256=hashlib.sha256(raw.encode()).hexdigest())
    (directory / "manifest.json").write_bytes((json.dumps(manifest, indent=2) + "\n").encode())
    return manifest


if __name__ == "__main__":
    for version in ("v1", "v2"):
        print(publish(version))

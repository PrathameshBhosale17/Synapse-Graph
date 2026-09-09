"""Reproducible synthetic ranking checks. No real candidates or human labels."""

import random

from .graph import load
from .scoring import rank


def examples(catalog):
    roles = sorted((k, v) for k, v in catalog["roles"].items() if len(v["skills"]) >= 6)
    result = []
    for code, role in roles[:30]:
        rng = random.Random(code)
        skills = rng.sample(role["skills"], 6)
        others = sorted(set(catalog["skills"]) - set(skills))
        pool = []
        for i in range(18):
            direct = 6 - (i + 2) // 3
            profile = rng.sample(skills, direct) + rng.sample(others, 6 - direct)
            pool.append(dict(id=str(i), name=f"Example {i+1:02}", skills=profile))
        result.append(dict(code=code, title=role["name"], required=skills, profiles=pool))
    return result


def check():
    catalog, graph = load()
    jobs = examples(catalog)
    for job in jobs:
        rows = rank(graph, job["required"], job["profiles"])
        if len(rows) != 18 or rows[0]["id"] != "0" or rows[0]["score"] != 1:
            raise RuntimeError(f"Unexpected ranking for {job['code']}")
    print(f"{len(jobs)} synthetic jobs, {18*len(jobs)} comparisons. Exact matches ranked first.")


if __name__ == "__main__":
    check()

"""Reproducible synthetic ranking checks. No real candidates or human labels."""

import random

from .graph import load
from .scoring import rank


def examples(catalog):
    roles = sorted((k, v) for k, v in catalog["roles"].items() if len(v["skills"]) >= 12)
    result = []
    for code, role in roles[:30]:
        rng = random.Random(code)
        skills = rng.sample(role["skills"], 6)
        inside = sorted(set(role["skills"]) - set(skills))
        outside = sorted(set(catalog["skills"]) - set(role["skills"]))
        pool = [dict(id="0", name="Example 01", skills=skills, tier="exact")]
        # Pair profiles with identical direct coverage. Only the other tools vary.
        for n in (5, 4, 4, 3, 3, 2, 2, 1):
            common = rng.sample(skills, n)
            for tier, options in [("same role", inside), ("other roles", outside)]:
                profile = common + rng.sample(options, 6 - n)
                pool.append(dict(id=str(len(pool)), name="", skills=profile, tier=tier))
        pool.append(dict(id="17", name="", skills=rng.sample(outside, 6), tier="control"))
        numbers = rng.sample(range(2, 19), 17)
        for number, person in zip(numbers, pool[1:]):
            person["name"] = f"Example {number:02}"
        result.append(dict(code=code, title=role["name"], required=skills, profiles=pool))
    return result


def ranked_example(graph, job):
    tiers = {p["id"]: p["tier"] for p in job["profiles"]}
    rows = rank(graph, job["required"], job["profiles"])
    return [{**row, "tier": tiers[row["id"]]} for row in rows]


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

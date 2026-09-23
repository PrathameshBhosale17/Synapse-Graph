"""Simple direct-match controls for examining synthetic examples."""


def coverage(required, held):
    needed = set(required)
    if not needed:
        raise ValueError("A job needs at least one skill.")
    return len(needed.intersection(held)) / len(needed)


def flat_credit(required, held, credit=.9):
    if not 0 <= credit <= 1:
        raise ValueError("Credit must be in [0, 1].")
    return round(credit + (1-credit)*coverage(required, held), 8)


def compare_direct(job):
    needs = job["required"]
    return [(coverage(needs, p["skills"]), flat_credit(needs, p["skills"]))
            for p in job["profiles"]]

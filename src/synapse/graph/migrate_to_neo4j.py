"""Check the database by default. Pass --seed to populate the Synapse labels."""

import argparse

from synapse_graph.graph import load
from .neo4j_client import connect
from .neo4j_loader import verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", action="store_true")
    args = parser.parse_args()
    with connect() as db:
        if args.seed:
            db.seed(load()[0])
        print(verify(db))


if __name__ == "__main__":
    main()

"""Validate AuraDB or explicitly seed an empty instance with public data."""
import argparse
from contextlib import closing
import os
import re

from dotenv import load_dotenv
from neo4j.exceptions import DriverError, Neo4jError

from synapse_graph.graph import load
from synapse_graph.storage import NeoStore
from .neo4j_loader import verify


def validate(settings):
    uri = settings.get("NEO4J_URI", "")
    if not re.fullmatch(r"neo4j\+s://[a-zA-Z0-9-]+\.databases\.neo4j\.io(?::7687)?/?", uri):
        raise ValueError("Use your AuraDB neo4j+s URI without embedded credentials.")
    for key in ("NEO4J_USERNAME", "NEO4J_PASSWORD"):
        if not settings.get(key, "").strip():
            raise ValueError(f"Missing {key}. Set it privately in .env.aura or the environment.")


def check_database(db, seed=False):
    if seed:
        if db.query("MATCH (n) RETURN 1 LIMIT 1").records:
            raise ValueError("Seeding requires an empty database. Run without --seed to verify.")
        db.seed(load()[0])
    return verify(db)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", action="store_true", help="Write the catalog to an empty database")
    args = parser.parse_args()
    load_dotenv(".env.aura", interpolate=False)
    try:
        validate(os.environ)
        with closing(NeoStore()) as db:
            print("AuraDB verified", check_database(db, args.seed))
    except (DriverError, Neo4jError, OSError):
        parser.exit(1, "AuraDB connection failed. Check the instance, network and credentials.\n")
    except (ValueError, RuntimeError) as exc:
        parser.exit(1, str(exc) + "\n")


if __name__ == "__main__":
    main()

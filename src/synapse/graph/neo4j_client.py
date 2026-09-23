"""Use short-lived Neo4j connections for maintenance tasks."""

from contextlib import closing, contextmanager
import os

from dotenv import load_dotenv

from synapse_graph.storage import NeoStore


@contextmanager
def connect():
    load_dotenv(".env")
    missing = [k for k in ("NEO4J_URI", "NEO4J_PASSWORD") if not os.getenv(k)]
    if missing:
        raise ValueError("Set " + " and ".join(missing) + " before connecting.")
    with closing(NeoStore()) as store:
        yield store

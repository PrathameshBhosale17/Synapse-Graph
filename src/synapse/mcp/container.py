"""Container entry point. Publish only on host loopback via Compose."""
from contextlib import closing
import os

from synapse.graph.aura import validate
from synapse.graph.neo4j_loader import verify
from synapse_graph.server import create
from synapse_graph.service import Service


def main():
    mode = os.getenv("SYNAPSE_BACKEND", "sqlite")
    if mode == "aura":
        validate(os.environ)
    elif mode == "neo4j":
        if not os.getenv("NEO4J_URI") or not os.getenv("NEO4J_PASSWORD"):
            raise ValueError("Configure the Neo4j connection before starting.")
    elif mode != "sqlite" or os.getenv("NEO4J_URI"):
        raise ValueError("Choose sqlite, neo4j or aura explicitly.")
    with closing(Service()) as service:
        if mode != "sqlite":
            verify(service.store)
        create(service).run(transport="http", host="0.0.0.0", port=8010)


if __name__ == "__main__":
    main()

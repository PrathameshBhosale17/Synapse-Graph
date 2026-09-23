"""Run from the checkout after installing the project."""

from synapse.graph.migrate_to_neo4j import main

if __name__ == "__main__":
    main()

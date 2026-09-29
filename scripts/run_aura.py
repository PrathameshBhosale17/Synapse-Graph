"""Run the local web and MCP server with the verified AuraDB catalog."""

import argparse
from contextlib import closing
import os
from pathlib import Path

from dotenv import dotenv_values
from neo4j.exceptions import DriverError, Neo4jError

from synapse.graph.aura import check_database, validate
from synapse_graph.server import create
from synapse_graph.service import Service


def serve(root, port=8011):
    # Read only the database settings from the private file. Ignore inherited
    # local Neo4j settings so this launcher cannot select another database.
    settings = dotenv_values(root / ".env.aura", interpolate=False)
    validate(settings)
    for key in ("NEO4J_URI", "NEO4J_USERNAME", "NEO4J_PASSWORD"):
        os.environ[key] = settings[key]
    os.environ["NEO4J_DATABASE"] = settings.get("NEO4J_DATABASE") or "neo4j"
    os.environ["SYNAPSE_CLOUD"] = "0"
    os.environ.pop("OPENAI_API_KEY", None)
    with closing(Service(root / "private" / "aura")) as engine:
        print("Verified AuraDB", check_database(engine.store), flush=True)
        print("Profile names and extracted skills will be saved in AuraDB.", flush=True)
        create(engine).run(transport="http", host="127.0.0.1", port=port)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default=8011, type=int)
    args = parser.parse_args()
    try:
        serve(Path(__file__).resolve().parents[1], args.port)
    except (DriverError, Neo4jError):
        parser.exit(1, "Could not connect to AuraDB. Check the instance and .env.aura.\n")
    except (ValueError, RuntimeError) as exc:
        parser.exit(1, str(exc) + "\n")

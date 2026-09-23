"""Serve the same application on loopback, or expose the tools over stdio."""

import argparse
import os

from synapse_graph.server import create
from .engine import open_engine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transport", choices=["http", "sse", "stdio"], default="http")
    parser.add_argument("--port", type=int)
    args = parser.parse_args()
    with open_engine() as service:
        server = create(service)
        if args.transport == "stdio":
            server.run(transport="stdio")
        else:
            port = args.port or int(os.getenv("PORT", "8010"))
            server.run(transport=args.transport, host="127.0.0.1", port=port)


if __name__ == "__main__":
    main()

"""Optional research graph. Only public catalog terms are sent for labeling."""

import argparse
import json
from pathlib import Path
from typing import Literal

import networkx as nx
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, ValidationError

from .assistant import MODEL, CloudError, respond
from .graph import load


class Relation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    index: int
    kind: Literal["substitute", "complement", "prerequisite", "unrelated"]
    direction: Literal["forward", "reverse", "both"]


class Labels(BaseModel):
    model_config = ConfigDict(extra="forbid")
    labels: list[Relation]


def classify(pairs):
    if not 1 <= len(pairs) <= 20:
        raise ValueError("Classify 1 to 20 pairs per request.")
    prompt = (
        "Label every pair of technical skills exactly once. Return the supplied zero-based index. "
        "Use substitute for tools that can serve the same purpose, complement for tools used "
        "together, prerequisite for a clear learning dependency, and unrelated otherwise. "
        "Only prerequisites can be directional. Use forward if the left skill is needed before "
        "the right, reverse for the opposite, and both for all symmetric relationships."
    )
    items = [dict(index=i, left=a, right=b) for i, (a, b) in enumerate(pairs)]
    answer = respond(prompt, items, Labels.model_json_schema())
    try:
        rows = sorted(Labels.model_validate_json(answer).labels, key=lambda r: r.index)
    except ValidationError:
        raise CloudError("Invalid relationship response.") from None
    if ([r.index for r in rows] != list(range(len(pairs))) or
            any(r.kind != "prerequisite" and r.direction != "both" for r in rows)):
        raise CloudError("Invalid pair indexes or directions.")
    return [dict(left=a, right=b, kind=r.kind, direction=r.direction)
            for (a,b), r in zip(pairs, rows)]


def network(skills, rows, prerequisites=False):
    graph = nx.DiGraph()
    graph.add_nodes_from(skills)
    for row in rows:
        a, b = row["left"], row["right"]
        if a not in graph or b not in graph:
            raise ValueError("Unknown skill.")
        if row["kind"] == "substitute":
            graph.add_edge(a, b, cost=.2)
            graph.add_edge(b, a, cost=.2)
        elif prerequisites and row["kind"] == "prerequisite":
            if row["direction"] in ("forward", "both"):
                graph.add_edge(a, b, cost=.6)
            if row["direction"] in ("reverse", "both"):
                graph.add_edge(b, a, cost=.6)
    return graph


def label_catalog(catalog, output, limit):
    pairs = [(a,b) for a,b,_ in catalog["links"]]
    rows = []
    if output.exists():
        data = json.loads(output.read_text(encoding="utf-8"))
        rows = data["rows"]
        if data["model"] != MODEL or [(r["left"],r["right"]) for r in rows] != pairs[:len(rows)]:
            raise ValueError("The saved labels use a different model or graph.")
    for start in range(len(rows), min(len(pairs), len(rows) + limit * 20), 20):
        rows.extend(classify(pairs[start:start+20]))
        output.parent.mkdir(parents=True, exist_ok=True)
        tmp = output.with_suffix(".tmp")
        tmp.write_text(json.dumps(dict(model=MODEL, rows=rows), indent=2), encoding="utf-8")
        tmp.replace(output)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Label catalog pairs with local Llama 3 via Ollama.")
    parser.add_argument("--requests", type=int, required=True, help="Maximum new requests (1–39)")
    args = parser.parse_args()
    if not 1 <= args.requests <= 39:
        parser.error("Choose between 1 and 39 requests.")
    load_dotenv(".env")
    catalog, _ = load()
    rows = label_catalog(catalog, Path("private/relationships.json"), args.requests)
    print(len(rows), "of", len(catalog["links"]), "pairs labeled")
    print(network(catalog["skills"], rows, prerequisites=True).number_of_edges(), "directed edges")

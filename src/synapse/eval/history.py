"""Read only the graph edges from two pinned reference research artifacts."""
import hashlib
import io
import math
import pickle
import subprocess

ARCHIVES = {
    "Historical sparse": ("e24985334f02b0ca7a44334ad967ec306844aa31",
                          "7eccd60ffec71af313e8043be66aa28e8d7f5c16d814fd833f00a9e320e58a2a"),
    "Historical dense": ("a0a2127b92a5e2e1781eb5ce230eddd52bd1b136",
                         "d36c14297801e87f231ddfb3389c5e9cdc22123a5c25d541de2d0478201105be"),
}


class _Record:
    """Keep only adjacency data. Discard NumPy arrays and cached NetworkX views."""
    def __new__(cls, *args):
        return object.__new__(cls)

    def __setstate__(self, state):
        if isinstance(state, dict) and "_adj" in state:
            self.table = state["_adj"]


class _DataOnly(pickle.Unpickler):
    def find_class(self, module, name):
        # No artifact-specified imports or constructors.
        return _Record


def read_edges(repo, revision, digest, skills):
    if (revision, digest) not in ARCHIVES.values():
        raise ValueError("Use a pinned graph revision.")
    raw = subprocess.check_output(["git", "-C", str(repo), "cat-file", "blob",
                                   revision + ":data/skill_graph.pkl"])
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Graph checksum mismatch.")
    table = _DataOnly(io.BytesIO(raw)).load().table
    edges = []
    for left, adjacent in table.items():
        for right, props in adjacent.items():
            if left >= right or props.get("relation") != "similar":
                continue
            weight = float(props["weight"])
            if left not in skills or right not in skills or not math.isfinite(weight) or not 0 <= weight <= 1:
                raise ValueError("Invalid edge in the reference graph.")
            edges.append((left, right, weight))
    return edges


def install(reference):
    """Export only checked numeric skill pairs. Serving never opens a pickle."""
    import json
    from synapse_graph.graph import load
    from synapse_graph.reference import DIGEST, location

    _, graph = load()
    edges = read_edges(reference, *ARCHIVES["Historical sparse"], set(graph))
    raw = json.dumps(sorted(edges), separators=(",", ":")).encode()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Unexpected sparse network.")
    path = location()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(raw)
    tmp.replace(path)
    return path


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Enable reference scoring from the pinned Synapse archive.")
    parser.add_argument("reference_repo")
    print(install(parser.parse_args().reference_repo))

"""Apply the same format and size rules to paths and uploaded bytes."""

from pathlib import Path
from synapse_graph.documents import MAX_BYTES, read


def read_file(path):
    path = Path(path)
    with path.open("rb") as stream:
        return read(path.name, stream.read(MAX_BYTES + 1))

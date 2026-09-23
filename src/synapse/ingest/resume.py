"""Read a bounded file and persist its extracted profile."""

from pathlib import Path
from synapse_graph.documents import MAX_BYTES
from .schemas import Profile


def ingest(service, batch, path, *, hosted=False):
    path = Path(path)
    with path.open("rb") as stream:
        content = stream.read(MAX_BYTES + 1)
    return Profile.model_validate(service.upload(batch, path.name, content, cloud=hosted))

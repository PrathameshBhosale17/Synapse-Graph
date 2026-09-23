"""Process a collection and return a result for every input."""

from pathlib import Path

from synapse_graph.assistant import CloudError
from synapse_graph.pipeline import Extractor, fingerprint
from synapse_graph.service import check_batch
from .resume import ingest
from .schemas import RejectedFile


def ingest_batch(service, batch, paths, *, hosted=False):
    batch = check_batch(batch)
    for path in paths:
        try:
            yield ingest(service, batch, path, hosted=hosted)
        except (ValueError, CloudError) as exc:
            yield RejectedFile(filename=Path(path).name, reason=str(exc))
        except OSError:
            yield RejectedFile(filename=Path(path).name, reason="Unable to open file.")

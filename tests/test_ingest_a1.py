import pytest

from synapse.ingest.extractor import extract
from synapse.ingest.reader import read_file


def test_source_phrases(samples):
    assert extract("Built on k8s and SQL")["Kubernetes"] == "k8s"
    assert "Python" in extract(read_file(samples / "sam_data.txt"))
    with pytest.raises(ValueError, match="checkpointed"):
        extract("test " * 621, hosted=True)

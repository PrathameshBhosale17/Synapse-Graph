from uuid import uuid4
import pytest
from synapse_graph.service import Service
from synapse_graph.storage import FileStore


def test_upload_persists_and_ranks(tmp_path):
    session = str(uuid4())
    s = Service(tmp_path, FileStore(tmp_path))
    try:
        assert not s.upload(session, "A.txt", b"Python Docker")["reused"]
        assert s.upload(session, "B.md", b"Python   Docker")["reused"]
        s.upload(session, "C.txt", b"Figma")
    finally:
        s.close()
    s = Service(tmp_path, FileStore(tmp_path))
    try:
        needs = s.job(session, "Python Docker Kubernetes Figma")
        assert s.ranking(session, needs)[0]["score"] == .725
        assert len(s.ranking(session, needs)) == 2
        assert "Kubernetes" in s.ask(session, needs, "Explain #1")
        assert s.ranking(str(uuid4()), needs) == []
        with pytest.raises(ValueError):
            s.ranking("", needs)
    finally:
        s.close()

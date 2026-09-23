from starlette.testclient import TestClient

from synapse.mcp.server import create


def test_rejected_and_repeated_uploads(local_engine, session_id, samples):
    with TestClient(create(local_engine).http_app()) as client:
        def send(name, raw):
            return client.post("/api/candidates", files={"file": (name, raw)},
                               data={"batch": session_id})

        assert send("invalid.pdf", b"hello").status_code == 400
        raw = (samples / "ravi_backend.docx").read_bytes()
        assert not send("test.docx", raw).json()["reused"]
        assert send("again.docx", raw).json()["reused"]
        assert len(client.get("/api/candidates", params={"batch":session_id}).json()) == 1

"""Exercise benchmark scoring through the public ranking route."""

import json
import os
from pathlib import Path
from uuid import uuid4

import pytest
from starlette.testclient import TestClient

from synapse.eval.replay import quality, read_jobs
from synapse_graph.reference import load_reference, network
from synapse_graph.server import create


def test_weighted_upload_and_chat(local_engine, session_id):
    service = local_engine
    service.reference = network(service.network, [("Docker", "Kubernetes", .542)])
    with TestClient(create(service).http_app()) as client:
        assert client.get("/health").json()["reference"]
        assert client.post("/api/candidates", data={"batch": session_id},
                           files={"file": ("sample.txt", b"Python Docker")}).is_success
        payload = dict(batch=session_id, skills={"Python": 1.5, "Kubernetes": 1}, reference=True)
        row = client.post("/api/rank_pool", json=payload).json()[0]
        assert row["score"] == 1.034 and row["total_weight"] == 2.5
        assert row["details"][1]["path"] == ["Docker", "Kubernetes"]
        answer = client.post("/api/chat", json=dict(**payload, question="Explain #1")).json()["answer"]
        assert "1.034 weighted score" in answer and "%" not in answer
        assert client.post("/api/rank_pool", json=dict(payload, skills={"Python": -1})).status_code == 400
        assert client.post("/api/rank_pool", json=dict(payload, reference=False)).status_code == 400
        capped = dict(batch=session_id, skills=["Python", "Kubernetes"])
        assert client.post("/api/rank_pool", json=capped).json()[0]["score"] == .95
        service.reference = None
        assert client.post("/api/rank_pool", json=payload).status_code == 400


def test_checked_reference_file(tmp_path, monkeypatch):
    monkeypatch.setenv("SYNAPSE_STATE", str(tmp_path))
    assert load_reference([]) is None
    (tmp_path / "reference-sparse.json").write_text("[]")
    with pytest.raises(ValueError, match="checksum"):
        load_reference([])


@pytest.mark.skipif(not os.getenv("SYNAPSE_REFERENCE_DATASET"), reason="Requires pinned upstream fixture")
def test_all_reference_jobs_through_http(local_engine):
    saved = json.loads(Path("reports/replay.json").read_text())["splits"]
    jobs = read_jobs(Path(os.environ["SYNAPSE_REFERENCE_DATASET"]), set(local_engine.network))
    with TestClient(create(local_engine).http_app()) as client:
        assert client.get("/health").json()["reference"]
        for job in jobs:
            batch = str(uuid4())
            people = job["candidates"]
            for p in people:
                local_engine.store.save(batch, dict(id=p["cand_id"], name=p["cand_id"], skills=p["skills"]))
            request = dict(batch=batch, skills=job["jd_skills"], reference=True)
            rows = client.post("/api/rank_pool", json=request).raise_for_status().json()
            scores = {row["id"]: row["score"] for row in rows}
            actual = quality([p["grade"] for p in people], [scores[p["cand_id"]] for p in people])
            expected = saved[job["split"]]["per_job"][job["jd_id"]]["Historical sparse"]
            assert actual == pytest.approx(expected, abs=1e-12)

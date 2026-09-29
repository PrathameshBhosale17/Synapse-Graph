import asyncio
from uuid import uuid4

import pytest
from fastmcp import Client
from starlette.testclient import TestClient

from synapse_graph.service import Service
from synapse_graph.server import create
from synapse_graph.storage import FileStore


@pytest.fixture
def server(tmp_path, monkeypatch):
    monkeypatch.setattr("synapse_graph.server.enabled", lambda: True)
    service = Service(tmp_path, FileStore(tmp_path))
    try:
        yield create(service)
    finally:
        service.close()


def test_http(server):
    with TestClient(server.http_app()) as c:
        batch = str(uuid4())
        assert 'id="files"' in c.get("/").text
        assert 'id="evaluation"' in c.get("/eval").text
        health = c.get("/health").json()
        assert not health["cloud"] and health["ollama"]
        assert "Use Llama 3 (Ollama)" in c.get("/").text
        assert c.get("/api/candidates").status_code == 400
        assert c.post("/api/jd_skills", json={}, headers={"Origin":"https://example.com"}).status_code == 403
        for name, data in [("ops.txt", b"Docker Python"), ("ui.md", b"Figma")]:
            uploaded = c.post("/api/candidates", data={"batch":batch}, files={"file":(name,data)})
            assert uploaded.status_code == 200, uploaded.text
        jd = c.post("/api/jd_skills", json={"batch":batch, "text":"Docker Python K8s Figma"})
        request = dict(batch=batch, skills=jd.json()["skills"])
        result = c.post("/api/rank_pool", json=request).json()
        assert len(result) == 2 and result[0]["score"] == .725
        item = {"candidate":result[0]["id"], "batch":batch}
        roles = c.post("/api/roles", json=item).json()
        assert len(roles) == 5 and roles[0]["score"] >= roles[1]["score"]
        item["batch"] = str(uuid4())
        assert c.post("/api/roles", json=item).status_code == 400
        answer = c.post("/api/chat", json=dict(**request,question="Explain #1"))
        assert "Kubernetes" in answer.json()["answer"]
        jobs = c.get("/api/jds").json()
        assert len(jobs) == 30
        assert len(c.get("/api/examples/" + jobs[0]["code"]).json()) == 18
        assert c.post("/api/rank", json={"code":jobs[0]["code"]}).json()[0]["score"] == 1


def test_mcp(server):
    async def run():
        async with Client(server) as client:
            tools = {tool.name for tool in await client.list_tools()}
            assert {"rank_candidates", "explain_score", "skill_gaps"} <= tools
            assert (await client.call_tool("graph_stats", {})).data["skills"] == 213
            batch = str(uuid4())
            with TestClient(server.http_app()) as http:
                uploaded = http.post("/api/candidates", data={"batch": batch},
                                     files={"file": ("platform.txt", b"Docker Python")}).json()
            args = dict(batch=batch, skills=["Docker", "Kubernetes"], candidate=uploaded["id"])
            gaps = await client.call_tool("skill_gaps", args)
            assert gaps.data[0]["skill"] == "Kubernetes"
    asyncio.run(run())

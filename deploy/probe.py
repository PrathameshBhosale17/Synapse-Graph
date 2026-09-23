"""Exercise a disposable deployment with fictional data, including all seven MCP tools."""

import argparse
import asyncio
import time
from uuid import uuid4

import httpx
from fastmcp import Client


def wait_for_server(client):
    for _ in range(60):
        try:
            return client.get("/health").raise_for_status().json()
        except httpx.HTTPError:
            time.sleep(1)
    raise RuntimeError("Server startup timed out")


async def exercise(url, store, batch, resumed):
    with httpx.Client(base_url=url, timeout=15, trust_env=False) as client:
        health = wait_for_server(client)
        assert health["storage"] == store and not health["cloud"], health
        assert health["skills"] == 213 and health["links"] == 773
        if not resumed:
            for i in range(18):
                text = ("Python Docker", "Figma", "Python Docker Kubernetes Figma")[i % 3]
                payload = f"Profile {i} " + "work " * 650 + text
                r = client.post("/api/candidates", data={"batch": batch},
                                files={"file": (f"cv{i:02}.txt", payload)})
                assert not r.raise_for_status().json()["reused"]
        query = dict(batch=batch)
        job = dict(**query, text="Python Docker Kubernetes Figma")
        query["skills"] = client.post("/api/jd_skills", json=job).raise_for_status().json()["skills"]
        rows = client.post("/api/rank_pool", json=query).raise_for_status().json()
        assert len(rows) == 18 and rows[0]["score"] == 1 and rows[6]["score"] == .725
        assert "Kubernetes" in client.post("/api/chat", json=dict(**query, question="Explain #7")
                                          ).raise_for_status().json()["answer"]
        jobs = client.get("/api/jds").raise_for_status().json()
        assert len(jobs) == 30
        for j in jobs:
            result = client.post("/api/rank", json={"code": j["code"]}).raise_for_status().json()
            assert len(result) == 18 and result[0]["score"] == 1
    async with Client(url + "/mcp") as mcp:
        item = dict(batch=batch, candidate=rows[6]["id"])
        detail = dict(query, candidate=item["candidate"])
        calls = {"graph_stats": {}, "list_candidates": {"batch": batch}, "rank_candidates": query,
                 "find_roles": item, "explain_score": detail, "skill_gaps": detail,
                 "get_bridgeable_gaps": detail}
        assert set(calls) <= {tool.name for tool in await mcp.list_tools()}
        results = {key: (await mcp.call_tool(key, args)).data for key, args in calls.items()}
        assert results["graph_stats"]["storage"] == store
        assert len(results["list_candidates"]) == 18 and len(results["find_roles"]) == 5
        assert results["rank_candidates"] == rows
        assert results["explain_score"]["score"] == .725
        assert len(results["skill_gaps"]) == 2
        assert results["get_bridgeable_gaps"]["bridgeable"][0]["skill"] == "Kubernetes"
    print(store, "restart" if resumed else "initial", "18 profiles, 540 comparisons, 7 MCP tools passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8011)
    parser.add_argument("--batch", default=str(uuid4()))
    parser.add_argument("--resumed", action="store_true")
    parser.add_argument("--store", choices=["NeoStore", "FileStore"], default="FileStore")
    args = parser.parse_args()
    asyncio.run(exercise(f"http://127.0.0.1:{args.port}", args.store, args.batch, args.resumed))

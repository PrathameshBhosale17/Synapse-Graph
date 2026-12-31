"""Local web and MCP interfaces on one loopback server."""

import os
from contextlib import closing
from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit

from dotenv import load_dotenv
from fastmcp import FastMCP
from pydantic import BaseModel, Field, ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse

from .assistant import CloudError, enabled
from .benchmark import examples, ranked_example
from .documents import MAX_BYTES
from .service import Service, check_batch


Requirements = list[str] | dict[str, Annotated[float, Field(gt=0, le=2, strict=True)]]


class Query(BaseModel):
    batch: str
    candidate: str = ""
    text: str = Field(default="", max_length=20000)
    skills: Requirements = Field(default_factory=list, max_length=250)
    reference: bool = False
    question: str = Field(default="", max_length=700)
    cloud: bool = False


def create(service):
    mcp = FastMCP("Synapse Graph")
    jobs = examples(service.data)

    @mcp.tool()
    def graph_stats() -> dict:
        """Describe the active skill network."""
        return dict(skills=len(service.network), links=service.network.number_of_edges(),
                    roles=len(service.data["roles"]), storage=type(service.store).__name__)

    @mcp.tool()
    def list_candidates(batch: str) -> list[dict]:
        """List saved profiles for an explicit session UUID."""
        return service.store.profiles(check_batch(batch))

    @mcp.tool()
    def rank_candidates(batch: str, skills: Requirements, reference: bool = False) -> list[dict]:
        """Rank a batch. Reference mode also accepts skill-to-weight mappings."""
        return service.ranking(batch, skills, reference)

    @mcp.tool()
    def explain_score(batch: str, skills: Requirements, candidate: str, reference: bool = False) -> dict:
        """Return per-skill evidence for a profile in this session."""
        for row in service.ranking(batch, skills, reference):
            if row["id"] == candidate:
                return row
        raise ValueError("Candidate not found in this batch.")

    @mcp.tool()
    def skill_gaps(batch: str, skills: Requirements, candidate: str, reference: bool = False) -> list[dict]:
        """List related and missing requirements, with shortest paths."""
        return [item for item in explain_score(batch, skills, candidate, reference)["details"]
                if item["status"] != "direct"]

    @mcp.tool()
    def get_bridgeable_gaps(batch: str, skills: Requirements, candidate: str, reference: bool = False) -> dict:
        """Separate potentially transferable skills from unsupported requirements."""
        gaps = skill_gaps(batch, skills, candidate, reference)
        return {group: [g for g in gaps if g["status"] == status]
                for group, status in [("bridgeable", "related"), ("missing", "missing")]}

    @mcp.tool()
    def find_roles(batch: str, candidate: str) -> list[dict]:
        """Find the five occupation lists with the highest skill coverage."""
        return service.roles(batch, candidate)

    @mcp.custom_route("/", methods=["GET"])
    @mcp.custom_route("/eval", methods=["GET"])
    async def home(request: Request):
        return HTMLResponse(Path(__file__).with_name("index.html").read_text(encoding="utf-8"))

    @mcp.custom_route("/health", methods=["GET"])
    async def health(request: Request):
        return JSONResponse(dict(status="ready", cloud=False, ollama=await run_in_threadpool(enabled),
                                 reference=service.reference is not None, **graph_stats()))

    @mcp.custom_route("/api/jds", methods=["GET"])
    async def catalog(request: Request):
        return JSONResponse([{k: j[k] for k in ("code","title","required")} for j in jobs])

    @mcp.custom_route("/api/examples/{code}", methods=["GET"])
    async def example(request: Request):
        for j in jobs:
            if j["code"] == request.path_params["code"]:
                return JSONResponse(ranked_example(service.network, j))
        return JSONResponse({"error": "Unknown job"}, 404)

    @mcp.custom_route("/api/candidates", methods=["GET"])
    async def pool(request: Request):
        try:
            return JSONResponse(list_candidates(request.query_params.get("batch", "")))
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, 400)

    @mcp.custom_route("/api/{action}", methods=["POST"])
    async def api(request: Request):
        host = request.headers.get("host", "")
        origin = request.headers.get("origin")
        action = request.path_params["action"]
        if request.url.hostname not in {"127.0.0.1", "localhost", "testserver"} or (
            origin and urlsplit(origin).netloc != host
        ):
            return JSONResponse({"error": "Only local requests are accepted."}, 403)
        try:
            if int(request.headers.get("content-length", "0")) > MAX_BYTES + 65536:
                return JSONResponse({"error": "File too large."}, 413)
            if action == "candidates":
                async with request.form(max_files=1, max_fields=3) as fields:
                    upload = fields.get("file")
                    if not hasattr(upload, "read"):
                        raise ValueError("Choose a document first.")
                    data = await upload.read(MAX_BYTES + 1)
                    args = (fields.get("batch"), upload.filename or "", data,
                            fields.get("cloud") == "true")
                return JSONResponse(await run_in_threadpool(service.upload, *args))
            if action == "rank":
                payload = await request.json()
                if isinstance(payload, dict):
                    for job in jobs:
                        if job["code"] == payload.get("code"):
                            return JSONResponse(ranked_example(service.network, job))
                raise ValueError("Select a catalog example.")
            q = Query.model_validate_json(await request.body())
            if action == "roles":
                return JSONResponse(await run_in_threadpool(service.roles, q.batch, q.candidate))
            if action == "jd_skills":
                found = await run_in_threadpool(service.job, q.batch, q.text, q.cloud)
                return JSONResponse({"skills": found})
            if action == "rank_pool":
                return JSONResponse(await run_in_threadpool(service.ranking, q.batch, q.skills, q.reference))
            if action == "chat":
                answer = await run_in_threadpool(service.ask, q.batch, q.skills, q.question, q.cloud, q.reference)
                return JSONResponse({"answer": answer})
            return JSONResponse({"error": "Unknown action."}, 404)
        except ValidationError:
            return JSONResponse({"error": "Invalid request fields."}, 400)
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, 400)
        except CloudError as exc:
            return JSONResponse({"error": str(exc)}, 503)

    return mcp


if __name__ == "__main__":
    load_dotenv(".env")
    with closing(Service()) as engine:
        create(engine).run(transport="http", host="127.0.0.1", port=int(os.getenv("PORT","8010")))

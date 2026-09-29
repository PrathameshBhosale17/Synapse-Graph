# Synapse Graph architecture

## Running the application

The web server (`python -m synapse_graph.server`), Streamlit (`app.py`) and MCP tools share the same [Service](synapse_graph/service.py). Public sample files are separate from the runtime databases. The optional [task modules](src/synapse) use that same service, so the two Python package names work against one catalog and one scoring implementation.

```mermaid
flowchart LR
  Browser --> HTTP[HTTP and MCP]
  Client[MCP client] --> HTTP
  HTTP --> Service
  Streamlit --> Service
  Service --> Reader[Document reader]
  Reader --> Pipeline[LangGraph checkpoints]
  Pipeline --> Vocabulary[Local catalog]
  Pipeline -->|opt in| LLM[Local Llama 3 via Ollama]
  Service --> Profiles[SQLite or Neo4j]
  Service --> Ranking[NetworkX Dijkstra]
  Ranking --> Evidence[Score and paths]
  Evidence --> Chat[Questions about results]
  Chat -->|opt in| LLM
```

### Input and storage

1. The browser creates a random batch ID. Uploads pass through the size and format checks in [documents.py](synapse_graph/documents.py). The original filenames provide display labels.
2. The [pipeline](synapse_graph/pipeline.py) splits text into overlapping chunks. Each completed chunk stores progress and recognized skill names in SQLite. Repeating a request with the same batch, text and extraction mode can reuse its checkpoint.
3. The [profile store](synapse_graph/storage.py) deduplicates normalized text within a batch and extraction mode. The default store uses SQLite. With Neo4j configured, SGProfile nodes connect to SGSkill nodes. Catalog mismatch stops startup.
4. Job descriptions use the same extraction rules. They do not create candidate profiles. The [scorer](src/synapse/KNOWLEDGE_GRAPH_AND_SCORING.md) compares each profile with the distinct requirements. The role finder repeats this against each nonempty occupation list.
5. Chat summarizes numbered results by default. With Llama 3 enabled, local Ollama receives the question and numbered skill results for chat and text chunks with catalog matches for skill checks. The optional labeling experiment uses public skill pairs.

### Code map

| Location | Responsibility |
| --- | --- |
| [synapse_graph](synapse_graph) | Application, portable JSON catalog, web UI and shared service |
| [src/synapse/graph](src/synapse/graph) | Export, graph report and Neo4j checks |
| [src/synapse/ingest](src/synapse/ingest) | Bounded file readers, typed batch results and extraction |
| [src/synapse/matching](src/synapse/matching) | Alias inspection, spelling suggestions and text comparison |
| [src/synapse/mcp](src/synapse/mcp) | HTTP, SSE and stdio launch options and local browser shortcuts |
| [src/synapse/agent](src/synapse/agent) | Session-scoped questions with optional Llama 3 |
| [src/synapse/eval](src/synapse/eval) | Reproducible datasets, methods, ablation and results |
| [data/samples](data/samples) | Fictional input files for testing |
| [reports](reports) | Searchable catalog snapshot |

### Operations

Run from the repository root after installing the project. The following commands use the current environment.

| Command | Effect |
| --- | --- |
| `sh scripts/fetch_onet.sh` | Downloads and checks the two source tables, or reuses the cache |
| `python -m synapse.graph.build_graph` | Exports the current JSON catalog as a NetworkX pickle and HTML report |
| `python scripts/calibrate_link_threshold.py` | Checks spelling suggestions on a small set of examples |
| `python scripts/migrate_graph.py` | Verifies the configured Neo4j catalog including occupation requirements |
| `python scripts/migrate_graph.py --seed` | Writes the catalog to a configured database before verification |
| `python -m synapse.mcp.server --transport stdio` | Serves local MCP tools over standard input and output |
| `python -m synapse.eval.run_eval` | Checks both dataset snapshots against their manifests |
| `python -m synapse.eval.run_eval_arms` | Regenerates offline results and the distance sweep |

### Boundaries

The service is designed for local demonstrations. Batch IDs do not enforce account access. Keep credentials, résumés and generated private data out of Git. Only load pickle files that you trust. The live service reads JSON or verifies the configured Neo4j graph. The role lists describe occupations broadly and contain tools that a single employer may never require. Always verify the original résumé and the actual job requirements.

# Synapse Graph

Match technical requirements to résumés and inspect the evidence behind each score. Upload a batch, describe a role and expand a profile to see direct matches, related skills and gaps. You can also explore the closest occupation lists for one profile.

This is an independent implementation inspired by [subhrajit36/Synapse](https://github.com/subhrajit36/Synapse). The workflow, graph parameters and research questions follow that reference. The code, interface, examples and tests were developed here. See [DATA.md](DATA.md) for O*NET attribution and changes.

## Explore this repository

Start with the [architecture guide](ARCHITECTURE.md), [scoring example](src/synapse/KNOWLEDGE_GRAPH_AND_SCORING.md) or [fictional résumés](data/samples). The [task modules](src/synapse) follow the reference project's directory layout and use the existing [application package](synapse_graph). Download the [catalog report](reports/graph_report.html) and open it in a browser to explore skills and roles offline.

The [datasets](data/eval) and [evaluation results](src/synapse/eval/RESULTS.md) were generated for this implementation. The small example relationship cache is hand-labeled. No live hosted results are included.

## Docker, AuraDB and benchmark reproduction

To run the desktop app against an existing AuraDB catalog, configure the private connection file using the [AuraDB setup guide](DEPLOYMENT.md#desktop-launcher). On Windows, launch [Start-Aura.cmd](scripts/Start-Aura.cmd) and open [port 8011](http://127.0.0.1:8011/). The local SQLite demo remains available separately on port 8010.

- [Deploy locally with Docker](DEPLOYMENT.md) using SQLite or an explicitly configured Neo4j AuraDB instance. The [Docker check](https://github.com/PrathameshBhosale17/Synapse-Graph/actions/runs/52680077753) exercised seven MCP tools against a separate Neo4j Community container with a 512 MiB app limit.
- [Reproduce the reference experiment](reports/REPLAY.md) on the upstream synthetic dataset. The seven-method comparison includes the active ranker and two historical graph snapshots. Only the historical sparse configuration reproduced 0.859 bridge ranking and 0.922 nDCG@10.
- [Compare embedding thresholds](reports/density.json) on all 22,578 unordered skill pairs. These experiments leave the active catalog and scoring rules unchanged.

## Try the demo

Use Python 3.11. In PowerShell, run these commands from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m synapse_graph.server
```

Open [the local app](http://127.0.0.1:8010/) and choose **Try an example**. Forest matches all four requirements. River matches Python and Docker directly, gets partial credit for Kubernetes and misses Figma. Its score is 72.5%. Try asking **Explain #2**. The [evaluation page](http://127.0.0.1:8010/eval) has 30 fictional job scenarios.

The checked-in graph works without a model download, API key or database server. The commands below assume an active virtual environment. On Windows you can substitute `.\.venv\Scripts\python.exe` for `python`.

- Run `python -m streamlit run app.py --server.address 127.0.0.1` for the Streamlit interface.
- Connect a local MCP client to `http://127.0.0.1:8010/mcp`. Tools include graph statistics, profile lists, role search, rankings, score breakdowns and skill gaps. Profile tools require the corresponding random batch UUID.
- Check [server status](http://127.0.0.1:8010/health) for the active store, graph size and whether hosted mode is configured. This check does not contact OpenAI.

## Extraction and questions

Local mode recognizes names and aliases from the catalog. It can miss unfamiliar spellings and misinterpret negation. Local questions return summaries for numbered results such as `#1 and #3`. They default to the first result. No local language model runs.

The optional hosted provider is [OpenAI GPT-5 mini](https://developers.openai.com/api/docs/models/gpt-5-mini). It extracts skills from résumés and job descriptions, answers questions about ranked results and labels skill pairs for the optional experiment. Every extracted skill must match an actual phrase and a known catalog term. NetworkX computes the scores.

To use hosted features, an authorized operator can set `SYNAPSE_CLOUD=1` and `OPENAI_API_KEY` in the process environment or an ignored local `.env` file, then restart the server. Follow the [service terms](https://openai.com/policies/services-agreement/) including applicable consent requirements. [API billing](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform) is separate from ChatGPT. Keep keys out of commits, screenshots and chats.

Select **Use GPT-5 mini** before uploading. Only use material you have permission to send to OpenAI. Extraction sends document text in chunks with the public catalog. Chat sends the question and numbered skill results. It omits filenames and source documents. Requests set `store=false`. Provider data handling terms still apply. Hosted errors are displayed, and you can turn the option off and retry. Use a new batch when switching extraction modes to avoid duplicate profiles.

## Storage and privacy

Use fictional data for demonstrations. This is a local development app without user authentication. Keep it on loopback. A batch ID separates groups of profiles and does not provide account security. Scores describe technical skill coverage. A related skill does not establish experience or suitability for employment. Always review the source material and avoid automated hiring decisions.

- Supported files include text PDFs up to 40 pages, DOCX, UTF-8 TXT and Markdown. Each file is limited to 5 MiB and 80,000 extracted characters. Scans need OCR first. Hosted extraction accepts up to 3,600 words.
- SQLite stores profiles in `private/profiles.sqlite`. LangGraph stores progress in `private/progress.sqlite`. Profile data includes the filename stem, a document fingerprint, batch ID and skills. The app does not save the original uploads. Use `SYNAPSE_STATE` to change the profile and checkpoint directory.
- The browser keeps the current batch ID in local storage. **New batch** starts a separate group. Old records remain on disk. The Streamlit interface uses its own session.
- For Neo4j 5, use a fresh database and configure `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD` and `NEO4J_DATABASE` in the environment or local `.env`. Run `python -m synapse_graph.storage` once, then restart the app. The graph and profiles use SGSkill, SGRole and SGProfile labels. Progress stays in SQLite. A missing or incompatible Neo4j graph stops startup.

## Graph and scoring

The catalog contains 213 skills, 38 occupation lists, 2,418 requirements and 773 similarity links. Rebuild with `python -m synapse_graph.graph` to fetch the source tables and use FastEmbed with `BAAI/bge-small-en-v1.5`. This is an embedding model used during graph construction. The rebuild uses the union of the five nearest neighbors per skill above a 0.3 similarity floor and adds selected anchor links. When compared with the reference artifact, all role requirements matched and 772 of 773 pairs were shared. Some rounded weights differed by 0.001. Scores near a threshold can differ.

NetworkX runs multi-source Dijkstra from the skills in a profile. Edge cost is one minus similarity. An exact match earns 1. A related skill qualifies when the minimum cost is at most 0.30 and the minimum hop count is at most two. The checks are independent, so the cheapest path can have more steps. Credit is capped at 0.90 using `min(0.90, 2 × (1 − cost))`. With these settings all qualifying related skills earn 0.90. All other gaps earn zero. The final score averages contributions across distinct requirements.

## Verify the project

```sh
python -m pytest -q
python -m synapse_graph.benchmark
python -m synapse_graph.evaluate
```

The tests simulate hosted responses and use temporary SQLite databases. The benchmark checks that an exact profile ranks first for each of 30 jobs with 18 profiles each. Eight pairs per job share identical direct matches. Their extra tools come from within or outside the occupation list. The evaluation measures how frequently the first group scores higher, awarding half credit for ties. It also calculates nDCG@10 using the direct match count plus a half point for extra tools from the same occupation. Intervals use 1,000 bootstrap samples of whole jobs.

Five methods run offline. Two more use optional GPT-labeled graph edges. With hosted settings enabled, `python -m synapse_graph.relationships --requests 1` sends up to 20 public skill pairs in one billable request. Repeat to resume or choose a larger request budget up to 39. Results are saved in `private/relationships.json`. Finish all 773 pairs before running the evaluation with that file present.

The synthetic proxy checks behavior on constructed examples. It cannot establish real-world accuracy or fairness. The separate [reference replay](reports/REPLAY.md) uses different inputs and relevance grades, so its scores cannot be compared directly with these proxy scores.

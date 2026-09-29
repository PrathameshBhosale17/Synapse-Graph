# Local Docker and optional Neo4j AuraDB

The existing desktop command still starts Synapse on port 8010. Docker publishes the new container only on the host's loopback address at [port 8011](http://127.0.0.1:8011/). The server has no login system. Keep it private.

## Docker with SQLite

```sh
docker compose up --build -d
docker compose ps
```

Open the ranking page and select **Try an example**. The [health endpoint](http://127.0.0.1:8011/health) should report FileStore. MCP clients can use `http://127.0.0.1:8011/mcp`. Use `docker compose down` to stop. The named volume retains profiles and checkpoints. Hosted LLM calls are disabled.

## Docker with AuraDB

Use an authorized, empty AuraDB instance. Follow the [Neo4j driver connection guide](https://neo4j.com/docs/python-manual/current/connect/) to get the encrypted connection URI. Create an ignored `.env.aura` file in the project root using the fields from [the example](deploy/aura.env.example). Enter the URI beginning with `neo4j+s://`, the database username, password and database name. Never commit or paste credentials in chat. Keep local Neo4j environment variables out of the shell used for these steps.

```sh
docker compose -f compose.yaml -f compose.aura.yaml build app
docker compose -f compose.yaml -f compose.aura.yaml run --rm app python -m synapse.graph.aura --seed
docker compose -f compose.yaml -f compose.aura.yaml run --rm app python -m synapse.graph.aura
docker compose -f compose.yaml -f compose.aura.yaml up -d
```

Run the seed command only once. It refuses a nonempty database and writes the public catalog. For a previously seeded instance skip directly to verification. The startup check validates the skill graph and every occupation requirement. The driver must connect successfully. No SQLite fallback occurs in Aura mode. Check for NeoStore in the health response. Aura mode keeps local checkpoints in a separate volume. Profiles with name stems, hashes and extracted skills will be sent to the configured cloud database when you upload documents. Use fictional profiles for testing.

Stop with `docker compose -f compose.yaml -f compose.aura.yaml down`. Stopping the app leaves the cloud database intact. Using the default Compose file again switches back to SQLite.

## What was verified

The [GitHub Actions run](https://github.com/PrathameshBhosale17/Synapse-Graph/actions/runs/52680077753) built the image and exercised it against an isolated Neo4j Community 5.26 database. The application ran under a **512 MiB** memory limit with swap disabled. Its peak cgroup memory was **162,729,984 bytes (155.2 MiB)** across the initial run and restart. The measurement excludes the separate Neo4j container, test client, image build and offline model experiments. See [Docker memory controls](https://docs.docker.com/engine/containers/resource_constraints/).

The probe exercises 18 multi-chunk fictional profiles, role lookup, score explanations, 540 synthetic comparisons and seven MCP tools. A second pass after restarting the application checks that the profiles persist. This is a small functional workload, not a production concurrency guarantee. An interruption and checkpoint resume are covered separately by [the pipeline test](tests/test_pipeline.py).

Repeat with `bash deploy/check.sh` on Linux with Docker Compose and cgroup v2. The disposable test never uses the Aura credentials. Aura-specific URI checks and seed protection have automated tests. A live AuraDB deployment has not been verified.

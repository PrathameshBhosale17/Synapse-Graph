#!/usr/bin/env bash
# Use a disposable Docker network. No credentials or data from the checkout are passed in.
set -euo pipefail
image=synapse-graph:local
suffix=$(cat /proc/sys/kernel/random/uuid)
app="synapse-app-$suffix"
db="synapse-db-$suffix"
net="synapse-net-$suffix"
cleanup() {
    docker rm -fv "$app" "$db" >/dev/null 2>&1 || true
    docker network rm "$net" >/dev/null 2>&1 || true
}
trap cleanup EXIT
docker network create "$net" >/dev/null
docker compose build app
export NEO4J_PASSWORD=$(openssl rand -hex 20)
docker run -d --name "$db" --network "$net" --network-alias graph \
    -e NEO4J_AUTH="neo4j/$NEO4J_PASSWORD" neo4j:5.26-community
ready=false
for i in $(seq 1 60); do
    if docker exec "$db" cypher-shell -u neo4j -p "$NEO4J_PASSWORD" 'RETURN 1' >/dev/null 2>&1; then
        ready=true
        break
    fi
    sleep 2
done
if [ "$ready" != true ]; then docker logs "$db"; exit 1; fi
connection=(--network "$net" -e NEO4J_URI=bolt://graph:7687 -e NEO4J_PASSWORD)
docker run --rm "${connection[@]}" "$image" python -m synapse.graph.migrate_to_neo4j --seed
docker run -d --name "$app" "${connection[@]}" -e SYNAPSE_BACKEND=neo4j \
    --memory=512m --memory-swap=512m -p 127.0.0.1:8011:8010 "$image"
peak=0
for phase in initial resumed; do
    flags=()
    if [ "$phase" = resumed ]; then
        docker restart "$app"
        flags+=(--resumed)
    fi
    docker run --rm --network host -v "$PWD/deploy/probe.py:/probe.py:ro" "$image" \
        python /probe.py --store NeoStore --batch "$suffix" "${flags[@]}" || { docker logs "$app"; exit 1; }
    read -r limit used < <(docker exec "$app" sh -c 'echo $(cat /sys/fs/cgroup/memory.max) $(cat /sys/fs/cgroup/memory.peak)')
    test "$limit" = 536870912
    test "$used" -gt 0
    test "$used" -le "$limit"
    if (( used > peak )); then peak=$used; fi
done
echo "Peak app cgroup memory $peak bytes, 512 MiB cap, separate Neo4j and client"
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then echo "peak=$peak" >> "$GITHUB_OUTPUT"; fi

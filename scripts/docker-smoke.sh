#!/bin/sh
# Use a disposable public image with dummy credentials and no mounted state.
set -eu
image=${1:-yandex-api-mcp:ci}
container=$(docker run -d --read-only --tmpfs /tmp:mode=1777,size=64m \
    --cap-drop ALL --security-opt no-new-privileges \
    -e MCP_PUBLIC_READONLY=false -e MCP_EDITION=pro \
    -e YANDEX_OAUTH_TOKEN=dummy -e YANDEX_ACCESS_TOKEN=dummy \
    -e MCP_BIND_HOST=0.0.0.0 -p 127.0.0.1::8001 "$image")
trap 'docker rm -f "$container" >/dev/null' EXIT
port=$(docker port "$container" 8001/tcp | cut -d: -f2)
for i in $(seq 1 30); do
    if curl --max-time 4 -fs "http://127.0.0.1:$port/healthz" | grep -q '"status":"ok"'; then
        MCP_SMOKE_PORT="$port" node scripts/smoke.mjs --docker
        exit 0
    fi
    sleep 1
done
docker logs "$container"
exit 1

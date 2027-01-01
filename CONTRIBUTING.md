# Contributing to Yandex API MCP

Use a clean checkout of the default branch and synthetic fixtures. You need Node.js 22+, npm and Python 3.10+ with venv. CI exercises Node.js 22 and the standalone installer on Python 3.10, 3.11 and 3.13.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
npm ci
npm --prefix core ci
npm run build
npm test
pytest -q
node scripts/smoke.mjs
node docs/catalog.mjs > catalog.md
diff -u docs/tools.md catalog.md
rm catalog.md
```

To verify both HTTP transports and the immutable public edition in a disposable container, run `docker build -t yandex-api-mcp:ci . && ./scripts/docker-smoke.sh`. The script uses a random loopback port and removes its test container.

The smoke check starts both backends with dummy credentials, lists tools and reads local profiles. No Yandex account is needed. For a real local stdio connection, set YANDEX_OAUTH_TOKEN in the client's secret environment, set YANDEX_PYTHON to the absolute path of the virtual environment's Python and run `node gateway/index.mjs` from the checkout. Avoid real credentials during development. Do not run live probes in PRs.

## Where changes belong

- Gateway routing, transports and public policy live in gateway/. TypeScript core handles Webmaster and Direct, plus Metrika tools. Python services live under src/mcp_yandex_ad/.
- Include an offline regression test. Mock the provider boundary and cover rejected inputs, timeouts and permissions. Keep retries bounded and avoid automatic retries of mutations.
- Propose tool changes in an issue before implementation. Public additions require explicit approval, contract review, tests and an update to gateway/public-tools.json. Regenerate docs/tools.md with `node docs/catalog.mjs > docs/tools.md` and update English and Russian usage guides.
- Run `python scripts/agent_lint.py` before committing Python changes. Include changelog notes, upgrade risks and verification commands in the PR. Keep examples fictional and remove secrets, tokens and customer identifiers.
- Preserve the [licenses](NOTICE) of upstream components. Submit security findings [privately](SECURITY.md).

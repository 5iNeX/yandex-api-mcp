# Yandex API MCP

Query Yandex Webmaster, Direct, Metrika, Wordstat, Audience and Search API from one [Model Context Protocol](https://modelcontextprotocol.io/) server. Use your own Yandex credentials to inspect search visibility, compare campaign spend with visits or explore keyword demand from an MCP client.

[Русское руководство](README.ru.md) · [Tool catalog](docs/tools.md) · [Operations](docs/unified-deployment.md) · [Releases](https://github.com/5iNeX/yandex-api-mcp/releases) · [Roadmap](docs/roadmap.md)

**Read-only by default.** The public gateway blocks changes to Yandex resources, including campaign edits and Logs API job creation, cancellation and cleanup. Reads can consume quota and incur charges. Reports can contain personal or commercial data. Connect only clients you trust with the data your account can access.

## What you can ask

| Integration | Example task | Access |
| --- | --- | --- |
| [Webmaster](docs/tools.md#webmaster) | List verified sites, summarize indexing problems and check sitemap status | `webmaster:hostinfo` and `webmaster:verify` |
| [Direct](docs/tools.md#direct) | Compare clicks and cost by campaign, inspect keywords and current bids | `direct:api`, API approval and account access |
| [Metrika](docs/tools.md#metrika) | Compare daily visits, list goals or read a processed log export | `metrika:read` |
| [Audience](docs/tools.md#audience) | Inspect segments, pixels and overlap where available | `audience:read` |
| [Wordstat](docs/tools.md#wordstat) | Find related queries, demand trends and regional differences | Yandex Cloud Search API |
| [Search API](docs/tools.md#search-api) | Inspect organic results and ads for a query | Yandex Cloud Search API |

The Node.js gateway combines the TypeScript core and Python services. It also exposes [project profiles, UTM joins and local dashboard generation](docs/tools.md#analysis-and-projects). Use `tools/list` on your installation to check available names and schemas. The dated design notes and legacy Python-only guides under `docs/` describe earlier deployments.

## Install on Debian or Ubuntu

Use a trusted Linux host with systemd, Git, Python 3.10+, sudo, [Docker Engine](https://docs.docker.com/engine/install/) and Compose v2. For a development checkout without the system installer, see [Contributing](CONTRIBUTING.md).

1. Create a [Yandex OAuth app](https://oauth.yandex.ru/) with redirect URI `https://oauth.yandex.ru/verification_code`. Enable only the permissions you need from the table. The gateway requires Yandex OAuth at startup, even if you also use Cloud services.
2. Review the checkout before installation. For a stable build, select a published release tag when available. The installer asks for your Client ID and Client Secret and installs the runtime in `/opt/yandex-api-mcp`. Enter credentials only in the terminal prompts.
3. Authorize the selected services. The example requests Webmaster and Metrika. Add `direct` or `audience` if needed. Follow the browser link and paste the authorization code into the terminal.

```bash
git clone https://github.com/5iNeX/yandex-api-mcp.git
cd yandex-api-mcp
sudo ./install.sh
sudo yp-api oauth webmaster metrika
sudo yp-api service start
sudo yp-api service status
```

Once both backends have started, `curl -fsS http://127.0.0.1:8001/healthz` should return `"status":"ok"`. This checks local readiness. To test permissions, `sudo yp-api doctor` runs a live API probe and `sudo yp-api discover` prints accessible resources locally. Services you omitted may report unavailable. Reauthorize after adding scopes.

### Optional Cloud credentials

For Wordstat and web search, enable [Yandex Cloud Search API](https://yandex.cloud/en/docs/search-api/) for your folder. Grant the service account `search-api.webSearch.user`. For scoped API keys include `yc.search-api.execute`. Use `sudoedit /opt/yandex-api-mcp/secrets/yandex.env` to set the following values locally.

```dotenv
YANDEX_SEARCH_API_FOLDER_ID=your-folder-id
YANDEX_SEARCH_API_API_KEY=your-api-key
```

Restore permissions with `sudo chown 0:10001 /opt/yandex-api-mcp/secrets/yandex.env` and `sudo chmod 440 /opt/yandex-api-mcp/secrets/yandex.env`. Run `sudo yp-api service restart` and reconnect clients. The optional `sudo yp-api verify` runs live read requests across services and can consume paid Cloud quota. Expect errors for missing permissions or credentials.

## Connect a client

**Codex CLI** on the same host can start the gateway over stdio in the running container.

```bash
codex mcp add yandex -- docker exec -i yandex-api-mcp-yandex-api-mcp-1 node gateway/index.mjs
codex mcp list
```

**Claude Desktop or Cursor** can use the same command in the client's MCP configuration. Merge the entry into any existing `mcpServers` object. Restart the client and confirm it can find Docker on its PATH.

```json
{
  "mcpServers": {
    "yandex": {
      "command": "docker",
      "args": ["exec", "-i", "yandex-api-mcp-yandex-api-mcp-1", "node", "gateway/index.mjs"]
    }
  }
}
```

**ChatGPT** workspaces with [OpenAI Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) access can configure the same stdio command on the tunnel host. Create the tunnel and its credentials separately, connect the tunnel in the workspace and refresh the tool list. Docker access is highly privileged. For a dedicated tunnel user, restrict execution to a fixed administrator-owned wrapper. See [operations](docs/unified-deployment.md).

**Local HTTP clients** can use Streamable HTTP at `http://127.0.0.1:8001/mcp` or legacy SSE at `http://127.0.0.1:8001/sse`. The Compose deployment binds to loopback. HTTP has no built-in user authentication. Keep it private and use an authenticated tunnel or a trusted access layer for remote clients. Yandex OAuth authorizes upstream API calls only.

## First calls

Start with `yandex_projects_list` and empty arguments `{}`. This reads local metadata. For a live check, ask *“Use yandex_webmaster_hosts_list and summarize the verification status for each host. Do not fetch any page content.”*

For multiple sites, bind identifiers returned by discovery to a local profile. Substitute your own values and omit unused flags.

```bash
sudo yp-api project add shop --name 'Example shop' \
  --direct-login example-login --counter 12345678 --host 'https:example.com:443'
sudo yp-api project list
sudo yp-api service restart
```

Profiles share credentials and provide defaults. They do not isolate tenants. Use explicit identifiers on each call and separate installations for different trust boundaries. For example, pass these `tools/call` parameters to read up to five Direct campaigns with an authorized account.

```json
{
  "name": "yandex_direct_campaigns_get",
  "arguments": {
    "project": "shop",
    "field_names": ["Id", "Name", "Status"],
    "page": { "Limit": 5, "Offset": 0 }
  }
}
```

For ad groups, ads and keywords, supply a supported filter such as `selection_criteria.CampaignIds`. For reports, start with a short date range and check units, attribution and pagination before comparing sources. See [more examples](docs/quickstart.md).

## Updates and support

Back up `/opt/yandex-api-mcp/state/` and `secrets/` securely. The first includes rotating OAuth credentials and project bindings. The second contains application secrets. Never include either directory in issues or images. Check out the reviewed release tag after `git fetch --tags`, rerun `sudo ./install.sh` from the checkout, then check health and reconnect clients. See [operations and rollback](docs/unified-deployment.md).

- [Report a bug](https://github.com/5iNeX/yandex-api-mcp/issues/new/choose) with sanitized reproduction steps.
- [Report security issues privately](SECURITY.md).
- [Contribute and test](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

Independent community project. See [Apache-2.0](LICENSE), [MIT for the TypeScript core](core/LICENSE) and [third-party notices](NOTICE).

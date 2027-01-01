// Exercise the real gateway and both child processes without provider requests.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";
import { SSEClientTransport } from "@modelcontextprotocol/sdk/client/sse.js";

const expected = JSON.parse(readFileSync("gateway/public-tools.json", "utf8"));
const endpoint = `http://127.0.0.1:${Number(process.env.MCP_SMOKE_PORT || 8001)}`;
const transports = process.argv.includes("--docker")
  ? [new StreamableHTTPClientTransport(new URL("/mcp", endpoint)),
     new SSEClientTransport(new URL("/sse", endpoint))]
  : [new StdioClientTransport({
      command: process.execPath, args: ["gateway/index.mjs"],
      env: {
        PATH: process.env.PATH, YANDEX_PYTHON: process.env.YANDEX_PYTHON || ".venv/bin/python",
        YANDEX_OAUTH_TOKEN: "dummy", YANDEX_ACCESS_TOKEN: "dummy", YANDEX_REQUIRE_ALL_BACKENDS: "true"
      }
    })];
for (const transport of transports) {
  const client = new Client({ name: "public-smoke", version: "1.0.0" });
  try {
    await client.connect(transport);
    assert.equal(client.getServerVersion().version, JSON.parse(readFileSync("package.json")).version);
    const tools = [];
    let cursor;
    do {
      const page = await client.listTools({ cursor });
      tools.push(...page.tools);
      cursor = page.nextCursor;
    } while (cursor);
    assert.deepEqual(tools.map(t => t.name).sort(), expected);
    for (const tool of tools) assert.equal(tool.inputSchema.type, "object", tool.name);
    for (const name of ["yandex_projects_list", "accounts.list"]) {
      const result = await client.callTool({ name, arguments: {} });
      assert.ok(!result.isError && result.content.length, name);
      assert.ok(!JSON.stringify(result).includes("dummy"));
    }
    console.log(transport.constructor.name, tools.length, "public tools, both local calls passed");
  } finally {
    await client.close();
  }
}

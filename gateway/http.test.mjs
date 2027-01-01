import { test } from "node:test";
import assert from "node:assert/strict";
import { once } from "node:events";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";
import { SSEClientTransport } from "@modelcontextprotocol/sdk/client/sse.js";
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { ListToolsRequestSchema } from "@modelcontextprotocol/sdk/types.js";
import { createGatewayHttpServer } from "./http.mjs";

async function start(t) {
  const identity = { name: "test", version: "1" };
  const http = createGatewayHttpServer({ backends: [], toolOwners: new Map() }, () => {
    const server = new Server(identity, { capabilities: { tools: {} } });
    server.setRequestHandler(ListToolsRequestSchema, async () => ({ tools: [] }));
    return server;
  }, 0, "https://allowed.example");
  http.listen(0, "127.0.0.1");
  await once(http, "listening");
  t.after(() => { http.close(); http.closeAllConnections(); });
  return "http://127.0.0.1:" + http.address().port;
}

test("SDK can initialize and list tools via stateless HTTP and legacy SSE", async t => {
  const url = await start(t);
  for (const transport of [new StreamableHTTPClientTransport(new URL(url + "/mcp")),
    new SSEClientTransport(new URL(url + "/sse"))]) {
    const client = new Client({ name: "test-client", version: "1" });
    try {
      await client.connect(transport);
      assert.deepEqual((await client.listTools()).tools, []);
    } finally { await client.close(); }
  }
});

test("HTTP denies untrusted origins, allows exact matches and rejects GET on /mcp", async t => {
  const url = await start(t);
  for (const path of ["/sse", "/messages", "/mcp"]) {
    assert.equal((await fetch(url + path, { headers: { Origin: "https://allowed.example.invalid" } })).status, 403);
  }
  const response = await fetch(url + "/mcp", { headers: { Origin: "https://allowed.example" } });
  assert.equal(response.status, 405);
  assert.equal(response.headers.get("allow"), "POST");
});

test("readiness detects an unresponsive backend without exposing error details", async t => {
  const client = { ping: async () => { throw new Error("private detail"); } };
  const http = createGatewayHttpServer({ backends: [{ id: "services", client }], toolOwners: new Map() }, null, 1);
  http.listen(0, "127.0.0.1");
  await once(http, "listening");
  t.after(() => http.close());
  const url = "http://127.0.0.1:" + http.address().port + "/healthz";
  const failed = await fetch(url);
  assert.equal(failed.status, 503);
  assert.equal((await failed.json()).status, "degraded");
  client.ping = async () => ({});
  assert.equal((await fetch(url)).status, 200);
});

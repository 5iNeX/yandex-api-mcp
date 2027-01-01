import { createServer } from "node:http";
import { SSEServerTransport } from "@modelcontextprotocol/sdk/server/sse.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";

export function createGatewayHttpServer(state, newServer, backendCount, allowedOrigins = "") {
  const sessions = new Map();
  const origins = new Set(allowedOrigins.split(",").map(value => value.trim()).filter(Boolean));
  let probing;
  function ready() {
    // Share concurrent probes so health checks cannot queue work in a stalled child.
    if (!probing) probing = Promise.all(state.backends.map(({ client }) =>
      client.ping({ timeout: 2000 }).then(() => true, () => false)
    )).finally(() => { probing = undefined; });
    return probing;
  }
  const http = createServer(async (req, res) => {
    try {
      const url = new URL(req.url || "/", "http://localhost");
      if (req.headers.origin !== undefined && !origins.has(req.headers.origin)) {
        res.writeHead(403).end();
        return;
      }
      if (url.pathname === "/healthz") {
        const healthy = state.backends.length === backendCount && (await ready()).every(Boolean);
        res.writeHead(healthy ? 200 : 503, { "content-type": "application/json" });
        res.end(JSON.stringify({ status: healthy ? "ok" : "degraded", backends: state.backends.map((b) => b.id), tools: state.toolOwners.size }));
      } else if (url.pathname === "/mcp") {
        if (req.method !== "POST") {
          res.writeHead(405, { Allow: "POST" }).end();
          return;
        }
        // Stateless mode requires a fresh MCP protocol instance per HTTP request.
        const transport = new StreamableHTTPServerTransport({
          sessionIdGenerator: undefined, enableJsonResponse: true
        });
        const server = newServer(state);
        res.once("close", () => void server.close().catch(() => {}));
        await server.connect(transport);
        await transport.handleRequest(req, res);
      } else if (url.pathname === "/sse" && req.method === "GET") {
        const transport = new SSEServerTransport("/messages", res);
        sessions.set(transport.sessionId, transport);
        transport.onclose = () => sessions.delete(transport.sessionId);
        await newServer(state).connect(transport);
      } else if (url.pathname === "/messages" && req.method === "POST") {
        const transport = sessions.get(url.searchParams.get("sessionId"));
        if (!transport) { res.writeHead(404); res.end(); return; }
        await transport.handlePostMessage(req, res);
      } else { res.writeHead(404); res.end(); }
    } catch (error) {
      console.error("HTTP MCP request failed");
      if (!res.headersSent) res.writeHead(500);
      res.end();
    }
  });
  http.once("close", () => sessions.clear());
  return http;
}

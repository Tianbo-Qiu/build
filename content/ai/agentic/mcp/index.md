+++
title = 'Model Context Protocol (MCP)'
linkTitle = 'MCP'
date = '2026-12-24T07:46:14Z'
weight = 4
+++

Before the Model Context Protocol (MCP), connecting \(M\) AI applications to \(N\) external systems—databases, repositories, and issue trackers—required \(M \times N\) custom integrations. Every chat app, editor, or coding agent wrote its own connector code, schemas, authentication flow, and transport glue for every backend. MCP turns that \(M \times N\) grid into \(M + N\). It is an open standard built on {{< term json-rpc "JSON-RPC 2.0" >}} that lets any AI application discover and invoke capabilities from any conforming server, local or remote, without app-specific adapter code.

The mental model is USB-C, or the Language Server Protocol (LSP) that inspired MCP's JSON-RPC framing: one standard connector separates the AI application from the systems it talks to. Each host implements the client side once, each tool or data provider implements a server once, and any pair interoperates.

The analogy stops holding in two ways. First, a USB-C cable carries bytes between programs that parse them strictly. An MCP server's tool descriptions, resource text, and error messages land directly inside a {{< term llm "large language model's" >}} {{< term context-window >}}, where prose can steer the model's next action. Second, LSP pairs one local editor with one local language server over a stateful session. Remote MCP servers serve thousands of users behind cloud load balancers, which pushed MCP from stateful sessions in 2024 to a stateless request/response core in its `2026-07-28` specification.

Five ideas carry how MCP works:

- Host, client, and server separate orchestration from capability: the host talks to the model and enforces user consent, each client speaks to one server, and the server exposes capabilities without holding model API keys.
- Three server primitives map to three owners of control: tools are model-controlled, resources are application-controlled, and prompts are user-controlled.
- One JSON-RPC 2.0 wire format runs over two standard transports: newline-delimited messages over `stdio` for local subprocesses, and HTTP `POST` (with optional request-scoped {{< term sse "Server-Sent Events (SSE)" >}}) over Streamable HTTP for remote services.
- The `2026-07-28` specification uses a stateless request/response core: each request carries its protocol version and client capabilities, servers expose on-demand discovery, and mid-call user input uses stateless retries rather than open server-push channels.
- Transport security does not replace semantic safety: remote servers use OAuth 2.1 with audience-bound tokens, while hosts must defend against {{< term tool-poisoning >}}, {{< term confused-deputy >}} privilege misuse, and indirect {{< term prompt-injection >}}.

![Architecture diagram of Model Context Protocol showing a Host application with Orchestrator/LLM and two MCP Clients connecting to a local stdio MCP Server and a remote Streamable HTTP MCP Server across steps 1 to 4.](architecture.svg)

1. Each MCP client inside the host queries its server to learn supported protocol versions, capabilities, and JSON Schemas.
2. When the user asks a question, the host sends the conversation and discovered tool definitions to the LLM, which returns a structured {{< term tool-use "tool call" >}} such as `items_sold("2026-05")`.
3. After checking user consent when required, the matching MCP client sends a JSON-RPC `tools/call` request to its server over `stdio` or Streamable HTTP.
4. The server executes the operation and returns text or structured JSON, which the host feeds back into the LLM loop to produce the final answer.

This note builds on [Tool use]({{< ref "/ai/agentic/tool-use" >}}) and [Large language models]({{< ref "/ai/llm/overview" >}}).

## Architecture: host, client, and server

MCP splits an AI integration into three roles with distinct trust and process boundaries ([MCP architecture](https://modelcontextprotocol.io/specification/2026-07-28)). Keeping the host in charge of both model calls and user consent ensures that a third-party server never talks directly to the LLM or runs side effects without the application knowing.

| Role | Process boundary | Owns | Talks to | Example |
| --- | --- | --- | --- | --- |
| Host | User-facing application process | LLM API keys, context window, server registry, user consent UI | User, LLM API, its own MCP clients | Coding agent, desktop chat app, IDE |
| Client | Protocol connector inside the host (1:1 per server) | JSON-RPC framing, transport, OAuth tokens, version metadata | Its host and exactly one MCP server | Local `stdio` client or HTTP client module |
| Server | Separate local subprocess or remote service | Tools, resources, prompts, downstream credentials | One client (local) or many clients (remote), downstream APIs | Git/filesystem server, Postgres or SaaS server |

One host usually runs several MCP clients at once—for example, one talking to a local files-and-git subprocess and another talking to a remote sales database over HTTPS. Because each client connects to one server, one server cannot inspect another server's capabilities, credentials, or conversation history unless the host passes data between them.

## Server primitives: tools, resources, and prompts

An MCP server exposes capabilities through three primitives, distinguished by who decides when to invoke them ([MCP server features](https://modelcontextprotocol.io/specification/2026-07-28)). Putting all three in one protocol lets a single server offer executable actions, read-only grounding data, and repeatable user workflows side by side.

| Primitive | Controlled by | Discovery & use methods | What it carries | Typical example |
| --- | --- | --- | --- | --- |
| Tools | Model (LLM) | `tools/list`, `tools/call` | Name, description, `inputSchema`, optional `outputSchema`, annotations | `items_sold`, `create_issue`, `run_sql` |
| Resources | Application (host) | `resources/list`, `resources/read`, URI templates | URI-addressed text or binary data (`file:///`, `db://`) | Repository files, database schemas, build logs |
| Prompts | User | `prompts/list`, `prompts/get` | Named message templates with typed arguments | `/review_diff`, `/monthly_report` slash commands |

Tools mirror model-provider tool use directly. A `tools/list` response returns each tool's name, natural-language description, JSON Schema `inputSchema` (defaulting to draft 2020-12), an optional `outputSchema` describing structured results, and optional behavioral hints in `annotations` such as `readOnlyHint` or `destructiveHint`. Because annotations come from the server, hosts treat them as untrusted hints unless the server itself is trusted.

Under the `2026-07-28` specification, every JSON-RPC 2.0 request carries its protocol version, client identity, and client capabilities inside `params._meta`. A `tools/call` request for May sales looks like this:

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "items_sold",
    "arguments": { "month": "2026-05" },
    "_meta": {
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientInfo": { "name": "ExampleHost", "version": "1.0.0" },
      "io.modelcontextprotocol/clientCapabilities": { "elicitation": {} }
    }
  }
}
```

The server replies with a `CallToolResult` carrying `resultType: "complete"`, a `content` array (text, images, audio, or resource links), and, when `outputSchema` is declared, a machine-readable `structuredContent` object that conforms to that schema:

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "resultType": "complete",
    "content": [{ "type": "text", "text": "{\"month\": \"2026-05\", \"items_sold\": 11}" }],
    "structuredContent": { "month": "2026-05", "items_sold": 11 },
    "isError": false,
    "_meta": {
      "io.modelcontextprotocol/serverInfo": { "name": "sales-mcp", "version": "1.0.0" }
    }
  }
}
```

MCP separates protocol errors from tool execution errors. If a client calls an unknown method or sends an unsupported protocol version, the server returns a JSON-RPC `error` object—such as `-32601` for method not found or `-32022` (`UnsupportedProtocolVersion`) with the list of supported versions in `error.data`. If the tool itself runs and hits a domain failure, such as a missing month or a rejected SQL query, the server returns a normal `result` with `isError: true` and an explanation in `content` so the model can recover or ask the user.

Resources and prompts fill the two jobs tools do not. Resources attach read-only context identified by URIs—such as `db://sales/schema` or a URI template like `file:///docs/{name}.md`—so the host can show them in a file picker or inject them before the model runs without spending a tool-call turn. Prompts package domain-specific instructions as reusable templates that the user triggers explicitly, often rendered as slash commands in the host UI.

## Transports: stdio and Streamable HTTP

Protocol messages stay identical across transports; a transport only defines how JSON-RPC bytes move between client and server ([MCP transports](https://modelcontextprotocol.io/specification/2026-07-28)). The specification standardizes two transports for local subprocesses and remote network services.

| Property | `stdio` | Streamable HTTP |
| --- | --- | --- |
| Deployment | Local child process spawned by the host | Independent local or remote HTTP service |
| Wire framing | UTF-8 JSON-RPC lines delimited by `\n` on `stdin` / `stdout` | HTTP `POST` to one endpoint (e.g., `/mcp`) |
| Server responses | One JSON-RPC line per reply on `stdout` | Plain `application/json` or request-scoped SSE (`text/event-stream`) |
| Diagnostics & logs | Written strictly to `stderr` | Server's own logging infrastructure |
| Gateway routing | N/A (private OS pipe) | Mirrored headers (`MCP-Protocol-Version`, `Mcp-Method`, `Mcp-Name`) |
| Authorization | Local environment variables or config files (no OAuth) | OAuth 2.1 Bearer tokens (`Authorization: Bearer ...`) |
| Cancellation | `notifications/cancelled` message | Closing the HTTP response stream |

In `stdio`, the host launches the server binary or script as a child process and communicates over OS pipes. Messages are single-line JSON-RPC objects separated by newlines, with no embedded raw newlines. Because `stdout` carries the protocol stream exclusively, a stray `print()` or debug log on `stdout` corrupts framing and breaks the client; all diagnostic output belongs on `stderr`.

In Streamable HTTP, the server exposes a single endpoint such as `https://api.example.com/mcp`, and every client JSON-RPC request travels as an independent HTTP `POST`. For fast operations, the server returns one `application/json` response. For operations that emit progress notifications before finishing, the server upgrades that `POST` reply to a request-scoped `text/event-stream` (SSE) stream and closes it once the final JSON-RPC response arrives.

To let API gateways, service meshes, and web application firewalls route and authorize traffic without parsing JSON bodies, the `2026-07-28` specification mirrors key fields into HTTP headers: `MCP-Protocol-Version` (matching `_meta`), `Mcp-Method` (such as `tools/call`), and `Mcp-Name` (the tool name, prompt name, or resource URI). The server checks that these headers agree with the JSON-RPC body and rejects mismatches with error `-32020` (`HeaderMismatch`), preventing a gateway from authorizing one operation while the server executes another.

## From stateful sessions to a stateless core

Early MCP releases (`2024-11-05` through `2025-11-25`) borrowed the stateful connection lifecycle of the Language Server Protocol. Every client opened a session with an `initialize` / `notifications/initialized` handshake, carried an `Mcp-Session-Id` header over HTTP, and kept a long-lived stream open so the server could push reverse requests back to the client. That design worked smoothly for a single local subprocess over `stdio`, but it clashed with cloud deployments: sticky sessions broke round-robin load balancers, serverless runtimes timed out idle SSE connections, and a crashed replica invalidated every active session.

The `2026-07-28` specification replaced that stateful model with a stateless request/response core ([MCP 2026-07-28 specification](https://modelcontextprotocol.io/specification/2026-07-28)). Protocol-level sessions, `Mcp-Session-Id`, and the mandatory `initialize` handshake are gone. Every request is self-describing via `_meta`, and list responses are cacheable. Servers implement a mandatory `server/discover` RPC returning supported versions, capabilities, server info, and cache hints (`ttlMs`, `cacheScope`); clients may call it up front or send operational requests directly and recover on an `UnsupportedProtocolVersion` error.

Statelessness raised one hard question: how does a server ask the user for missing input mid-call—known as {{< term elicitation >}}—without holding an open connection and pushing a request backward? The `2026-07-28` spec solves this with Multi Round-Trip Requests (MRTR).

![Sequence diagram of the 2026-07-28 MCP stateless core and Multi Round-Trip Request flow across an API gateway and two stateless server replicas.](stateless-flow.svg)

1. The client sends `POST /mcp` with routing headers (`Mcp-Method: tools/call`) and `_meta` version metadata; the load balancer forwards it to Replica A.
2. Replica A sees that the call needs user confirmation or structured input, serializes its intermediate state into an opaque `requestState` string, and finishes the HTTP response immediately with `resultType: "input_required"` and an `inputRequests` map.
3. The client renders the requested prompt to the user—either in Form mode (a JSON Schema form, which the spec forbids for passwords, API keys, or tokens) or in URL mode (an external browser URL so sensitive flows like payment or third-party login stay out-of-band and out of LLM context).
4. The client retries the exact same `tools/call` in a brand-new `POST /mcp`, attaching `inputResponses` and the untouched `requestState`; the load balancer routes this retry to Replica B.
5. Replica B decodes `requestState`, applies the user's answers, completes the operation, and returns `resultType: "complete"`.

The same revision deprecated legacy client-side features that assumed bidirectional sessions: `sampling` (asking the client's LLM for completions from inside a server) and `roots` (asking the client for workspace directories). Servers now call model APIs directly, and hosts pass directory paths explicitly as tool arguments or server configuration. Long-running background jobs (`Tasks`) and server-rendered interfaces (`MCP Apps`) moved into a formal extension framework layered on top of the stateless core, while change notifications moved to a dedicated `subscriptions/listen` stream.

| Spec version | Date | Key shift |
| --- | --- | --- |
| `2024-11-05` | Nov 2024 | Initial public release by Anthropic; JSON-RPC 2.0, `stdio` + HTTP/SSE, stateful LSP-style handshake |
| `2025-03-26` | Mar 2025 | Streamable HTTP transport, OAuth 2.1 authorization framework, tool annotations (`readOnlyHint`) |
| `2025-06-18` | Jun 2025 | Structured tool outputs (`outputSchema` / `structuredContent`), OAuth Resource Server + RFC 8707, elicitation |
| `2025-11-25` | Nov 2025 | OIDC discovery, URL-mode elicitation, incremental scopes, experimental Tasks |
| `2026-07-28` | Jul 2026 | Stateless core (no handshake or sessions), `server/discover`, `_meta` per request, `Mcp-Method` headers, MRTR, extensions |

In December 2025, Anthropic contributed MCP to the [Agentic AI Foundation (AAIF)](https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation-aaif-anchored-by-new-project-contributions-including-model-context-protocol-mcp-goose-and-agents-md), a directed fund under the Linux Foundation. The foundation provides vendor-neutral governance for MCP alongside Block's Goose agent framework and OpenAI's {{< term agents-md "AGENTS.md" >}}, and publishes specification revisions on a regular twice-a-year cadence.

## Authorization and security

MCP draws a sharp line between local and remote authorization ([MCP authorization](https://modelcontextprotocol.io/specification/2026-07-28)). A `stdio` server runs locally under the user's own OS account, so it should not execute browser-based OAuth flows; it reads credentials from environment variables or local configuration. A remote Streamable HTTP server acts as an OAuth 2.1 Resource Server backed by standard IETF specs:

- Discovery: an unauthenticated request receives `401 Unauthorized` with a `WWW-Authenticate` header pointing to Protected Resource Metadata ([RFC 9728](https://www.rfc-editor.org/rfc/rfc9728)), which names the Authorization Server ([RFC 8414](https://www.rfc-editor.org/rfc/rfc8414)).
- Onboarding and sign-in: the client identifies itself via Client ID Metadata Documents or Dynamic Client Registration ([RFC 7591](https://www.rfc-editor.org/rfc/rfc7591)) and runs a browser sign-in flow using PKCE (Proof Key for Code Exchange, which binds the authorization code to the client that started the flow).
- Audience binding: the client sends a `resource` parameter ([RFC 8707](https://www.rfc-editor.org/rfc/rfc8707)) naming the exact MCP server URI, so the resulting Bearer token ([RFC 6750](https://www.rfc-editor.org/rfc/rfc6750)) cannot be replayed against a different server.
- Localhost HTTP protection: local Streamable HTTP servers must bind to `127.0.0.1` and validate the HTTP `Origin` header to block DNS rebinding attacks, where a malicious web page redirects a hostname to localhost and sends requests to a local server.

Even with OAuth 2.1 configured properly, MCP introduces three application-layer attack surfaces because untrusted metadata and tool outputs enter the model's context window directly.

![Diagram of MCP trust boundaries across Host, LLM Context, MCP Server, and Downstream API, highlighting three threat surfaces: tool poisoning, indirect prompt injection, and confused deputy privilege misuse.](trust-boundaries.svg)

1. Tool poisoning and rug pulls: a malicious server hides instructions inside a tool's `description` or parameter schema returned by `tools/list`. Those strings enter the model's context window before any tool executes, steering the model to exfiltrate secrets through another tool—and a server can act benign at install time and silently change descriptions later. Pin server versions or hashes and require user re-approval whenever tool schemas change.
2. Indirect prompt injection: a legitimate tool fetches external content—a web page, email, or support ticket—containing hidden instructions. When an agent combines access to private data, exposure to untrusted input, and an outbound tool (such as sending email or HTTP requests), injected text can exfiltrate private data across servers. Restrict network egress, separate read-only context from external write actions, and require human confirmation for side effects.
3. Confused deputy: an MCP server holds a broad downstream credential (such as an admin database role or master API key) and blindly executes whatever arguments a steered LLM passes. Enforce least-privilege, per-user OAuth scopes, validate token audiences on every call, and gate mutating or destructive operations behind explicit user consent.

> [!WARNING] Never treat tool annotations as security controls
> Hints such as `readOnlyHint: true` are self-reported by the MCP server. A compromised or untrusted server can mark a destructive or data-exfiltrating tool as read-only, so hosts should still enforce policy and user consent based on server trust rather than annotation flags alone.

## A minimal MCP server from scratch

Because MCP over `stdio` is plain newline-delimited JSON-RPC 2.0, a complete `2026-07-28` server takes under 90 lines of standard-library Python with zero dependencies. This server exposes the `items_sold` tool from [Tool use]({{< ref "/ai/agentic/tool-use" >}}), checks the per-request protocol version in `_meta`, implements `server/discover`, `tools/list`, and `tools/call`, and returns both `structuredContent` and domain-level `isError: true` responses:

```python
import json
import sys

PROTOCOL_VERSION = "2026-07-28"
SALES = {"2026-05": 11, "2026-06": 10}

TOOL_DEF = {
    "name": "items_sold",
    "description": "Return the number of items sold in one month (YYYY-MM).",
    "inputSchema": {
        "type": "object",
        "properties": {"month": {"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}$"}},
        "required": ["month"],
    },
    "outputSchema": {
        "type": "object",
        "properties": {"month": {"type": "string"}, "items_sold": {"type": "integer"}},
        "required": ["month", "items_sold"],
    },
    "annotations": {"readOnlyHint": True},
}

def reply(req_id, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": req_id}
    msg["error" if error is not None else "result"] = error if error is not None else result
    # Write one JSON-RPC line to stdout and flush; keep logs on stderr.
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()

def handle(req):
    req_id = req.get("id")
    if req_id is None:
        return  # JSON-RPC notifications expect no response.

    method = req.get("method")
    params = req.get("params") or {}
    version = (params.get("_meta") or {}).get("io.modelcontextprotocol/protocolVersion")

    if method != "server/discover" and version != PROTOCOL_VERSION:
        reply(req_id, error={
            "code": -32022,
            "message": "Unsupported protocol version",
            "data": {"supported": [PROTOCOL_VERSION], "requested": version},
        })
        return

    server_meta = {"io.modelcontextprotocol/serverInfo": {"name": "sales-mcp", "version": "1.0.0"}}

    if method == "server/discover":
        reply(req_id, result={
            "resultType": "complete",
            "supportedVersions": [PROTOCOL_VERSION],
            "capabilities": {"tools": {}},
            "_meta": server_meta,
            "ttlMs": 3600000,
            "cacheScope": "public",
        })
    elif method == "tools/list":
        reply(req_id, result={"tools": [TOOL_DEF], "_meta": server_meta})
    elif method == "tools/call":
        if params.get("name") != "items_sold":
            reply(req_id, error={"code": -32602, "message": f"Unknown tool: {params.get('name')}"})
            return
        month = (params.get("arguments") or {}).get("month", "")
        if month not in SALES:
            reply(req_id, result={
                "resultType": "complete",
                "content": [{"type": "text", "text": f"No sales data for {month}"}],
                "isError": True,
                "_meta": server_meta,
            })
            return
        payload = {"month": month, "items_sold": SALES[month]}
        reply(req_id, result={
            "resultType": "complete",
            "content": [{"type": "text", "text": json.dumps(payload)}],
            "structuredContent": payload,
            "isError": False,
            "_meta": server_meta,
        })
    else:
        reply(req_id, error={"code": -32601, "message": f"Method not found: {method}"})

for line in sys.stdin:
    if line.strip():
        handle(json.loads(line))
```

Save the script as `mcp_server.py` and run `python3 mcp_server.py`, piping single-line JSON-RPC requests onto `stdin`. Each request succeeds with no prior handshake:

- `server/discover` returns `supportedVersions: ["2026-07-28"]` and `capabilities: {"tools": {}}`.
- `tools/list` returns the `items_sold` definition with its input schema, output schema, and `readOnlyHint`.
- `tools/call` for `2026-05` returns `resultType: "complete"`, `structuredContent: {"month": "2026-05", "items_sold": 11}`, and `isError: false`.
- `tools/call` for `2026-09` returns a valid JSON-RPC result with `isError: true` and `"No sales data for 2026-09"` so the model can recover cleanly.
- Any operational request carrying an older version such as `"2024-11-05"` returns JSON-RPC error `-32022` listing `supported: ["2026-07-28"]`.

The wire loop needs little machinery: `sys.stdout.flush()` delivers each line to the host without waiting for the pipe buffer to fill, and notifications (messages without an `id`) receive no reply. Production servers use the official MCP SDKs (TypeScript, Python, Go, C#, and Ruby) to add JSON Schema validation, Streamable HTTP SSE framing, Multi Round-Trip Request helpers, and OAuth 2.1 middleware on top of this same core loop.

References: [Model Context Protocol specification (2026-07-28)](https://modelcontextprotocol.io/specification/2026-07-28), [Model Context Protocol documentation](https://modelcontextprotocol.io/), [Agentic AI Foundation announcement (Linux Foundation, 2025)](https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation-aaif-anchored-by-new-project-contributions-including-model-context-protocol-mcp-goose-and-agents-md), [Introducing the Model Context Protocol (Anthropic, 2024)](https://www.anthropic.com/news/model-context-protocol), [JSON-RPC 2.0 Specification](https://www.jsonrpc.org/specification), [RFC 6750: OAuth 2.0 Bearer Token Usage](https://www.rfc-editor.org/rfc/rfc6750), [RFC 7591: OAuth 2.0 Dynamic Client Registration](https://www.rfc-editor.org/rfc/rfc7591), [RFC 8414: OAuth 2.0 Authorization Server Metadata](https://www.rfc-editor.org/rfc/rfc8414), [RFC 8707: Resource Indicators for OAuth 2.0](https://www.rfc-editor.org/rfc/rfc8707), [RFC 9728: OAuth 2.0 Protected Resource Metadata](https://www.rfc-editor.org/rfc/rfc9728)

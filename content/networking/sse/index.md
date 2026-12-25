+++
title = 'Server-Sent Events (SSE)'
linkTitle = 'SSE'
date = '2026-12-25T03:54:41Z'
+++

Ordinary HTTP follows request and response: a client asks for a resource, and the server returns one finite body and finishes. When a server needs to push live updates—such as stock ticks, build logs, {{< term token "tokens" >}} from a language model, or progress notifications—clients without SSE must poll on a timer or switch to another protocol such as {{< term websocket "WebSockets" >}}. Server-Sent Events (SSE), defined in Section 9.2 of the [WHATWG HTML Living Standard](https://html.spec.whatwg.org/multipage/server-sent-events.html), solve this within plain HTTP. The client sends one HTTP request, the server replies with `200 OK` and `Content-Type: text/event-stream`, and then keeps the response body open, flushing UTF-8 text blocks delimited by blank lines as events occur.

The mental model: an SSE stream is an HTTP response whose body never ends, like keeping one phone line open while the other side reads out bulletins separated by pauses. The analogy stops at direction: traffic on that response flows only from server to client, so any message the client sends back travels on a separate HTTP request.

The key ideas:

- Plain HTTP, no protocol upgrade: SSE runs over HTTP/1.1, HTTP/2, and {{< term http3 "HTTP/3" >}}, passing through existing load balancers, firewalls, and TLS setups without a `101 Switching Protocols` handshake.
- Line-oriented UTF-8 framing: every event is a block of `field: value` lines (`data`, `event`, `id`, `retry`, or `:` comments) terminated by a blank line.
- Automatic reconnection and replay: the browser's {{< term eventsource "EventSource" >}} client reconnects after drops and sends the last seen identifier in `Last-Event-ID` so the server can resume without losing updates.
- Wire format decoupled from `EventSource`: browsers restrict `EventSource` to HTTP `GET` without custom headers, so APIs that need `POST` bodies or `Authorization` headers—such as LLM streaming and {{< term mcp "MCP" >}} Streamable HTTP—parse `text/event-stream` over `fetch()`.

![Five-step sequence diagram of Server-Sent Events between Client (EventSource) and HTTP Server. Step 1: Client sends GET /events with Accept text/event-stream and no-store cache mode. Step 2: Server responds 200 OK with Content-Type text/event-stream and Cache-Control no-cache, holding the response open. Step 3: Server flushes event 41, a colon keepalive comment, and named event 42 separated by blank lines. After a connection drop, the client waits retry milliseconds. Step 4: Client automatically sends GET /events with Last-Event-ID 42. Step 5: Server replies 200 OK and replays events from id 43 onward.](flow.svg)

1. The client opens an HTTP `GET` request with `Accept: text/event-stream` and bypasses the browser cache (`cache` mode `no-store`).
2. The server replies `200 OK` with `Content-Type: text/event-stream` and `Cache-Control: no-cache`, then holds the response open.
3. As events happen, the server writes one UTF-8 block per event, ends each block with a blank line, and flushes the buffer immediately. During quiet intervals, it flushes `:` comment lines so idle proxies do not close the connection.
4. If the connection drops, `EventSource` returns to `CONNECTING`, waits the server's `retry` interval, and opens a new `GET` request with `Last-Event-ID: 42`.
5. The server reads `Last-Event-ID`, replays missed events from `43` onward, and continues streaming live updates.

This note builds on [Networking basics]({{< ref "/networking/basics" >}}), [TCP]({{< ref "/networking/tcp" >}}), [HTTP/3]({{< ref "/networking/http3" >}}), and [Keepalive]({{< ref "/networking/keepalive" >}}).

## The wire format

An SSE response body is a continuous UTF-8 text stream divided into events by blank lines. Over HTTP/1.1 ([RFC 9112](https://www.rfc-editor.org/rfc/rfc9112)), the server omits `Content-Length` and normally sends `Transfer-Encoding: chunked`, turning each flush into a hex-length-prefixed chunk (omitting both headers and delimiting the body by connection close is also valid HTTP/1.1). Over HTTP/2 ([RFC 9113](https://www.rfc-editor.org/rfc/rfc9113)) and HTTP/3 ([RFC 9114](https://www.rfc-editor.org/rfc/rfc9114)), chunked encoding is forbidden, and each flush travels inside HTTP `DATA` frames.

```http
HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-cache
Transfer-Encoding: chunked

: keepalive

retry: 3000
data: hello

id: 42
event: tick
data: {"sym":"AAPL",
data:  "px":182.55}

```

The listing above shows the decoded response body after chunked framing is stripped. On a raw HTTP/1.1 {{< term tcp "TCP" >}} connection, each flushed block is framed with its byte length in hexadecimal—for example, `19\r\n` before the 25-byte `retry` + `hello` block and `\r\n` after it. Every line follows the grammar in Section 9.2.6 of the [WHATWG HTML Living Standard](https://html.spec.whatwg.org/multipage/server-sent-events.html#parsing-an-event-stream).

![Two-column diagram mapping raw UTF-8 text/event-stream lines to parsed client events. Top row: a colon keepalive comment line is ignored and refreshes proxy idle timers. Middle row: retry 3000 and data hello followed by a blank line updates reconnect delay to 3,000 ms and dispatches a default message event. Bottom row: id 42, event tick, and two data lines followed by a blank line set lastEventId to 42, join the two data lines with a newline while stripping only one leading space after the colon, and dispatch a named tick event. Footer notes that EOF without a blank line discards buffered fields.](wire-format.svg)

| Line form | Field name | Effect on parser buffers | Notes |
| --- | --- | --- | --- |
| `data: <value>` | `data` | Appends `<value>` followed by `\n` to the data buffer | Multiple `data:` lines join with `\n`; one trailing `\n` is stripped before dispatch |
| `event: <name>` | `event` | Sets the event type buffer to `<name>` | Defaults to `message` when omitted; dispatched to `addEventListener(<name>, ...)` |
| `id: <value>` | `id` | Sets the last event ID buffer to `<value>` | Ignored if `<value>` contains NUL (`U+0000`); bare `id` or `id:` clears the buffer |
| `retry: <ms>` | `retry` | Sets the reconnection delay if `<ms>` is ASCII digits only | Non-digit values (including negatives or spaces) are ignored |
| `: <text>` | Comment | Ignored by the parser as soon as its line ends | Standard mechanism for application keepalives and proxy padding |
| Empty line | Delimiter | Dispatches the buffered event and resets `data` and `event` | Accepted as `\r\n`, `\n`, or `\r`; `lastEventId` is not reset |
| Other / no colon | Unknown | Line without a colon uses the whole line as field name and `""` as value | Unrecognized field names are silently ignored |

Several edge cases in the specification catch real parsers and servers off guard:

- Encoding is unconditionally UTF-8. User agents decode event streams as UTF-8 regardless of any `charset` parameter on `Content-Type`, and strip one leading UTF-8 byte order mark (`0xEF 0xBB 0xBF`) if present.
- Only one leading space (`U+0020`) after the first colon is stripped. Because `data:  "px":182.55` has two spaces after the colon, the parser strips the first and keeps the second, producing ` "px":182.55`.
- A single `data:` line cannot contain raw newlines. Because `\r\n`, `\n`, and `\r` all end a field line, a server sending multi-line text or pretty-printed JSON must prefix each line with `data:` (or serialize JSON onto one line).
- An empty `data:` line still dispatches an event whose `data` is `""`, because `data:` appends `\n` to the buffer and dispatch strips that trailing `\n`. A block with no `data:` line dispatches no event at all. Even without `data:`, however, a blank line still commits any `id:` field to the `EventSource` object's last event ID string and resets the `event` type buffer.
- End of stream (EOF) does not flush an unterminated block. If the server closes the response right after `data: done\n` without a second newline, the client discards `done`.
- Comment lines end at a single newline (`: keepalive\n`), so they need no blank line after them. Servers often send `: keepalive\n\n` anyway, which is harmless when no event fields are buffered.

## Reconnection and state machine

A browser `EventSource` exposes three `readyState` values: `0` (`CONNECTING`), `1` (`OPEN`), and `2` (`CLOSED`). When a stream fails or stops, the [WHATWG HTML Living Standard](https://html.spec.whatwg.org/multipage/server-sent-events.html#sse-processing-model) chooses between two algorithms: reestablish the connection (keep retrying) or fail the connection (transition to `CLOSED` permanently).

| Server or network outcome | Algorithm | `readyState` | Client behavior |
| --- | --- | --- | --- |
| `200 OK` with `Content-Type: text/event-stream` | Announce connection | `1` (`OPEN`) | Fires `open` event and begins streaming |
| HTTP redirect (`301`, `302`, `307`, `308`) | Follow redirect | `0` (`CONNECTING`) | Follows redirects automatically like a normal HTTP request |
| TCP drop, server EOF, or network timeout | Reestablish | `0` (`CONNECTING`) | Fires `error`, waits `retry` ms, reconnects with `Last-Event-ID` |
| `204 No Content` | Fail connection | `2` (`CLOSED`) | Fires `error` and stops reconnecting; standard signal to end a stream |
| Any other non-200 status (`401`, `404`, `500`, `503`) | Fail connection | `2` (`CLOSED`) | Fires `error` and stops reconnecting |
| `200 OK` with wrong `Content-Type` (e.g., `text/html`) | Fail connection | `2` (`CLOSED`) | Fires `error` and stops reconnecting |
| Client calls `es.close()` | Close | `2` (`CLOSED`) | Aborts the request; fires no `error` event and never reconnects |

> [!WARNING] Cleanly ending a stream requires `204` or `es.close()`
> If a server finishes writing events and closes a `200 OK` response, `EventSource` treats the EOF as an unexpected disconnect and reconnects after the `retry` delay in an infinite loop. To end a finite stream permanently, either send a terminal application event that tells the client to call `es.close()`, or return `204 No Content` on reconnect.

Automatic resume with `Last-Event-ID` provides at-least-once delivery only while the `EventSource` instance stays alive in memory. Reloading the page or switching devices resets the last event ID string to empty unless the application stores it itself (for example in `sessionStorage`). On the server side, replay requires a bounded ring buffer, log, or database cursor. Clients must also tolerate duplicates when a connection breaks after the server flushes an event but before the client processes it.

## HTTP versions, proxies, and buffering

Because SSE uses ordinary HTTP responses, every intermediary between the application server and the browser handles the stream. Two operational limits dominate production deployments: HTTP/1.1 connection caps and intermediate buffering.

![Two-part diagram of HTTP versions and reverse-proxy buffering for SSE. Top panel compares HTTP/1.1, where browsers limit an origin to 6 TCP connections across tabs so 6 open SSE tabs block further requests, against HTTP/2 and HTTP/3, which multiplex many SSE and normal streams on one connection up to HTTP/2 SETTINGS_MAX_CONCURRENT_STREAMS or QUIC bidirectional stream limits (often 100 or more). Bottom panel compares a proxy with default buffering or gzip enabled, which holds small flushed events until a 4 to 8 KiB buffer fills and delivers delayed bursts, against a proxy with buffering disabled via X-Accel-Buffering no and periodic colon keepalive comments, which forwards each event live and prevents idle timeouts.](transport-proxies.svg)

- HTTP/1.1 per-origin connection limit: major browsers cap persistent HTTP/1.1 connections at 6 per origin, shared across every tab pointing to the same host and port ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)). Opening six tabs with one SSE stream each exhausts the pool and blocks ordinary API calls and page loads to that origin until a tab closes. HTTP/2 and HTTP/3 remove this bottleneck by multiplexing many streams on one connection—bounded by `SETTINGS_MAX_CONCURRENT_STREAMS` in HTTP/2 ([RFC 9113](https://www.rfc-editor.org/rfc/rfc9113#section-6.5.2)) or QUIC's `initial_max_streams_bidi` and `MAX_STREAMS` limits in HTTP/3 ([RFC 9000](https://www.rfc-editor.org/rfc/rfc9000)), commonly 100 or more by default.
- Reverse-proxy buffering: proxies optimize normal pages by buffering upstream responses before forwarding them. In [NGINX](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering), `proxy_buffering` defaults to `on`, holding small SSE events in memory until a 4 KiB or 8 KiB buffer fills and then releasing them in delayed bursts. Setting `proxy_buffering off;` in NGINX—or sending `X-Accel-Buffering: no` from the upstream application, which NGINX honors and strips before replying—delivers each flushed chunk immediately.
- Response compression: `gzip` and `brotli` middleware buffer kilobytes of output to build compression dictionaries, causing the same stall as proxy buffering. Exclude `text/event-stream` from compression (or flush the compressor after every event) and send `Cache-Control: no-cache, no-transform` so intermediaries neither cache nor rewrite the stream.
- Idle timeouts: reverse proxies, load balancers, and {{< term nat "NAT" >}} gateways close idle connections after fixed timeouts—60 seconds by default for NGINX `proxy_read_timeout` and AWS Application Load Balancers. Flushing `: keepalive\n\n` every 15 to 30 seconds resets those timers end to end without invoking any client event listener; see [Keepalive]({{< ref "/networking/keepalive" >}}) for why application bytes cross proxies while TCP keepalive probes stop at each hop.

## SSE vs. polling, WebSockets, and gRPC

Real-time updates over the web usually come down to five patterns. SSE sits between polling and full-duplex WebSockets: it removes polling overhead without introducing a non-HTTP framing protocol.

| Property | Short polling | Long polling | SSE | WebSockets ([RFC 6455](https://www.rfc-editor.org/rfc/rfc6455)) | gRPC streaming (HTTP/2) |
| --- | --- | --- | --- | --- | --- |
| Direction | Client-initiated | Server push per request | Server to client | Full-duplex | Unary, server, client, or bidi |
| Transport and framing | Repeated HTTP requests | Repeated hanging HTTP requests | Single HTTP response (`text/event-stream`) | HTTP `Upgrade` (`101`) to custom binary frames | HTTP/2 `DATA` frames with length-prefixed payloads |
| Payload format | Any | Any | UTF-8 text only (binary requires Base64) | Text and raw binary | Binary (typically Protobuf) |
| Auto-reconnect and resume | Application code | Application code | Built into `EventSource` (`retry`, `Last-Event-ID`) | Application code | Channel reconnect; resume in app code |
| Proxy and firewall path | Standard HTTP | Standard HTTP | Standard HTTP (disable buffering) | Requires `Upgrade` support at every proxy | Requires HTTP/2-capable proxies (or gRPC-Web) |
| Typical use | Infrequent status checks | Legacy fallback | Feeds, logs, notifications, LLM tokens, MCP | Chat, multiplayer games, collaborative editors | Internal service-to-service RPC streams |

SSE fits whenever data flows mainly from server to client as UTF-8 text or JSON—such as dashboards, CI logs, notifications, LLM completions, and progress updates. Because every stream is a regular HTTP response, authentication, routing, TLS termination, and logging work unchanged. WebSockets win when the client must stream high-frequency messages back to the server on the same connection or send raw binary frames without Base64's 33% overhead.

## EventSource vs. fetch() streaming

The browser's built-in `EventSource` API and the `text/event-stream` wire format are separable. Many modern clients keep the SSE wire format on the server while replacing `EventSource` with `fetch()` and a `ReadableStream` parser.

| Capability | Browser `EventSource` | `fetch()` + `ReadableStream` SSE parser |
| --- | --- | --- |
| HTTP method | `GET` only | Any method (`POST`, `PUT`, `GET`) with a request body |
| Custom request headers | None (cookies and `withCredentials` cross-origin cookies only) | Arbitrary headers (`Authorization: Bearer ...`, API keys) |
| Reconnection and `Last-Event-ID` | Built into browser | Implemented in application or client library |
| HTTP status inspection | Hidden (non-200 only fires `error`) | Full access to `response.status` and headers (e.g., `429 Retry-After`) |
| Typical use | Long-lived feeds authenticated by session cookie | LLM token streaming (`POST /v1/messages`), MCP Streamable HTTP |

LLM inference APIs standardized on `POST` plus `text/event-stream` for two reasons. First, a prompt can carry tens of kilobytes of JSON and a bearer token, neither of which fits cleanly in a `GET` URL or query string. Second, once generation begins, output flows strictly one way—token by token—until the final chunk closes the response.

## In a program

An SSE server handler sets the streaming headers, clears any per-connection write deadline so a server-wide `WriteTimeout` does not cut off long-lived streams, flushes after every event, sends periodic comment heartbeats, and exits when the client disconnects. In Go using `net/http` and [http.ResponseController](https://pkg.go.dev/net/http#ResponseController):

```go
func eventsHandler(w http.ResponseWriter, r *http.Request) {
	rc := http.NewResponseController(w)
	// Clear server-wide WriteTimeout for this long-lived stream.
	_ = rc.SetWriteDeadline(time.Time{})

	w.Header().Set("Content-Type", "text/event-stream")
	w.Header().Set("Cache-Control", "no-cache, no-transform")
	w.Header().Set("X-Accel-Buffering", "no")

	// Resume after Last-Event-ID when a client reconnects.
	nextID := 1
	if last := r.Header.Get("Last-Event-ID"); last != "" {
		if n, err := strconv.Atoi(last); err == nil && n > 0 {
			nextID = n + 1
		}
	}

	if _, err := fmt.Fprint(w, "retry: 3000\n\n"); err != nil {
		return
	}
	if err := rc.Flush(); err != nil {
		return
	}

	events := time.NewTicker(time.Second)
	keepalive := time.NewTicker(15 * time.Second)
	defer events.Stop()
	defer keepalive.Stop()

	for {
		select {
		case <-r.Context().Done():
			return
		case <-keepalive.C:
			if _, err := fmt.Fprint(w, ": keepalive\n\n"); err != nil {
				return
			}
			if err := rc.Flush(); err != nil {
				return
			}
		case <-events.C:
			if _, err := fmt.Fprintf(w, "id: %d\nevent: tick\ndata: {\"seq\":%d}\n\n", nextID, nextID); err != nil {
				return
			}
			nextID++
			if err := rc.Flush(); err != nil {
				return
			}
		}
	}
}
```

Register the handler with `http.HandleFunc("GET /events", eventsHandler)` and start `http.ListenAndServe(":8080", nil)`. Under Go 1.26's `http.Server` over HTTP/1.1, the first `rc.Flush()` sends the response headers with `Transfer-Encoding: chunked` and flushes `retry: 3000\n\n` as a 13-byte (`0xd`) chunk; each single-digit `tick` event flushes as a 35-byte (`0x23`) chunk. Reconnecting with `Last-Event-ID: 3` resumes directly at `id: 4`, and `r.Context().Done()` stops the loop and frees both tickers as soon as the client closes the connection.

In a browser, consuming that endpoint with `EventSource` takes a few lines:

```js
const es = new EventSource('/events');

es.addEventListener('tick', (e) => {
  const payload = JSON.parse(e.data);
  console.log(e.lastEventId, payload.seq);
});

es.onerror = () => {
  if (es.readyState === EventSource.CLOSED) {
    console.error('Stream closed permanently');
  }
};
```

Because the server sets `event: tick`, the client registers `addEventListener('tick', ...)` rather than `es.onmessage`, which receives only events whose type is `message` (the default when `event:` is omitted). If the endpoint requires a `POST` body or a bearer token instead, the browser calls `fetch('/events', { method: 'POST', headers: { Authorization: 'Bearer ...' }, body })`, decodes `response.body` through `TextDecoderStream`, and splits chunks on blank lines using the wire rules above.

References: [WHATWG HTML Living Standard: Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html), [RFC 9000: QUIC](https://www.rfc-editor.org/rfc/rfc9000), [RFC 9110: HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110), [RFC 9112: HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112), [RFC 9113: HTTP/2](https://www.rfc-editor.org/rfc/rfc9113), [RFC 9114: HTTP/3](https://www.rfc-editor.org/rfc/rfc9114), [RFC 6455: The WebSocket Protocol](https://www.rfc-editor.org/rfc/rfc6455), [MDN: Using server-sent events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events), [NGINX ngx_http_proxy_module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering), [Go net/http ResponseController](https://pkg.go.dev/net/http#ResponseController).

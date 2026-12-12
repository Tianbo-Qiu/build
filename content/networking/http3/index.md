+++
title = 'HTTP/3'
date = '2026-12-12T18:28:00Z'
+++

HTTP/3 ([RFC 9114](https://www.rfc-editor.org/rfc/rfc9114)) is the third major version of HTTP, mapping HTTP requests, responses, and headers directly onto {{< term quic "QUIC" >}} streams instead of {{< term tcp "TCP" >}}. It keeps HTTP's semantics intact—methods, status codes, headers, and bodies work the same way as in HTTP/1.1 and HTTP/2—while deleting HTTP/2's application-layer stream multiplexer, replacing HPACK with {{< term qpack "QPACK" >}} header compression, and discovering UDP support through `Alt-Svc` headers or DNS `HTTPS` records with automatic fallback to TCP.

The mental model: HTTP/2 had to build its own miniature stream multiplexer on top of one TCP byte stream; HTTP/3 deletes that layer and gives each HTTP request its own QUIC stream, keeping only `HEADERS`, `DATA`, connection control frames, and out-of-order-safe QPACK headers.

The key ideas:

- Every HTTP request and response runs on its own client-initiated bidirectional QUIC stream (`0, 4, 8…`), so HTTP/3 needs no stream-ID framing, no HTTP-level flow control, and no `RST_STREAM` frame.
- Long-lived unidirectional streams carry connection-wide `SETTINGS` and `GOAWAY` control frames alongside QPACK dynamic-table updates.
- QPACK ([RFC 9204](https://www.rfc-editor.org/rfc/rfc9204)) decouples header compression from packet arrival order so one lost packet never stalls header decoding on unrelated requests.
- Browsers learn HTTP/3 support via `Alt-Svc` headers or DNS `HTTPS` records and race QUIC against HTTP/2 over TCP whenever UDP {{< term port >}} 443 might be blocked.

![Side-by-side comparison of HTTP/1.1, HTTP/2, and HTTP/3 protocol stacks. HTTP/1.1 runs text requests over multiple TLS and TCP connections. HTTP/2 adds an HTTP-level framing multiplexer, HPACK, and flow control over TLS and a single TCP stream, suffering from cross-stream head-of-line blocking. HTTP/3 removes the HTTP multiplexer and runs minimal HTTP/3 frames and QPACK directly over QUIC streams with embedded TLS 1.3 on UDP.](evolution.svg)

This note builds on [QUIC]({{< ref "/networking/quic" >}}), [TCP]({{< ref "/networking/tcp" >}}), and [TLS]({{< ref "/networking/tls" >}}).

## How HTTP/3 maps onto QUIC streams

Because QUIC provides independent, flow-controlled, encrypted streams, HTTP/3 strips out most of HTTP/2's framing layer. A request stream is simply a client-initiated bidirectional QUIC stream (`0, 4, 8…`) carrying one `HEADERS` frame, zero or more `DATA` frames, and optional trailing `HEADERS`. Ending a request or aborting it uses QUIC's own `FIN`, `RESET_STREAM`, and `STOP_SENDING` signals rather than HTTP-level flags or reset frames.

Connection-wide metadata moves onto dedicated unidirectional streams, each identified by a single type byte at the start of the stream:

| Stream type byte | Name | Direction | Purpose |
| --- | --- | --- | --- |
| `0x00` | Control stream | One per peer | Carries mandatory initial `SETTINGS` plus `GOAWAY` on graceful shutdown |
| `0x01` | Push stream | Server to client | Server Push responses (defined in [RFC 9114](https://www.rfc-editor.org/rfc/rfc9114), rarely enabled in browsers) |
| `0x02` | QPACK encoder stream | One per peer | Sends dynamic-table header insertions to the peer's decoder |
| `0x03` | QPACK decoder stream | One per peer | Acknowledges dynamic-table insertions and completed header sections |

Closing either peer's control stream or QPACK stream is a fatal connection error, keeping connection-level state unambiguous for the life of the session.

![Diagram of five parallel QUIC streams inside one HTTP/3 connection. Bidirectional streams 0 and 4 each carry one HTTP request and response using HEADERS, DATA, and QUIC FIN. Unidirectional stream 2 (type 0x00) carries SETTINGS and GOAWAY; stream 6 (type 0x02) carries QPACK dynamic-table insertions; stream 10 (type 0x03) carries QPACK decoder acknowledgments.](h3-streams.svg)

## Why QPACK replaced HPACK

HTTP/2 compresses repeated headers (such as `:scheme`, `user-agent`, and cookies) using HPACK ([RFC 7541](https://www.rfc-editor.org/rfc/rfc7541)), which updates a shared dynamic table inline inside each request's header block. That design worked over TCP only because TCP delivers every frame in strict order: if Stream 1 inserts a header at index 62 and Stream 3 references index 62, Stream 1 always arrives first.

Over QUIC, streams arrive independently and can be reordered by packet loss. If HTTP/3 reused HPACK and Stream 4 dropped in flight, Stream 8 would stall waiting for index 62—reintroducing cross-stream {{< term head-of-line-blocking "head-of-line blocking" >}} at the HTTP layer even though QUIC removed it at the transport layer.

QPACK ([RFC 9204](https://www.rfc-editor.org/rfc/rfc9204)) fixes this in three steps:

- Larger static table: 99 pre-defined common HTTP headers (0-indexed, up from HPACK's 61) require zero dynamic state and decode immediately.
- Separate update streams: dynamic-table insertions travel on unidirectional stream `0x02`, and the receiver confirms them on unidirectional stream `0x03` (`Insert Count Increment` and `Section Acknowledgment`).
- Non-blocking references by default: an encoder waits for confirmation before referencing a new dynamic entry, guaranteeing zero blocking on arriving requests. A peer may optionally permit a bounded number of speculative references via `SETTINGS_QPACK_BLOCKED_STREAMS`.

![Two-part diagram comparing HPACK versus QPACK header compression on QUIC. Top: HPACK updates its dynamic table inline, so losing Stream 4 stalls Stream 8 when Stream 8 references index 62. Bottom, animated: QPACK sends dynamic updates on unidirectional stream 0x02 and lets Stream 8 decode immediately from the 99-entry static table; once stream 0x03 confirms the insert, Stream 12 compresses safely using the confirmed entry.](qpack-vs-hpack.svg)

## Discovery, connection racing, and fallback

HTTP/2 rides on TCP port 443 and negotiates itself inside the TLS handshake via ALPN (Application-Layer Protocol Negotiation, using the token `h2`). HTTP/3 switches transport protocols from TCP to UDP, so a client visiting a domain for the first time needs a signal that the server listens on UDP 443—and a way to recover when a local firewall drops UDP.

Two mechanisms advertise HTTP/3 support:

- DNS `HTTPS` record ([RFC 9460](https://www.rfc-editor.org/rfc/rfc9460)): the DNS response includes `alpn="h3,h2"` alongside the server's IP address, letting the client attempt HTTP/3 on the very first visit in one {{< term rtt "round trip" >}}.
- `Alt-Svc` response header ([RFC 7838](https://www.rfc-editor.org/rfc/rfc7838)): if no `HTTPS` record exists, the first request runs over HTTP/2 on TCP and the server replies with `Alt-Svc: h3=":443"; ma=86400`, caching HTTP/3 availability for subsequent requests (86,400 seconds here).

Because some corporate firewalls and captive portals block UDP port 443, browsers do not bet exclusively on QUIC. They start QUIC with a short head start while preparing a backup HTTP/2 connection over TCP; on open networks QUIC connects in 1 RTT and cancels TCP, while on UDP-blocked networks TCP completes seamlessly and the browser remembers to skip HTTP/3 on that network.

![Animated two-step diagram of HTTP/3 discovery and fallback. Step 1: The browser discovers HTTP/3 either on the first visit through a DNS HTTPS record advertising alpn=h3,h2, or from an Alt-Svc header returned over HTTP/2. Step 2: The browser starts QUIC on UDP 443 with a brief head start over a backup TCP HTTP/2 connection; if UDP 443 is open QUIC wins in one round trip, and if a firewall blocks UDP 443 TCP completes seamlessly.](discovery-fallback.svg)

## HTTP/1.1 vs. HTTP/2 vs. HTTP/3

Each major HTTP revision kept request semantics intact while fixing the transport bottleneck of the previous era.

| Property | HTTP/1.1 | HTTP/2 | HTTP/3 ([RFC 9114](https://www.rfc-editor.org/rfc/rfc9114)) |
| --- | --- | --- | --- |
| Transport | TCP (typically 6 connections per origin) | Single TCP connection | Single QUIC connection over UDP |
| Encryption | Optional (TLS on HTTPS) | Practically required (TLS) | Mandatory (TLS 1.3 inside QUIC) |
| Multiplexing | None (one active request per connection) | HTTP framing layer on 1 TCP stream | Native QUIC streams (1 bidi stream per request) |
| Header compression | None (plain text) | HPACK (61 static entries, ordered dynamic) | QPACK (99 static entries, async dynamic) |
| Cold HTTPS setup | 2–3 RTTs (TCP + TLS) | 2 RTTs (TCP + TLS 1.3) | 1 RTT (0 RTT resumed) |
| Packet loss impact | Stalls one connection | Stalls all streams on that TCP connection | Stalls only the affected stream |
| Survives IP change | No | No | Yes (QUIC {{< term connection-id "Connection ID" >}}) |
| Prioritization | Connection order | Complex dependency tree (deprecated) | Extensible priority header (`u=0..7, i`, [RFC 9218](https://www.rfc-editor.org/rfc/rfc9218)) |

HTTP/3 also dropped features that proved problematic in HTTP/2. HTTP/2's complex stream-priority tree was replaced by the simple `Priority` header ([RFC 9218](https://www.rfc-editor.org/rfc/rfc9218)), which carries an urgency level from 0 to 7 and an incremental flag (`i`) for progressive rendering. Server Push remains specified in [RFC 9114](https://www.rfc-editor.org/rfc/rfc9114), though major browsers disabled it in favor of `103 Early Hints` (an interim response listing assets for the client to preload only if not cached) because push frequently wasted bandwidth sending resources the client already held.

## In a program

Because HTTP/3 preserves standard HTTP semantics, application handlers and clients look nearly identical to HTTP/1.1 or HTTP/2—only the server listener and client transport change. In Go with `quic-go/http3`:

```go
// Server: wrap tls.Config so QUIC negotiates ALPN "h3".
server := &http3.Server{
    Addr:      ":4433",
    Handler:   mux, // Standard http.Handler; r.Proto reports "HTTP/3.0".
    TLSConfig: http3.ConfigureTLSConfig(tlsConf),
}
go server.ListenAndServe()

// Client: swap only Transport on a standard http.Client.
tr := &http3.Transport{TLSClientConfig: clientTLSConf}
defer tr.Close()

client := &http.Client{Transport: tr}
resp, err := client.Get("https://example.com:4433/")
```

Production deployments usually run both an HTTP/2 TCP server and an HTTP/3 UDP server on port 443 (with `server.SetQUICHeaders(w.Header())` adding `Alt-Svc` on TCP responses) so clients can upgrade automatically and fall back to TCP whenever UDP is blocked.

References: [RFC 9114: HTTP/3](https://www.rfc-editor.org/rfc/rfc9114), [RFC 9204: QPACK header compression for HTTP/3](https://www.rfc-editor.org/rfc/rfc9204), [RFC 9218: Extensible Prioritization Scheme for HTTP](https://www.rfc-editor.org/rfc/rfc9218), [RFC 7838: HTTP Alternative Services (Alt-Svc)](https://www.rfc-editor.org/rfc/rfc7838), [RFC 9460: Service Binding and Parameter Specification via the DNS (SVCB and HTTPS)](https://www.rfc-editor.org/rfc/rfc9460), [RFC 9113: HTTP/2](https://www.rfc-editor.org/rfc/rfc9113), [RFC 7541: HPACK](https://www.rfc-editor.org/rfc/rfc7541), [quic-go/http3](https://pkg.go.dev/github.com/quic-go/quic-go/http3).

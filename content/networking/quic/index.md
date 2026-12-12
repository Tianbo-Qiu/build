+++
title = 'QUIC'
date = '2026-12-12T18:15:00Z'
+++

QUIC ([RFC 9000](https://www.rfc-editor.org/rfc/rfc9000)) is an encrypted, multiplexed transport protocol built in user space on top of UDP, designed to replace {{< term tcp "TCP" >}} plus TLS 1.3 for {{< term http3 "HTTP/3" >}} and modern network applications. Rather than treating a connection as one ordered stream of bytes tied to an IP address and {{< term port >}}, QUIC carries independent streams inside authenticated UDP datagrams, folds the TLS 1.3 handshake into the first {{< term rtt "round trip" >}}, and identifies connections by an explicit {{< term connection-id "Connection ID" >}}.

The mental model: every QUIC packet is an encrypted UDP envelope carrying small typed instructions called frames—stream bytes, acknowledgments, handshake messages, and flow-control credits—whose packet number only moves forward and whose identity is a Connection ID rather than an IP address.

The key ideas:

- Packet numbers never repeat, even on retransmission, removing TCP's retransmission ambiguity so every acknowledgment gives an exact round-trip time sample.
- One packet carries many typed frames across independent streams, eliminating cross-stream {{< term head-of-line-blocking "head-of-line blocking" >}} while enforcing both per-stream and connection-wide flow control.
- TLS 1.3 runs inside QUIC's own `CRYPTO` frames across four encryption levels, and header protection encrypts even the packet number and header flags on the wire.
- Connection IDs plus an explicit `PATH_CHALLENGE` check let live connections migrate from Wi-Fi to cellular without reconnecting or exposing a reflection vector.

![Layered architecture diagram showing HTTP/3 at the top with bidirectional request/response streams (0, 4, 8), unidirectional control streams (2, 3), and QPACK header streams (6, 7), mapping onto QUIC in user space with independent streams and flow control, embedded TLS 1.3 CRYPTO frames, monotonic packet numbers with RFC 9002 loss and congestion control, and Connection IDs with PATH_CHALLENGE migration, packed into UDP datagrams over IP at the bottom.](stack.svg)

This note builds on [UDP]({{< ref "/networking/udp" >}}), [TCP]({{< ref "/networking/tcp" >}}), [TLS]({{< ref "/networking/tls" >}}), [Reliable transfer over UDP]({{< ref "/networking/reliable-udp" >}}), and [Securing UDP]({{< ref "/networking/secure-udp" >}}).

## Packets, frames, and monotonic packet numbers

QUIC uses two packet formats: a Long Header during connection setup (carrying version, source and destination Connection IDs, and handshake type) and a compact Short Header once 1-RTT application data begins. Inside either header, the {{< term aead "AEAD" >}}-encrypted payload holds one or more typed frames packed back to back—for example, two `STREAM` frames from different requests, an `ACK` frame, and a `MAX_DATA` flow-control credit inside a single UDP datagram.

![Anatomy of a QUIC 1-RTT Short Header packet. Routers see only the UDP header, unmasked flags, and Destination Connection ID. The Packet Number and key phase are XOR-masked using header protection derived from a 16-byte ciphertext sample. Inside the AEAD-encrypted payload, typed frames such as two STREAM frames, an ACK frame, and a MAX_DATA frame are packed together before a 16-byte authentication tag.](packet-anatomy.svg)

In TCP, the 32-bit sequence number does two jobs at once: it orders bytes in the stream and identifies a transmission on the wire. When TCP resends bytes 1000–1999, the arriving acknowledgment cannot tell the sender whether it is acknowledging the original transmission or the retry, forcing TCP to ignore retransmitted segments when estimating round-trip time (Karn's algorithm).

QUIC splits those two jobs cleanly. A Packet Number increases strictly by one on every sent packet and is never reused; a Stream Offset orders bytes inside a specific stream. When packet #4 carrying Stream 4 offset 1000 drops, QUIC retransmits Stream 4 offset 1000 inside a brand-new packet #9. Acknowledging #9 proves the retry arrived and yields an exact round-trip sample (after subtracting the receiver's reported `ack_delay`), while Stream 4 reassembles bytes 1000–4999 in order.

![Animated three-step diagram showing how QUIC separates monotonic packet numbers from stream offsets. Step 1: Packet 4 carrying Stream 4 offset 1000 drops while packets 5, 6, and 7 arrive. Step 2: Three later acknowledgments trigger loss detection and the sender retransmits Stream 4 offset 1000 inside a brand-new Packet 9. Step 3: The receiver acknowledges Packet 9, giving an unambiguous RTT measurement and completing Stream 4 in order.](pn-vs-offset.svg)

## Streams and two-level flow control

Every QUIC stream is a lightweight, ordered byte pipe identified by a 62-bit Stream ID. The lowest two bits of that integer encode who opened the stream (`0x01`: 0 for client, 1 for server) and whether data flows one way or both ways (`0x02`: 0 for bidirectional, 1 for unidirectional).

| Low two bits | Stream type | Example IDs | Typical use |
| --- | --- | --- | --- |
| `0x00` | Client-initiated, bidirectional | 0, 4, 8, … | HTTP/3 requests and responses |
| `0x01` | Server-initiated, bidirectional | 1, 5, 9, … | Server-opened RPCs |
| `0x02` | Client-initiated, unidirectional | 2, 6, 10, … | Client HTTP/3 control and QPACK streams |
| `0x03` | Server-initiated, unidirectional | 3, 7, 11, … | Server HTTP/3 control and QPACK streams |

Because many streams share one connection, QUIC enforces credit-based flow control at two levels. Each stream has a byte ceiling updated via `MAX_STREAM_DATA` frames so one slow reader cannot starve other streams, and the whole connection has a shared ceiling updated via `MAX_DATA` frames so all streams combined cannot exhaust the receiver's memory. A third limit, `MAX_STREAMS`, caps how many concurrent streams a peer may open.

## Four encryption levels and header protection

QUIC does not layer TLS records on top of a transport; instead, it carries TLS 1.3 handshake messages inside `CRYPTO` frames and uses the derived keys to protect QUIC packets directly. Packets move through four encryption levels, using three separate packet number spaces so handshake acknowledgments and application traffic never interfere:

| Encryption level | Packet number space | Key source | Carries |
| --- | --- | --- | --- |
| Initial | Initial | Derived from client's Destination CID + [RFC 9001](https://www.rfc-editor.org/rfc/rfc9001) salt | `CRYPTO` (ClientHello, ServerHello), `ACK`, `PADDING` |
| 0-RTT (Early Data) | Application Data | Resumption secret from a prior connection | Replay-safe early `STREAM` data before handshake finishes |
| Handshake | Handshake | TLS 1.3 handshake keys | `CRYPTO` (EncryptedExtensions, Certificate, Finished), `ACK` |
| 1-RTT | Application Data | TLS 1.3 application traffic keys (rotatable via Key Phase bit) | `STREAM`, `ACK`, flow control, path validation, `DATAGRAM` |

Initial keys are derived from a public salt and the client's Destination Connection ID, so they obfuscate setup packets against casual middlebox tampering rather than providing secrecy; true confidentiality starts with Handshake and 1-RTT packets. Because 0-RTT packets arrive before the server proves freshness, servers restrict 0-RTT to idempotent requests (such as safe HTTP GETs) to guard against {{< term replay-attack "replay attacks" >}}.

To stop routers and firewalls from inspecting or ossifying packet metadata, [RFC 9001](https://www.rfc-editor.org/rfc/rfc9001) adds header protection on top of AEAD encryption. The sender takes a 16-byte ciphertext sample starting 4 bytes past the start of the Packet Number field, encrypts that sample with a header-protection key (AES-ECB or ChaCha20) to produce a 5-byte mask, and XORs the mask over the protected header flag bits and the 1–4 byte Packet Number. On the wire, an observer sees only the UDP header, the Destination Connection ID, and an optional latency spin bit (one bit that peers toggle each round trip so passive monitors can still estimate delay).

## Loss detection, congestion control, and migration

Because packet numbers never repeat, QUIC's loss detection ([RFC 9002](https://www.rfc-editor.org/rfc/rfc9002)) is simpler than TCP's. Within a packet number space, an unacknowledged packet is declared lost as soon as either of two conditions holds:

- Packet threshold: a packet at least `kPacketThreshold` (3) numbers higher has been acknowledged.
- Time threshold: a later packet has been acknowledged and at least `kTimeThreshold` (`9/8` of the larger of smoothed RTT and latest RTT) has passed since the unacknowledged packet was sent.

If an entire flight vanishes and no later packets are acknowledged, a Probe Timeout (PTO) sends one or two probe packets to elicit fresh acknowledgments. Congestion control lives in user space alongside loss detection: [RFC 9002](https://www.rfc-editor.org/rfc/rfc9002) specifies NewReno as a baseline, while production implementations commonly run CUBIC or BBR with packet pacing. Clients also pad Initial datagrams to at least 1,200 bytes to confirm a usable path {{< term mtu "MTU" >}} and bound server replies to a 3× anti-amplification cap (3,600 bytes) before validating the client's address.

When a client's IP address or {{< term nat >}} mapping changes—for instance, a phone switching from Wi-Fi to cellular—the connection stays alive because server state is keyed by Connection ID rather than IP address and port. To prevent network observers from correlating the two IP addresses, the client switches to a fresh, pre-issued Connection ID supplied earlier in a `NEW_CONNECTION_ID` frame. Before sending full-rate traffic to the new address, the server holds the 3× amplification cap and transmits an 8-byte random `PATH_CHALLENGE`; once the client echoes that value in `PATH_RESPONSE`, the server lifts the cap, resets its congestion window and RTT estimate for the new link, and retires the old Connection ID.

![Animated two-step diagram of QUIC connection migration and path validation. Step 1: A phone switches from Wi-Fi to cellular, rotates to a pre-issued Connection ID 0x9c12 to prevent tracking, and sends 1-RTT traffic; the server matches the session and sends an 8-byte PATH_CHALLENGE while holding a 3x amplification cap. Step 2: The phone echoes PATH_RESPONSE, proving address ownership so the server lifts the cap, resets congestion state for the new link, and continues open streams without reconnecting.](path-validation.svg)

## HTTP/3 over QUIC

HTTP/3 ([RFC 9114](https://www.rfc-editor.org/rfc/rfc9114)) is the first major application built natively on QUIC, mapping HTTP semantics directly onto QUIC streams instead of adding a second framing mux layer as HTTP/2 did over TCP. Every HTTP request and response uses its own client-initiated bidirectional stream (`0, 4, 8…`), so a dropped packet pauses only that one request. Control frames (`SETTINGS`, `GOAWAY`) and {{< term qpack "QPACK" >}} header compression run on dedicated unidirectional streams.

Replacing HTTP/2's HPACK with QPACK ([RFC 9204](https://www.rfc-editor.org/rfc/rfc9204)) was necessary to preserve stream independence. HPACK required headers to be decoded in strict arrival order across all requests; QPACK allows header blocks to reference confirmed dynamic-table entries asynchronously, avoiding cross-stream stalls when packets arrive out of order. Clients discover HTTP/3 via an `Alt-Svc` response header or a DNS `HTTPS` record and race or fall back to TCP whenever a firewall blocks UDP port 443.

## In a program

A QUIC server reflects the protocol's two-level hierarchy directly in code: an outer loop accepts encrypted connections, and an inner loop per connection accepts independent streams concurrently. In Go with `quic-go` (complementing the client example in [Reliable transfer over UDP]({{< ref "/networking/reliable-udp" >}})):

```go
// tlsConf must include a certificate and NextProtos (ALPN is mandatory in RFC 9001).
listener, err := quic.ListenAddr(":4433", tlsConf, nil)
if err != nil {
    return err
}
defer listener.Close()

for {
    conn, err := listener.Accept(ctx)
    if err != nil {
        return err
    }
    go func() {
        for {
            // Each client-opened bidirectional stream runs without blocking siblings.
            stream, err := conn.AcceptStream(ctx)
            if err != nil {
                return
            }
            go func() {
                defer stream.Close()
                _, _ = io.Copy(stream, stream)
            }()
        }
    }()
}
```

A single `quic.Listener` multiplexes all clients and all streams over one UDP socket, routing each arriving datagram to the right connection state by its Destination Connection ID before decrypting its frames.

References: [RFC 9000: QUIC transport](https://www.rfc-editor.org/rfc/rfc9000), [RFC 9001: Using TLS to secure QUIC](https://www.rfc-editor.org/rfc/rfc9001), [RFC 9002: QUIC loss detection and congestion control](https://www.rfc-editor.org/rfc/rfc9002), [RFC 9114: HTTP/3](https://www.rfc-editor.org/rfc/rfc9114), [RFC 9204: QPACK header compression for HTTP/3](https://www.rfc-editor.org/rfc/rfc9204), [RFC 9221: Unreliable datagram extension to QUIC](https://www.rfc-editor.org/rfc/rfc9221), [quic-go](https://github.com/quic-go/quic-go).

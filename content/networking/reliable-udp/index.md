+++
title = 'Reliable transfer over UDP'
linkTitle = 'Reliable UDP'
date = '2026-12-12T17:48:00Z'
+++

Reliable transfer over UDP puts sequence numbers, acknowledgments, retransmission, flow control, and congestion control inside a user-space library on top of a UDP socket, instead of relying on the operating system's {{< term tcp >}} stack. Far from a niche workaround, it is now standard Internet plumbing: {{< term quic "QUIC" >}} ([RFC 9000](https://www.rfc-editor.org/rfc/rfc9000)) and {{< term http3 "HTTP/3" >}} carry a large share of modern web traffic this way, alongside WebRTC DataChannels, multiplayer game transports, and low-latency video protocols.

The mental model: UDP is the shipping container that every firewall and {{< term nat >}} lets through, and the library inside your program is the courier that tracks what arrived, resends what dropped, and decides which streams wait for each other.

The key ideas:

- UDP crosses middleboxes that drop new IP protocols and lets transport logic ship with the application instead of waiting years for kernel updates.
- Independent user-space streams remove cross-stream {{< term head-of-line-blocking "head-of-line blocking" >}}: one lost packet pauses only its own stream.
- Folding TLS 1.3 into the first flight cuts cold setup from two round trips to one, and keying state to a {{< term connection-id "Connection ID" >}} instead of IP and {{< term port >}} lets connections survive a Wi-Fi-to-cellular switch.
- Reliability on UDP is tunable, from simple request timeouts to full encrypted multiplexing, but the library inherits congestion control, path {{< term mtu >}} sizing, and DDoS anti-amplification rules.

![Side-by-side layer comparison. On the left, TCP plus TLS for HTTP/2 places ordering, ACKs, retries, and congestion control inside the OS kernel under user-space TLS and HTTP/2. On the right, QUIC for HTTP/3 keeps only UDP ports, checksum, and IP in the kernel, moving streams, ACKs, retries, congestion control, and TLS 1.3 into user space.](layers.svg)

This note builds on [UDP]({{< ref "/networking/udp" >}}), [TCP]({{< ref "/networking/tcp" >}}), and [TLS]({{< ref "/networking/tls" >}}).

## Why build reliability on UDP

Firewalls, NATs, and carrier routers inspect TCP headers and routinely drop unfamiliar TCP options or new IP transport numbers such as raw SCTP. Almost every network passes UDP, and encrypting transport headers inside UDP prevents middleboxes from interfering with newer protocol versions. Because the transport lives in user space rather than the kernel, browsers and apps ship congestion-control or handshake improvements on their own release cycle.

### Avoiding cross-stream head-of-line blocking

When HTTP/2 multiplexes several requests over one TCP connection, the kernel still sees a single ordered stream of bytes. Losing one packet stalls every later byte in the receive buffer until its retransmission arrives, spiking tail {{< term latency >}} for unrelated requests, as the loss test on the [UDP]({{< ref "/networking/udp" >}}) page measured. QUIC gives each stream its own byte offsets on one UDP connection, so a dropped packet delays only the stream it belonged to.

![Animated diagram comparing head-of-line blocking in TCP versus QUIC over UDP. When packet A2 drops, TCP holds packets B1, A3, and B2 frozen in the receive buffer until A2 is retransmitted. QUIC pauses only Stream A while Stream B keeps delivering B1, B2, and B3 immediately.](hol-blocking.svg)

### Faster handshakes and connection migration

A cold TCP plus TLS 1.3 connection takes two round trips ({{< term rtt "RTTs" >}}) before the first request leaves: one for TCP's SYN/SYN-ACK and a second for TLS 1.3. QUIC embeds TLS 1.3 inside its first transport flight, so a cold connection sends application data after 1 RTT, and a resumed connection can send replay-safe 0-RTT data in its first packet.

QUIC also tags packets with a Connection ID rather than tying state to the client's IP address and port. When a phone switches from Wi-Fi to cellular, a TCP connection breaks and must reconnect; a QUIC server matches the arriving packets by Connection ID, validates the new path, and keeps the transfer moving.

![Two-part diagram showing QUIC setup speed and connection migration. Top: TCP plus TLS 1.3 takes 2 round trips before application data starts, whereas QUIC combines transport and TLS 1.3 into 1 round trip or 0 round trips on resume. Bottom, animated: when a phone moves from Wi-Fi 192.168.1.5:51000 to cellular 100.64.2.9:62000, the server still matches the session by Connection ID 0x7a3f instead of dropping the connection.](handshake-migration.svg)

## The building blocks you inherit

UDP hands a program raw datagrams with no state, so any reliable protocol built on it must re-implement what TCP's kernel does—plus an anti-amplification guard because UDP has no initial handshake.

| Building block | What it prevents | How QUIC ([RFC 9000](https://www.rfc-editor.org/rfc/rfc9000)–[9002](https://www.rfc-editor.org/rfc/rfc9002)) handles it |
| --- | --- | --- |
| Packet numbering | Ambiguous RTT samples on retries | Monotonic numbers, never reused; resent data gets a new number |
| ACKs and loss | Waiting on slow timeouts | Selective ACK ranges with packet-count and time loss triggers |
| Flow control | Fast sender overflowing a reader | Receive windows per stream and per connection |
| Congestion control | Collapsing shared links ([RFC 8085](https://www.rfc-editor.org/rfc/rfc8085)) | CUBIC, NewReno, or BBR in user space with packet pacing |
| Path MTU sizing | Fragmentation or blackholes | Initial datagrams padded to 1,200+ bytes; probes larger sizes |
| Anti-amplification | UDP reflection DDoS attacks | Server sends at most 3× received bytes (3,600 B) until client IP is verified |

That last rule is why "just add sequence numbers to UDP" breaks in production. Without TCP's three-way handshake proving the sender owns its source IP, an attacker can spoof a victim's address in a tiny packet; [RFC 9000](https://www.rfc-editor.org/rfc/rfc9000)'s 1,200-byte client Initial minimum and 3× cap (3,600 bytes before address validation) strictly bound reflection.

## Standard protocols on UDP

Unlike TCP's single all-or-nothing byte stream, protocols on UDP pick only the reliability they need.

![Horizontal spectrum of reliability built on UDP, from None (raw UDP and RTP dropping late packets), to Simple retry (DNS, TFTP, CoAP), to Tunable or partial reliability (WebRTC DataChannels, ENet, KCP, SRT), to Full transport (QUIC and HTTP/3 with per-stream ordering, TLS 1.3, and congestion control).](reliability-spectrum.svg)

| Protocol | Reliability model | Encryption | Typical use |
| --- | --- | --- | --- |
| QUIC / HTTP/3 | Per-stream reliable, optional datagrams ([RFC 9221](https://www.rfc-editor.org/rfc/rfc9221)) | Mandatory TLS 1.3 | Web, APIs, mobile apps |
| WebRTC DataChannels | Per-channel: reliable, partial retry, or unreliable | Mandatory {{< term dtls "DTLS" >}} | Browser peer-to-peer data |
| ENet, KCP, GameNetworkingSockets | Reliable control plus unreliable state updates | Optional | Multiplayer games |
| SRT | Bounded-latency retries; drops too-late frames | Optional AES | Live video over WANs |
| DNS, TFTP, CoAP | Timeout and retry per message | Separate (TLS or DTLS) | Short lookups, IoT |

## TCP vs. reliable UDP (QUIC)

Reliable UDP is not strictly better than TCP in every environment; each trades different operational costs.

| Property | TCP + TLS 1.3 | QUIC over UDP |
| --- | --- | --- |
| Transport state | OS kernel | User-space library |
| Cold setup | 2 RTTs | 1 RTT (0 RTT resumed) |
| Cross-stream blocking | Yes, one byte stream | No, independent streams |
| Survives IP change | No, tied to 4-tuple | Yes, Connection ID |
| Encryption | Layer above TCP | Built in (TLS 1.3), headers encrypted |
| High-throughput CPU | Lower by default (kernel and NIC offloads) | Higher unless packets are batched |
| Firewall reachability | Passes almost everywhere | Blocked or throttled on some corporate networks |

User-space UDP triggers more syscalls per megabyte than kernel TCP unless the stack batches several packets per call (using Linux UDP segmentation offload, GSO/GRO, and `sendmmsg`/`recvmmsg`). Because a small share of enterprise firewalls block UDP port 443, HTTP/3 clients race or fall back to TCP whenever QUIC fails to connect.

## In a program

In practice, programs rarely implement their own retransmission loop on raw UDP. Request-reply clients add a short read deadline on `net.ListenUDP` or `net.DialUDP`; streaming and bulk transfers use a QUIC library such as `quic-go` or `golang.org/x/net/quic` in Go.

Opening a multiplexed, encrypted stream with `quic-go` looks much like dialing TCP, except one connection carries many independent streams:

```go
// tlsConf must set NextProtos (QUIC requires ALPN, RFC 9001).
conn, err := quic.DialAddr(ctx, "example.com:443", tlsConf, nil)
if err != nil {
    return err
}
defer conn.CloseWithError(0, "done")

// Each stream has its own ordering and flow control on the same UDP socket.
stream, err := conn.OpenStreamSync(ctx)
if err != nil {
    return err
}
defer stream.Close()

_, err = stream.Write([]byte("hello over QUIC"))
```

A second call to `conn.OpenStreamSync(ctx)` reuses the same encrypted UDP connection with zero extra handshake, and packet loss on one stream does not stall reads on the other.

References: [RFC 9000: QUIC transport](https://www.rfc-editor.org/rfc/rfc9000), [RFC 9001: Using TLS to secure QUIC](https://www.rfc-editor.org/rfc/rfc9001), [RFC 9002: QUIC loss detection and congestion control](https://www.rfc-editor.org/rfc/rfc9002), [RFC 9114: HTTP/3](https://www.rfc-editor.org/rfc/rfc9114), [RFC 9221: Unreliable datagram extension to QUIC](https://www.rfc-editor.org/rfc/rfc9221), [RFC 8085: UDP usage guidelines](https://www.rfc-editor.org/rfc/rfc8085), [RFC 8831: WebRTC data channels](https://www.rfc-editor.org/rfc/rfc8831), [RFC 768: User Datagram Protocol](https://www.rfc-editor.org/rfc/rfc768), [quic-go](https://github.com/quic-go/quic-go), [golang.org/x/net/quic](https://pkg.go.dev/golang.org/x/net/quic).

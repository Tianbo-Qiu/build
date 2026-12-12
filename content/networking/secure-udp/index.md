+++
title = 'Securing UDP'
date = '2026-12-12T18:07:00Z'
+++

Securing UDP adds confidentiality, tamper detection, peer authentication, and spoofing defense on top of raw UDP datagrams, without pulling in {{< term tcp "TCP" >}}. Plain TLS cannot sit directly on a UDP socket because TLS assumes every byte arrives once and in order. Four standardized designs solve that gap—{{< term dtls "DTLS" >}} 1.3, {{< term quic "QUIC" >}}, WireGuard, and DTLS-SRTP—each fitting a different workload from web APIs and VPN tunnels to live audio and video.

The mental model: because UDP neither orders packets nor proves who sent them, securing it means making every datagram carry enough header metadata to decrypt on its own, tracking seen packet numbers in a sliding window to block replays, and verifying the sender owns its IP address before sending a large reply.

The key ideas:

- Plain TLS breaks on UDP because an implicit record counter desynchronizes on the first lost or reordered packet, turning every later packet into a failed decryption.
- Datagram protocols attach an explicit sequence number, an epoch or key phase, and an {{< term aead "AEAD" >}} authentication tag to every packet so each one decrypts independently.
- A fixed-size sliding bitmap window lets out-of-order packets pass while silently dropping replayed or expired copies.
- Without TCP's three-way handshake, a UDP server must use stateless cookies, amplification caps, or silent drops so forged source IPs cannot turn it into a traffic reflector.

![Diagram of a UDP socket branching into a two-by-two grid of the four standard ways to secure UDP: DTLS 1.3 (RFC 9147) for encrypted datagrams in WebRTC data and CoAP, QUIC (RFC 9001) for TLS 1.3 with streams and header encryption in HTTP/3 and APIs, WireGuard (Noise) for an encrypted IP tunnel with silent drop in VPNs and node meshes, and DTLS-SRTP (RFC 3711) for DTLS key exchange plus compact media frames in WebRTC audio and video.](options.svg)

This note builds on [UDP]({{< ref "/networking/udp" >}}), [TLS]({{< ref "/networking/tls" >}}), and [Reliable transfer over UDP]({{< ref "/networking/reliable-udp" >}}).

## Why plain TLS breaks on UDP

Modern TLS 1.3 encrypts each record with an AEAD cipher such as AES-GCM or ChaCha20-Poly1305. Every record needs a unique nonce (a number used once with a given key) so identical plaintexts produce different ciphertexts and the cipher stays secure. Over TCP, both endpoints derive that nonce from a 64-bit record counter that they increment locally and never send on the wire, because TCP guarantees that every record arrives in exact order.

Over UDP, that assumption fails on the first dropped or reordered datagram. If record #2 is lost and record #3 arrives next, the receiver still expects #2, derives nonce #2, and tries to verify record #3's 16-byte authentication tag. The tag check fails, and TLS immediately kills the connection with a fatal alert. Handshakes break too: a TLS certificate chain often exceeds the 1,500-byte Ethernet {{< term mtu "MTU" >}}, so a UDP security layer must fragment, reassemble, and retransmit its own handshake messages.

![Comparison of plain TLS over TCP versus datagram encryption in DTLS 1.3, QUIC, and WireGuard. Plain TLS uses an implicit record counter so losing record 2 causes record 3 to be decrypted with nonce 2 and abort the connection. Datagram protocols carry an explicit epoch, packet number, encrypted payload, and 16-byte authentication tag in every packet so each datagram decrypts independently.](tls-vs-dtls.svg)

Datagram protocols fix this by making every packet self-describing. Each datagram carries an explicit sequence number (reconstructed from compact wire bits plus the highest seen number), an epoch or key-phase bit that identifies which session key encrypted it after key rotation, the encrypted payload, and a 16-byte authentication tag covering both payload and header metadata. DTLS 1.3 and QUIC also mask the wire sequence number with a dedicated header-protection key so on-path observers cannot measure loss or link packets across address changes. When a datagram fails its tag check, the receiver silently drops it rather than aborting the connection, so off-path attackers cannot kill live sessions with forged UDP packets.

## Replay protection and reordering

Because UDP datagrams legitimately arrive out of order, a receiver cannot require strictly increasing sequence numbers. Allowing older numbers, however, opens a {{< term replay-attack "replay attack" >}}: an attacker copies a valid encrypted datagram off the wire and sends it again later, and its authentication tag still passes.

Datagram protocols handle reordering and replays together with a fixed-size sliding bitmap window (commonly 64 to 2,048 bits wide, as in DTLS and WireGuard) anchored at the highest authenticated sequence number seen so far. Each incoming datagram falls into one of three cases:

- Inside the window with its bit set to 0: verify the AEAD tag, flip that bit to 1, and deliver the datagram.
- Inside the window with its bit already 1, or older than the window's left edge: drop it silently as a duplicate, replay, or too-late packet.
- Above the window's right edge: verify the AEAD tag first, then slide the window right to the new highest number and mark its bit 1.

Order of checks matters. A receiver must verify the authentication tag before shifting the window or flipping any bit; otherwise a single forged packet with a huge sequence number could push the window forward and cause all genuine traffic to be discarded.

![Animated diagram of an anti-replay sliding bitmap window. First, reordered packet 45 arrives with its bit at 0 and is accepted. Second, a replayed copy of packet 45 sees bit 1 and is dropped silently. Third, new packet 50 authenticates and slides the window right to 43 through 50, rejecting older packets.](replay-window.svg)

## IP spoofing, amplification, and stateless cookies

On TCP, the kernel's three-way handshake forces a client to echo back the server's random initial sequence number before TLS begins. That round trip proves the client can receive packets at its claimed source IP address.

UDP has no connection handshake, so an attacker can forge a victim's IP address in the source field of a small datagram. If a UDP server answers a 100-byte ClientHello immediately with a 4,000-byte certificate chain, the server becomes a 40× traffic amplifier aimed at the victim and burns memory tracking fake half-open handshakes.

![Two-part diagram showing UDP IP spoofing amplification and stateless cookie defense. Top: a naive UDP server answers a forged 100-byte Hello with a 4,000-byte certificate chain to the victim IP. Bottom, animated: the server sends a tiny stateless cookie with zero allocated state, and only sends certificates or allocates state after the real client echoes that cookie back.](cookie-defense.svg)

Standard UDP security protocols block spoofing and reflection in three ways:

- Stateless cookies (DTLS `HelloRetryRequest`, QUIC `Retry`): the server computes a keyed tag over the client's IP address, {{< term port >}}, and handshake parameters using a rotating server secret, stores no per-client state, and returns a small cookie. A spoofer never sees the reply, while a real client echoes the cookie to prove address ownership.
- Anti-amplification caps (QUIC, [RFC 9000](https://www.rfc-editor.org/rfc/rfc9000)): clients pad their first Initial datagram to at least 1,200 bytes, and the server sends at most three times as many bytes as it has received (3,600 bytes) until the client proves its IP address.
- Silent drop and load-triggered cookies (WireGuard): packets that fail a fast static-key check are dropped with zero reply, hiding the service from port scans and preventing reflection altogether. Under heavy CPU load, WireGuard replies with an encrypted `Cookie Reply` so peers prove their IP before triggering expensive public-key operations.

## The four standard designs

Four protocols cover almost every real-world need for encrypted UDP, trading off handshake model, framing overhead, and reliability.

| Protocol | What it protects | Handshake and identity | DoS defense | Typical use |
| --- | --- | --- | --- | --- |
| DTLS 1.3 ([RFC 9147](https://www.rfc-editor.org/rfc/rfc9147)) | Individual UDP datagrams | TLS 1.3 over UDP; X.509 certs or pre-shared keys | Stateless `HelloRetryRequest` cookie | WebRTC data, CoAP, syslog |
| QUIC ([RFC 9001](https://www.rfc-editor.org/rfc/rfc9001)) | Multiplexed streams + optional datagrams | Embedded TLS 1.3; X.509 certs | 1,200 B Initial min, 3× cap, `Retry` | HTTP/3, web APIs, mobile apps |
| WireGuard (Noise) | Whole IP packets (VPN tunnel) | 1-RTT Noise handshake; static public keys | Silent drop + load-triggered cookie | VPNs, site-to-site meshes |
| DTLS-SRTP ([RFC 3711](https://www.rfc-editor.org/rfc/rfc3711), [RFC 5764](https://www.rfc-editor.org/rfc/rfc5764)) | Real-time media frames (RTP) | DTLS handshake exports SRTP keys | DTLS cookie during key setup | WebRTC audio and video |

Each design makes deliberate choices for its layer. DTLS 1.3 keeps application datagram boundaries intact without forcing retransmission of lost data, and optional {{< term connection-id "Connection IDs" >}} ([RFC 9146](https://www.rfc-editor.org/rfc/rfc9146)) let sessions survive {{< term nat >}} rebinding much like QUIC. DTLS-SRTP separates setup from media: DTLS runs once to authenticate peers and derive keys, after which each audio or video frame uses SRTP's minimal framing—reusing RTP's 16-bit sequence number plus an implicit rollover counter—so a lost packet never stalls playback. WireGuard omits X.509 certificates and cipher negotiation altogether, fixing one cipher suite (ChaCha20-Poly1305 with Noise) and static public keys to finish its handshake in one {{< term rtt "round trip" >}} with minimal attack surface.

## In a program

Go's standard library provides `crypto/tls` for TCP, not DTLS or QUIC. Programs reach for dedicated libraries instead: `pion/dtls` for encrypted datagrams, `quic-go` for encrypted streams (shown in [Reliable transfer over UDP]({{< ref "/networking/reliable-udp" >}})), and kernel WireGuard or `wireguard-go` for encrypted IP tunnels.

With `pion/dtls/v3`, dialing a DTLS server looks familiar from TLS, except each `Write` sends one encrypted datagram and each `Read` returns one decrypted datagram:

```go
addr := &net.UDPAddr{IP: net.ParseIP("127.0.0.1"), Port: 4433}

// Each Read and Write preserves UDP datagram boundaries.
conn, err := dtls.DialWithOptions("udp", addr,
    dtls.WithRootCAs(rootCertPool),
    dtls.WithServerName("example.com"),
)
if err != nil {
    return err
}
defer conn.Close()

// Explicit handshake attaches a deadline; otherwise the first Read/Write runs it.
if err := conn.HandshakeContext(ctx); err != nil {
    return err
}

if _, err := conn.Write([]byte("sensor reading: 21.4C")); err != nil {
    return err
}

// Size the receive buffer to fit the largest expected decrypted datagram.
buf := make([]byte, 1500)
n, err := conn.Read(buf)
```

Unlike a TCP stream where `Read` can return half a message, a DTLS `Read` delivers one complete authenticated datagram, while tampered or replayed packets are dropped underneath. Application payloads stay below the path MTU minus UDP and DTLS headers so individual datagrams avoid IP fragmentation.

References: [RFC 9147: Datagram Transport Layer Security (DTLS) Version 1.3](https://www.rfc-editor.org/rfc/rfc9147), [RFC 9146: Connection Identifier for DTLS](https://www.rfc-editor.org/rfc/rfc9146), [RFC 6347: DTLS Version 1.2](https://www.rfc-editor.org/rfc/rfc6347), [RFC 9000: QUIC transport](https://www.rfc-editor.org/rfc/rfc9000), [RFC 9001: Using TLS to secure QUIC](https://www.rfc-editor.org/rfc/rfc9001), [RFC 3711: Secure Real-time Transport Protocol (SRTP)](https://www.rfc-editor.org/rfc/rfc3711), [RFC 5764: DTLS Extension to Establish Keys for SRTP](https://www.rfc-editor.org/rfc/rfc5764), [RFC 8085: UDP usage guidelines](https://www.rfc-editor.org/rfc/rfc8085), [WireGuard: Next Generation Kernel Network Tunnel (Donenfeld)](https://www.wireguard.com/papers/wireguard.pdf), [pion/dtls](https://github.com/pion/dtls).

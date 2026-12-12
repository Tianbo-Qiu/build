"""Draws the figures in content/networking/secure-udp:
tls-vs-dtls.svg, replay-window.svg, and cookie-defense.svg.

Usage: python3 scripts/secure-udp-charts.py content/networking/secure-udp

Plain SVG in the site's greys and link blue (#0645ad / #8ab4f8), with
dark-mode styles and pure CSS @keyframes animations (frozen cleanly under
prefers-reduced-motion: reduce).
"""
import html
import sys

out = sys.argv[1]
MONO = '"JetBrains Mono",Menlo,Consolas,monospace'
SANS = '"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif'

BASE_STYLE = f'''
.ink{{fill:#222}} .muted{{fill:#666}} .accent{{fill:#0645ad}}
.paper{{fill:#fff}} .panel{{fill:#f6f6f6;stroke:#ccc;stroke-width:1.4}}
.card{{fill:#fff;stroke:#bbb;stroke-width:1.2}}
.card-hi{{fill:#fff;stroke:#0645ad;stroke-width:1.7}}
.pill-on{{fill:#0645ad;stroke:#0645ad;stroke-width:1.4}}
.pill-dim{{fill:#555;stroke:#555;stroke-width:1.4}}
.pill-drop{{fill:#fff;stroke:#0645ad;stroke-width:1.7;stroke-dasharray:5 4}}
.pill-rej{{fill:#f0f0f0;stroke:#999;stroke-width:1.3;stroke-dasharray:4 3}}
.pill-txt{{fill:#fff;font-weight:600}}
.cell-0{{fill:#fff;stroke:#bbb;stroke-width:1.2}}
.cell-1{{fill:#e6e6e6;stroke:#999;stroke-width:1.2}}
.cell-hi{{fill:#0645ad;stroke:#0645ad;stroke-width:1.4}}
.cell-old{{fill:#f4f4f4;stroke:#ccc;stroke-width:1;stroke-dasharray:3 3}}
.wire{{fill:none;stroke:#888;stroke-width:1.6}}
.wire-hi{{fill:none;stroke:#0645ad;stroke-width:2.3}}
.wire-dash{{fill:none;stroke:#0645ad;stroke-width:2.1;stroke-dasharray:6 4}}
text{{font-family:{SANS};font-size:18px}}
.sm{{font-size:15.5px}} .xs{{font-size:13.5px}} .title{{font-size:19.5px;font-weight:600}}
.mono{{font-family:{MONO};font-size:13.5px}}
@media (prefers-color-scheme: dark){{
  .ink{{fill:#ddd}} .muted{{fill:#aaa}} .accent{{fill:#8ab4f8}}
  .paper{{fill:#111}} .panel{{fill:#1a1a1a;stroke:#444}}
  .card{{fill:#161616;stroke:#555}} .card-hi{{fill:#161616;stroke:#8ab4f8}}
  .pill-on{{fill:#8ab4f8;stroke:#8ab4f8}} .pill-dim{{fill:#777;stroke:#777}}
  .pill-drop{{fill:#161616;stroke:#8ab4f8}}
  .pill-rej{{fill:#242424;stroke:#666}}
  .pill-txt{{fill:#111}}
  .cell-0{{fill:#161616;stroke:#555}} .cell-1{{fill:#2c2c2c;stroke:#666}}
  .cell-hi{{fill:#8ab4f8;stroke:#8ab4f8}} .cell-old{{fill:#1a1a1a;stroke:#444}}
  .wire{{stroke:#666}} .wire-hi,.wire-dash{{stroke:#8ab4f8}}
}}
'''


def write_svg(name, w, h, label, body, extra_css=''):
    style = f'<style>{BASE_STYLE}{extra_css}</style>'
    doc = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" role="img" aria-label="{html.escape(label)}">',
        style,
        *body,
        '</svg>',
    ]
    with open(f'{out}/{name}.svg', 'w') as f:
        f.write('\n'.join(doc) + '\n')


def draw_tls_vs_dtls():
    """Shows why plain TLS breaks on UDP (implicit record counter desyncs on loss)
    and how DTLS / QUIC / WireGuard make every datagram self-describing."""
    w, h = 840, 410
    b = []
    b.append('<text class="ink title" x="20" y="34">Why plain TLS breaks on UDP — and what datagram crypto adds</text>')
    b.append('<text class="muted xs" x="20" y="56">AEAD ciphers derive a unique nonce from each record number; losing one datagram desynchronizes an implicit counter.</text>')

    # Top panel: Plain TLS
    b.append('<rect class="panel" x="20" y="74" width="800" height="148" rx="8"/>')
    b.append('<text class="ink sm" style="font-weight:600" x="36" y="100">Plain TLS (assumes TCP): implicit record counter, not sent on wire</text>')

    # Packet 1 ok, Packet 2 dropped, Packet 3 fails MAC
    b.append('<rect class="pill-dim" x="36" y="118" width="128" height="44" rx="6"/>')
    b.append('<text class="pill-txt mono" x="100" y="137" text-anchor="middle">ciphertext</text>')
    b.append('<text class="pill-txt xs" x="100" y="154" text-anchor="middle">(implicit #1 ✓)</text>')

    b.append('<rect class="pill-drop" x="184" y="118" width="128" height="44" rx="6"/>')
    b.append('<text class="accent mono" x="248" y="137" text-anchor="middle">record #2</text>')
    b.append('<text class="accent xs" x="248" y="154" text-anchor="middle">lost in UDP</text>')

    b.append('<rect class="pill-rej" x="332" y="118" width="142" height="44" rx="6"/>')
    b.append('<text class="ink mono" x="403" y="137" text-anchor="middle">ciphertext (#3)</text>')
    b.append('<text class="muted xs" x="403" y="154" text-anchor="middle">arrives next</text>')

    b.append('<line class="wire" x1="474" y1="140" x2="516" y2="140"/>')
    b.append('<rect class="card" x="516" y="114" width="288" height="52" rx="6"/>')
    b.append('<text class="ink xs" style="font-weight:600" x="530" y="134">Receiver tries nonce #2 on record #3</text>')
    b.append('<text class="muted xs" x="530" y="154">Auth tag fails → fatal alert, connection dies</text>')

    b.append('<text class="muted xs" x="36" y="204">Any dropped or reordered datagram permanently breaks decryption for the rest of the connection.</text>')

    # Bottom panel: Datagram crypto (DTLS 1.3 / QUIC / WireGuard)
    b.append('<rect class="panel" x="20" y="238" width="800" height="154" rx="8"/>')
    b.append('<text class="accent sm" style="font-weight:600" x="36" y="264">DTLS 1.3 / QUIC / WireGuard: self-describing datagram</text>')

    # Anatomy of one encrypted datagram
    fields = [
        ('UDP header', 'ports + len', 112, 'card', 'ink'),
        ('Header + CID', 'epoch · flags', 132, 'card-hi', 'accent'),
        ('Packet # (seq 3)', 'explicit nonce input', 152, 'card-hi', 'accent'),
        ('Encrypted payload', 'AEAD ciphertext', 184, 'pill-on', 'pill-txt'),
        ('Auth tag', '16-byte MAC', 118, 'card-hi', 'accent'),
    ]
    fx = 36
    for top_t, bot_t, fw, cls, tcls in fields:
        b.append(f'<rect class="{cls}" x="{fx}" y="284" width="{fw}" height="52" rx="5"/>')
        b.append(f'<text class="{tcls} xs" style="font-weight:600" x="{fx + fw/2:.1f}" y="306" text-anchor="middle">{html.escape(top_t)}</text>')
        sub_cls = 'pill-txt xs' if cls == 'pill-on' else 'muted xs'
        b.append(f'<text class="{sub_cls}" x="{fx + fw/2:.1f}" y="325" text-anchor="middle">{html.escape(bot_t)}</text>')
        fx += fw + 10

    b.append('<text class="accent xs" x="36" y="366">Even if packet #2 drops, packet #3 carries its own sequence number so the receiver derives nonce #3 and decrypts cleanly.</text>')
    b.append('<text class="muted xs" x="36" y="384">DTLS 1.3 and QUIC also encrypt the packet number itself on the wire so on-path observers cannot track pacing.</text>')

    write_svg(
        'tls-vs-dtls', w, h,
        'Comparison of plain TLS over TCP versus datagram encryption in DTLS 1.3, QUIC, and WireGuard. Plain TLS uses an implicit record counter so losing record 2 causes record 3 to be decrypted with nonce 2 and abort the connection. Datagram protocols carry an explicit epoch, packet number, encrypted payload, and 16-byte authentication tag in every packet so each datagram decrypts independently.',
        b,
    )


def draw_replay_window():
    """Animated 3-frame illustration of a sliding anti-replay bitmap window."""
    w, h = 840, 360
    css = '''
    @keyframes rw0 { 0%, 30% { opacity: 1 } 34%, 96% { opacity: 0 } 100% { opacity: 1 } }
    @keyframes rw1 { 0%, 30% { opacity: 0 } 34%, 63% { opacity: 1 } 67%, 100% { opacity: 0 } }
    @keyframes rw2 { 0%, 63% { opacity: 0 } 67%, 96% { opacity: 1 } 100% { opacity: 0 } }
    .r0 { animation: rw0 8.4s infinite; }
    .r1 { animation: rw1 8.4s infinite; opacity: 0; }
    .r2 { animation: rw2 8.4s infinite; opacity: 0; }
    @media (prefers-reduced-motion: reduce) {
      .r0 { animation: none; opacity: 1; }
      .r1, .r2 { animation: none; opacity: 0; }
    }
    '''

    b = []
    b.append('<text class="ink title" x="20" y="34">Anti-replay sliding window: allow reordering, block duplicates</text>')
    b.append('<text class="muted xs" x="20" y="56">A compact bitmap tracks recently authenticated packet numbers (1 = already seen, 0 = not yet seen).</text>')
    b.append('<rect class="panel" x="20" y="74" width="800" height="266" rx="8"/>')

    def draw_bitmap(start_seq, bits, hi_seq=None, old_count=2):
        g = []
        bx = 36
        # Old expired slots on left
        for k in range(old_count):
            seq = start_seq - old_count + k
            g.append(f'<rect class="cell-old" x="{bx}" y="176" width="58" height="58" rx="5"/>')
            g.append(f'<text class="muted xs" x="{bx + 29}" y="198" text-anchor="middle">#{seq}</text>')
            g.append(f'<text class="muted xs" x="{bx + 29}" y="220" text-anchor="middle">old</text>')
            bx += 64
        # Active window outline
        win_w = len(bits) * 64 - 6 + 16
        g.append(f'<rect class="card-hi" x="{bx - 8}" y="164" width="{win_w}" height="82" rx="8" fill-opacity="0"/>')
        g.append(f'<text class="accent xs" x="{bx}" y="156">Active window (#{start_seq}..#{start_seq + len(bits) - 1})</text>')
        for i, bit in enumerate(bits):
            seq = start_seq + i
            if seq == hi_seq:
                cls, tcls = 'cell-hi', 'pill-txt'
            elif bit == 1:
                cls, tcls = 'cell-1', 'ink'
            else:
                cls, tcls = 'cell-0', 'muted'
            g.append(f'<rect class="{cls}" x="{bx}" y="176" width="58" height="58" rx="5"/>')
            g.append(f'<text class="{tcls} xs" x="{bx + 29}" y="198" text-anchor="middle">#{seq}</text>')
            g.append(f'<text class="{tcls} mono" style="font-weight:600" x="{bx + 29}" y="222" text-anchor="middle">{bit}</text>')
            bx += 64
        return g

    # Frame 0: Late reordered packet #45 arrives (bit was 0 -> accepted, flips to 1)
    f0 = ['<g class="r0">']
    f0.append('<rect class="pill-on" x="36" y="92" width="186" height="36" rx="6"/>')
    f0.append('<text class="pill-txt mono" x="129" y="115" text-anchor="middle">Arrives: seq #45</text>')
    f0.append('<text class="accent sm" style="font-weight:600" x="242" y="115">Reordered packet → inside window, bit was 0 → ACCEPT (set bit to 1)</text>')
    f0.extend(draw_bitmap(41, [1, 1, 1, 0, 1, 1, 0, 1], hi_seq=45))
    f0.append('<text class="muted xs" x="36" y="286">Packet #45 arrived after #48 due to normal UDP reordering. AEAD tag is valid and bit #45 was 0, so it is delivered.</text>')
    f0.append('<text class="muted xs" x="36" y="310">Step 1 of 3 · Valid reordered datagrams pass without blocking.</text>')
    f0.append('</g>')

    # Frame 1: Attacker replays #45 (bit is already 1 -> silently dropped)
    f1 = ['<g class="r1">']
    f1.append('<rect class="pill-rej" x="36" y="92" width="186" height="36" rx="6"/>')
    f1.append('<text class="ink mono" x="129" y="115" text-anchor="middle">Arrives: seq #45</text>')
    f1.append('<text class="accent sm" style="font-weight:600" x="242" y="115">Replayed copy → bit #45 is already 1 → DROP SILENTLY</text>')
    f1.extend(draw_bitmap(41, [1, 1, 1, 0, 1, 1, 0, 1], hi_seq=45))
    f1.append('<text class="muted xs" x="36" y="286">An on-path attacker replays a captured #45 datagram. The bitmap already marks #45 seen, so it is discarded immediately.</text>')
    f1.append('<text class="muted xs" x="36" y="310">Step 2 of 3 · Duplicate and replayed packets are rejected in O(1) time.</text>')
    f1.append('</g>')

    # Frame 2: Fresh packet #50 arrives -> window slides right to 43..50
    f2 = ['<g class="r2">']
    f2.append('<rect class="pill-on" x="36" y="92" width="186" height="36" rx="6"/>')
    f2.append('<text class="pill-txt mono" x="129" y="115" text-anchor="middle">Arrives: seq #50</text>')
    f2.append('<text class="accent sm" style="font-weight:600" x="242" y="115">New highest seq #50 → ACCEPT and slide window right (#43..#50)</text>')
    f2.extend(draw_bitmap(43, [1, 0, 1, 1, 0, 1, 0, 1], hi_seq=50))
    f2.append('<text class="muted xs" x="36" y="286">Once #50 authenticates, the window shifts right. Any packet older than #43 is automatically rejected as too old.</text>')
    f2.append('<text class="muted xs" x="36" y="310">Step 3 of 3 · Fixed memory (typically 64 to 2,048 bits) tracks an entire connection.</text>')
    f2.append('</g>')

    b.extend(f0 + f1 + f2)

    write_svg(
        'replay-window', w, h,
        'Animated diagram of an anti-replay sliding bitmap window. First, reordered packet 45 arrives with its bit at 0 and is accepted. Second, a replayed copy of packet 45 sees bit 1 and is dropped silently. Third, new packet 50 authenticates and slides the window right to 43 through 50, rejecting older packets.',
        b,
        extra_css=css,
    )


def draw_cookie_defense():
    """Animated 2-step diagram comparing naive UDP amplification vs. stateless cookie exchange."""
    w, h = 840, 415
    css = '''
    @keyframes ck0 { 0%, 48% { opacity: 1 } 52%, 96% { opacity: 0 } 100% { opacity: 1 } }
    @keyframes ck1 { 0%, 48% { opacity: 0 } 52%, 96% { opacity: 1 } 100% { opacity: 0 } }
    .c0 { animation: ck0 7.0s infinite; }
    .c1 { animation: ck1 7.0s infinite; opacity: 0; }
    @media (prefers-reduced-motion: reduce) {
      .c0 { animation: none; opacity: 1; }
      .c1 { animation: none; opacity: 0; }
    }
    '''

    b = []
    b.append('<text class="ink title" x="20" y="34">Stopping UDP spoofing and amplification with stateless cookies</text>')
    b.append('<text class="muted xs" x="20" y="56">Without TCP\'s SYN-ACK, a UDP server must verify the client controls its source IP before sending certificates or allocating state.</text>')

    # Top panel: Naive server (amplification attack)
    b.append('<rect class="panel" x="20" y="74" width="800" height="126" rx="8"/>')
    b.append('<text class="ink sm" style="font-weight:600" x="36" y="100">Naive UDP handshake — vulnerable to 40× reflection</text>')
    b.append('<rect class="card" x="36" y="114" width="164" height="46" rx="6"/>')
    b.append('<text class="ink xs" style="font-weight:600" x="118" y="134" text-anchor="middle">Attacker (spoofed)</text>')
    b.append('<text class="muted mono" x="118" y="151" text-anchor="middle">src: victim IP</text>')

    b.append('<line class="wire" x1="200" y1="137" x2="340" y2="137"/>')
    b.append('<text class="muted xs" x="270" y="129" text-anchor="middle">100 B Hello</text>')

    b.append('<rect class="card" x="340" y="114" width="150" height="46" rx="6"/>')
    b.append('<text class="ink xs" style="font-weight:600" x="415" y="134" text-anchor="middle">UDP Server</text>')
    b.append('<text class="muted xs" x="415" y="151" text-anchor="middle">sends full cert chain</text>')

    b.append('<line class="wire-hi" x1="490" y1="137" x2="646" y2="137"/>')
    b.append('<text class="accent xs" style="font-weight:600" x="568" y="129" text-anchor="middle">4,000 B flood!</text>')

    b.append('<rect class="card-hi" x="646" y="114" width="158" height="46" rx="6"/>')
    b.append('<text class="accent xs" style="font-weight:600" x="725" y="134" text-anchor="middle">Victim IP</text>')
    b.append('<text class="muted xs" x="725" y="151" text-anchor="middle">never asked for it</text>')

    b.append('<text class="muted xs" x="36" y="186">A small forged UDP packet triggers a large certificate reply aimed at the forged source IP.</text>')

    # Bottom panel: Stateless Cookie defense (animated 2 steps)
    b.append('<rect class="panel" x="20" y="216" width="800" height="180" rx="8"/>')
    b.append('<text class="accent sm" style="font-weight:600" x="36" y="242">DTLS HelloRetryRequest / QUIC Retry / WireGuard Cookie Reply</text>')

    # Fixed Client & Server boxes
    b.append('<rect class="card-hi" x="36" y="264" width="170" height="72" rx="8"/>')
    b.append('<text class="ink sm" x="121" y="294" text-anchor="middle">Client</text>')
    b.append('<text class="muted mono" x="121" y="316" text-anchor="middle">198.51.100.4</text>')

    b.append('<rect class="card-hi" x="614" y="264" width="190" height="72" rx="8"/>')
    b.append('<text class="ink sm" x="709" y="294" text-anchor="middle">Server</text>')
    b.append('<text class="muted xs" x="709" y="316" text-anchor="middle">zero state until verified</text>')

    # Step 1: ClientHello -> tiny stateless Cookie back
    b.append('<g class="c0">')
    b.append('<line class="wire" x1="206" y1="284" x2="614" y2="284"/>')
    b.append('<text class="ink xs" x="410" y="276" text-anchor="middle">1. ClientHello (no cookie yet) →</text>')
    b.append('<line class="wire-dash" x1="614" y1="316" x2="206" y2="316"/>')
    b.append('<rect class="pill-on" x="312" y="302" width="196" height="28" rx="5"/>')
    b.append('<text class="pill-txt xs" x="410" y="321" text-anchor="middle">← tiny stateless Cookie</text>')
    b.append('<text class="accent xs" x="36" y="374">Step 1: Server computes a keyed MAC cookie over the client IP, stores nothing, and replies small. A spoofer never receives it.</text>')
    b.append('</g>')

    # Step 2: Client echoes Cookie -> Server verifies IP -> full handshake
    b.append('<g class="c1">')
    b.append('<line class="wire-hi" x1="206" y1="284" x2="614" y2="284"/>')
    b.append('<rect class="pill-on" x="294" y="268" width="232" height="28" rx="5"/>')
    b.append('<text class="pill-txt xs" x="410" y="287" text-anchor="middle">2. ClientHello + Cookie →</text>')
    b.append('<line class="wire-hi" x1="614" y1="318" x2="206" y2="318"/>')
    b.append('<text class="accent xs" x="410" y="336" text-anchor="middle">← ServerHello + Certificate (IP now proven)</text>')
    b.append('<text class="accent xs" x="36" y="374">Step 2: Echoing the valid cookie proves the client owns 198.51.100.4. Now the server allocates state and completes TLS.</text>')
    b.append('</g>')

    write_svg(
        'cookie-defense', w, h,
        'Two-part diagram showing UDP IP spoofing amplification and stateless cookie defense. Top: a naive UDP server answers a forged 100-byte Hello with a 4,000-byte certificate chain to the victim IP. Bottom, animated: the server sends a tiny stateless cookie with zero allocated state, and only sends certificates or allocates state after the real client echoes that cookie back.',
        b,
        extra_css=css,
    )


draw_tls_vs_dtls()
draw_replay_window()
draw_cookie_defense()

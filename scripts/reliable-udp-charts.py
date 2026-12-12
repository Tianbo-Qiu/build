"""Draws the figures in content/networking/reliable-udp:
hol-blocking.svg, handshake-migration.svg, and reliability-spectrum.svg.

Usage: python3 scripts/reliable-udp-charts.py content/networking/reliable-udp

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
.pkt-a{{fill:#0645ad;stroke:#0645ad;stroke-width:1.4}}
.pkt-b{{fill:#555;stroke:#555;stroke-width:1.4}}
.pkt-drop{{fill:#fff;stroke:#0645ad;stroke-width:1.8;stroke-dasharray:5 4}}
.pkt-stall{{fill:#e8e8e8;stroke:#999;stroke-width:1.3;stroke-dasharray:4 3}}
.pill-txt{{fill:#fff;font-weight:600}}
.axis{{stroke:#999;stroke-width:1.6}}
.wire{{fill:none;stroke:#999;stroke-width:1.6}}
.wire-hi{{fill:none;stroke:#0645ad;stroke-width:2.4}}
.wire-dash{{fill:none;stroke:#0645ad;stroke-width:2.2;stroke-dasharray:6 4}}
.divider{{stroke:#e0e0e0;stroke-width:1}}
.dot{{fill:#fff;stroke:#666;stroke-width:2}}
.dot-hi{{fill:#0645ad;stroke:#0645ad;stroke-width:2}}
text{{font-family:{SANS};font-size:18px}}
.sm{{font-size:15.5px}} .xs{{font-size:13.5px}} .title{{font-size:19.5px;font-weight:600}}
.mono{{font-family:{MONO};font-size:14px}}
@media (prefers-color-scheme: dark){{
  .ink{{fill:#ddd}} .muted{{fill:#aaa}} .accent{{fill:#8ab4f8}}
  .paper{{fill:#111}} .panel{{fill:#1a1a1a;stroke:#444}}
  .card{{fill:#161616;stroke:#555}} .card-hi{{fill:#161616;stroke:#8ab4f8}}
  .pkt-a{{fill:#8ab4f8;stroke:#8ab4f8}} .pkt-b{{fill:#777;stroke:#777}}
  .pkt-drop{{fill:#161616;stroke:#8ab4f8}}
  .pkt-stall{{fill:#262626;stroke:#666}}
  .pill-txt{{fill:#111}} .axis{{stroke:#666}}
  .wire{{stroke:#666}} .wire-hi,.wire-dash{{stroke:#8ab4f8}}
  .divider{{stroke:#333}}
  .dot{{fill:#161616;stroke:#aaa}} .dot-hi{{fill:#8ab4f8;stroke:#8ab4f8}}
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


def draw_hol_blocking():
    """Animated head-of-line blocking comparison: TCP vs. QUIC over UDP.

    Cycles across two phases (7s loop):
      Phase 0 (0-52%): A2 drops in flight. TCP stalls BOTH A and B behind the gap;
                       QUIC pauses only Stream A while Stream B keeps delivering.
      Phase 1 (55-97%): A2 retransmission arrives; both streams resume.
    """
    w, h = 840, 430
    css = '''
    @keyframes ph0 { 0%, 52% { opacity: 1 } 56%, 96% { opacity: 0 } 100% { opacity: 1 } }
    @keyframes ph1 { 0%, 52% { opacity: 0 } 56%, 96% { opacity: 1 } 100% { opacity: 0 } }
    .h0 { animation: ph0 7.0s infinite; }
    .h1 { animation: ph1 7.0s infinite; opacity: 0; }
    @media (prefers-reduced-motion: reduce) {
      .h0 { animation: none; opacity: 1; }
      .h1 { animation: none; opacity: 0; }
    }
    '''

    b = []
    b.append('<text class="ink title" x="20" y="34">One lost packet: TCP stalls every stream; QUIC stalls only one</text>')
    b.append('<text class="muted xs" x="20" y="56">Blue packets belong to Stream A; grey packets belong to Stream B. Packet A2 is lost on the wire.</text>')

    # --- Top panel: TCP ---
    b.append('<rect class="panel" x="20" y="74" width="800" height="154" rx="8"/>')
    b.append('<text class="ink sm" style="font-weight:600" x="36" y="100">TCP — one ordered byte stream</text>')

    # Phase 0 (A2 missing -> B1, B2 stalled in receive buffer)
    b.append('<g class="h0">')
    b.append('<text class="accent xs" x="804" y="100" text-anchor="end">A2 lost: B1 and B2 wait in kernel buffer</text>')
    # Delivered to app
    b.append('<text class="muted xs" x="66" y="124" text-anchor="middle">Delivered</text>')
    b.append('<rect class="pkt-a" x="36" y="134" width="60" height="34" rx="5"/><text class="pill-txt mono" x="66" y="156" text-anchor="middle">A1</text>')
    # Gap
    b.append('<text class="accent xs" x="150" y="124" text-anchor="middle">Missing</text>')
    b.append('<rect class="pkt-drop" x="120" y="134" width="60" height="34" rx="5"/><text class="accent mono" x="150" y="156" text-anchor="middle">A2?</text>')
    # Stalled box
    b.append('<rect class="card" x="204" y="114" width="286" height="68" rx="6"/>')
    b.append('<text class="muted xs" x="218" y="131">Stalled in TCP receive buffer (already arrived)</text>')
    for i, (lab, cls) in enumerate([('B1', 'pkt-stall'), ('A3', 'pkt-stall'), ('B2', 'pkt-stall')]):
        px = 218 + i * 74
        b.append(f'<rect class="{cls}" x="{px}" y="140" width="60" height="32" rx="5"/>')
        b.append(f'<text class="muted mono" x="{px + 30}" y="161" text-anchor="middle">{lab}</text>')
    b.append('<text class="muted xs" x="512" y="154">Stream B cannot be read until A2 arrives.</text>')
    b.append('<text class="muted xs" x="36" y="210">Every stream multiplexed on the TCP connection freezes behind one missing byte range.</text>')
    b.append('</g>')

    # Phase 1 (A2 retransmitted -> burst release)
    b.append('<g class="h1">')
    b.append('<text class="accent xs" x="804" y="100" text-anchor="end">1 RTT later: A2 retransmitted, whole backlog released</text>')
    b.append('<text class="muted xs" x="36" y="124">Delivered to app (after stall)</text>')
    for i, (lab, cls) in enumerate([('A1', 'pkt-a'), ('A2', 'pkt-a'), ('B1', 'pkt-b'), ('A3', 'pkt-a'), ('B2', 'pkt-b')]):
        px = 36 + i * 72
        b.append(f'<rect class="{cls}" x="{px}" y="134" width="60" height="34" rx="5"/>')
        b.append(f'<text class="pill-txt mono" x="{px + 30}" y="156" text-anchor="middle">{lab}</text>')
    b.append('<text class="muted xs" x="420" y="156">B1 and B2 paid a full retransmit delay for A2.</text>')
    b.append('<text class="muted xs" x="36" y="210">Tail latency spikes for every unrelated stream on the connection.</text>')
    b.append('</g>')

    # --- Bottom panel: QUIC over UDP ---
    b.append('<rect class="panel" x="20" y="246" width="800" height="164" rx="8"/>')
    b.append('<text class="accent sm" style="font-weight:600" x="36" y="272">QUIC over UDP — independent streams on one socket</text>')

    # Phase 0 (Stream A waits for A2; Stream B delivers B1, B2 immediately)
    b.append('<g class="h0">')
    b.append('<text class="accent xs" x="804" y="272" text-anchor="end">A2 lost: only Stream A pauses; Stream B flows</text>')
    # Stream A row
    b.append('<text class="accent xs" x="36" y="310">Stream A</text>')
    b.append('<rect class="pkt-a" x="116" y="288" width="58" height="32" rx="5"/><text class="pill-txt mono" x="145" y="309" text-anchor="middle">A1</text>')
    b.append('<rect class="pkt-drop" x="186" y="288" width="58" height="32" rx="5"/><text class="accent mono" x="215" y="309" text-anchor="middle">A2?</text>')
    b.append('<rect class="pkt-stall" x="256" y="288" width="58" height="32" rx="5"/><text class="muted mono" x="285" y="309" text-anchor="middle">A3</text>')
    b.append('<text class="muted xs" x="332" y="309">A3 waits for A2 inside Stream A</text>')
    # Stream B row
    b.append('<text class="ink xs" x="36" y="356">Stream B</text>')
    for i, lab in enumerate(['B1', 'B2', 'B3']):
        px = 116 + i * 70
        b.append(f'<rect class="pkt-b" x="{px}" y="334" width="58" height="32" rx="5"/>')
        b.append(f'<text class="pill-txt mono" x="{px + 29}" y="355" text-anchor="middle">{lab}</text>')
    b.append('<text class="accent xs" x="332" y="355">Delivered immediately — zero wait for A2</text>')
    b.append('<text class="muted xs" x="36" y="394">Each stream carries its own byte offsets, so loss stays isolated to one stream.</text>')
    b.append('</g>')

    # Phase 1 (A2 recovered)
    b.append('<g class="h1">')
    b.append('<text class="accent xs" x="804" y="272" text-anchor="end">1 RTT later: A2 retransmitted; Stream A catches up</text>')
    b.append('<text class="accent xs" x="36" y="310">Stream A</text>')
    for i, lab in enumerate(['A1', 'A2', 'A3']):
        px = 116 + i * 70
        b.append(f'<rect class="pkt-a" x="{px}" y="288" width="58" height="32" rx="5"/>')
        b.append(f'<text class="pill-txt mono" x="{px + 29}" y="309" text-anchor="middle">{lab}</text>')
    b.append('<text class="accent xs" x="332" y="309">A2 arrives, releasing A3</text>')
    b.append('<text class="ink xs" x="36" y="356">Stream B</text>')
    for i, lab in enumerate(['B1', 'B2', 'B3', 'B4']):
        px = 116 + i * 70
        b.append(f'<rect class="pkt-b" x="{px}" y="334" width="58" height="32" rx="5"/>')
        b.append(f'<text class="pill-txt mono" x="{px + 29}" y="355" text-anchor="middle">{lab}</text>')
    b.append('<text class="muted xs" x="404" y="355">Kept moving without pause</text>')
    b.append('<text class="muted xs" x="36" y="394">Reliability is preserved per stream without coupling unrelated transfers.</text>')
    b.append('</g>')

    write_svg(
        'hol-blocking', w, h,
        'Animated diagram comparing head-of-line blocking in TCP versus QUIC over UDP. When packet A2 drops, TCP holds packets B1, A3, and B2 frozen in the receive buffer until A2 is retransmitted. QUIC pauses only Stream A while Stream B keeps delivering B1, B2, and B3 immediately.',
        b,
        extra_css=css,
    )


def draw_handshake_migration():
    """Two-part visual: (top) Handshake RTTs TCP+TLS vs QUIC, (bottom) Animated
    Wi-Fi to cellular connection migration using QUIC Connection ID.
    """
    w, h = 840, 440
    css = '''
    @keyframes net0 { 0%, 46% { opacity: 1 } 50%, 96% { opacity: 0 } 100% { opacity: 1 } }
    @keyframes net1 { 0%, 46% { opacity: 0 } 50%, 96% { opacity: 1 } 100% { opacity: 0 } }
    .n0 { animation: net0 7.0s infinite; }
    .n1 { animation: net1 7.0s infinite; opacity: 0; }
    @media (prefers-reduced-motion: reduce) {
      .n0 { animation: none; opacity: 1; }
      .n1 { animation: none; opacity: 0; }
    }
    '''

    b = []
    # --- Top section: Handshake RTTs ---
    b.append('<text class="ink title" x="20" y="34">Setup round trips and surviving a network switch</text>')
    b.append('<rect class="panel" x="20" y="52" width="800" height="162" rx="8"/>')
    b.append('<text class="ink sm" style="font-weight:600" x="36" y="78">1. Cold handshake before the first application request</text>')

    # TCP + TLS 1.3 timeline
    b.append('<text class="muted xs" x="36" y="114">TCP + TLS 1.3</text>')
    b.append('<rect class="card" x="164" y="94" width="184" height="30" rx="5"/><text class="ink xs" x="256" y="114" text-anchor="middle">RTT 1: TCP SYN / SYN-ACK</text>')
    b.append('<rect class="card" x="358" y="94" width="210" height="30" rx="5"/><text class="ink xs" x="463" y="114" text-anchor="middle">RTT 2: TLS 1.3 ClientHello</text>')
    b.append('<rect class="pkt-b" x="578" y="94" width="150" height="30" rx="5"/><text class="pill-txt xs" x="653" y="114" text-anchor="middle">App data starts</text>')
    b.append('<text class="muted xs" x="742" y="114">2 RTTs</text>')

    # QUIC cold timeline
    b.append('<text class="accent xs" style="font-weight:600" x="36" y="156">QUIC (cold)</text>')
    b.append('<rect class="card-hi" x="164" y="136" width="210" height="30" rx="5"/><text class="accent xs" x="269" y="156" text-anchor="middle">RTT 1: Transport + TLS 1.3</text>')
    b.append('<rect class="pkt-a" x="384" y="136" width="150" height="30" rx="5"/><text class="pill-txt xs" x="459" y="156" text-anchor="middle">App data starts</text>')
    b.append('<text class="accent xs" x="548" y="156">1 RTT (0 RTT when resumed)</text>')

    b.append('<text class="muted xs" x="36" y="198">QUIC folds TLS 1.3 inside its first flight, saving one full round trip on every new connection.</text>')

    # --- Bottom section: Connection migration (animated) ---
    b.append('<rect class="panel" x="20" y="232" width="800" height="188" rx="8"/>')
    b.append('<text class="ink sm" style="font-weight:600" x="36" y="258">2. Connection migration when a phone switches Wi-Fi → cellular</text>')

    # Server box on right (fixed)
    b.append('<rect class="card-hi" x="606" y="280" width="194" height="92" rx="8"/>')
    b.append('<text class="ink sm" x="703" y="306" text-anchor="middle">Server (UDP :443)</text>')
    b.append('<text class="muted xs" x="703" y="328" text-anchor="middle">Matches connection by:</text>')
    b.append('<rect class="pkt-a" x="642" y="338" width="122" height="24" rx="4"/>')
    b.append('<text class="pill-txt mono" x="703" y="355" text-anchor="middle">CID 0x7a3f</text>')

    # Frame 0: On Wi-Fi
    b.append('<g class="n0">')
    b.append('<rect class="card-hi" x="36" y="280" width="210" height="92" rx="8"/>')
    b.append('<text class="accent sm" x="141" y="306" text-anchor="middle">Client on Wi-Fi</text>')
    b.append('<text class="ink mono" x="141" y="330" text-anchor="middle">192.168.1.5:51000</text>')
    b.append('<text class="muted xs" x="141" y="354" text-anchor="middle">Connection active</text>')
    b.append('<line class="wire-hi" x1="246" y1="326" x2="606" y2="326"/>')
    b.append('<rect class="card-hi" x="330" y="306" width="194" height="40" rx="6"/>')
    b.append('<text class="accent mono" x="427" y="324" text-anchor="middle">CID 0x7a3f · seq 41</text>')
    b.append('<text class="muted xs" x="427" y="340" text-anchor="middle">src 192.168.1.5:51000</text>')
    b.append('<text class="muted xs" x="36" y="402">Normal transfer on Wi-Fi: packets carry Connection ID 0x7a3f.</text>')
    b.append('</g>')

    # Frame 1: Switched to Cellular
    b.append('<g class="n1">')
    b.append('<rect class="card-hi" x="36" y="280" width="210" height="92" rx="8"/>')
    b.append('<text class="accent sm" x="141" y="306" text-anchor="middle">Client on Cellular</text>')
    b.append('<text class="accent mono" x="141" y="330" text-anchor="middle">100.64.2.9:62000</text>')
    b.append('<text class="muted xs" x="141" y="354" text-anchor="middle">New IP and port</text>')
    b.append('<line class="wire-dash" x1="246" y1="326" x2="606" y2="326"/>')
    b.append('<rect class="card-hi" x="330" y="306" width="194" height="40" rx="6"/>')
    b.append('<text class="accent mono" x="427" y="324" text-anchor="middle">CID 0x7a3f · seq 42</text>')
    b.append('<text class="accent xs" x="427" y="340" text-anchor="middle">src 100.64.2.9:62000</text>')
    b.append('<text class="accent xs" x="36" y="402">TCP would break when the IP changes; QUIC keeps the same connection via CID 0x7a3f.</text>')
    b.append('</g>')

    write_svg(
        'handshake-migration', w, h,
        'Two-part diagram showing QUIC setup speed and connection migration. Top: TCP plus TLS 1.3 takes 2 round trips before application data starts, whereas QUIC combines transport and TLS 1.3 into 1 round trip or 0 round trips on resume. Bottom, animated: when a phone moves from Wi-Fi 192.168.1.5:51000 to cellular 100.64.2.9:62000, the server still matches the session by Connection ID 0x7a3f instead of dropping the connection.',
        b,
        extra_css=css,
    )


def draw_reliability_spectrum():
    """Visual spectrum showing standard UDP protocols from zero reliability
    to full multiplexed, encrypted transport (QUIC).
    """
    w, h = 840, 290
    b = []
    b.append('<text class="ink title" x="20" y="34">The reliability spectrum on UDP</text>')
    b.append('<text class="muted xs" x="20" y="56">Programs pick only the guarantees they need, instead of taking TCP\'s all-or-nothing byte stream.</text>')

    y = 148
    left, right = 88, 738
    b.append(f'<line class="axis" x1="{left}" x2="{right}" y1="{y}" y2="{y}"/>')

    stops = [
        (0.0, 'None', 'Raw UDP, RTP', 'Drop late packets;', 'never stall playback', False),
        (0.32, 'Simple retry', 'DNS, TFTP, CoAP', 'Timeout + resend', 'tiny request/reply', False),
        (0.66, 'Tunable / partial', 'WebRTC, ENet, KCP, SRT', 'Mix reliable control', 'and low-latency frames', False),
        (1.0, 'Full transport', 'QUIC / HTTP/3', 'Per-stream order,', 'TLS 1.3, congestion', True),
    ]

    for t, stage, protos, d1, d2, hi in stops:
        px = left + t * (right - left)
        if hi:
            b.append(f'<circle class="dot-hi" cx="{px:.1f}" cy="{y}" r="9"/>')
            b.append(f'<text class="accent sm" style="font-weight:600" x="{px:.1f}" y="{y - 42}" text-anchor="middle">{html.escape(stage)}</text>')
            b.append(f'<text class="accent xs" x="{px:.1f}" y="{y - 20}" text-anchor="middle">{html.escape(protos)}</text>')
            b.append(f'<text class="accent xs" x="{px:.1f}" y="{y + 32}" text-anchor="middle">{html.escape(d1)}</text>')
            b.append(f'<text class="accent xs" x="{px:.1f}" y="{y + 50}" text-anchor="middle">{html.escape(d2)}</text>')
        else:
            b.append(f'<circle class="dot" cx="{px:.1f}" cy="{y}" r="7"/>')
            b.append(f'<text class="ink sm" style="font-weight:600" x="{px:.1f}" y="{y - 42}" text-anchor="middle">{html.escape(stage)}</text>')
            b.append(f'<text class="muted xs" x="{px:.1f}" y="{y - 20}" text-anchor="middle">{html.escape(protos)}</text>')
            b.append(f'<text class="muted xs" x="{px:.1f}" y="{y + 32}" text-anchor="middle">{html.escape(d1)}</text>')
            b.append(f'<text class="muted xs" x="{px:.1f}" y="{y + 50}" text-anchor="middle">{html.escape(d2)}</text>')

    b.append('<text class="muted xs" x="20" y="268">Less state, lower tail latency  ←  →  More guarantees, heavier library</text>')

    write_svg(
        'reliability-spectrum', w, h,
        'Horizontal spectrum of reliability built on UDP, from None (raw UDP and RTP dropping late packets), to Simple retry (DNS, TFTP, CoAP), to Tunable or partial reliability (WebRTC DataChannels, ENet, KCP, SRT), to Full transport (QUIC and HTTP/3 with per-stream ordering, TLS 1.3, and congestion control).',
        b,
    )


draw_hol_blocking()
draw_handshake_migration()
draw_reliability_spectrum()

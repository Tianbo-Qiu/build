"""Draws the figures in content/networking/http3:
h3-streams.svg, qpack-vs-hpack.svg, and discovery-fallback.svg.

Usage: python3 scripts/http3-charts.py content/networking/http3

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
.card-dash{{fill:#fff;stroke:#0645ad;stroke-width:1.5;stroke-dasharray:5 4}}
.pill-on{{fill:#0645ad;stroke:#0645ad;stroke-width:1.4}}
.pill-dim{{fill:#555;stroke:#555;stroke-width:1.4}}
.pill-drop{{fill:#fff;stroke:#0645ad;stroke-width:1.7;stroke-dasharray:5 4}}
.pill-rej{{fill:#efefef;stroke:#999;stroke-width:1.3;stroke-dasharray:4 3}}
.pill-txt{{fill:#fff;font-weight:600}}
.wire{{fill:none;stroke:#888;stroke-width:1.6}}
.wire-hi{{fill:none;stroke:#0645ad;stroke-width:2.3}}
.wire-dash{{fill:none;stroke:#0645ad;stroke-width:2.0;stroke-dasharray:6 4}}
text{{font-family:{SANS};font-size:18px}}
.sm{{font-size:15.5px}} .xs{{font-size:13.5px}} .xxs{{font-size:12px}}
.title{{font-size:19.5px;font-weight:600}}
.mono{{font-family:{MONO};font-size:13px}}
@media (prefers-color-scheme: dark){{
  .ink{{fill:#ddd}} .muted{{fill:#aaa}} .accent{{fill:#8ab4f8}}
  .paper{{fill:#111}} .panel{{fill:#1a1a1a;stroke:#444}}
  .card{{fill:#161616;stroke:#555}} .card-hi{{fill:#161616;stroke:#8ab4f8}}
  .card-dash{{fill:#161616;stroke:#8ab4f8}}
  .pill-on{{fill:#8ab4f8;stroke:#8ab4f8}} .pill-dim{{fill:#777;stroke:#777}}
  .pill-drop{{fill:#161616;stroke:#8ab4f8}}
  .pill-rej{{fill:#242424;stroke:#666}}
  .pill-txt{{fill:#111}}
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


def draw_h3_streams():
    """Shows how one HTTP/3 connection splits traffic across bidirectional request
    streams and typed unidirectional control + QPACK streams."""
    w, h = 840, 410
    b = []
    b.append('<text class="ink title" x="20" y="34">How HTTP/3 maps requests and control traffic onto QUIC streams</text>')
    b.append('<text class="muted xs" x="20" y="56">Each request uses its own bidirectional stream; unidirectional streams carry settings and QPACK.</text>')
    b.append('<rect class="panel" x="20" y="74" width="800" height="316" rx="8"/>')

    lanes = [
        ('Bidi #0', 'Request 1', True, [
            (218, 224, 'pill-on', 'pill-txt', 'HEADERS (GET /index.html)'),
            (456, 232, 'card-hi', 'accent', 'DATA (200 OK + HTML)'),
            (702, 98, 'card-hi', 'accent', 'QUIC FIN'),
        ]),
        ('Bidi #4', 'Request 2', True, [
            (218, 224, 'pill-on', 'pill-txt', 'HEADERS (GET /app.js)'),
            (456, 232, 'card-hi', 'accent', 'DATA (200 OK + JS)'),
            (702, 98, 'card-hi', 'accent', 'QUIC FIN'),
        ]),
        ('Uni #2', 'Control (0x00)', False, [
            (218, 126, 'card', 'ink', 'type = 0x00'),
            (358, 176, 'card', 'ink', 'SETTINGS (once)'),
            (548, 252, 'card', 'muted', 'GOAWAY (graceful shutdown)'),
        ]),
        ('Uni #6', 'QPACK Enc (0x02)', False, [
            (218, 126, 'card', 'ink', 'type = 0x02'),
            (358, 212, 'card', 'ink', 'Insert dynamic header #0'),
            (584, 216, 'card', 'ink', 'Insert dynamic header #1'),
        ]),
        ('Uni #10', 'QPACK Dec (0x03)', False, [
            (218, 126, 'card', 'ink', 'type = 0x03'),
            (358, 212, 'card', 'ink', 'Insert Count Increment'),
            (584, 216, 'card', 'ink', 'Section Ack (stream #0)'),
        ]),
    ]

    ly = 94
    for sid, role, is_req, pills in lanes:
        label_cls = 'card-hi' if is_req else 'card'
        sid_cls = 'accent' if is_req else 'ink'
        b.append(f'<rect class="{label_cls}" x="36" y="{ly}" width="164" height="44" rx="6"/>')
        b.append(f'<text class="{sid_cls} mono" style="font-weight:600" x="118" y="{ly+19}" text-anchor="middle">{html.escape(sid)}</text>')
        b.append(f'<text class="muted xxs" x="118" y="{ly+36}" text-anchor="middle">{html.escape(role)}</text>')
        # Lane line behind pills
        b.append(f'<line class="{"wire-hi" if is_req else "wire"}" x1="200" y1="{ly+22}" x2="800" y2="{ly+22}"/>')
        for px, pw, pcls, tcls, ptxt in pills:
            b.append(f'<rect class="{pcls}" x="{px}" y="{ly+5}" width="{pw}" height="34" rx="5"/>')
            b.append(f'<text class="{tcls} xxs" style="font-weight:600" x="{px + pw/2:.1f}" y="{ly+26}" text-anchor="middle">{html.escape(ptxt)}</text>')
        ly += 56

    b.append('<text class="muted xs" x="36" y="378">QUIC handles stream IDs, flow control, and FIN/RESET, so HTTP/3 drops HTTP-level multiplexing.</text>')

    write_svg(
        'h3-streams', w, h,
        'Diagram of five parallel QUIC streams inside one HTTP/3 connection. Bidirectional streams 0 and 4 each carry one HTTP request and response using HEADERS, DATA, and QUIC FIN. Unidirectional stream 2 (type 0x00) carries SETTINGS and GOAWAY; stream 6 (type 0x02) carries QPACK dynamic-table insertions; stream 10 (type 0x03) carries QPACK decoder acknowledgments.',
        b,
    )


def draw_qpack_vs_hpack():
    """Animated 2-step diagram showing why HPACK stalls on out-of-order streams
    and how QPACK avoids blocking with static + confirmed dynamic entries."""
    w, h = 840, 425
    css = '''
    @keyframes qp0 { 0%, 48% { opacity: 1 } 52%, 96% { opacity: 0 } 100% { opacity: 1 } }
    @keyframes qp1 { 0%, 48% { opacity: 0 } 52%, 96% { opacity: 1 } 100% { opacity: 0 } }
    .q0 { animation: qp0 8.0s infinite; }
    .q1 { animation: qp1 8.0s infinite; opacity: 0; }
    @media (prefers-reduced-motion: reduce) {
      .q0 { animation: none; opacity: 1; }
      .q1 { animation: none; opacity: 0; }
    }
    '''

    b = []
    b.append('<text class="ink title" x="20" y="34">Why QPACK replaced HPACK on out-of-order QUIC streams</text>')
    b.append('<text class="muted xs" x="20" y="56">HPACK couples header decoding across streams; QPACK separates dynamic table updates and waits for confirmation.</text>')

    # Top panel: HPACK problem
    b.append('<rect class="panel" x="20" y="74" width="800" height="140" rx="8"/>')
    b.append('<text class="ink sm" style="font-weight:600" x="36" y="100">If HTTP/3 used HPACK: inline table updates reintroduce cross-stream blocking</text>')

    b.append('<rect class="pill-drop" x="36" y="116" width="214" height="44" rx="6"/>')
    b.append('<text class="accent mono" x="143" y="135" text-anchor="middle">Stream #4 (LOST)</text>')
    b.append('<text class="muted xxs" x="143" y="152" text-anchor="middle">inserts dynamic index #62</text>')

    b.append('<rect class="pill-rej" x="272" y="116" width="228" height="44" rx="6"/>')
    b.append('<text class="ink mono" x="386" y="135" text-anchor="middle">Stream #8 (arrives)</text>')
    b.append('<text class="muted xxs" x="386" y="152" text-anchor="middle">references index #62</text>')

    b.append('<line class="wire" x1="500" y1="138" x2="538" y2="138"/>')
    b.append('<rect class="card" x="538" y="114" width="266" height="48" rx="6"/>')
    b.append('<text class="ink xs" style="font-weight:600" x="671" y="134" text-anchor="middle">Decoder STALLED</text>')
    b.append('<text class="muted xxs" x="671" y="152" text-anchor="middle">Index #62 missing until #4 retries</text>')

    b.append('<text class="muted xs" x="36" y="196">TCP hid this because #4 always arrived before #8; on unordered QUIC streams, inline updates stall siblings.</text>')

    # Bottom panel: QPACK (animated 2 steps)
    b.append('<rect class="panel" x="20" y="230" width="800" height="176" rx="8"/>')

    # Step 1
    b.append('<g class="q0">')
    b.append('<text class="accent sm" style="font-weight:600" x="36" y="256">QPACK · Step 1 of 2: Stream #8 decodes immediately without waiting for #4</text>')

    b.append('<rect class="card" x="36" y="274" width="246" height="44" rx="6"/>')
    b.append('<text class="ink mono" x="159" y="293" text-anchor="middle">Uni 0x02 (Encoder)</text>')
    b.append('<text class="muted xxs" x="159" y="310" text-anchor="middle">sends Insert "x-tenant: acme"</text>')

    b.append('<rect class="pill-on" x="304" y="274" width="246" height="44" rx="6"/>')
    b.append('<text class="pill-txt mono" x="427" y="293" text-anchor="middle">Stream #8 (arrives)</text>')
    b.append('<text class="pill-txt xxs" x="427" y="310" text-anchor="middle">uses static table + literal</text>')

    b.append('<line class="wire-hi" x1="550" y1="296" x2="584" y2="296"/>')
    b.append('<rect class="card-hi" x="584" y="272" width="220" height="48" rx="6"/>')
    b.append('<text class="accent xs" style="font-weight:600" x="694" y="292" text-anchor="middle">DECODES NOW ✓</text>')
    b.append('<text class="muted xxs" x="694" y="310" text-anchor="middle">zero dependency on #4</text>')

    b.append('<text class="muted xs" x="36" y="356">Until the new entry is confirmed, Stream #8 avoids referencing it and uses the 99-entry static table.</text>')
    b.append('<text class="muted xs" x="36" y="382">Even if Stream #4 drops in flight, Stream #8 finishes decoding and serves its response right away.</text>')
    b.append('</g>')

    # Step 2
    b.append('<g class="q1">')
    b.append('<text class="accent sm" style="font-weight:600" x="36" y="256">QPACK · Step 2 of 2: Decoder confirms insert → later streams compress safely</text>')

    b.append('<rect class="card-hi" x="36" y="274" width="246" height="44" rx="6"/>')
    b.append('<text class="accent mono" x="159" y="293" text-anchor="middle">Uni 0x03 (Decoder)</text>')
    b.append('<text class="muted xxs" x="159" y="310" text-anchor="middle">← Insert Count Inc (confirmed!)</text>')

    b.append('<rect class="pill-on" x="304" y="274" width="246" height="44" rx="6"/>')
    b.append('<text class="pill-txt mono" x="427" y="293" text-anchor="middle">Stream #12 (later)</text>')
    b.append('<text class="pill-txt xxs" x="427" y="310" text-anchor="middle">references confirmed entry #0</text>')

    b.append('<line class="wire-hi" x1="550" y1="296" x2="584" y2="296"/>')
    b.append('<rect class="card-hi" x="584" y="272" width="220" height="48" rx="6"/>')
    b.append('<text class="accent xs" style="font-weight:600" x="694" y="292" text-anchor="middle">COMPRESSED + SAFE ✓</text>')
    b.append('<text class="muted xxs" x="694" y="310" text-anchor="middle">entry guaranteed present</text>')

    b.append('<text class="muted xs" x="36" y="356">Once confirmed on stream 0x03, later requests reference entry #0 with zero risk of blocking.</text>')
    b.append('<text class="muted xs" x="36" y="382">Peers may also allow a bounded number of speculative references via SETTINGS_QPACK_BLOCKED_STREAMS.</text>')
    b.append('</g>')

    write_svg(
        'qpack-vs-hpack', w, h,
        'Two-part diagram comparing HPACK versus QPACK header compression on QUIC. Top: HPACK updates its dynamic table inline, so losing Stream 4 stalls Stream 8 when Stream 8 references index 62. Bottom, animated: QPACK sends dynamic updates on unidirectional stream 0x02 and lets Stream 8 decode immediately from the 99-entry static table; once stream 0x03 confirms the insert, Stream 12 compresses safely using the confirmed entry.',
        b,
        extra_css=css,
    )


def draw_discovery_fallback():
    """Animated 2-step diagram showing HTTP/3 discovery (DNS HTTPS / Alt-Svc)
    and Happy Eyeballs QUIC-vs-TCP connection racing with seamless fallback."""
    w, h = 840, 390
    css = '''
    @keyframes df0 { 0%, 48% { opacity: 1 } 52%, 96% { opacity: 0 } 100% { opacity: 1 } }
    @keyframes df1 { 0%, 48% { opacity: 0 } 52%, 96% { opacity: 1 } 100% { opacity: 0 } }
    .d0 { animation: df0 8.0s infinite; }
    .d1 { animation: df1 8.0s infinite; opacity: 0; }
    @media (prefers-reduced-motion: reduce) {
      .d0 { animation: none; opacity: 1; }
      .d1 { animation: none; opacity: 0; }
    }
    '''

    b = []
    b.append('<text class="ink title" x="20" y="34">How browsers discover HTTP/3 and fall back to HTTP/2</text>')
    b.append('<text class="muted xs" x="20" y="56">Clients learn HTTP/3 support from DNS HTTPS records or Alt-Svc headers, then race UDP 443 against TCP.</text>')
    b.append('<rect class="panel" x="20" y="74" width="800" height="296" rx="8"/>')

    # Fixed Browser & Origin boxes
    b.append('<rect class="card-hi" x="36" y="138" width="144" height="132" rx="8"/>')
    b.append('<text class="ink sm" style="font-weight:600" x="108" y="198" text-anchor="middle">Browser</text>')
    b.append('<text class="muted xxs" x="108" y="220" text-anchor="middle">h3 + h2 client</text>')

    b.append('<rect class="card-hi" x="660" y="138" width="144" height="132" rx="8"/>')
    b.append('<text class="ink sm" style="font-weight:600" x="732" y="198" text-anchor="middle">Origin / CDN</text>')
    b.append('<text class="muted xxs" x="732" y="220" text-anchor="middle">TCP 443 + UDP 443</text>')

    # Step 1: Discovery
    b.append('<g class="d0">')
    b.append('<text class="accent sm" style="font-weight:600" x="36" y="106">Step 1 of 2 · Discover HTTP/3 via DNS HTTPS record (RFC 9460) or Alt-Svc (RFC 7838)</text>')

    b.append('<line class="wire-hi" x1="180" y1="168" x2="660" y2="168"/>')
    b.append('<rect class="pill-on" x="246" y="150" width="348" height="36" rx="6"/>')
    b.append('<text class="pill-txt mono" x="420" y="173" text-anchor="middle">Fast path: DNS HTTPS → alpn="h3,h2"</text>')

    b.append('<line class="wire" x1="660" y1="236" x2="180" y2="236"/>')
    b.append('<rect class="card" x="234" y="218" width="372" height="36" rx="6"/>')
    b.append('<text class="ink mono" x="420" y="241" text-anchor="middle">Warm-up path: Alt-Svc: h3=":443"; ma=86400</text>')

    b.append('<text class="muted xs" x="36" y="314">A DNS HTTPS record advertises h3 before the first packet leaves, letting the very first visit use HTTP/3.</text>')
    b.append('<text class="muted xs" x="36" y="340">Otherwise, the first visit runs HTTP/2 over TCP and caches the server\'s Alt-Svc header for later.</text>')
    b.append('</g>')

    # Step 2: Racing + Fallback
    b.append('<g class="d1">')
    b.append('<text class="accent sm" style="font-weight:600" x="36" y="106">Step 2 of 2 · Race QUIC (UDP 443) with a short head start; fall back to TCP if blocked</text>')

    b.append('<line class="wire-hi" x1="180" y1="168" x2="660" y2="168"/>')
    b.append('<rect class="pill-on" x="242" y="150" width="356" height="36" rx="6"/>')
    b.append('<text class="pill-txt mono" x="420" y="173" text-anchor="middle">UDP 443 · QUIC Initial (1 RTT) → wins</text>')

    b.append('<line class="wire-dash" x1="180" y1="236" x2="660" y2="236"/>')
    b.append('<rect class="card" x="232" y="218" width="376" height="36" rx="6"/>')
    b.append('<text class="ink mono" x="420" y="241" text-anchor="middle">TCP 443 · HTTP/2 backup (if UDP blocked)</text>')

    b.append('<text class="muted xs" x="36" y="314">On normal networks QUIC connects in 1 RTT and cancels the delayed TCP attempt.</text>')
    b.append('<text class="muted xs" x="36" y="340">If a firewall blocks UDP 443, TCP finishes seamlessly and the browser skips h3 on that network.</text>')
    b.append('</g>')

    write_svg(
        'discovery-fallback', w, h,
        'Animated two-step diagram of HTTP/3 discovery and fallback. Step 1: The browser discovers HTTP/3 either on the first visit through a DNS HTTPS record advertising alpn=h3,h2, or from an Alt-Svc header returned over HTTP/2. Step 2: The browser starts QUIC on UDP 443 with a brief head start over a backup TCP HTTP/2 connection; if UDP 443 is open QUIC wins in one round trip, and if a firewall blocks UDP 443 TCP completes seamlessly.',
        b,
        extra_css=css,
    )


draw_h3_streams()
draw_qpack_vs_hpack()
draw_discovery_fallback()

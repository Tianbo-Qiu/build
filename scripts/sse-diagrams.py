"""Draws the figures in content/networking/sse:
flow.svg, wire-format.svg, and transport-proxies.svg.

Usage: python3 scripts/sse-diagrams.py content/networking/sse

Plain SVG in the site's greys and link blue (#0645ad / #8ab4f8), with
dark-mode styles.
"""
import html
import os
import sys
import xml.etree.ElementTree as ET

out = sys.argv[1] if len(sys.argv) > 1 else 'content/networking/sse'
os.makedirs(out, exist_ok=True)

MONO = '"JetBrains Mono",Menlo,Consolas,monospace'
SANS = '"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif'

BASE_STYLE = f'''
.ink{{fill:#222}} .muted{{fill:#666}} .accent{{fill:#0645ad}}
.paper{{fill:#fff}} .band{{fill:#f7f7f7}} .band-hi{{fill:#f2f6fc}}
.band-hi-box{{fill:#f2f6fc;stroke:#0645ad;stroke-width:1.2}}
.band-hi-dash{{fill:#f2f6fc;stroke:#0645ad;stroke-width:1.1;stroke-dasharray:4 3}}
.panel{{fill:#f6f6f6;stroke:#ccc;stroke-width:1.3}}
.panel-hi{{fill:#f2f6fc;stroke:#0645ad;stroke-width:1.5}}
.card{{fill:#fff;stroke:#bbb;stroke-width:1.3}}
.card-hi{{fill:#fff;stroke:#0645ad;stroke-width:1.7}}
.card-dash{{fill:#fff;stroke:#999;stroke-width:1.2;stroke-dasharray:5 4}}
.box-hi{{fill:#dce8fb;stroke:#0645ad;stroke-width:1.3}}
.pill-hi{{fill:#0645ad}} .pill-sub{{fill:#eee;stroke:#bbb;stroke-width:1.1}}
.line{{fill:none;stroke:#666;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.line-hi{{fill:none;stroke:#0645ad;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}}
.line-dash{{fill:none;stroke:#0645ad;stroke-width:1.6;stroke-dasharray:5 4;stroke-linecap:round}}
.wall{{fill:none;stroke:#999;stroke-width:1.3;stroke-dasharray:6 4}}
.arrow{{fill:#666}} .arrow-hi{{fill:#0645ad}}
text{{font-family:{SANS};font-size:14px}}
.title{{font-size:19.5px;font-weight:600}}
.subtitle{{font-size:13.5px}}
.sec{{font-size:11.5px;font-weight:600;letter-spacing:0.05em}}
.hdr{{font-size:14.5px;font-weight:600}}
.node-t{{font-size:13.5px;font-weight:600}}
.node-s{{font-size:12px}}
.mono{{font-family:{MONO};font-size:11.6px}}
.mono-sm{{font-family:{MONO};font-size:10.8px}}
.step-num{{font-family:{MONO};font-size:11.5px;font-weight:700;fill:#fff}}
@media (prefers-color-scheme: dark){{
  .ink{{fill:#ddd}} .muted{{fill:#aaa}} .accent{{fill:#8ab4f8}}
  .paper{{fill:#111}} .band{{fill:#181818}} .band-hi{{fill:#151d2b}}
  .band-hi-box{{fill:#151d2b;stroke:#8ab4f8}}
  .band-hi-dash{{fill:#151d2b;stroke:#8ab4f8}}
  .panel{{fill:#1a1a1a;stroke:#444}}
  .panel-hi{{fill:#151d2b;stroke:#8ab4f8}}
  .card{{fill:#161616;stroke:#555}} .card-hi{{fill:#161616;stroke:#8ab4f8}}
  .card-dash{{fill:#161616;stroke:#666}}
  .box-hi{{fill:#1a2b49;stroke:#8ab4f8}}
  .pill-hi{{fill:#8ab4f8}} .pill-sub{{fill:#222;stroke:#555}}
  .line{{stroke:#aaa}} .line-hi{{stroke:#8ab4f8}} .line-dash{{stroke:#8ab4f8}}
  .wall{{stroke:#555}}
  .arrow{{fill:#aaa}} .arrow-hi{{fill:#8ab4f8}}
  .step-num{{fill:#111}}
}}
'''


def esc(s):
    return html.escape(s)


def write_svg(name, w, h, label, body):
    doc = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" role="img" aria-label="{esc(label)}">',
        f'<style>{BASE_STYLE}</style>',
        *body,
        '</svg>',
    ]
    svg_text = '\n'.join(doc) + '\n'
    ET.fromstring(svg_text)
    path = os.path.join(out, f'{name}.svg')
    with open(path, 'w') as f:
        f.write(svg_text)
    print(f'wrote {path} ({w}x{h})')


def arrow_head(x, y, direction='right', cls='arrow'):
    if direction == 'down':
        pts = f'{x - 5},{y - 8} {x + 5},{y - 8} {x},{y}'
    elif direction == 'up':
        pts = f'{x - 5},{y + 8} {x + 5},{y + 8} {x},{y}'
    elif direction == 'right':
        pts = f'{x - 8},{y - 5} {x - 8},{y + 5} {x},{y}'
    else:
        pts = f'{x + 8},{y - 5} {x + 8},{y + 5} {x},{y}'
    return f'<polygon class="{cls}" points="{pts}"/>'


def step_badge(cx, cy, num):
    return (
        f'<circle class="pill-hi" cx="{cx}" cy="{cy}" r="10.5"/>'
        f'<text class="step-num" x="{cx}" y="{cy + 4}" text-anchor="middle">{num}</text>'
    )


def draw_flow():
    """Five-step lifecycle of an SSE connection: request, open 200 stream,
    incremental events + heartbeat, disconnect + retry wait, Last-Event-ID resume."""
    w, h = 860, 506
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">Server-Sent Events: one open HTTP response and automatic resume</text>')
    b.append('<text class="muted subtitle" x="20" y="54">One HTTP GET opens a server-to-client text stream; on drops, the client reconnects with Last-Event-ID.</text>')

    # Outer frame
    b.append('<rect class="panel" x="20" y="70" width="820" height="420" rx="8"/>')

    # Actor headers
    cx, sx = 140, 720
    b.append('<rect class="card" x="48" y="86" width="184" height="44" rx="6"/>')
    b.append('<text class="ink node-t" x="140" y="106" text-anchor="middle">Client (EventSource)</text>')
    b.append('<text class="muted mono-sm" x="140" y="122" text-anchor="middle">readyState: 0 → 1</text>')

    b.append('<rect class="card" x="628" y="86" width="184" height="44" rx="6"/>')
    b.append('<text class="ink node-t" x="720" y="106" text-anchor="middle">HTTP Server</text>')
    b.append('<text class="muted mono-sm" x="720" y="122" text-anchor="middle">GET /events</text>')

    # Lifelines
    b.append(f'<line class="wall" x1="{cx}" y1="130" x2="{cx}" y2="474"/>')
    b.append(f'<line class="wall" x1="{sx}" y1="130" x2="{sx}" y2="474"/>')

    # Step 1: GET /events (Client -> Server)
    y1 = 166
    b.append(step_badge(cx - 28, y1, '1'))
    b.append(f'<line class="line" x1="{cx}" y1="{y1}" x2="{sx - 2}" y2="{y1}"/>')
    b.append(arrow_head(sx, y1, 'right', 'arrow'))
    b.append(f'<text class="ink mono" x="430" y="{y1 - 8}" text-anchor="middle">GET /events · Accept: text/event-stream (cache: no-store)</text>')

    # Step 2: 200 OK open response (Server -> Client)
    y2 = 208
    b.append(step_badge(sx + 28, y2, '2'))
    b.append(f'<line class="line-hi" x1="{sx}" y1="{y2}" x2="{cx + 2}" y2="{y2}"/>')
    b.append(arrow_head(cx, y2, 'left', 'arrow-hi'))
    b.append(f'<text class="accent mono" x="430" y="{y2 - 8}" text-anchor="middle">200 OK · Content-Type: text/event-stream · Cache-Control: no-cache</text>')

    # Step 3: Streamed events + keepalive (Server -> Client)
    b.append('<rect class="band-hi-dash" x="156" y="226" width="548" height="106" rx="6"/>')
    b.append(step_badge(sx + 28, 279, '3'))

    rows = [
        (250, 'id: 41   data: {"price": 182.40}  + blank line', True),
        (281, ': keepalive  (comment line — refreshes proxy/NAT idle timers)', False),
        (312, 'id: 42   event: tick   data: {"price": 182.55}  + blank line', True),
    ]
    for ry, txt, hi in rows:
        lcls = 'line-hi' if hi else 'line'
        acls = 'arrow-hi' if hi else 'arrow'
        tcls = 'accent mono-sm' if hi else 'muted mono-sm'
        b.append(f'<line class="{lcls}" x1="{sx}" y1="{ry}" x2="{cx + 2}" y2="{ry}"/>')
        b.append(arrow_head(cx, ry, 'left', acls))
        b.append(f'<text class="{tcls}" x="430" y="{ry - 6}" text-anchor="middle">{esc(txt)}</text>')

    # Connection drop divider
    b.append('<rect class="card-dash" x="156" y="346" width="548" height="28" rx="5"/>')
    b.append('<text class="muted node-s" x="430" y="364" text-anchor="middle">Connection drops (EOF or timeout) → readyState = 0 · wait retry (3,000 ms)</text>')

    # Step 4: Reconnect with Last-Event-ID (Client -> Server)
    y4 = 408
    b.append(step_badge(cx - 28, y4, '4'))
    b.append(f'<line class="line-hi" x1="{cx}" y1="{y4}" x2="{sx - 2}" y2="{y4}"/>')
    b.append(arrow_head(sx, y4, 'right', 'arrow-hi'))
    b.append(f'<text class="accent mono" x="430" y="{y4 - 8}" text-anchor="middle">GET /events · Last-Event-ID: 42</text>')

    # Step 5: Replay from 43 (Server -> Client)
    y5 = 452
    b.append(step_badge(sx + 28, y5, '5'))
    b.append(f'<line class="line-hi" x1="{sx}" y1="{y5}" x2="{cx + 2}" y2="{y5}"/>')
    b.append(arrow_head(cx, y5, 'left', 'arrow-hi'))
    b.append(f'<text class="accent mono" x="430" y="{y5 - 8}" text-anchor="middle">200 OK · replays id: 43, id: 44, …</text>')

    write_svg(
        'flow', w, h,
        'Five-step sequence diagram of Server-Sent Events between Client (EventSource) and HTTP Server. Step 1: Client sends GET /events with Accept text/event-stream and no-store cache mode. Step 2: Server responds 200 OK with Content-Type text/event-stream and Cache-Control no-cache, holding the response open. Step 3: Server flushes event 41, a colon keepalive comment, and named event 42 separated by blank lines. After a connection drop, the client waits retry milliseconds. Step 4: Client automatically sends GET /events with Last-Event-ID 42. Step 5: Server replies 200 OK and replays events from id 43 onward.',
        b,
    )


def draw_wire_format():
    """Maps raw UTF-8 text/event-stream bytes on the left to parsed client events
    and state updates on the right."""
    w, h = 860, 474
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">How text/event-stream bytes parse into client events</text>')
    b.append('<text class="muted subtitle" x="20" y="54">Each block is plain UTF-8 lines of field: value; a blank line dispatches the buffered event and resets it.</text>')

    # Left column header & Right column header
    b.append('<rect class="panel" x="20" y="72" width="388" height="332" rx="8"/>')
    b.append('<text class="muted sec" x="36" y="94">RAW UTF-8 RESPONSE BODY (ON THE WIRE)</text>')

    b.append('<rect class="panel" x="452" y="72" width="388" height="332" rx="8"/>')
    b.append('<text class="muted sec" x="468" y="94">PARSED CLIENT STATE &amp; DISPATCHED EVENT</text>')

    # Block 1: Comment (y=108..172)
    b.append('<rect class="card" x="34" y="108" width="360" height="62" rx="6"/>')
    b.append('<text class="muted mono" x="48" y="132">: keepalive</text>')
    b.append('<text class="muted mono-sm" x="48" y="154">(ends at newline; blank line optional)</text>')

    b.append('<line class="line" x1="394" y1="139" x2="464" y2="139"/>')
    b.append(arrow_head(466, 139, 'right', 'arrow'))

    b.append('<rect class="card" x="466" y="108" width="360" height="62" rx="6"/>')
    b.append('<text class="ink node-t" x="480" y="131">Comment line — ignored</text>')
    b.append('<text class="muted node-s" x="480" y="152">No event fired; traffic resets proxy idle timers.</text>')

    # Block 2: retry + default message (y=184..264)
    b.append('<rect class="card" x="34" y="184" width="360" height="78" rx="6"/>')
    b.append('<text class="ink mono" x="48" y="206"><tspan class="accent">retry:</tspan> 3000</text>')
    b.append('<text class="ink mono" x="48" y="226"><tspan class="accent">data:</tspan> hello</text>')
    b.append('<text class="accent mono-sm" x="48" y="248">(blank line → dispatch)</text>')

    b.append('<line class="line-hi" x1="394" y1="223" x2="464" y2="223"/>')
    b.append(arrow_head(466, 223, 'right', 'arrow-hi'))

    b.append('<rect class="card-hi" x="466" y="184" width="360" height="78" rx="6"/>')
    b.append('<text class="ink node-t" x="480" y="206">Default message event</text>')
    b.append('<text class="accent mono-sm" x="480" y="226">type = "message" · data = "hello"</text>')
    b.append('<text class="muted node-s" x="480" y="248">Reconnect delay updated to 3,000 ms.</text>')

    # Block 3: id + named event + multi-line data (y=276..390)
    b.append('<rect class="card-hi" x="34" y="276" width="360" height="114" rx="6"/>')
    b.append('<text class="ink mono" x="48" y="298"><tspan class="accent">id:</tspan> 42</text>')
    b.append('<text class="ink mono" x="48" y="317"><tspan class="accent">event:</tspan> tick</text>')
    b.append('<text class="ink mono" x="48" y="336"><tspan class="accent">data:</tspan> {"sym":"AAPL",</text>')
    b.append('<text class="ink mono" x="48" y="355"><tspan class="accent">data:</tspan>  "px":182.55}</text>')
    b.append('<text class="accent mono-sm" x="48" y="376">(blank line → dispatch)</text>')

    b.append('<line class="line-hi" x1="394" y1="333" x2="464" y2="333"/>')
    b.append(arrow_head(466, 333, 'right', 'arrow-hi'))

    b.append('<rect class="card-hi" x="466" y="276" width="360" height="114" rx="6"/>')
    b.append('<text class="ink node-t" x="480" y="298">Named event ("tick")</text>')
    b.append('<text class="accent mono-sm" x="480" y="318">lastEventId = "42" (persists across events)</text>')
    b.append('<text class="ink mono-sm" x="480" y="338">data = "{\"sym\":\"AAPL\",\\n \"px\":182.55}"</text>')
    b.append('<text class="muted node-s" x="480" y="359">Lines join with \\n; one space after ":" is stripped.</text>')
    b.append('<text class="muted node-s" x="480" y="377">Dispatched to addEventListener("tick", …).</text>')

    # Footer rule strip
    b.append('<rect class="band-hi-box" x="20" y="418" width="820" height="40" rx="6"/>')
    b.append('<text class="ink node-s" x="430" y="443" text-anchor="middle">A blank line (\\n\\n, \\r\\n\\r\\n, or \\r\\r) dispatches the event; EOF without a trailing blank line discards buffered fields.</text>')

    write_svg(
        'wire-format', w, h,
        'Two-column diagram mapping raw UTF-8 text/event-stream lines to parsed client events. Top row: a colon keepalive comment line followed by a blank line is ignored and refreshes proxy idle timers. Middle row: retry 3000 and data hello followed by a blank line updates reconnect delay to 3,000 ms and dispatches a default message event. Bottom row: id 42, event tick, and two data lines followed by a blank line set lastEventId to 42, join the two data lines with a newline while stripping only one leading space after the colon, and dispatch a named tick event. Footer notes that EOF without a blank line discards buffered fields.',
        b,
    )


def draw_transport_proxies():
    """Two-part diagram: (top) HTTP/1.1 6-connection origin cap vs HTTP/2 & HTTP/3
    multiplexed streams; (bottom) reverse-proxy buffering vs unbuffered streaming."""
    w, h = 860, 488
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">HTTP versions and reverse-proxy buffering</text>')
    b.append('<text class="muted subtitle" x="20" y="54">HTTP/2 and HTTP/3 remove the 6-tab HTTP/1.1 limit; proxies must disable buffering so events arrive live.</text>')

    # ── Top panel: HTTP/1.1 vs HTTP/2 & HTTP/3 ──────────────────────────────
    b.append('<rect class="panel" x="20" y="72" width="820" height="190" rx="8"/>')
    b.append('<text class="muted sec" x="36" y="94">1. CONNECTION LIMITS ACROSS BROWSER TABS (SAME ORIGIN)</text>')

    # Left card: HTTP/1.1
    b.append('<rect class="card" x="36" y="106" width="380" height="142" rx="6"/>')
    b.append('<text class="ink hdr" x="50" y="129">HTTP/1.1 (Transfer-Encoding: chunked)</text>')
    b.append('<text class="muted node-s" x="50" y="149">Browser cap: 6 TCP connections per origin across tabs</text>')

    # 6 small occupied slot pills + 7th blocked pill
    for i in range(6):
        px = 50 + i * 48
        b.append(f'<rect class="pill-sub" x="{px}" y="162" width="42" height="28" rx="4"/>')
        b.append(f'<text class="ink mono-sm" x="{px + 21}" y="180" text-anchor="middle">SSE {i + 1}</text>')
    b.append('<rect class="card-dash" x="342" y="162" width="60" height="28" rx="4"/>')
    b.append('<text class="muted mono-sm" x="372" y="180" text-anchor="middle">WAIT</text>')
    b.append('<text class="muted node-s" x="50" y="212">6 open SSE tabs exhaust the origin pool; a 7th tab or</text>')
    b.append('<text class="muted node-s" x="50" y="230">API request to the same host stalls until one closes.</text>')

    # Right card: HTTP/2 and HTTP/3
    b.append('<rect class="card-hi" x="436" y="106" width="388" height="142" rx="6"/>')
    b.append('<text class="accent hdr" x="450" y="129">HTTP/2 &amp; HTTP/3 (multiplexed DATA streams)</text>')
    b.append('<text class="muted node-s" x="450" y="149">1 connection carries many SSE + API streams at once</text>')

    stream_pills = [
        (450, 68, 'box-hi', 'accent', 'SSE A'),
        (526, 68, 'box-hi', 'accent', 'SSE B'),
        (602, 68, 'box-hi', 'accent', 'SSE C'),
        (678, 66, 'pill-sub', 'ink', 'GET'),
        (752, 58, 'pill-sub', 'ink', '… 100'),
    ]
    for px, pw, pcls, tcls, txt in stream_pills:
        b.append(f'<rect class="{pcls}" x="{px}" y="162" width="{pw}" height="28" rx="4"/>')
        b.append(f'<text class="{tcls} mono-sm" x="{px + pw / 2:.1f}" y="180" text-anchor="middle">{esc(txt)}</text>')
    b.append('<text class="muted node-s" x="450" y="212">Bounded by HTTP/2 MAX_CONCURRENT_STREAMS</text>')
    b.append('<text class="muted node-s" x="450" y="230">or QUIC max streams (often 100+). No chunking.</text>')

    # ── Bottom panel: Proxy buffering ───────────────────────────────────────
    b.append('<rect class="panel-hi" x="20" y="278" width="820" height="194" rx="8"/>')
    b.append('<text class="muted sec" x="36" y="300">2. REVERSE-PROXY BUFFERING AND IDLE TIMEOUTS</text>')

    # Row A: Buffered (broken latency)
    yA = 314
    b.append(f'<rect class="card" x="36" y="{yA}" width="174" height="58" rx="6"/>')
    b.append(f'<text class="ink node-t" x="123" y="{yA + 23}" text-anchor="middle">App server</text>')
    b.append(f'<text class="muted mono-sm" x="123" y="{yA + 42}" text-anchor="middle">Flush() every 1 s</text>')

    b.append(f'<line class="line" x1="210" y1="{yA + 29}" x2="262" y2="{yA + 29}"/>')
    b.append(arrow_head(264, yA + 29, 'right', 'arrow'))

    b.append(f'<rect class="card-dash" x="264" y="{yA}" width="320" height="58" rx="6"/>')
    b.append(f'<text class="ink node-t" x="424" y="{yA + 23}" text-anchor="middle">Proxy (default buffering / gzip on)</text>')
    b.append(f'<text class="muted node-s" x="424" y="{yA + 42}" text-anchor="middle">Holds small events until 4–8 KiB buffer fills</text>')

    b.append(f'<line class="wall" x1="584" y1="{yA + 29}" x2="636" y2="{yA + 29}"/>')
    b.append(arrow_head(638, yA + 29, 'right', 'arrow'))

    b.append(f'<rect class="card" x="638" y="{yA}" width="186" height="58" rx="6"/>')
    b.append(f'<text class="ink node-t" x="731" y="{yA + 23}" text-anchor="middle">Client stalls</text>')
    b.append(f'<text class="muted node-s" x="731" y="{yA + 42}" text-anchor="middle">Receives delayed bursts</text>')

    # Row B: Unbuffered streaming (blue highlight)
    yB = 388
    b.append(f'<rect class="card-hi" x="36" y="{yB}" width="174" height="68" rx="6"/>')
    b.append(f'<text class="ink node-t" x="123" y="{yB + 22}" text-anchor="middle">App server</text>')
    b.append(f'<text class="accent mono-sm" x="123" y="{yB + 40}" text-anchor="middle">X-Accel-Buffering: no</text>')
    b.append(f'<text class="muted mono-sm" x="123" y="{yB + 56}" text-anchor="middle">Flush() + : keepalive</text>')

    b.append(f'<line class="line-hi" x1="210" y1="{yB + 34}" x2="262" y2="{yB + 34}"/>')
    b.append(arrow_head(264, yB + 34, 'right', 'arrow-hi'))

    b.append(f'<rect class="card-hi" x="264" y="{yB}" width="320" height="68" rx="6"/>')
    b.append(f'<text class="accent node-t" x="424" y="{yB + 22}" text-anchor="middle">Proxy (buffering off, no gzip)</text>')
    b.append(f'<text class="muted node-s" x="424" y="{yB + 41}" text-anchor="middle">Forwards each chunk immediately; heartbeats</text>')
    b.append(f'<text class="muted node-s" x="424" y="{yB + 58}" text-anchor="middle">keep 60 s read / ALB idle timeouts alive</text>')

    b.append(f'<line class="line-hi" x1="584" y1="{yB + 34}" x2="636" y2="{yB + 34}"/>')
    b.append(arrow_head(638, yB + 34, 'right', 'arrow-hi'))

    b.append(f'<rect class="card-hi" x="638" y="{yB}" width="186" height="68" rx="6"/>')
    b.append(f'<text class="accent node-t" x="731" y="{yB + 26}" text-anchor="middle">Client receives live</text>')
    b.append(f'<text class="muted node-s" x="731" y="{yB + 46}" text-anchor="middle">Events arrive as flushed</text>')

    write_svg(
        'transport-proxies', w, h,
        'Two-part diagram of HTTP versions and reverse-proxy buffering for SSE. Top panel compares HTTP/1.1, where browsers limit an origin to 6 TCP connections across tabs so 6 open SSE tabs block further requests, against HTTP/2 and HTTP/3, which multiplex many SSE and normal streams on one connection up to HTTP/2 SETTINGS_MAX_CONCURRENT_STREAMS or QUIC bidirectional stream limits (often 100 or more). Bottom panel compares a proxy with default buffering or gzip enabled, which holds small flushed events until a 4 to 8 KiB buffer fills and delivers delayed bursts, against a proxy with buffering disabled via X-Accel-Buffering no and periodic colon keepalive comments, which forwards each event live and prevents idle timeouts.',
        b,
    )


if __name__ == '__main__':
    draw_flow()
    draw_wire_format()
    draw_transport_proxies()

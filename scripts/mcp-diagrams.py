"""Draws the figures in content/ai/agentic/mcp:
architecture.svg, stateless-flow.svg, and trust-boundaries.svg.

Usage: python3 scripts/mcp-diagrams.py content/ai/agentic/mcp

Plain SVG in the site's greys and link blue (#0645ad / #8ab4f8), with
dark-mode styles.
"""
import html
import os
import sys
import xml.etree.ElementTree as ET

out = sys.argv[1] if len(sys.argv) > 1 else 'content/ai/agentic/mcp'
os.makedirs(out, exist_ok=True)

MONO = '"JetBrains Mono",Menlo,Consolas,monospace'
SANS = '"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif'

BASE_STYLE = f'''
.ink{{fill:#222}} .muted{{fill:#666}} .accent{{fill:#0645ad}}
.paper{{fill:#fff}} .band{{fill:#f7f7f7}} .band-hi{{fill:#f2f6fc}}
.panel{{fill:#f6f6f6;stroke:#ccc;stroke-width:1.3}}
.panel-hi{{fill:#f2f6fc;stroke:#0645ad;stroke-width:1.5}}
.card{{fill:#fff;stroke:#bbb;stroke-width:1.3}}
.card-hi{{fill:#fff;stroke:#0645ad;stroke-width:1.8}}
.card-dash{{fill:#fff;stroke:#999;stroke-width:1.2;stroke-dasharray:5 4}}
.box-hi{{fill:#dce8fb;stroke:#0645ad;stroke-width:1.4}}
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
.mono{{font-family:{MONO};font-size:11.4px}}
.mono-sm{{font-family:{MONO};font-size:10.5px}}
.step-num{{font-family:{MONO};font-size:11.5px;font-weight:700;fill:#fff}}
@media (prefers-color-scheme: dark){{
  .ink{{fill:#ddd}} .muted{{fill:#aaa}} .accent{{fill:#8ab4f8}}
  .paper{{fill:#111}} .band{{fill:#181818}} .band-hi{{fill:#151d2b}}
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


def build_architecture_svg():
    """Zero-crossing Host / Clients / Servers figure with numbered steps 1-4."""
    w, h = 860, 494
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">Model Context Protocol: host, clients, and servers</text>')
    b.append('<text class="muted subtitle" x="20" y="54">The host owns the LLM loop and user consent; each client connects 1:1 to a server over JSON-RPC 2.0.</text>')

    # Host container (left: x=20..356)
    b.append('<rect class="panel" x="20" y="72" width="336" height="402" rx="8"/>')
    b.append('<text class="muted sec" x="34" y="94">HOST APPLICATION (CHAT APP OR AGENT)</text>')

    # Orchestrator + LLM (top inside host: x=46..342)
    b.append('<rect class="card-hi" x="46" y="106" width="296" height="106" rx="6"/>')
    b.append('<text class="ink hdr" x="58" y="129">Orchestrator, consent &amp; LLM</text>')
    b.append('<text class="muted node-s" x="58" y="149">Sends prompt + tool schemas to LLM</text>')
    b.append('<text class="muted node-s" x="58" y="168">Asks user before side-effecting calls</text>')
    b.append('<text class="accent mono" x="58" y="194">LLM emits: items_sold("2026-05")</text>')
    b.append(step_badge(324, 126, '2'))

    # Client 1 (middle inside host: x=46..342)
    b.append('<rect class="card" x="46" y="236" width="296" height="100" rx="6"/>')
    b.append('<text class="ink node-t" x="58" y="259">MCP Client 1 (local)</text>')
    b.append('<text class="muted node-s" x="58" y="279">Spawns local server as child process</text>')
    b.append('<text class="muted mono-sm" x="58" y="302">stdio · newline JSON-RPC · env auth</text>')
    b.append('<text class="muted mono-sm" x="58" y="320">1 client instance : 1 server</text>')

    # Client 2 (bottom inside host: x=46..342)
    b.append('<rect class="card-hi" x="46" y="358" width="296" height="100" rx="6"/>')
    b.append('<text class="ink node-t" x="58" y="381">MCP Client 2 (remote)</text>')
    b.append('<text class="muted node-s" x="58" y="401">Calls remote service over HTTPS</text>')
    b.append('<text class="accent mono-sm" x="58" y="424">Streamable HTTP · POST /mcp + SSE</text>')
    b.append('<text class="muted mono-sm" x="58" y="442">OAuth 2.1 Bearer · RFC 8707 audience</text>')

    # Internal host connectors (zero crossing: straight center to Client 1, left rail x=33 to Client 2)
    b.append('<line class="line" x1="194" y1="212" x2="194" y2="234"/>')
    b.append(arrow_head(194, 236, 'down', 'arrow'))
    b.append('<path class="line-hi" d="M 46 164 L 33 164 L 33 408 L 44 408"/>')
    b.append(arrow_head(46, 408, 'right', 'arrow-hi'))

    # Top-right callout: M x N -> M + N (x=584..840)
    b.append('<rect class="band" x="584" y="72" width="256" height="114" rx="8"/>')
    b.append('<text class="muted sec" x="598" y="94">WHY ONE PROTOCOL?</text>')
    b.append('<text class="ink node-t" x="598" y="116">M apps × N tools  →  M + N</text>')
    b.append('<text class="muted node-s" x="598" y="136">Any MCP host talks to any MCP</text>')
    b.append('<text class="muted node-s" x="598" y="153">server without custom glue code.</text>')
    b.append('<text class="muted node-s" x="598" y="172">Servers never hold LLM API keys.</text>')

    # Local MCP Server (aligned with Client 1: x=584..840, y=210..338)
    b.append('<rect class="panel" x="584" y="210" width="256" height="128" rx="8"/>')
    b.append('<text class="muted sec" x="598" y="230">LOCAL MCP SERVER (STDIO)</text>')
    b.append('<rect class="card" x="596" y="240" width="232" height="86" rx="6"/>')
    b.append('<text class="ink node-t" x="608" y="261">Files &amp; Git server</text>')
    b.append('<text class="muted node-s" x="608" y="280">Tools: read_file, git_diff</text>')
    b.append('<text class="muted node-s" x="608" y="297">Resources: file:///repo/...</text>')
    b.append('<text class="muted mono-sm" x="608" y="315">Prompts: /review_diff</text>')

    # Remote MCP Server (aligned with Client 2: x=584..840, y=350..478)
    b.append('<rect class="panel-hi" x="584" y="350" width="256" height="128" rx="8"/>')
    b.append('<text class="accent sec" x="598" y="370">REMOTE MCP SERVER (HTTP)</text>')
    b.append('<rect class="card-hi" x="596" y="380" width="232" height="86" rx="6"/>')
    b.append('<text class="ink node-t" x="608" y="401">Sales database server</text>')
    b.append('<text class="muted node-s" x="608" y="420">Tools: items_sold, top_skus</text>')
    b.append('<text class="muted node-s" x="608" y="437">Resources: db://sales/schema</text>')
    b.append('<text class="accent mono-sm" x="608" y="455">stateless behind load balancer</text>')

    # Horizontal arrows: Client 1 <-> Local Server (x=342..584)
    b.append('<line class="line" x1="342" y1="266" x2="576" y2="266"/>')
    b.append(arrow_head(584, 266, 'right', 'arrow'))
    b.append(step_badge(376, 250, '1'))
    b.append('<text class="ink mono-sm" x="392" y="254">server/discover, tools/list</text>')

    b.append('<line class="line" x1="584" y1="306" x2="350" y2="306"/>')
    b.append(arrow_head(342, 306, 'left', 'arrow'))
    b.append('<text class="muted mono-sm" x="470" y="322" text-anchor="middle">capabilities &amp; JSON schemas</text>')

    # Horizontal arrows: Client 2 <-> Remote Server (x=342..584)
    b.append('<line class="line-hi" x1="342" y1="386" x2="576" y2="386"/>')
    b.append(arrow_head(584, 386, 'right', 'arrow-hi'))
    b.append(step_badge(376, 370, '3'))
    b.append('<text class="accent mono-sm" x="392" y="374">tools/call ("items_sold")</text>')

    b.append('<line class="line-hi" x1="584" y1="432" x2="350" y2="432"/>')
    b.append(arrow_head(342, 432, 'left', 'arrow-hi'))
    b.append(step_badge(376, 448, '4'))
    b.append('<text class="accent mono-sm" x="392" y="452">result: {items_sold: 11}</text>')

    write_svg(
        'architecture', w, h,
        'Architecture diagram of Model Context Protocol showing a Host application with Orchestrator/LLM and two MCP Clients connecting to a local stdio MCP Server and a remote Streamable HTTP MCP Server across steps 1 to 4.',
        b,
    )


def build_stateless_flow_svg():
    """Shows the 2026-07-28 stateless request/response core and Multi Round-Trip
    Request (MRTR) elicitation flow across two load-balanced server instances."""
    w, h = 860, 504
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">Stateless core and Multi Round-Trip Requests (2026-07-28)</text>')
    b.append('<text class="muted subtitle" x="20" y="54">Every request carries its own metadata and opaque requestState, so any backend replica can resume.</text>')

    # Column headers
    b.append('<rect class="card" x="20" y="74" width="214" height="50" rx="6"/>')
    b.append('<text class="ink hdr" x="127" y="96" text-anchor="middle">MCP Client (in Host)</text>')
    b.append('<text class="muted node-s" x="127" y="114" text-anchor="middle">Holds user UI &amp; retry loop</text>')

    b.append('<rect class="card-hi" x="332" y="74" width="160" height="50" rx="6"/>')
    b.append('<text class="ink hdr" x="412" y="96" text-anchor="middle">API Gateway / LB</text>')
    b.append('<text class="accent mono-sm" x="412" y="114" text-anchor="middle">reads Mcp-Method</text>')

    b.append('<rect class="panel" x="542" y="74" width="298" height="408" rx="8"/>')
    b.append('<text class="muted sec" x="556" y="95">STATELESS SERVER POOL</text>')

    # Vertical lifelines (drawn before boxes/arrows so Step 3 masks Client lifeline cleanly)
    b.append('<line class="wall" x1="127" y1="124" x2="127" y2="478"/>')
    b.append('<line class="wall" x1="412" y1="124" x2="412" y2="478"/>')

    # Instance A (top: x=556..826, width=270)
    b.append('<rect class="card" x="556" y="108" width="270" height="152" rx="6"/>')
    b.append('<text class="ink hdr" x="570" y="131">Server Replica A</text>')
    b.append('<text class="muted node-s" x="570" y="151">1. Reads _meta version &amp; capabilities</text>')
    b.append('<text class="muted node-s" x="570" y="170">2. Sees missing confirmation for booking</text>')
    b.append('<text class="muted node-s" x="570" y="189">3. Packs progress into requestState</text>')
    b.append('<text class="accent mono-sm" x="570" y="214">returns resultType: "input_required"</text>')
    b.append('<text class="muted mono-sm" x="570" y="233">holds zero in-memory session state</text>')

    # Instance B (bottom: x=556..826, width=270)
    b.append('<rect class="card-hi" x="556" y="308" width="270" height="156" rx="6"/>')
    b.append('<text class="ink hdr" x="570" y="331">Server Replica B</text>')
    b.append('<text class="muted node-s" x="570" y="351">1. Never saw Round Trip 1</text>')
    b.append('<text class="muted node-s" x="570" y="370">2. Decodes echoed requestState token</text>')
    b.append('<text class="muted node-s" x="570" y="389">3. Applies user inputResponses &amp; runs</text>')
    b.append('<text class="accent mono-sm" x="570" y="414">returns resultType: "complete"</text>')
    b.append('<text class="muted mono-sm" x="570" y="433">plain JSON or request-scoped SSE</text>')

    # Step 1: Round Trip 1 POST /mcp -> LB -> Replica A (y=160)
    b.append('<line class="line-hi" x1="127" y1="160" x2="404" y2="160"/>')
    b.append(arrow_head(412, 160, 'right', 'arrow-hi'))
    b.append('<line class="line-hi" x1="412" y1="160" x2="548" y2="160"/>')
    b.append(arrow_head(556, 160, 'right', 'arrow-hi'))
    b.append(step_badge(146, 144, '1'))
    b.append('<text class="accent mono-sm" x="163" y="148">POST /mcp · Mcp-Method: tools/call</text>')
    b.append('<text class="muted mono-sm" x="140" y="177">_meta: {protocolVersion: "2026-07-28"}</text>')

    # Step 2: Response input_required <- Replica A (y=224)
    b.append('<line class="line" x1="556" y1="224" x2="135" y2="224"/>')
    b.append(arrow_head(127, 224, 'left', 'arrow'))
    b.append(step_badge(146, 208, '2'))
    b.append('<text class="ink mono-sm" x="163" y="212">resultType: "input_required"</text>')
    b.append('<text class="accent mono-sm" x="140" y="241">inputRequests + requestState: "eyJ..."</text>')

    # Step 3: Client-side user elicitation box (y=260..324)
    b.append('<rect class="box-hi" x="28" y="260" width="240" height="64" rx="6"/>')
    b.append(step_badge(48, 282, '3'))
    b.append('<text class="ink node-t" x="66" y="286">Client elicits user input</text>')
    b.append('<text class="muted node-s" x="42" y="308">Form mode (no secrets) or URL mode</text>')

    # Step 4: Round Trip 2 retry -> LB -> Replica B (y=364)
    b.append('<line class="line-hi" x1="127" y1="364" x2="404" y2="364"/>')
    b.append(arrow_head(412, 364, 'right', 'arrow-hi'))
    b.append('<line class="line-hi" x1="412" y1="364" x2="548" y2="364"/>')
    b.append(arrow_head(556, 364, 'right', 'arrow-hi'))
    b.append(step_badge(146, 348, '4'))
    b.append('<text class="accent mono-sm" x="163" y="352">Retry POST /mcp · same tool call</text>')
    b.append('<text class="accent mono-sm" x="140" y="381">inputResponses + requestState: "eyJ..."</text>')
    b.append('<text class="muted node-s" x="484" y="354" text-anchor="middle">round-robin</text>')

    # Step 5: Final response complete <- Replica B (y=432)
    b.append('<line class="line-hi" x1="556" y1="432" x2="135" y2="432"/>')
    b.append(arrow_head(127, 432, 'left', 'arrow-hi'))
    b.append(step_badge(146, 416, '5'))
    b.append('<text class="ink mono-sm" x="163" y="420">resultType: "complete"</text>')
    b.append('<text class="muted mono-sm" x="140" y="449">content + structuredContent</text>')

    write_svg(
        'stateless-flow', w, h,
        'Sequence diagram of the 2026-07-28 MCP stateless core and Multi Round-Trip Request flow across an API gateway and two stateless server replicas.',
        b,
    )


def build_trust_boundaries_svg():
    """Shows the four trust zones (Host, LLM Context, MCP Server, Downstream API)
    and the three primary MCP security threats + defenses."""
    w, h = 860, 444
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">MCP trust boundaries and attack surfaces</text>')
    b.append('<text class="muted subtitle" x="20" y="54">Transport auth verifies who runs a server, not whether its descriptions or tool outputs are safe for the LLM.</text>')

    # Top row: 4 components separated by dashed trust walls
    top_y = 84
    box_h = 92
    zones = [
        (20, 172, 'Host & User', 'Owns UI, consent,\nand server list', False),
        (236, 176, 'LLM Context', 'Treats all text\nas potential cues', True),
        (456, 176, 'MCP Server', 'Exposes tools,\nholds credentials', False),
        (676, 164, 'Downstream API', 'DB, email, git,\ncloud resources', False),
    ]
    for x, bw, title, desc, hi in zones:
        cls = 'card-hi' if hi else 'card'
        b.append(f'<rect class="{cls}" x="{x}" y="{top_y}" width="{bw}" height="{box_h}" rx="6"/>')
        b.append(f'<text class="ink hdr" x="{x + bw/2:.1f}" y="{top_y + 28}" text-anchor="middle">{esc(title)}</text>')
        for idx, line in enumerate(desc.split('\n')):
            b.append(f'<text class="muted node-s" x="{x + bw/2:.1f}" y="{top_y + 52 + idx * 18}" text-anchor="middle">{esc(line)}</text>')

    # Trust walls between boxes (x=214, 434, 654)
    for wx in (214, 434, 654):
        b.append(f'<line class="wall" x1="{wx}" y1="74" x2="{wx}" y2="190"/>')

    # Connecting arrows between adjacent boxes
    b.append('<line class="line" x1="192" y1="120" x2="228" y2="120"/>')
    b.append(arrow_head(236, 120, 'right', 'arrow'))
    b.append('<line class="line" x1="236" y1="142" x2="200" y2="142"/>')
    b.append(arrow_head(192, 142, 'left', 'arrow'))

    b.append('<line class="line-hi" x1="412" y1="120" x2="448" y2="120"/>')
    b.append(arrow_head(456, 120, 'right', 'arrow-hi'))
    b.append('<line class="line-hi" x1="456" y1="142" x2="420" y2="142"/>')
    b.append(arrow_head(412, 142, 'left', 'arrow-hi'))

    b.append('<line class="line" x1="632" y1="131" x2="668" y2="131"/>')
    b.append(arrow_head(676, 131, 'right', 'arrow'))

    # Three threat/defense cards below
    card_y = 224
    card_h = 198
    cards = [
        (
            20, 262, '1', 'Tool poisoning & rug pulls',
            'Seam: tools/list metadata → LLM',
            [
                'Hidden instructions inside tool',
                'descriptions load into context',
                'before any tool executes.',
                'Servers can mutate schemas later.',
            ],
            'Pin versions; re-approve diffs',
        ),
        (
            299, 262, '2', 'Indirect prompt injection',
            'Seam: tool output / resource → LLM',
            [
                'Untrusted web pages, tickets, or',
                'emails returned by tools can steer',
                'the LLM into calling other tools',
                'to exfiltrate private data.',
            ],
            'Restrict egress; confirm actions',
        ),
        (
            578, 262, '3', 'Confused deputy',
            'Seam: MCP Server → Downstream API',
            [
                'Server runs a steered call using',
                'an over-broad master credential',
                'or replayed token across tenants',
                'or unrelated MCP servers.',
            ],
            'OAuth 2.1 + RFC 8707 + min scope',
        ),
    ]

    for cx, cw, num, title, seam, lines, defense in cards:
        b.append(f'<rect class="panel" x="{cx}" y="{card_y}" width="{cw}" height="{card_h}" rx="8"/>')
        b.append(step_badge(cx + 22, card_y + 24, num))
        b.append(f'<text class="ink node-t" x="{cx + 40}" y="{card_y + 28}">{esc(title)}</text>')
        b.append(f'<text class="accent mono-sm" x="{cx + 14}" y="{card_y + 52}">{esc(seam)}</text>')
        for i, ln in enumerate(lines):
            b.append(f'<text class="muted node-s" x="{cx + 14}" y="{card_y + 76 + i * 19}">{esc(ln)}</text>')
        b.append(f'<rect class="box-hi" x="{cx + 12}" y="{card_y + 158}" width="{cw - 24}" height="28" rx="4"/>')
        b.append(f'<text class="accent mono-sm" x="{cx + cw/2:.1f}" y="{card_y + 176}" text-anchor="middle">{esc(defense)}</text>')

    # Clean dashed pointers from cards to their target zones/seams
    b.append('<path class="line-dash" d="M 151 224 L 151 206 L 324 206 L 324 184"/>')
    b.append(arrow_head(324, 178, 'up', 'arrow-hi'))

    b.append('<path class="line-dash" d="M 434 224 L 434 196"/>')
    b.append(arrow_head(434, 190, 'up', 'arrow-hi'))

    b.append('<path class="line-dash" d="M 709 224 L 709 206 L 654 206 L 654 196"/>')
    b.append(arrow_head(654, 190, 'up', 'arrow-hi'))

    write_svg(
        'trust-boundaries', w, h,
        'Diagram of MCP trust boundaries across Host, LLM Context, MCP Server, and Downstream API, highlighting three threat surfaces: tool poisoning, indirect prompt injection, and confused deputy privilege misuse.',
        b,
    )


if __name__ == '__main__':
    build_architecture_svg()
    build_stateless_flow_svg()
    build_trust_boundaries_svg()

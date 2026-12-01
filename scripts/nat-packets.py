"""Draws the packet diagrams in content/networking/nat: snat.svg, dnat.svg, and ports.svg.

Usage: python3 scripts/nat-packets.py content/networking/nat

Each diagram is plain SVG in the site's greys, with its own dark-mode colors.
Every diagram has the same layout: the hosts in a row, then each packet as
it looks before and after the router. The part the router rewrites is drawn
in the site's link blue, and a label above the packets says in words what
changed. The addresses and ports are the ones the lab recorded. They are 960px
wide, so on phones they scroll sideways instead of shrinking.
"""
import sys
out = sys.argv[1]
W = 960
MONO = '"JetBrains Mono",Menlo,Consolas,monospace'

STYLE = f'''<style>
.ink{{fill:#222}} .muted{{fill:#666}} .new{{fill:#0645ad;font-weight:700}}
.box{{fill:none;stroke:#222;stroke-width:2}} .pkt{{fill:#f6f6f6;stroke:#999;stroke-width:2}}
.mem{{fill:none;stroke:#999;stroke-width:2;stroke-dasharray:8 6}} .arrow{{stroke:#222;stroke-width:2.5;fill:none}} .head{{fill:#222}}
text{{font-family:"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif;font-size:24px}}
.mono{{font-family:{MONO};font-size:23px}} .addr{{font-family:{MONO};font-size:20px}} .name{{font-weight:600}}
@media (prefers-color-scheme: dark){{.ink{{fill:#ddd}}.muted{{fill:#aaa}}.new{{fill:#8ab4f8}}.box{{stroke:#ddd}}.pkt{{fill:#1a1a1a;stroke:#666}}.mem{{stroke:#777}}.arrow{{stroke:#ddd}}.head{{fill:#ddd}}}}
</style>'''


def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def line(x, y, parts, cls='mono'):
    """parts: text, with any rewritten piece wrapped in [brackets]."""
    spans, new = [], False
    for piece in parts.replace(']', '[').split('['):
        if piece:
            spans.append(f'<tspan class="{"new" if new else "ink"}">{esc(piece)}</tspan>')
        new = not new
    return f'<text class="{cls}" x="{x}" y="{y}" xml:space="preserve">{"".join(spans)}</text>'


def arrow(x1, x2, y):
    d = 1 if x2 > x1 else -1
    return (f'<line class="arrow" x1="{x1}" y1="{y}" x2="{x2 - d * 12}" y2="{y}"/>'
            f'<path class="head" d="M{x2} {y} L{x2 - d * 16} {y - 9} L{x2 - d * 16} {y + 9} Z"/>')


def diagram(name, title, hosts, rows, memory=None):
    """hosts: three (name, [address lines]).
    rows: (label, direction 'right' or 'left', before lines, after lines).
    memory: one line drawn under the router, between the rows."""
    s, y = [], 20
    hh = 58 + 30 * max(len(a) for _, a in hosts)
    for i, (n, addrs) in enumerate(hosts):
        x = 20 + i * 320
        s.append(f'<rect class="box" x="{x}" y="{y}" width="280" height="{hh}" rx="10"/>')
        s.append(f'<text class="ink name" x="{x + 140}" y="{y + 40}" text-anchor="middle">{esc(n)}</text>')
        for j, a in enumerate(addrs):
            s.append(f'<text class="muted addr" x="{x + 140}" y="{y + 74 + 30 * j}" text-anchor="middle">{esc(a)}</text>')
    y += hh + 30
    for k, (label, direction, before, after) in enumerate(rows):
        s.append(line(20, y + 26, label, 'muted'))
        y += 44
        ph = 30 + 36 * len(before)
        left, right = (before, after) if direction == 'right' else (after, before)
        for x, lines in ((20, left), (540, right)):
            s.append(f'<rect class="pkt" x="{x}" y="{y}" width="400" height="{ph}" rx="8"/>')
            for j, t in enumerate(lines):
                s.append(line(x + 22, y + 42 + 36 * j, t))
        s.append(arrow(430, 530, y + ph / 2) if direction == 'right' else arrow(530, 430, y + ph / 2))
        y += ph + 24
        if memory and k == 0 and len(rows) > 1:
            s.append(f'<rect class="mem" x="100" y="{y}" width="760" height="56" rx="8"/>')
            s.append(line(480, y + 37, memory, 'mono').replace('x="480"', 'x="480" text-anchor="middle"'))
            y += 56 + 24
    h = y
    head = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-label="{esc(title)}">'
    open(f'{out}/{name}', 'w').write('\n'.join([head, STYLE] + s + ['</svg>']) + '\n')


router = ('router', ['192.168.50.254 inside', '203.0.113.2 outside'])

diagram('snat.svg',
        'Source NAT, a request and its reply. The laptop, 192.168.50.10, sends from port 59784 to the server, '
        '203.0.113.80 port 80. The router changes the source address to its own outside address, 203.0.113.2, '
        'and keeps the port. Conntrack remembers 192.168.50.10:59784 as 203.0.113.2:59784. The reply comes back '
        'to 203.0.113.2:59784, and the router changes its destination back to 192.168.50.10:59784.',
        [('laptop', ['192.168.50.10']), router, ('server', ['203.0.113.80'])],
        [('Request: the router changes the source address', 'right',
          ['src 192.168.50.10:59784', 'dst 203.0.113.80:80'],
          ['src [203.0.113.2]:59784', 'dst 203.0.113.80:80']),
         ('Reply: the router changes the destination back', 'left',
          ['src 203.0.113.80:80', 'dst 203.0.113.2:59784'],
          ['src 203.0.113.80:80', 'dst [192.168.50.10]:59784'])],
        memory='conntrack: 192.168.50.10:59784 = 203.0.113.2:59784')

diagram('dnat.svg',
        'Destination NAT, port forwarding. The server, 203.0.113.80, connects from port 45920 to the router, '
        '203.0.113.2 port 8080. The router changes the destination to the laptop, 192.168.50.10 port 80, and keeps '
        'the source, so the laptop sees the real client. The laptop replies from port 80, and the router changes '
        'the reply source back to 203.0.113.2:8080.',
        [('server', ['203.0.113.80']), router, ('laptop', ['192.168.50.10'])],
        [('Request: the router changes the destination address and port', 'right',
          ['src 203.0.113.80:45920', 'dst 203.0.113.2:8080'],
          ['src 203.0.113.80:45920', 'dst [192.168.50.10:80]']),
         ('Reply: the router changes the source back', 'left',
          ['src 192.168.50.10:80', 'dst 203.0.113.80:45920'],
          ['src [203.0.113.2:8080]', 'dst 203.0.113.80:45920'])],
        memory='conntrack: 203.0.113.2:8080 = 192.168.50.10:80')

diagram('ports.svg',
        'Port translation. laptop2, 192.168.50.11, and laptop, 192.168.50.10, both connect from port 40002 to the '
        'server, 203.0.113.80 port 80, at the same time. The router gives laptop2 203.0.113.2:40002, keeping its port, '
        'and gives laptop 203.0.113.2:20358, a new port, because 40002 is already taken for that server.',
        [('laptops', ['laptop2 192.168.50.11', 'laptop 192.168.50.10']), router, ('server', ['203.0.113.80'])],
        [('laptop2 first: its port is free, so only the address changes', 'right',
          ['src 192.168.50.11:40002', 'dst 203.0.113.80:80'],
          ['src [203.0.113.2]:40002', 'dst 203.0.113.80:80']),
         ('laptop next: port 40002 is taken, so the port changes too', 'right',
          ['src 192.168.50.10:40002', 'dst 203.0.113.80:80'],
          ['src [203.0.113.2:20358]', 'dst 203.0.113.80:80'])])

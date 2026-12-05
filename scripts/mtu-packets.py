"""Draws the packet layouts in content/networking/mtu: sizes.svg, tunnels.svg,
and flags.svg.

Usage: python3 scripts/mtu-packets.py content/networking/mtu

Each layout is plain SVG in the site's greys, with its own dark-mode colors.
Every row is one packet that fills a 1,500-byte MTU, drawn as its headers
and what's left after them. Boxes aren't to scale: a header gets room for its
name, and the payload takes the rest of the row. The payload, the part that
changes from row to row, is in the site's link blue, and its label says in
words how many bytes it holds. flags.svg draws bytes 4 to 7 of the IPv4
header for three captured packets, with the field that differs in blue; the
1-bit flags are drawn wide enough for their names. The sizes and values are the ones the lab measured. They are
960px wide, so on phones they scroll sideways instead of shrinking.
"""
import sys
out = sys.argv[1]
W, L, R = 960, 20, 20
MONO = '"JetBrains Mono",Menlo,Consolas,monospace'

STYLE = f'''<style>
.ink{{fill:#222}} .muted{{fill:#666}} .new{{fill:#0645ad}}
.box{{fill:none;stroke:#222;stroke-width:2}} .pay{{fill:none;stroke:#0645ad;stroke-width:2.5}}
text{{font-family:"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif;font-size:24px}}
.num{{font-family:{MONO};font-size:20px}} .name{{font-weight:600}}
@media (prefers-color-scheme: dark){{.ink{{fill:#ddd}}.muted{{fill:#aaa}}.new{{fill:#8ab4f8}}.box{{stroke:#ddd}}.pay{{stroke:#8ab4f8}}}}
</style>'''


def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def layout(name, title, rows):
    """rows: (label, [(field, bytes, payload?), ...]). Header boxes get a fixed
    width from their name; the payload box takes the rest of the row."""
    s, y, BOX = [], 10, 74
    for label, fields in rows:
        s.append(f'<text class="ink name" x="{L}" y="{y + 26}">{esc(label)}</text>')
        y += 40
        fixed = {f: 46 + 13 * len(f) for f, _, pay in fields if not pay}
        rest = W - L - R - sum(fixed.values())
        x = L
        for f, n, pay in fields:
            w = rest if pay else fixed[f]
            s.append(f'<rect class="{"pay" if pay else "box"}" x="{x}" y="{y}" width="{w}" height="{BOX}"/>')
            cx = x + w / 2
            s.append(f'<text class="{"new" if pay else "ink"}" x="{cx:.0f}" y="{y + 32}" text-anchor="middle">{esc(f)}</text>')
            s.append(f'<text class="{"new" if pay else "muted"} num" x="{cx:.0f}" y="{y + 60}" text-anchor="middle">{n:,}</text>')
            x += w
        y += BOX + 26
    h = y
    head = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-label="{esc(title)}">'
    open(f'{out}/{name}', 'w').write('\n'.join([head, STYLE] + s + ['</svg>']) + '\n')


layout('sizes.svg',
       'Four 1,500-byte packets and the data each carries. TCP over IPv4: IP header 20 bytes, '
       'TCP header 20, timestamp option 12, data 1,448. UDP over IPv4: IP 20, UDP 8, data 1,472. '
       'Ping over IPv4: IP 20, ICMP 8, data 1,472. TCP over IPv6: IPv6 header 40, TCP 20, '
       'timestamp option 12, data 1,428.',
       [('TCP, IPv4: MSS 1,460, minus 12 bytes of timestamps', [('IP', 20, 0), ('TCP', 20, 0), ('options', 12, 0), ('data', 1448, 1)]),
        ('UDP, IPv4: one datagram', [('IP', 20, 0), ('UDP', 8, 0), ('data', 1472, 1)]),
        ('Ping, IPv4: ping -s 1472', [('IP', 20, 0), ('ICMP', 8, 0), ('data', 1472, 1)]),
        ('TCP, IPv6: MSS 1,440, minus 12 bytes of timestamps', [('IPv6', 40, 0), ('TCP', 20, 0), ('options', 12, 0), ('data', 1428, 1)])])

layout('tunnels.svg',
       'Three tunnels, each carrying an inner packet inside a 1,500-byte outer packet. '
       'IP-in-IP: outer IP header 20 bytes, inner packet 1,480. VXLAN: outer IP 20, UDP 8, VXLAN 8, '
       'inner Ethernet header 14, inner packet 1,450. WireGuard: outer IPv6 40, UDP 8, '
       'WireGuard header 16, inner packet 1,420, authentication tag 16.',
       [('IP-in-IP: tunnel MTU 1,480', [('outer IP', 20, 0), ('inner packet', 1480, 1)]),
        ('VXLAN over IPv4: tunnel MTU 1,450', [('outer IP', 20, 0), ('UDP', 8, 0), ('VXLAN', 8, 0), ('Ethernet', 14, 0), ('inner packet', 1450, 1)]),
        ('WireGuard over IPv6: tunnel MTU 1,420', [('outer IPv6', 40, 0), ('UDP', 8, 0), ('WireGuard', 16, 0), ('inner packet', 1420, 1), ('tag', 16, 0)])])


def bits(name, title, rows):
    """rows: (label, [(field, width in px, value, changed?), ...])."""
    BOX = 74
    s, y = [], 10
    for label, fields in rows:
        s.append(f'<text class="ink name" x="{L}" y="{y + 26}">{esc(label)}</text>')
        y += 40
        x = L
        for f, n, v, new in fields:
            w = n
            s.append(f'<rect class="{"pay" if new else "box"}" x="{x}" y="{y}" width="{w}" height="{BOX}"/>')
            cx = x + w / 2
            s.append(f'<text class="{"new" if new else "ink"}" x="{cx:.0f}" y="{y + 32}" text-anchor="middle">{esc(f)}</text>')
            s.append(f'<text class="{"new" if new else "muted"} num" x="{cx:.0f}" y="{y + 60}" text-anchor="middle">{esc(v)}</text>')
            x += w
        y += BOX + 26
    head = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {y}" width="{W}" height="{y}" role="img" aria-label="{esc(title)}">'
    open(f'{out}/{name}', 'w').write('\n'.join([head, STYLE] + s + ['</svg>']) + '\n')


def row(ident, df, mf, off, changed):
    return [('Identification', 380, ident, False), ('reserved', 130, '0', False),
            ('DF', 70, df, changed == 'df'), ('MF', 70, mf, changed == 'mf'),
            ('Fragment offset', 270, off, changed == 'off')]


bits('flags.svg',
     'Bytes 4 to 7 of the IPv4 header in three captured packets: identification, 16 bits; '
     'a reserved bit; DF; MF; and fragment offset, 13 bits. A TCP segment: identification 0x201b, '
     'DF 1, MF 0, offset 0. The first fragment of a 2,000-byte UDP datagram: identification 0xbed3, '
     'DF 0, MF 1, offset 0. Its second fragment: identification 0xbed3, DF 0, MF 0, offset 185, '
     'which is byte 1,480.',
     [('A TCP segment: DF set, so no router may split it', row('0x201b', '1', '0', '0', 'df')),
      ('A 2,000-byte UDP datagram, first fragment: MF set, more follow', row('0xbed3', '0', '1', '0', 'mf')),
      ('Its second fragment: offset 185, in 8-byte units, so byte 1,480', row('0xbed3', '0', '0', '185', 'off'))])

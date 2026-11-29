"""Draws the message layouts in content/networking/icmp: echo.svg and error.svg.

Usage: python3 scripts/icmp-headers.py content/networking/icmp

Each layout is plain SVG in the site's greys, with its own dark-mode colors:
32 bits to a row, the byte offset of each row on the left, and in each field
its name and the value it held in a captured message: an echo request from
ping, and the port unreachable a server sent back for a UDP datagram. They
are 976px wide, so on phones they scroll sideways instead of shrinking.
"""
import sys
out = sys.argv[1]
BIT, L, R, T, ROW = 28, 64, 16, 56, 84
W = L + 32 * BIT + R

STYLE = '''<style>
.ink{fill:#222} .muted{fill:#666} .box{fill:none;stroke:#222;stroke-width:2}
.opt{fill:none;stroke:#999;stroke-width:2;stroke-dasharray:8 6} .tick{stroke:#999}
text{font-family:"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif;font-size:26px}
.num{font-size:18px} .val{font-family:"JetBrains Mono",Menlo,Consolas,monospace;font-size:24px}
@media (prefers-color-scheme: dark){.ink{fill:#ddd}.muted{fill:#aaa}.box{stroke:#ddd}.opt{stroke:#777}.tick{stroke:#777}}
</style>'''


def layout(name, title, rows):
    """rows: list of (height in rows, [(bits, field, value), ...], offset label, dashed)."""
    height = T + sum(h for h, *_ in rows) * ROW + 12
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}" role="img" aria-label="{title}">', STYLE]
    s.append(f'<text class="muted num" x="{L-12}" y="{T-30}" text-anchor="end">byte</text>')
    for b in range(32):
        cx = L + b * BIT + BIT / 2
        s.append(f'<text class="muted num" x="{cx:.0f}" y="{T-30}" text-anchor="middle">{b}</text>')
        s.append(f'<line class="tick" x1="{L+b*BIT}" x2="{L+b*BIT}" y1="{T-(16 if b % 8 == 0 else 8)}" y2="{T}"/>')
    s.append(f'<line class="tick" x1="{L+32*BIT}" x2="{L+32*BIT}" y1="{T-16}" y2="{T}"/>')
    y = T
    for h, fields, offset, dashed in rows:
        hh = h * ROW
        s.append(f'<text class="muted num" x="{L-12}" y="{y+30}" text-anchor="end">{offset}</text>')
        x = L
        for bits, field, value in fields:
            w = bits * BIT
            s.append(f'<rect class="{"opt" if dashed else "box"}" x="{x}" y="{y}" width="{w}" height="{hh}"/>')
            cx, cy = x + w / 2, y + hh / 2
            s.append(f'<text class="ink" x="{cx:.0f}" y="{cy-8:.0f}" text-anchor="middle">{field}</text>')
            s.append(f'<text class="muted val" x="{cx:.0f}" y="{cy+26:.0f}" text-anchor="middle">{value}</text>')
            x += w
        y += hh
    s.append('</svg>')
    open(f'{out}/{name}', 'w').write('\n'.join(s) + '\n')


layout('echo.svg',
       'An ICMP echo request, 32 bits to a row, with the values ping sent. '
       'Byte 0: type, 8 bits, value 8; code, 8 bits, 0; checksum, 16 bits, 0x6575. '
       'Byte 4: identifier, 16 bits, 35; sequence number, 16 bits, 1. '
       'Byte 8: data, 56 bytes: a 16-byte timestamp, then the bytes 0x10 to 0x37.',
       [(1, [(8, 'Type', '8'), (8, 'Code', '0'), (16, 'Checksum', '0x6575')], 0, False),
        (1, [(16, 'Identifier', '35'), (16, 'Sequence number', '1')], 4, False),
        (1, [(32, 'Data, 56 bytes', 'timestamp, then 0x10 to 0x37')], 8, True)])

layout('error.svg',
       'An ICMP port unreachable, 32 bits to a row, with the values a server sent. '
       'Byte 0: type, 8 bits, value 3; code, 8 bits, 3; checksum, 16 bits, 0xf917. '
       'Byte 4: unused, 32 bits, 0; for code 4 it holds the next-hop MTU. '
       'Byte 8: the original IP header, 20 bytes, from 10.50.1.10 to 10.50.2.20, protocol 17. '
       'Byte 28: the original UDP header, 8 bytes, port 33110 to 9999. Byte 36: the original data, hello.',
       [(1, [(8, 'Type', '3'), (8, 'Code', '3'), (16, 'Checksum', '0xf917')], 0, False),
        (1, [(32, 'Unused; next-hop MTU for code 4', '0')], 4, False),
        (1, [(32, 'Original IP header, 20 bytes', '10.50.1.10 → 10.50.2.20, protocol 17')], 8, False),
        (1, [(32, 'Original UDP header, 8 bytes', 'port 33110 → 9999')], 28, False),
        (1, [(32, 'Original data, as much as fits', 'hello')], 36, True)])

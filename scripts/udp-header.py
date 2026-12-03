"""Draws the header layout in content/networking/udp: header.svg.

Usage: python3 scripts/udp-header.py content/networking/udp

The layout is plain SVG in the site's greys, with its own dark-mode colors:
32 bits to a row, the byte offset of each row on the left, and in each field
its name and the value it held in a captured datagram from 10.70.1.10 port
40000 to 10.70.2.20 port 9000, carrying the 3 bytes "one". It is 976px wide,
so on phones it scrolls sideways instead of shrinking.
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


layout('header.svg',
       'The UDP header, 32 bits to a row, with the values from a captured datagram. '
       'Byte 0: source port, 16 bits, value 40000; destination port, 16 bits, 9000. '
       'Byte 4: length, 16 bits, 11, the header and the data; checksum, 16 bits, 0x5457. '
       'Byte 8: data, 3 bytes, one.',
       [(1, [(16, 'Source port', '40000'), (16, 'Destination port', '9000')], 0, False),
        (1, [(16, 'Length', '11'), (16, 'Checksum', '0x5457')], 4, False),
        (1, [(32, 'Data, length − 8 bytes', 'one')], 8, True)])

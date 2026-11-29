"""Draws the header layouts in content/networking/ip: ipv4.svg and ipv6.svg.

Usage: python3 scripts/ip-headers.py content/networking/ip

Each layout is plain SVG in the site's greys, with its own dark-mode colors:
32 bits to a row, the byte offset of each row on the left, and in each field
its name and the value it held in a captured TCP SYN from 10.40.1.10 (or
fd40:1::10) to port 8006 or 8000. They are 976px wide, so on phones they
scroll sideways instead of shrinking.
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
            small = ' style="font-size:20px"' if bits <= 2 else ''
            s.append(f'<text class="ink" x="{cx:.0f}" y="{cy-8:.0f}" text-anchor="middle"{small}>{field}</text>')
            s.append(f'<text class="muted val" x="{cx:.0f}" y="{cy+26:.0f}" text-anchor="middle">{value}</text>')
            x += w
        y += hh
    s.append('</svg>')
    open(f'{out}/{name}', 'w').write('\n'.join(s) + '\n')


layout('ipv4.svg',
       'The IPv4 header, 32 bits to a row, with the values from a captured TCP SYN. '
       'Byte 0: version 4 bits, value 4; IHL 4 bits, value 5; DSCP 6 bits, 0; ECN 2 bits, 0; total length 16 bits, 60. '
       'Byte 4: identification 16 bits, 3031; flags 3 bits, DF; fragment offset 13 bits, 0. '
       'Byte 8: TTL 8 bits, 64; protocol 8 bits, 6 for TCP; header checksum 16 bits, 0x1778. '
       'Byte 12: source address, 10.40.1.10. Byte 16: destination address, 10.40.2.20. '
       'Byte 20: options, 0 to 40 bytes, none in this packet.',
       [(1, [(4, 'Version', '4'), (4, 'IHL', '5'), (6, 'DSCP', '0'), (2, 'ECN', '0'), (16, 'Total length', '60')], 0, False),
        (1, [(16, 'Identification', '3031'), (3, 'Flags', 'DF'), (13, 'Fragment offset', '0')], 4, False),
        (1, [(8, 'TTL', '64'), (8, 'Protocol', '6 (TCP)'), (16, 'Header checksum', '0x1778')], 8, False),
        (1, [(32, 'Source address', '10.40.1.10')], 12, False),
        (1, [(32, 'Destination address', '10.40.2.20')], 16, False),
        (1, [(32, 'Options, 0 to 40 bytes', 'none in this packet')], 20, True)])

layout('ipv6.svg',
       'The IPv6 header, 32 bits to a row, with the values from a captured TCP SYN. '
       'Byte 0: version 4 bits, value 6; traffic class 8 bits, 0; flow label 20 bits, 0x5fd21. '
       'Byte 4: payload length 16 bits, 40; next header 8 bits, 6 for TCP; hop limit 8 bits, 64. '
       'Bytes 8 to 23: source address, 128 bits, fd40:1::10. Bytes 24 to 39: destination address, 128 bits, fd40:2::20.',
       [(1, [(4, 'Version', '6'), (8, 'Traffic class', '0'), (20, 'Flow label', '0x5fd21')], 0, False),
        (1, [(16, 'Payload length', '40'), (8, 'Next header', '6 (TCP)'), (8, 'Hop limit', '64')], 4, False),
        (2, [(32, 'Source address, 128 bits', 'fd40:1::10')], 8, False),
        (2, [(32, 'Destination address, 128 bits', 'fd40:2::20')], 24, False)])

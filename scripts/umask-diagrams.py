"""Draws the figures in content/linux/umask:
stencil.svg, bitwise.svg, and inheritance.svg.

Usage: python3 scripts/umask-diagrams.py content/linux/umask

Plain SVG in the site's greys and link blue (#0645ad / #8ab4f8), with
dark-mode styles.
"""
import html
import os
import sys
import xml.etree.ElementTree as ET

out = sys.argv[1] if len(sys.argv) > 1 else 'content/linux/umask'
os.makedirs(out, exist_ok=True)

MONO = '"JetBrains Mono",Menlo,Consolas,monospace'
SANS = '"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif'

BASE_STYLE = f'''
.ink{{fill:#222}} .muted{{fill:#666}} .accent{{fill:#0645ad}}
.paper{{fill:#fff}} .band{{fill:#f7f7f7}} .band-hi{{fill:#f2f6fc}}
.panel{{fill:#f6f6f6;stroke:#ccc;stroke-width:1.3}}
.card{{fill:#fff;stroke:#bbb;stroke-width:1.3}}
.card-hi{{fill:#fff;stroke:#0645ad;stroke-width:1.8}}
.box-hi{{fill:#f2f6fc;stroke:#0645ad;stroke-width:1.4}}
.bit{{fill:#fff;stroke:#ccc;stroke-width:1.1}}
.bit-hi{{fill:#e8f0fe;stroke:#0645ad;stroke-width:1.6}}
.pill-hi{{fill:#0645ad}} .pill-hi-txt{{fill:#fff;font-weight:600}}
.pill-sub{{fill:#eee;stroke:#bbb;stroke-width:1.1}}
.line{{fill:none;stroke:#555;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}}
.line-hi{{fill:none;stroke:#0645ad;stroke-width:2.0;stroke-linecap:round;stroke-linejoin:round}}
.dash{{fill:none;stroke:#888;stroke-width:1.4;stroke-dasharray:5 4;stroke-linecap:round}}
.rule{{stroke:#e0e0e0;stroke-width:1}}
.arrow{{fill:#555}} .arrow-hi{{fill:#0645ad}}
text{{font-family:{SANS};font-size:14px}}
.title{{font-size:19px;font-weight:600}}
.subtitle{{font-size:13.5px}}
.sec{{font-size:11.5px;font-weight:600;letter-spacing:0.05em}}
.node-t{{font-size:13.5px;font-weight:600}}
.node-s{{font-size:12px}}
.mono{{font-family:{MONO};font-size:12.5px}}
.mono-b{{font-family:{MONO};font-size:12.5px;font-weight:600}}
.mono-sm{{font-family:{MONO};font-size:11.5px}}
.step-num{{font-family:{MONO};font-size:11.5px;font-weight:700;fill:#fff}}
@media (prefers-color-scheme: dark){{
  .ink{{fill:#ddd}} .muted{{fill:#aaa}} .accent{{fill:#8ab4f8}}
  .paper{{fill:#111}} .band{{fill:#181818}} .band-hi{{fill:#151d2b}}
  .panel{{fill:#1a1a1a;stroke:#444}}
  .card{{fill:#161616;stroke:#555}} .card-hi{{fill:#161616;stroke:#8ab4f8}}
  .box-hi{{fill:#151d2b;stroke:#8ab4f8}}
  .bit{{fill:#161616;stroke:#444}}
  .bit-hi{{fill:#1a2b49;stroke:#8ab4f8}}
  .pill-hi{{fill:#8ab4f8}} .pill-hi-txt{{fill:#111}}
  .pill-sub{{fill:#222;stroke:#555}}
  .line{{stroke:#aaa}} .line-hi{{stroke:#8ab4f8}}
  .dash{{stroke:#777}} .rule{{stroke:#2c2c2c}}
  .arrow{{fill:#aaa}} .arrow-hi{{fill:#8ab4f8}}
  .step-num{{fill:#111}}
}}
'''


def esc(t):
    return html.escape(str(t))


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
        f'<circle class="pill-hi" cx="{cx}" cy="{cy}" r="10"/>'
        f'<text class="step-num" x="{cx}" y="{cy + 4}" text-anchor="middle">{num}</text>'
    )


def draw_stencil():
    """Big-picture figure: program requested mode -> kernel umask stencil -> resulting mode."""
    w, h = 860, 404
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">How umask filters a new file\'s permissions at creation time</text>')
    b.append('<text class="muted subtitle" x="20" y="54">The program picks the maximum mode for the object type; the kernel masks off bits set in the process\'s umask.</text>')

    # Column 1: Program requests
    c1_x, c1_w = 20, 270
    b.append(f'<rect class="panel" x="{c1_x}" y="74" width="{c1_w}" height="310" rx="8"/>')
    b.append(step_badge(c1_x + 20, 96, 1))
    b.append(f'<text class="ink sec" x="{c1_x + 38}" y="100">PROGRAM REQUESTS MODE</text>')

    # Column 2: Kernel umask stencil (blue highlight)
    c2_x, c2_w = 322, 236
    b.append(f'<rect class="box-hi" x="{c2_x}" y="74" width="{c2_w}" height="310" rx="8"/>')
    b.append(step_badge(c2_x + 20, 96, 2))
    b.append(f'<text class="accent sec" x="{c2_x + 38}" y="100">KERNEL APPLIES UMASK</text>')

    # Column 3: Resulting permissions on disk
    c3_x, c3_w = 590, 250
    b.append(f'<rect class="panel" x="{c3_x}" y="74" width="{c3_w}" height="310" rx="8"/>')
    b.append(step_badge(c3_x + 20, 96, 3))
    b.append(f'<text class="ink sec" x="{c3_x + 38}" y="100">RESULT ON DISK</text>')

    # Inside Column 2: umask stencil explanation
    b.append(f'<rect class="card-hi" x="{c2_x + 14}" y="118" width="{c2_w - 28}" height="82" rx="6"/>')
    b.append(f'<text class="accent mono-b" x="{c2_x + c2_w/2}" y="142" text-anchor="middle">umask = 0022</text>')
    b.append(f'<text class="ink mono" x="{c2_x + c2_w/2}" y="164" text-anchor="middle">final = mode &amp; ~umask</text>')
    b.append(f'<text class="muted node-s" x="{c2_x + c2_w/2}" y="186" text-anchor="middle">Blocks group write &amp; other write</text>')

    # Visual 9-slot stencil bar inside Column 2
    b.append(f'<text class="muted node-s" x="{c2_x + c2_w/2}" y="224" text-anchor="middle">9-bit stencil (1 = blocked)</text>')
    slots = [
        ('r', 0), ('w', 0), ('x', 0),
        ('r', 0), ('w', 1), ('x', 0),
        ('r', 0), ('w', 1), ('x', 0),
    ]
    sx = c2_x + (c2_w - 208) / 2
    sy = 236
    sw = 20
    for idx, (ch, blocked) in enumerate(slots):
        grp_gap = (idx // 3) * 10
        x = sx + idx * (sw + 1) + grp_gap
        cls = 'bit-hi' if blocked else 'bit'
        tcls = 'accent mono-b' if blocked else 'muted mono-sm'
        b.append(f'<rect class="{cls}" x="{x}" y="{sy}" width="{sw}" height="28" rx="3"/>')
        b.append(f'<text class="{tcls}" x="{x + sw/2}" y="{sy + 18}" text-anchor="middle">{ch}</text>')
        b.append(f'<text class="{"accent mono-b" if blocked else "muted mono-sm"}" x="{x + sw/2}" y="{sy + 44}" text-anchor="middle">{blocked}</text>')

    # Group brackets labels
    b.append(f'<text class="muted node-s" x="{sx + 31}" y="{sy + 62}" text-anchor="middle">u (0)</text>')
    b.append(f'<text class="accent node-s" x="{sx + 104}" y="{sy + 62}" text-anchor="middle">g (2)</text>')
    b.append(f'<text class="accent node-s" x="{sx + 177}" y="{sy + 62}" text-anchor="middle">o (2)</text>')

    b.append(f'<text class="muted node-s" x="{c2_x + c2_w/2}" y="340" text-anchor="middle">Only removes bits;</text>')
    b.append(f'<text class="muted node-s" x="{c2_x + c2_w/2}" y="357" text-anchor="middle">never adds permissions.</text>')

    # Three rows across Column 1 and Column 3
    rows = [
        ('Data file (touch, fopen)', 'mode 0666  rw-rw-rw-', '0644  rw-r--r--', 'g:w and o:w blocked', True),
        ('Directory / binary (mkdir, cc)', 'mode 0777  rwxrwxrwx', '0755  rwxr-xr-x', 'g:w and o:w blocked', True),
        ('Secret key (ssh-keygen)', 'mode 0600  rw-------', '0600  rw-------', 'already private; unchanged', False),
    ]
    y0 = 118
    rh = 76
    rgap = 12
    for i, (title, req, res, note, changed) in enumerate(rows):
        y = y0 + i * (rh + rgap)
        cy = y + rh / 2

        # Left card
        b.append(f'<rect class="card" x="{c1_x + 12}" y="{y}" width="{c1_w - 24}" height="{rh}" rx="6"/>')
        b.append(f'<text class="ink node-t" x="{c1_x + 24}" y="{y + 26}">{esc(title)}</text>')
        b.append(f'<text class="muted mono" x="{c1_x + 24}" y="{y + 52}">{esc(req)}</text>')

        # Right card
        rcls = 'card-hi' if changed else 'card'
        b.append(f'<rect class="{rcls}" x="{c3_x + 12}" y="{y}" width="{c3_w - 24}" height="{rh}" rx="6"/>')
        b.append(f'<text class="{"accent" if changed else "ink"} mono-b" x="{c3_x + 24}" y="{y + 28}">{esc(res)}</text>')
        b.append(f'<text class="muted node-s" x="{c3_x + 24}" y="{y + 52}">{esc(note)}</text>')

        # Arrow from col1 to col2
        b.append(f'<line class="line" x1="{c1_x + c1_w}" y1="{cy}" x2="{c2_x - 4}" y2="{cy}"/>')
        b.append(arrow_head(c2_x, cy, 'right', 'arrow'))

        # Arrow from col2 to col3
        acls = 'line-hi' if changed else 'line'
        hcls = 'arrow-hi' if changed else 'arrow'
        b.append(f'<line class="{acls}" x1="{c2_x + c2_w}" y1="{cy}" x2="{c3_x - 4}" y2="{cy}"/>')
        b.append(arrow_head(c3_x, cy, 'right', hcls))

    write_svg(
        'stencil',
        w,
        h,
        'Diagram showing how umask 0022 filters three file creation requests: a data file requesting 0666 becomes 0644, a directory or binary requesting 0777 becomes 0755, and a secret key requesting 0600 stays 0600.',
        b,
    )


def draw_bitwise():
    """Bit-level breakdown comparing normal umask 0022 and why umask 0011 disproves octal subtraction."""
    w, h = 860, 546
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">Bitwise AND-NOT: why umask is not octal subtraction</text>')
    b.append('<text class="muted subtitle" x="20" y="54">Each permission bit is evaluated independently with mode &amp; ~umask. Highlighted columns show bits masked by umask.</text>')

    def draw_case(y_top, heading, mode_oct, mask_oct, not_oct, res_oct, res_sym, hi_cols, footer):
        ph = 218
        b.append(f'<rect class="panel" x="20" y="{y_top}" width="820" height="{ph}" rx="8"/>')
        b.append(f'<text class="ink node-t" x="36" y="{y_top + 26}">{esc(heading)}</text>')

        # Column layout for 9 bits in 3 groups
        gx0 = 216
        cell_w = 40
        cell_h = 26
        grp_gap = 18

        def col_x(idx):
            return gx0 + idx * (cell_w + 2) + (idx // 3) * grp_gap

        # Group headers
        groups = [('owner (u)', 0), ('group (g)', 3), ('others (o)', 6)]
        for gname, start in groups:
            cx = (col_x(start) + col_x(start + 2) + cell_w) / 2
            b.append(f'<text class="muted node-s" x="{cx}" y="{y_top + 48}" text-anchor="middle">{gname}</text>')

        bit_names = ['r', 'w', 'x'] * 3
        for idx, bn in enumerate(bit_names):
            cx = col_x(idx) + cell_w / 2
            cls = 'accent mono-b' if idx in hi_cols else 'muted mono-sm'
            b.append(f'<text class="{cls}" x="{cx}" y="{y_top + 64}" text-anchor="middle">{bn}</text>')

        # Octal summary header on right
        rx_oct = 648
        b.append(f'<text class="muted node-s" x="{rx_oct}" y="{y_top + 64}">octal / symbolic</text>')

        def to_bits(oct_str):
            val = int(oct_str, 8)
            return [(val >> (8 - i)) & 1 for i in range(9)]

        row_defs = [
            ('requested mode', to_bits(mode_oct), mode_oct, ''),
            ('umask (blocks 1s)', to_bits(mask_oct), mask_oct, 'mask'),
            ('~umask (allowed)', to_bits(not_oct), not_oct, 'inv'),
            ('final = mode & ~umask', to_bits(res_oct), f'{res_oct}  {res_sym}', 'res'),
        ]

        ry0 = y_top + 72
        row_step = 28
        for r_i, (rlabel, bits, rtext, kind) in enumerate(row_defs):
            ry = ry0 + r_i * row_step
            if kind == 'res':
                ry += 5
                b.append(f'<line class="rule" x1="36" y1="{ry - 3}" x2="824" y2="{ry - 3}"/>')
            lcls = 'ink node-t' if kind == 'res' else 'ink node-s'
            b.append(f'<text class="{lcls}" x="36" y="{ry + 18}">{esc(rlabel)}</text>')

            for idx, bit in enumerate(bits):
                x = col_x(idx)
                is_hi = idx in hi_cols
                if is_hi and kind in ('mask', 'inv', 'res'):
                    rect_cls = 'bit-hi'
                    txt_cls = 'accent mono-b'
                else:
                    rect_cls = 'card' if kind == 'res' else 'bit'
                    txt_cls = 'ink mono-b' if kind == 'res' else 'ink mono'
                b.append(f'<rect class="{rect_cls}" x="{x}" y="{ry}" width="{cell_w}" height="{cell_h}" rx="3"/>')
                b.append(f'<text class="{txt_cls}" x="{x + cell_w/2}" y="{ry + 17}" text-anchor="middle">{bit}</text>')

            tcls = 'accent mono-b' if kind == 'res' else 'muted mono'
            b.append(f'<text class="{tcls}" x="{rx_oct}" y="{ry + 17}">{esc(rtext)}</text>')

        b.append(f'<text class="muted node-s" x="36" y="{y_top + ph - 12}">{esc(footer)}</text>')

    draw_case(
        74,
        'Case 1: Regular file (0666) with default umask 0022 -> 0644 (rw-r--r--)',
        '0666', '0022', '0755', '0644', 'rw-r--r--',
        {4, 7},
        'Masked bits (g:w and o:w) were 1 in mode, so clearing them drops 6 to 4 in both group and others.',
    )

    draw_case(
        308,
        'Case 2: Regular file (0666) with umask 0011 -> 0666 (not 0655)',
        '0666', '0011', '0766', '0666', 'rw-rw-rw-',
        {5, 8},
        'Masked bits (g:x and o:x) were already 0 in mode, so clearing them changes nothing. Subtraction (666 - 011 = 655) is wrong.',
    )

    write_svg(
        'bitwise',
        w,
        h,
        'Bitwise permission tables for two examples. Case 1: mode 0666 with umask 0022 clears group write and other write to produce 0644. Case 2: mode 0666 with umask 0011 targets group execute and other execute, which are already 0, leaving 0666 rather than 0655.',
        b,
    )


def draw_inheritance():
    """Process tree showing how umask is inherited downward and isolated across branches/subshells."""
    w, h = 860, 404
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">How umask flows through a process tree</text>')
    b.append('<text class="muted subtitle" x="20" y="54">Children inherit a copy of their parent\'s umask at fork(). Changes stay in that process and its descendants.</text>')

    def node(x, y, nw, nh, title, line1, line2=None, hi=False):
        cls = 'card-hi' if hi else 'card'
        tcls = 'accent node-t' if hi else 'ink node-t'
        b.append(f'<rect class="{cls}" x="{x}" y="{y}" width="{nw}" height="{nh}" rx="7"/>')
        b.append(f'<text class="{tcls}" x="{x + nw/2}" y="{y + 23}" text-anchor="middle">{esc(title)}</text>')
        b.append(f'<text class="{"accent" if hi else "ink"} mono" x="{x + nw/2}" y="{y + 43}" text-anchor="middle">{esc(line1)}</text>')
        if line2:
            b.append(f'<text class="muted node-s" x="{x + nw/2}" y="{y + 62}" text-anchor="middle">{esc(line2)}</text>')

    # Tier 1: PID 1
    node(310, 74, 240, 56, 'systemd (PID 1)', 'default umask 0022')

    # Tier 1 -> Tier 2 arrows
    b.append('<path class="line" d="M 390 130 L 390 150 L 250 150 L 250 168"/>')
    b.append(arrow_head(250, 174, 'down', 'arrow'))
    b.append('<path class="line" d="M 470 130 L 470 150 L 680 150 L 680 168"/>')
    b.append(arrow_head(680, 174, 'down', 'arrow'))

    # Tier 2: Interactive shell (left) vs systemd service (right)
    node(90, 174, 320, 74, 'bash  (alice login shell)', 'umask 0002', 'set at login by pam_umask (usergroups)')
    node(540, 174, 280, 74, 'nginx.service  (daemon)', 'UMask=0027', 'set in unit file; ignores shell profiles', hi=True)

    # Tier 2 -> Tier 3 arrows (left splits into two children; right spawns worker)
    b.append('<path class="line" d="M 210 248 L 210 268 L 135 268 L 135 288"/>')
    b.append(arrow_head(135, 294, 'down', 'arrow'))

    b.append('<path class="line-hi" d="M 290 248 L 290 268 L 390 268 L 390 288"/>')
    b.append(arrow_head(390, 294, 'down', 'arrow-hi'))

    b.append('<line class="line" x1="680" y1="248" x2="680" y2="288"/>')
    b.append(arrow_head(680, 294, 'down', 'arrow'))

    # Tier 3 nodes
    node(20, 294, 230, 74, 'touch notes.txt', 'inherits 0002 -> 0664', 'rw-rw-r-- in alice:alice')
    node(270, 294, 240, 74, 'subshell (umask 0077; ...)', 'sets 0077 -> 0600', 'parent bash stays 0002', hi=True)
    node(550, 294, 260, 74, 'nginx worker process', 'inherits 0027 -> 0640', 'access.log readable by group only')

    # Footer note
    b.append('<text class="muted node-s" x="20" y="392">Note: POSIX threads in one process share a single umask (CLONE_FS), so calling umask() from one thread affects all sibling threads.</text>')

    write_svg(
        'inheritance',
        w,
        h,
        'Process tree showing umask inheritance. systemd (PID 1) starts with 0022. On the left, alice login shell gets 0002 from pam_umask; touch inherits 0002 to create 0664 files, while a subshell setting umask 0077 creates 0600 files without changing the parent shell. On the right, nginx.service sets UMask=0027 in its unit file, and its worker inherits 0027 to create 0640 logs.',
        b,
    )


if __name__ == '__main__':
    draw_stencil()
    draw_bitwise()
    draw_inheritance()

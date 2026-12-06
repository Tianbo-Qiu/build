"""Draws the tensor example in content/ai/deep-learning/gradients: shapes.svg.

Usage: python3 scripts/gradient-shapes.py content/ai/deep-learning/gradients

Plain SVG in the site's greys, with its own dark-mode colors. The top row is
the forward pass, y = W x and L = y1^2 + y2^2, with W a 2 x 3 matrix and x a
vector of 3; each tensor is drawn as its grid of numbers. The bottom row is
W.grad, in the site's link blue with a blue border: a 2 x 3 matrix like W,
whose entry in each row and column is 2 times that
row's y times that column's x. The values are the ones a
PyTorch 2.15 run printed. The SVG is 840px wide and shrinks to fit the
column.
"""
import sys
out = sys.argv[1]
W_, H_ = 840, 440
MONO = '"JetBrains Mono",Menlo,Consolas,monospace'

STYLE = f'''<style>
.ink{{fill:#222}} .muted{{fill:#666}} .new{{fill:#0645ad}}
.cell{{fill:none;stroke:#222;stroke-width:1.5}} .gcell{{fill:none;stroke:#0645ad;stroke-width:2}}
text{{font-family:"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif;font-size:24px}}
.num{{font-family:{MONO};font-size:22px}} .op{{font-size:30px}}
@media (prefers-color-scheme: dark){{.ink{{fill:#ddd}}.muted{{fill:#aaa}}.new{{fill:#8ab4f8}}.cell{{stroke:#ddd}}.gcell{{stroke:#8ab4f8}}}}
</style>'''


def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def text(x, y, t, cls, anchor='middle'):
    return f'<text class="{cls}" x="{x:.0f}" y="{y:.0f}" text-anchor="{anchor}">{esc(t)}</text>'


def grid(x, y, rows, name, cw=78, ch=48, cell='cell', num='num ink', label='ink'):
    """rows: lists of numbers as text. Draws the name above the grid."""
    s = [text(x + cw * len(rows[0]) / 2, y - 14, name, label)]
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            s.append(f'<rect class="{cell}" x="{x + j * cw}" y="{y + i * ch}" width="{cw}" height="{ch}"/>')
            s.append(text(x + j * cw + cw / 2, y + i * ch + ch / 2 + 8, v, num))
    return s


s = []
TOP = 100
s.append(text(20, 30, 'Forward: y = W x, then the loss L', 'ink', 'start'))
s += grid(20, TOP, [['0.1', '0.2', '0.3'], ['0.4', '0.5', '0.6']], 'W, 2 × 3')
s.append(text(282, TOP + 58, '×', 'ink op'))
s += grid(310, TOP - 24, [['1'], ['2'], ['3']], 'x, 3')
s.append(text(420, TOP + 58, '=', 'ink op'))
s += grid(448, TOP, [['1.4'], ['3.2']], 'y, 2')
s.append(text(560, TOP + 58, '→', 'ink op'))
s.append(text(592, TOP + 46, 'L = y₁² + y₂²', 'ink', 'start'))
s.append(text(592, TOP + 80, '= 12.2', 'num ink', 'start'))

BOT = 320
s.append(text(20, BOT - 58, 'Backward: L.backward() fills W.grad, the shape of W', 'new', 'start'))
s += grid(20, BOT, [['2.8', '5.6', '8.4'], ['6.4', '12.8', '19.2']], 'W.grad, 2 × 3',
          cell='gcell', num='num new', label='new')
s.append(text(282, BOT + 42, 'each entry = 2 × its row’s y × its column’s x', 'new', 'start'))
s.append(text(282, BOT + 76, 'row 1: 2 × 1.4 × (1, 2, 3)', 'muted', 'start'))
s.append(text(282, BOT + 106, 'row 2: 2 × 3.2 × (1, 2, 3)', 'muted', 'start'))

title = ('A weight matrix and its gradient. Forward: W, a 2 × 3 matrix with rows 0.1, 0.2, 0.3 and 0.4, 0.5, 0.6, '
         'times x = (1, 2, 3) gives y = (1.4, 3.2), and the loss L = y₁² + y₂² is 12.2. Below, in blue: W.grad is '
         'also 2 × 3, with rows 2.8, 5.6, 8.4 and 6.4, 12.8, 19.2, because each entry is 2 times its row’s y, times its column’s x.')
head = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W_} {H_}" width="{W_}" height="{H_}" role="img" aria-label="{esc(title)}">'
open(f'{out}/shapes.svg', 'w').write('\n'.join([head, STYLE] + s + ['</svg>']) + '\n')

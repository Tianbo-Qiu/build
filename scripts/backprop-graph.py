"""Draws the one-neuron graph in content/ai/deep-learning/backpropagation: neuron.svg.

Usage: python3 scripts/backprop-graph.py content/ai/deep-learning/backpropagation

Plain SVG in the site's greys, with its own dark-mode colors, laid out like
scripts/autograd-graph.py. The neuron is u = w * x, z = u + b, a = sigmoid(z),
and L = binary cross-entropy of a against y, with x = 2, w = 0.5, b = -0.5,
and y = 1. The forward pass runs left to right; each box shows its result,
its value, and its local derivative. The backward pass is in the site's link
blue: under each box, the derivative of the loss with respect to its result,
and in the leaves w and b, their gradients, with a blue border. The values are
the ones a PyTorch 2.15 run printed. The SVG is 960px wide, so on phones it
scrolls sideways instead of shrinking.
"""
import sys
out = sys.argv[1]
W, H = 960, 420
MONO = '"JetBrains Mono",Menlo,Consolas,monospace'

STYLE = f'''<style>
.ink{{fill:#222}} .muted{{fill:#666}} .new{{fill:#0645ad}}
.box{{fill:none;stroke:#222;stroke-width:2}} .grad{{fill:none;stroke:#0645ad;stroke-width:2.5}}
.arrow{{stroke:#222;stroke-width:2;fill:none}} .head{{fill:#222}}
.back{{stroke:#0645ad;stroke-width:2.5;fill:none}} .bhead{{fill:#0645ad}}
text{{font-family:"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif;font-size:22px}}
.num{{font-family:{MONO};font-size:20px}} .fn{{font-family:{MONO};font-size:16px}}
@media (prefers-color-scheme: dark){{.ink{{fill:#ddd}}.muted{{fill:#aaa}}.new{{fill:#8ab4f8}}.box{{stroke:#ddd}}.grad{{stroke:#8ab4f8}}.arrow{{stroke:#ddd}}.head{{fill:#ddd}}.back{{stroke:#8ab4f8}}.bhead{{fill:#8ab4f8}}}}
</style>'''


def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def text(x, y, t, cls):
    return f'<text class="{cls}" x="{x:.0f}" y="{y:.0f}" text-anchor="middle">{esc(t)}</text>'


def box(x, y, w, h, lines, border='box'):
    """lines: (text, class) from top to bottom."""
    s = [f'<rect class="{border}" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>']
    for i, (t, cls) in enumerate(lines):
        s.append(text(x + w / 2, y + 30 + 28 * i, t, cls))
    return s


def arrow(x1, y1, x2, y2, line='arrow', head='head'):
    """A straight arrow, horizontal or vertical, with its head at (x2, y2)."""
    dx, dy = (x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1)
    s = f'<line class="{line}" x1="{x1}" y1="{y1}" x2="{x2 - dx * 12}" y2="{y2 - dy * 12}"/>'
    if dx:
        p = f'M{x2} {y2} L{x2 - dx * 16} {y2 - 8} L{x2 - dx * 16} {y2 + 8} Z'
    else:
        p = f'M{x2} {y2} L{x2 - 8} {y2 - dy * 16} L{x2 + 8} {y2 - dy * 16} Z'
    return s + f'<path class="{head}" d="{p}"/>'


BW, GAP, L = 156, 38, 20
col = [L + i * (BW + GAP) for i in range(5)]
TOP, TH = 20, 96
MID, MH = 164, 124

s = []
s += box(col[1], TOP, BW, TH, [('x', 'ink'), ('2', 'num muted'), ('no grad', 'muted')])
s += box(col[2], TOP, BW, TH, [('b', 'ink'), ('−0.5', 'num muted'), ('grad −0.378', 'new')], 'grad')
s += box(col[4], TOP, BW, TH, [('y', 'ink'), ('1', 'num muted'), ('no grad', 'muted')])
for c in (col[1], col[2], col[4]):
    s.append(arrow(c + BW / 2, TOP + TH, c + BW / 2, MID))

s += box(col[0], MID, BW, MH, [('w', 'ink'), ('0.5', 'num muted'), ('grad −0.755', 'new')], 'grad')
ops = [('u = w × x', '1', 'du/dw = x = 2', '∂L/∂u = −0.378'),
       ('z = u + b', '0.5', 'dz/du = 1', '∂L/∂z = −0.378'),
       ('a = σ(z)', '0.6225', 'da/dz = 0.235', '∂L/∂a = −1.607'),
       ('L = −log a', '0.4741', 'dL/da = −1/a', '∂L/∂L = 1')]
for i, (name, val, local, g) in enumerate(ops, 1):
    s += box(col[i], MID, BW, MH, [(name, 'ink'), (val, 'num muted'), (local, 'fn muted')])
    s.append(text(col[i] + BW / 2, MID + MH + 32, g, 'fn new'))
for i in range(4):
    s.append(arrow(col[i] + BW, MID + MH / 2, col[i + 1], MID + MH / 2))

by = MID + MH + 62
s.append(arrow(col[4] + BW, by, col[0] + 8, by, 'back', 'bhead'))
s.append(f'<text class="new" x="{col[0]}" y="{by + 40}">backward: multiply local derivatives, from L back to w and b</text>')

title = ('One neuron as a graph, with x = 2, w = 0.5, b = −0.5, and y = 1. Forward, left to right: '
         'u = w × x is 1, z = u + b is 0.5, a = σ(z) is 0.6225, and the loss L = −log a is 0.4741, '
         'because y is 1. The local derivatives are du/dw = x = 2, dz/du = dz/db = 1, da/dz = 0.235, '
         'and dL/da = −1/a. Backward, right to left, in blue: ∂L/∂L is 1, ∂L/∂a is −1.607, ∂L/∂z and '
         '∂L/∂u are −0.378, so b.grad is −0.378 and w.grad is −0.755. x and y get no gradient.')
head = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(title)}">'
open(f'{out}/neuron.svg', 'w').write('\n'.join([head, STYLE] + s + ['</svg>']) + '\n')

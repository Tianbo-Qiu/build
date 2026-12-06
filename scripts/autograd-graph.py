"""Draws the computation graph in content/ai/deep-learning/autograd: graph.svg.

Usage: python3 scripts/autograd-graph.py content/ai/deep-learning/autograd

Plain SVG in the site's greys, with its own dark-mode colors. The graph is
loss = (w * x + b - y) ** 2 with w = 2, x = 3, b = 1, y = 10. The forward
pass runs left to right along the middle row, with the inputs x, b, and y
coming in from above. Each operation's box shows its result, its value, and
the grad_fn node PyTorch recorded for it. The backward pass is in the site's
link blue: under each operation, the derivative of the loss with respect to
its result, and in the leaves w and b, the .grad that backward() fills in,
with a blue border. The values are the ones a PyTorch 2.15 run printed. The
SVG is 960px wide, so on phones it scrolls sideways instead of shrinking.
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
TOP, TH = 20, 96          # inputs above
MID, MH = 164, 124        # the chain of operations

s = []
# Inputs from above: x into the multiply, b into the add, y into the subtract.
s += box(col[1], TOP, BW, TH, [('x', 'ink'), ('3', 'num muted'), ('no grad', 'muted')])
s += box(col[2], TOP, BW, TH, [('b', 'ink'), ('1', 'num muted'), ('grad −6', 'new')], 'grad')
s += box(col[3], TOP, BW, TH, [('y', 'ink'), ('10', 'num muted'), ('no grad', 'muted')])
for c in col[1:4]:
    s.append(arrow(c + BW / 2, TOP + TH, c + BW / 2, MID))

# The chain: w, then each operation's result.
s += box(col[0], MID, BW, MH, [('w', 'ink'), ('2', 'num muted'), ('grad −18', 'new')], 'grad')
ops = [('p = w × x', '6', 'MulBackward0', '∂loss/∂p = −6'),
       ('z = p + b', '7', 'AddBackward0', '∂loss/∂z = −6'),
       ('d = z − y', '−3', 'SubBackward0', '∂loss/∂d = −6'),
       ('loss = d²', '9', 'PowBackward0', '∂loss/∂loss = 1')]
for i, (name, val, fn, g) in enumerate(ops, 1):
    s += box(col[i], MID, BW, MH, [(name, 'ink'), (val, 'num muted'), (fn, 'fn muted')])
    s.append(text(col[i] + BW / 2, MID + MH + 32, g, 'fn new'))
for i in range(4):
    s.append(arrow(col[i] + BW, MID + MH / 2, col[i + 1], MID + MH / 2))

# The backward pass, right to left, labeled in words.
by = MID + MH + 62
s.append(arrow(col[4] + BW, by, col[0] + 8, by, 'back', 'bhead'))
s.append(f'<text class="new" x="{col[0]}" y="{by + 40}">loss.backward(): the chain rule, from loss back to w and b</text>')

title = ('The computation graph of loss = (w × x + b − y)², with w = 2, x = 3, b = 1, and y = 10. '
         'Forward, left to right: p = w × x is 6 (MulBackward0), z = p + b is 7 (AddBackward0), '
         'd = z − y is −3 (SubBackward0), and loss = d² is 9 (PowBackward0). Backward, right to left, '
         'in blue: the derivative of the loss is 1 at loss, −6 at d, z, and p, so b.grad is −6 and '
         'w.grad is −18. x and y get no gradient.')
head = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(title)}">'
open(f'{out}/graph.svg', 'w').write('\n'.join([head, STYLE] + s + ['</svg>']) + '\n')

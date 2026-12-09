"""Draws the figures in content/ai/deep-learning/digit-classifier: digits.svg,
accuracy.svg, and mistakes.svg.

Usage: python3 scripts/digit-charts.py content/ai/deep-learning/digit-classifier

Plain SVG in the site's greys, with their own dark-mode colors. The digits are
8 x 8 images from the UCI Optical Recognition of Handwritten Digits dataset
(Alpaydin and Kaynak, 1998, CC BY 4.0), each pixel a count from 0 to 16 drawn
as a shade of the ink color. The accuracy curves and the misread digits come
from one PyTorch 2.15 run of the note's program, with seed 0: 50 epochs of
a 64-32-10 network, SGD at learning rate 0.5, batches of 32.
"""
import sys
out = sys.argv[1]
MONO = '"JetBrains Mono",Menlo,Consolas,monospace'
STYLE = f'''<style>
.ink{{fill:#222}} .muted{{fill:#666}} .new{{fill:#0645ad}} .px{{fill:#222}} .paper{{fill:#fff}}
.edge{{fill:none;stroke:#ccc;stroke-width:1}} .grid{{stroke:#e5e5e5}} .axis{{stroke:#999}}
.solid{{stroke:#222;stroke-width:3;fill:none}} .dash{{stroke:#222;stroke-width:3;fill:none;stroke-dasharray:10 7}}
.dot{{fill:#0645ad}} .on{{fill:#fff}} .off{{fill:#222}}
text{{font-family:"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif;font-size:24px}}
.num{{font-family:{MONO};font-size:20px}}
@media (prefers-color-scheme: dark){{.ink{{fill:#ddd}}.muted{{fill:#aaa}}.new{{fill:#8ab4f8}}.px{{fill:#ddd}}
.paper{{fill:#1a1a1a}}.edge{{stroke:#444}}.grid{{stroke:#333}}.axis{{stroke:#666}}.solid,.dash{{stroke:#ddd}}
.dot{{fill:#8ab4f8}}.on{{fill:#111}}.off{{fill:#ddd}}}}
</style>'''
EXAMPLE = [0, 1, 8, 12, 11, 4, 0, 0, 0, 12, 16, 11, 15, 14, 0, 0, 0, 3, 3, 3, 16, 11, 0, 0, 0, 0, 1, 13, 16, 1, 0, 0, 0, 0, 0, 5, 16, 7, 0, 0, 0, 0, 0, 0, 12, 14, 0, 0, 0, 0, 0, 7, 16, 9, 0, 0, 0, 0, 10, 13, 7, 0, 0, 0]
EXAMPLE_LABEL = 3
EXAMPLES = [[0, 1, 6, 15, 12, 1, 0, 0, 0, 7, 16, 6, 6, 10, 0, 0, 0, 8, 16, 2, 0, 11, 2, 0, 0, 5, 16, 3, 0, 5, 7, 0, 0, 7, 13, 3, 0, 8, 7, 0, 0, 4, 12, 0, 1, 13, 5, 0, 0, 0, 14, 9, 15, 9, 0, 0, 0, 0, 6, 14, 7, 1, 0, 0], [0, 0, 0, 3, 16, 11, 1, 0, 0, 0, 0, 8, 16, 16, 1, 0, 0, 0, 0, 9, 16, 14, 0, 0, 0, 1, 7, 16, 16, 11, 0, 0, 0, 9, 16, 16, 16, 8, 0, 0, 0, 1, 8, 6, 16, 7, 0, 0, 0, 0, 0, 5, 16, 9, 0, 0, 0, 0, 0, 2, 14, 14, 1, 0], [0, 0, 11, 16, 10, 1, 0, 0, 0, 4, 16, 10, 15, 8, 0, 0, 0, 4, 16, 3, 11, 13, 0, 0, 0, 1, 14, 6, 9, 14, 0, 0, 0, 0, 0, 0, 12, 10, 0, 0, 0, 0, 0, 6, 16, 6, 0, 0, 0, 0, 5, 15, 15, 8, 8, 3, 0, 0, 10, 16, 16, 16, 16, 6], [0, 0, 7, 11, 11, 6, 0, 0, 0, 9, 16, 12, 10, 14, 0, 0, 0, 5, 2, 0, 4, 14, 0, 0, 0, 0, 1, 5, 14, 6, 0, 0, 0, 1, 15, 16, 16, 10, 0, 0, 0, 0, 7, 4, 4, 15, 6, 0, 0, 0, 5, 4, 8, 13, 12, 0, 0, 0, 14, 16, 12, 10, 1, 0], [0, 0, 0, 3, 11, 16, 0, 0, 0, 0, 5, 16, 11, 13, 7, 0, 0, 3, 15, 8, 1, 15, 6, 0, 0, 11, 16, 16, 16, 16, 10, 0, 0, 1, 4, 4, 13, 10, 2, 0, 0, 0, 0, 0, 15, 4, 0, 0, 0, 0, 0, 3, 16, 0, 0, 0, 0, 0, 0, 1, 15, 2, 0, 0], [0, 0, 1, 11, 13, 11, 7, 0, 0, 0, 9, 14, 6, 4, 3, 0, 0, 0, 16, 12, 16, 15, 2, 0, 0, 5, 16, 10, 4, 12, 6, 0, 0, 1, 1, 0, 0, 10, 4, 0, 0, 0, 0, 0, 5, 10, 0, 0, 0, 0, 0, 8, 15, 3, 0, 0, 0, 0, 1, 13, 5, 0, 0, 0], [0, 0, 5, 14, 4, 0, 0, 0, 0, 0, 13, 8, 0, 0, 0, 0, 0, 3, 14, 4, 0, 0, 0, 0, 0, 6, 16, 14, 9, 2, 0, 0, 0, 4, 16, 3, 4, 11, 2, 0, 0, 0, 14, 3, 0, 4, 11, 0, 0, 0, 10, 8, 4, 11, 12, 0, 0, 0, 4, 12, 14, 7, 0, 0], [0, 0, 8, 15, 16, 13, 0, 0, 0, 1, 11, 9, 11, 16, 1, 0, 0, 0, 0, 0, 7, 14, 0, 0, 0, 0, 3, 4, 14, 12, 2, 0, 0, 1, 16, 16, 16, 16, 10, 0, 0, 2, 12, 16, 10, 0, 0, 0, 0, 0, 2, 16, 4, 0, 0, 0, 0, 0, 9, 14, 0, 0, 0, 0], [0, 0, 3, 13, 13, 2, 0, 0, 0, 6, 16, 12, 10, 8, 0, 0, 0, 9, 15, 12, 16, 6, 0, 0, 0, 10, 16, 16, 13, 0, 0, 0, 0, 1, 12, 16, 12, 14, 4, 0, 0, 0, 11, 8, 0, 3, 12, 0, 0, 0, 13, 11, 8, 13, 12, 0, 0, 0, 3, 15, 11, 6, 0, 0], [0, 0, 0, 4, 13, 16, 16, 3, 0, 0, 8, 16, 9, 12, 16, 4, 0, 7, 16, 3, 3, 15, 13, 0, 0, 9, 15, 14, 16, 16, 6, 0, 0, 1, 8, 7, 12, 15, 0, 0, 0, 0, 0, 0, 13, 10, 0, 0, 0, 0, 0, 3, 15, 6, 0, 0, 0, 0, 0, 5, 15, 4, 0, 0]]
MISTAKES = [[7, 5, 1.0, [0, 0, 0, 10, 12, 15, 16, 13, 0, 0, 6, 15, 6, 4, 14, 9, 0, 0, 10, 6, 0, 3, 14, 2, 0, 1, 14, 1, 0, 12, 6, 0, 0, 0, 3, 0, 5, 13, 0, 0, 0, 0, 0, 1, 13, 3, 0, 0, 0, 0, 0, 6, 13, 0, 0, 0, 0, 0, 0, 14, 6, 0, 0, 0]], [7, 5, 0.95, [0, 0, 1, 8, 11, 13, 15, 3, 0, 0, 7, 16, 10, 10, 16, 5, 0, 1, 13, 3, 0, 9, 14, 0, 0, 3, 15, 0, 2, 15, 4, 0, 0, 5, 8, 0, 10, 11, 0, 0, 0, 0, 0, 2, 15, 4, 0, 0, 0, 0, 0, 8, 14, 0, 0, 0, 0, 0, 0, 13, 7, 0, 0, 0]], [7, 5, 0.92, [0, 0, 2, 12, 12, 12, 9, 2, 0, 0, 9, 15, 12, 13, 16, 5, 0, 0, 12, 8, 0, 8, 10, 0, 0, 1, 16, 3, 3, 15, 2, 0, 0, 1, 3, 0, 12, 7, 0, 0, 0, 0, 0, 4, 13, 0, 0, 0, 0, 0, 0, 13, 9, 0, 0, 0, 0, 0, 3, 15, 3, 0, 0, 0]], [7, 5, 0.8, [0, 0, 6, 12, 12, 15, 16, 6, 0, 2, 15, 16, 14, 16, 15, 3, 0, 3, 16, 6, 6, 16, 6, 0, 0, 7, 15, 4, 14, 11, 0, 0, 0, 1, 2, 8, 15, 3, 0, 0, 0, 0, 1, 16, 9, 0, 0, 0, 0, 0, 6, 16, 4, 0, 0, 0, 0, 0, 8, 16, 3, 0, 0, 0]], [2, 1, 0.99, [0, 0, 0, 0, 11, 15, 4, 0, 0, 0, 0, 3, 16, 16, 12, 0, 0, 0, 0, 8, 14, 16, 12, 0, 0, 0, 0, 5, 10, 16, 6, 0, 0, 1, 7, 11, 16, 13, 0, 0, 0, 9, 16, 16, 14, 1, 0, 0, 0, 3, 8, 14, 16, 9, 0, 0, 0, 0, 0, 1, 11, 16, 12, 0]], [8, 1, 0.99, [0, 0, 0, 2, 15, 5, 0, 0, 0, 0, 2, 4, 10, 12, 0, 0, 0, 3, 15, 14, 10, 8, 0, 0, 0, 8, 15, 1, 11, 4, 0, 0, 0, 1, 8, 15, 16, 0, 0, 0, 0, 0, 0, 6, 16, 12, 1, 0, 0, 0, 0, 4, 14, 15, 4, 0, 0, 0, 0, 2, 14, 11, 0, 0]], [3, 2, 0.9, [0, 0, 3, 15, 16, 12, 0, 0, 0, 0, 6, 16, 6, 14, 6, 0, 0, 0, 0, 3, 1, 15, 6, 0, 0, 0, 0, 1, 14, 16, 3, 0, 0, 5, 8, 2, 13, 16, 3, 0, 0, 5, 16, 0, 0, 9, 13, 0, 0, 1, 15, 11, 8, 12, 16, 1, 0, 0, 3, 14, 16, 16, 9, 0]], [3, 5, 1.0, [0, 1, 7, 13, 16, 13, 0, 0, 0, 7, 16, 16, 16, 14, 0, 0, 0, 1, 7, 16, 10, 1, 0, 0, 0, 1, 16, 15, 0, 0, 0, 0, 0, 0, 8, 15, 14, 3, 0, 0, 0, 0, 0, 1, 14, 15, 3, 0, 0, 0, 1, 5, 13, 16, 7, 0, 0, 0, 8, 15, 10, 6, 0, 0]], [7, 9, 0.97, [0, 0, 2, 12, 8, 7, 6, 2, 0, 0, 9, 16, 15, 16, 16, 5, 0, 0, 13, 11, 0, 10, 14, 0, 0, 0, 11, 3, 2, 15, 4, 0, 0, 0, 0, 0, 11, 9, 0, 0, 0, 0, 0, 8, 16, 4, 0, 0, 0, 0, 0, 15, 12, 0, 0, 0, 0, 0, 4, 16, 2, 0, 0, 0]], [1, 8, 0.98, [0, 0, 5, 15, 13, 12, 4, 0, 0, 0, 11, 16, 16, 14, 0, 0, 0, 0, 16, 16, 16, 8, 0, 0, 0, 4, 16, 16, 15, 3, 0, 0, 0, 2, 16, 16, 8, 0, 0, 0, 0, 0, 16, 15, 3, 0, 0, 0, 0, 0, 10, 16, 4, 0, 0, 0, 0, 0, 8, 15, 3, 0, 0, 0]], [6, 4, 0.97, [0, 0, 1, 13, 3, 0, 0, 0, 0, 0, 7, 14, 2, 0, 0, 0, 0, 0, 13, 13, 8, 5, 0, 0, 0, 2, 15, 15, 12, 15, 5, 0, 0, 7, 16, 4, 0, 12, 8, 0, 0, 2, 15, 7, 0, 12, 6, 0, 0, 0, 5, 15, 5, 15, 5, 0, 0, 0, 0, 13, 16, 9, 0, 0]], [8, 9, 0.81, [0, 0, 0, 4, 14, 14, 1, 0, 0, 0, 3, 14, 12, 10, 4, 0, 0, 3, 13, 4, 0, 8, 6, 0, 0, 3, 15, 9, 2, 15, 1, 0, 0, 0, 2, 10, 16, 13, 0, 0, 0, 0, 0, 0, 12, 14, 4, 0, 0, 0, 0, 2, 12, 9, 3, 0, 0, 0, 0, 2, 16, 14, 0, 0]]]
CURVE = [[1, 0.9205, 0.9194], [2, 0.9425, 0.9162], [3, 0.9264, 0.911], [4, 0.9679, 0.9508], [5, 0.9641, 0.9445], [6, 0.9188, 0.8995], [7, 0.9777, 0.9665], [8, 0.9648, 0.9466], [9, 0.9878, 0.9675], [10, 0.9822, 0.956], [11, 0.978, 0.9518], [12, 0.9874, 0.9634], [13, 0.993, 0.9686], [14, 0.9888, 0.9665], [15, 0.9909, 0.9602], [16, 0.9955, 0.9707], [17, 0.9944, 0.9696], [18, 0.9958, 0.9686], [19, 0.9965, 0.9686], [20, 0.9815, 0.9539], [21, 0.9983, 0.9717], [22, 0.9944, 0.9665], [23, 0.9874, 0.9634], [24, 0.9983, 0.9717], [25, 0.9899, 0.9654], [26, 0.993, 0.9623], [27, 0.9976, 0.9675], [28, 0.9976, 0.9717], [29, 0.9986, 0.9686], [30, 0.9997, 0.9749], [31, 0.9993, 0.9675], [32, 0.992, 0.9686], [33, 0.9997, 0.9728], [34, 0.9979, 0.9717], [35, 0.9997, 0.9728], [36, 0.9997, 0.9686], [37, 0.9979, 0.9634], [38, 0.9993, 0.9738], [39, 0.9997, 0.9728], [40, 0.9997, 0.9696], [41, 0.9993, 0.9738], [42, 0.9997, 0.9738], [43, 0.9997, 0.9738], [44, 1.0, 0.9738], [45, 0.9997, 0.9707], [46, 0.9993, 0.9738], [47, 1.0, 0.9738], [48, 1.0, 0.9749], [49, 1.0, 0.9728], [50, 1.0, 0.9738]]
BEST_EPOCH = 30
TEST = 0.9583


def svg(w, h, label, body):
    return '\n'.join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
                      f'role="img" aria-label="{label}">', STYLE] + body + ['</svg>']) + '\n'


def text(x, y, t, cls='ink', anchor='middle'):
    return f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}">{t}</text>'


def digit(x, y, pixels, cell, numbers=False):
    """An 8 x 8 image: each pixel a square whose opacity is its count out of 16."""
    s = [f'<rect class="paper" x="{x}" y="{y}" width="{8*cell}" height="{8*cell}"/>']
    for i, v in enumerate(pixels):
        cx, cy = x + (i % 8) * cell, y + (i // 8) * cell
        if v:
            s.append(f'<rect class="px" x="{cx}" y="{cy}" width="{cell}" height="{cell}" fill-opacity="{v/16:.3f}"/>')
        if numbers:
            s.append(f'<text class="num {"on" if v >= 9 else "off"}" x="{cx+cell/2}" y="{cy+cell/2+7}" '
                     f'text-anchor="middle">{v}</text>')
    if numbers:
        for k in range(9):
            s.append(f'<line class="edge" x1="{x+k*cell}" x2="{x+k*cell}" y1="{y}" y2="{y+8*cell}"/>')
            s.append(f'<line class="edge" x1="{x}" x2="{x+8*cell}" y1="{y+k*cell}" y2="{y+k*cell}"/>')
    else:
        s.append(f'<rect class="edge" x="{x}" y="{y}" width="{8*cell}" height="{8*cell}"/>')
    return s


# digits.svg: the 8 as numbers, and one example of each digit.
body = []
body += digit(0, 40, EXAMPLE, 48, numbers=True)
body.append(text(192, 24, f'One {EXAMPLE_LABEL}: 64 numbers from 0 to 16'))
for d, px in enumerate(EXAMPLES):
    x = 440 + (d % 2) * 90
    y = 40 + (d // 2) * 78
    body += digit(x, y, px, 7)
    body.append(text(x + 66, y + 38, str(d), 'muted', 'start'))
body.append(text(500, 24, 'One of each'))
open(f'{out}/digits.svg', 'w').write(svg(620, 434, (
    f'An 8 x 8 image of a handwritten {EXAMPLE_LABEL}, each square labeled with its count of dark pixels from 0 to 16, '
    'and beside it one small image of each digit from 0 to 9.'), body))

# accuracy.svg: training and validation accuracy by epoch, and the test result.
W, H = 900, 520
L, R, T, B = 90, 230, 30, 72
def x(e): return L + (e - 1) / 49 * (W - L - R)
def y(a): return T + (1 - (a - 0.88) / 0.12) * (H - T - B)
body = []
for a in (0.88, 0.90, 0.92, 0.94, 0.96, 0.98, 1.00):
    body.append(f'<line class="grid" x1="{L}" x2="{W-R}" y1="{y(a):.1f}" y2="{y(a):.1f}"/>')
    body.append(text(L - 12, y(a) + 8, f'{a*100:.0f}%', 'muted', 'end'))
for e in (1, 10, 20, 30, 40, 50):
    body.append(text(x(e), H - B + 32, str(e), 'muted'))
body.append(f'<line class="axis" x1="{L}" x2="{W-R}" y1="{H-B}" y2="{H-B}"/>')
body.append(text(L, H - 6, 'Accuracy after each epoch', 'muted', 'start'))
for cls, k in (('solid', 1), ('dash', 2)):
    pts = ' '.join(f'{x(c[0]):.1f},{y(c[k]):.1f}' for c in CURVE)
    body.append(f'<polyline class="{cls}" points="{pts}"/>')
last = CURVE[-1]
body.append(text(W - R + 14, y(last[1]) + 2, f'training {last[1]*100:.1f}%', 'ink', 'start'))
body.append(text(W - R + 14, y(last[2]) + 14, f'validation {last[2]*100:.1f}%', 'ink', 'start'))
body.append(f'<circle class="dot" cx="{x(BEST_EPOCH):.1f}" cy="{y(TEST):.1f}" r="8"/>')
body.append(text(W - R + 14, y(TEST) + 22, f'test {TEST*100:.1f}%', 'new', 'start'))
body.append(text(W - R + 14, y(TEST) + 50, f'(epoch {BEST_EPOCH}, once)', 'new', 'start'))
open(f'{out}/accuracy.svg', 'w').write(svg(W, H, (
    f'Accuracy by epoch, from 1 to 50. Training accuracy, solid, rises from {CURVE[0][1]*100:.0f}% to '
    f'{last[1]*100:.1f}%. Validation accuracy, dashed, rises from {CURVE[0][2]*100:.0f}% to {last[2]*100:.1f}% '
    f'and stays below it. In blue, one point: the test accuracy of the epoch-{BEST_EPOCH} weights, {TEST*100:.1f}%.'),
    body))

def pct(p):
    # Probabilities are stored to two places; 1.00 means at least 0.995.
    return '>99%' if p >= 0.995 else f'{p*100:.0f}%'


# mistakes.svg: test digits the model got wrong.
body = []
for i, (label, pred, conf, px) in enumerate(MISTAKES):
    cx, cy = (i % 6) * 150, (i // 6) * 200
    body += digit(cx + 11, cy, px, 16)
    body.append(text(cx + 75, cy + 158, f'a {label}', 'ink'))
    body.append(text(cx + 75, cy + 186, f'read {pred}, {pct(conf)}', 'new'))
open(f'{out}/mistakes.svg', 'w').write(svg(890, 390, (
    'Twelve test digits the model misread, each labeled with the true digit and, in blue, the digit the model '
    'read and its probability: ' + '; '.join(f'a {l} read as {p}, {pct(c)}' for l, p, c, _ in MISTAKES) + '.'),
    body))

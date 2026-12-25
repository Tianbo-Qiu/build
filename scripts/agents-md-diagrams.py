"""Draws the figures in content/ai/agentic/agents-md:
hierarchy.svg, context-budget.svg, and enforcement-ladder.svg.

Usage: python3 scripts/agents-md-diagrams.py content/ai/agentic/agents-md

Plain SVG in the site's greys and link blue (#0645ad / #8ab4f8), with
dark-mode styles.
"""
import html
import os
import sys
import xml.etree.ElementTree as ET

out = sys.argv[1] if len(sys.argv) > 1 else 'content/ai/agentic/agents-md'
os.makedirs(out, exist_ok=True)

MONO = '"JetBrains Mono",Menlo,Consolas,monospace'
SANS = '"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif'

BASE_STYLE = f'''
.ink{{fill:#222}} .muted{{fill:#666}} .accent{{fill:#0645ad}}
.paper{{fill:#fff}} .band{{fill:#f7f7f7}} .band-hi{{fill:#f2f6fc}}
.band-box{{fill:#f7f7f7;stroke:#ccc;stroke-width:1}}
.band-hi-box{{fill:#f2f6fc;stroke:#0645ad;stroke-width:1.2}}
.panel{{fill:#f6f6f6;stroke:#ccc;stroke-width:1.3}}
.panel-hi{{fill:#f2f6fc;stroke:#0645ad;stroke-width:1.5}}
.card{{fill:#fff;stroke:#bbb;stroke-width:1.3}}
.card-hi{{fill:#fff;stroke:#0645ad;stroke-width:1.7}}
.card-dash{{fill:#fff;stroke:#999;stroke-width:1.2;stroke-dasharray:5 4}}
.box-hi{{fill:#dce8fb;stroke:#0645ad;stroke-width:1.3}}
.pill-hi{{fill:#0645ad}} .pill-sub{{fill:#eee;stroke:#bbb;stroke-width:1.1}}
.line{{fill:none;stroke:#666;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.line-hi{{fill:none;stroke:#0645ad;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}}
.wall{{fill:none;stroke:#999;stroke-width:1.3;stroke-dasharray:6 4}}
.arrow{{fill:#666}} .arrow-hi{{fill:#0645ad}}
text{{font-family:{SANS};font-size:14px}}
.title{{font-size:19.5px;font-weight:600}}
.subtitle{{font-size:13.5px}}
.sec{{font-size:11.5px;font-weight:600;letter-spacing:0.05em}}
.hdr{{font-size:14.5px;font-weight:600}}
.node-t{{font-size:13.5px;font-weight:600}}
.node-s{{font-size:12px}}
.mono{{font-family:{MONO};font-size:11.4px}}
.mono-sm{{font-family:{MONO};font-size:10.6px}}
.step-num{{font-family:{MONO};font-size:11.5px;font-weight:700;fill:#fff}}
@media (prefers-color-scheme: dark){{
  .ink{{fill:#ddd}} .muted{{fill:#aaa}} .accent{{fill:#8ab4f8}}
  .paper{{fill:#111}} .band{{fill:#181818}} .band-hi{{fill:#151d2b}}
  .band-box{{fill:#181818;stroke:#444}}
  .band-hi-box{{fill:#151d2b;stroke:#8ab4f8}}
  .panel{{fill:#1a1a1a;stroke:#444}}
  .panel-hi{{fill:#151d2b;stroke:#8ab4f8}}
  .card{{fill:#161616;stroke:#555}} .card-hi{{fill:#161616;stroke:#8ab4f8}}
  .card-dash{{fill:#161616;stroke:#666}}
  .box-hi{{fill:#1a2b49;stroke:#8ab4f8}}
  .pill-hi{{fill:#8ab4f8}} .pill-sub{{fill:#222;stroke:#555}}
  .line{{stroke:#aaa}} .line-hi{{stroke:#8ab4f8}}
  .wall{{stroke:#555}}
  .arrow{{fill:#aaa}} .arrow-hi{{fill:#8ab4f8}}
  .step-num{{fill:#111}}
}}
'''


def esc(s):
    return html.escape(s)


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
        f'<circle class="pill-hi" cx="{cx}" cy="{cy}" r="10.5"/>'
        f'<text class="step-num" x="{cx}" y="{cy + 4}" text-anchor="middle">{num}</text>'
    )


def draw_hierarchy():
    """Shows how an agent walks from global config through repo root to the
    target subdirectory, with nearest-file precedence and override rules."""
    w, h = 860, 466
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">How coding agents discover and layer AGENTS.md files</text>')
    b.append('<text class="muted subtitle" x="20" y="54">Agents walk from global config to the active directory; closer files override broader ones above.</text>')

    # Left: Directory tree (x=20..366)
    b.append('<rect class="panel" x="20" y="74" width="346" height="320" rx="8"/>')
    b.append('<text class="muted sec" x="34" y="96">FILESYSTEM TREE (EDITING BILLING/INVOICE.GO)</text>')

    tree_rows = [
        (114, False, '~/.codex/AGENTS.md', 'Personal cross-repo defaults'),
        (174, False, '/repo/AGENTS.md', 'Repo build, test, and git rules'),
        (234, True, '/repo/services/billing/AGENTS.md', 'Package rules (closest wins)'),
        (294, True, '/repo/services/billing/AGENTS.override.md', 'Replaces AGENTS.md in same dir'),
    ]
    for idx, (y, hi, path, note) in enumerate(tree_rows):
        ccls = 'card-hi' if hi else 'card'
        pcls = 'accent mono-sm' if hi else 'ink mono-sm'
        b.append(f'<rect class="{ccls}" x="34" y="{y}" width="318" height="48" rx="6"/>')
        b.append(f'<text class="{pcls}" x="46" y="{y + 20}">{esc(path)}</text>')
        b.append(f'<text class="muted node-s" x="46" y="{y + 38}">{esc(note)}</text>')
        if idx < len(tree_rows) - 1:
            b.append(f'<line class="line" x1="193" y1="{y + 48}" x2="193" y2="{y + 58}"/>')
            b.append(arrow_head(193, y + 60, 'down', 'arrow'))

    b.append('<text class="muted node-s" x="34" y="378">Skipped: /repo/frontend/AGENTS.md (not on path)</text>')

    # Center arrows -> Right precedence stack
    b.append('<line class="line-hi" x1="366" y1="234" x2="414" y2="234"/>')
    b.append(arrow_head(416, 234, 'right', 'arrow-hi'))

    # Right: Precedence stack (lowest -> highest) (x=416..840)
    b.append('<rect class="panel-hi" x="416" y="74" width="424" height="320" rx="8"/>')
    b.append('<text class="accent sec" x="432" y="96">INSTRUCTION PRECEDENCE (LOWEST → HIGHEST)</text>')

    layers = [
        (114, False, '1', 'Global user instructions', '~/.codex/AGENTS.md or ~/.claude/CLAUDE.md'),
        (178, False, '2', 'Repository root AGENTS.md', 'Shared commands, invariants, and pointers'),
        (242, True, '3', 'Nearest subdirectory file', 'billing/AGENTS.override.md (replaces AGENTS.md)'),
        (306, True, '4', 'Direct user prompt in chat', 'Always overrides conflicting repository rules'),
    ]
    for y, hi, num, title, desc in layers:
        ccls = 'card-hi' if hi else 'card'
        tcls = 'accent node-t' if hi else 'ink node-t'
        b.append(f'<rect class="{ccls}" x="444" y="{y}" width="380" height="52" rx="6"/>')
        b.append(step_badge(434, y + 26, num))
        b.append(f'<text class="{tcls}" x="458" y="{y + 22}">{esc(title)}</text>')
        b.append(f'<text class="muted mono-sm" x="458" y="{y + 41}">{esc(desc)}</text>')

    # Footer bar noting byte cap
    b.append('<rect class="band-hi-box" x="20" y="410" width="820" height="40" rx="6"/>')
    b.append('<text class="ink node-s" x="430" y="435" text-anchor="middle">Some loaders cap total size (Codex defaults project_doc_max_bytes to 32 KiB) and stop past the cap.</text>')

    write_svg(
        'hierarchy', w, h,
        'Two-panel diagram showing how coding agents discover and layer AGENTS.md files. Left panel shows a directory tree from global ~/.codex/AGENTS.md through /repo/AGENTS.md down to /repo/services/billing/AGENTS.md and AGENTS.override.md, while skipping unrelated sibling directories such as frontend/. Right panel ranks precedence from lowest to highest: 1. Global user instructions, 2. Repository root AGENTS.md, 3. Nearest subdirectory file (in Codex, AGENTS.override.md replaces AGENTS.md in the same directory), and 4. Direct user prompt in chat. Footer notes that some loaders cap total size, such as Codex defaulting project_doc_max_bytes to 32 KiB.',
        b,
    )


def draw_context_budget():
    """Compares a bloated monolithic AGENTS.md against progressive disclosure."""
    w, h = 860, 424
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">Monolithic AGENTS.md vs. progressive disclosure</text>')
    b.append('<text class="muted subtitle" x="20" y="54">Root AGENTS.md loads on every session; keep it short and pull deeper specs on demand.</text>')

    # Left panel: Bloated anti-pattern
    b.append('<rect class="panel" x="20" y="74" width="400" height="330" rx="8"/>')
    b.append('<text class="ink hdr" x="34" y="100">Anti-pattern: 500-line root file</text>')
    b.append('<text class="muted node-s" x="34" y="120">Loaded in full on every single task, even 1-line fixes</text>')

    bad_blocks = [
        (134, 46, 'Pasted directory tree & architecture wiki', 'Drifts out of date as soon as files move'),
        (190, 46, 'Long style guide & formatting essays', 'Duplicates what ruff / eslint / gofmt enforce'),
        (246, 46, 'Appended one-off patches from past bugs', 'Contradictory rules dilute model attention'),
        (302, 46, 'Vague slogans ("write clean, bug-free code")', 'Zero verifiable signal; wastes token budget'),
    ]
    for y, ch, t, s in bad_blocks:
        b.append(f'<rect class="card-dash" x="34" y="{y}" width="372" height="{ch}" rx="6"/>')
        b.append(f'<text class="ink node-t" x="46" y="{y + 19}">{esc(t)}</text>')
        b.append(f'<text class="muted node-s" x="46" y="{y + 37}">{esc(s)}</text>')

    b.append('<text class="muted node-s" x="34" y="378">Result: higher token cost, skipped rules, silent truncation.</text>')

    # Right panel: Progressive disclosure
    b.append('<rect class="panel-hi" x="440" y="74" width="400" height="330" rx="8"/>')
    b.append('<text class="accent hdr" x="454" y="100">Best practice: progressive disclosure</text>')
    b.append('<text class="muted node-s" x="454" y="120">Lean root file + scoped files read only when relevant</text>')

    good_blocks = [
        (134, 62, '1. Root AGENTS.md (< 150–200 lines)',
         'Always loaded: build/test commands, repo invariants,',
         'Always / Ask first / Never boundaries, and pointers'),
        (208, 62, '2. Subdirectory AGENTS.md files',
         'Loaded only inside that package (e.g. frontend/,',
         'services/billing/) for local tools and conventions'),
        (282, 62, '3. Linked docs & deterministic checks',
         'docs/migrations.md read on demand; linters and CI',
         'enforce formatting and types deterministically'),
    ]
    for y, ch, t, s1, s2 in good_blocks:
        b.append(f'<rect class="card-hi" x="454" y="{y}" width="372" height="{ch}" rx="6"/>')
        b.append(f'<text class="accent node-t" x="466" y="{y + 20}">{esc(t)}</text>')
        b.append(f'<text class="muted node-s" x="466" y="{y + 38}">{esc(s1)}</text>')
        b.append(f'<text class="muted node-s" x="466" y="{y + 54}">{esc(s2)}</text>')

    b.append('<text class="accent node-s" x="454" y="378">Result: focused context, higher adherence, low drift.</text>')

    write_svg(
        'context-budget', w, h,
        'Side-by-side comparison of a bloated 500-line root AGENTS.md versus progressive disclosure. Left panel shows the anti-pattern: pasted directory trees that drift, formatting essays duplicating linters, appended contradictory bug patches, and vague slogans loaded on every task. Right panel shows progressive disclosure: 1. a lean root AGENTS.md under 150 to 200 lines with commands, invariants, boundaries, and pointers; 2. nested subdirectory AGENTS.md files loaded only in those packages; and 3. on-demand linked docs plus deterministic linters and CI.',
        b,
    )


def draw_enforcement_ladder():
    """Four-layer enforcement ladder showing what belongs in AGENTS.md vs.
    linters, hooks, and sandboxes."""
    w, h = 860, 412
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">The enforcement ladder: what belongs in AGENTS.md</text>')
    b.append('<text class="muted subtitle" x="20" y="54">AGENTS.md is advisory prompt text; push mechanical checks and safety rules down to harder layers.</text>')

    b.append('<rect class="panel" x="20" y="74" width="820" height="320" rx="8"/>')

    rungs = [
        (92, False, '1', 'AGENTS.md (advisory prompt text)', 'Probabilistic',
         'Judgment calls, repo gotchas, fast test commands, pointers to docs'),
        (164, False, '2', 'Linters, formatters, and test suites', 'Deterministic',
         'Code style, import order, type safety, unit and integration tests'),
        (236, True, '3', 'Pre-commit and agent hooks', 'Automated gate',
         'Block secrets, verify schemas, auto-run formatters on every edit'),
        (308, True, '4', 'OS sandboxes, IAM, and branch protection', 'Hard boundary',
         'Block destructive shell commands, network exfiltration, force-push'),
    ]
    for y, hi, num, name, kind, scope in rungs:
        ccls = 'card-hi' if hi else 'card'
        tcls = 'accent hdr' if hi else 'ink hdr'
        pcls = 'box-hi' if hi else 'pill-sub'
        ptcls = 'accent mono-sm' if hi else 'ink mono-sm'
        b.append(f'<rect class="{ccls}" x="46" y="{y}" width="778" height="58" rx="6"/>')
        b.append(step_badge(36, y + 29, num))
        b.append(f'<text class="{tcls}" x="62" y="{y + 24}">{esc(name)}</text>')
        b.append(f'<text class="muted node-s" x="62" y="{y + 44}">{esc(scope)}</text>')
        b.append(f'<rect class="{pcls}" x="664" y="{y + 15}" width="144" height="28" rx="5"/>')
        b.append(f'<text class="{ptcls}" x="736" y="{y + 33}" text-anchor="middle">{esc(kind)}</text>')

    write_svg(
        'enforcement-ladder', w, h,
        'Four-rung enforcement ladder showing where rules belong from probabilistic to hard boundaries: 1. AGENTS.md (advisory prompt text, probabilistic) for judgment calls, repo gotchas, fast commands, and doc pointers; 2. Linters, formatters, and test suites (deterministic) for style, types, and invariants; 3. Pre-commit and agent hooks (automated gate) to block secrets and verify schemas on every edit; and 4. OS sandboxes, IAM, and branch protection (hard boundary) to block destructive commands, exfiltration, and force-pushes.',
        b,
    )


if __name__ == '__main__':
    draw_hierarchy()
    draw_context_budget()
    draw_enforcement_ladder()

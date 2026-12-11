"""Draws the figures in content/ai/local-inference/qwen4-35b-a3b:
memory.svg, settings-ui.svg, moe-routing.svg, ple-lookup.svg,
mtp-speculative.svg, and where-we-stand.svg.

Usage: python3 scripts/local-inference-charts.py content/ai/local-inference/qwen4-35b-a3b

Plain SVG in the site's greys and link blue (#0645ad / #8ab4f8), with
dark-mode styles and CSS @keyframes animations (disabled automatically
under prefers-reduced-motion: reduce). Every number comes from oMLX
0.8.6rc1 and mlx-community/Qwen4-35B-A3B-oQ4e-mtp on an Apple M5 Pro
with 48 GB unified memory.
"""
import html
import math
import sys

out = sys.argv[1]
MONO = '"JetBrains Mono",Menlo,Consolas,monospace'
SANS = '"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif'

BASE_STYLE = f'''
.ink{{fill:#222}} .muted{{fill:#666}} .accent{{fill:#0645ad}}
.paper{{fill:#fff}} .panel{{fill:#f6f6f6;stroke:#ccc;stroke-width:1.5}}
.card{{fill:#fff;stroke:#ccc;stroke-width:1.2}}
.card-hi{{fill:#fff;stroke:#0645ad;stroke-width:1.6}}
.bar{{fill:#777}} .bar-over{{fill:#d8d8d8;stroke:#999;stroke-width:1.2}}
.bar-fit{{fill:#0645ad}} .grid{{stroke:#e5e5e5;stroke-width:1}}
.axis{{stroke:#999;stroke-width:1.5}}
.limit{{stroke:#0645ad;stroke-width:2.5;stroke-dasharray:8 6}}
.pill-on{{fill:#0645ad}} .pill-txt{{fill:#fff;font-weight:600}}
.divider{{stroke:#e5e5e5;stroke-width:1}}
.wire{{fill:none;stroke:#ccc;stroke-width:1.5}}
.wire-hi{{fill:none;stroke:#0645ad;stroke-width:2.5}}
.tile{{fill:#fff;stroke:#bbb;stroke-width:1.3}}
.tile-ssd{{fill:#f0f0f0;stroke:#bbb;stroke-width:1.3;stroke-dasharray:4 3}}
.tile-on{{fill:#0645ad;stroke:#0645ad;stroke-width:1.5}}
.zone-ram{{fill:#fafafa;stroke:#ccc;stroke-width:1.3}}
.zone-ssd{{fill:#f2f2f2;stroke:#aaa;stroke-width:1.3;stroke-dasharray:6 4}}
.reject{{fill:#f6f6f6;stroke:#999;stroke-width:1.3;stroke-dasharray:4 3}}
text{{font-family:{SANS};font-size:18px}}
.sm{{font-size:16px}} .xs{{font-size:14px}} .title{{font-size:20px;font-weight:600}}
.mono{{font-family:{MONO};font-size:15px}}
.mono-lg{{font-family:{MONO};font-size:17px}}
@media (prefers-color-scheme: dark){{
  .ink{{fill:#ddd}} .muted{{fill:#aaa}} .accent{{fill:#8ab4f8}}
  .paper{{fill:#111}} .panel{{fill:#1a1a1a;stroke:#444}}
  .card{{fill:#161616;stroke:#444}} .card-hi{{fill:#161616;stroke:#8ab4f8}}
  .bar{{fill:#888}} .bar-over{{fill:#2a2a2a;stroke:#666}}
  .bar-fit{{fill:#8ab4f8}} .grid{{stroke:#333}} .axis{{stroke:#666}}
  .limit{{stroke:#8ab4f8}} .pill-on{{fill:#8ab4f8}} .pill-txt{{fill:#111}}
  .divider{{stroke:#333}}
  .wire{{stroke:#444}} .wire-hi{{stroke:#8ab4f8}}
  .tile{{fill:#161616;stroke:#555}}
  .tile-ssd{{fill:#1f1f1f;stroke:#555}}
  .tile-on{{fill:#8ab4f8;stroke:#8ab4f8}}
  .zone-ram{{fill:#151515;stroke:#444}}
  .zone-ssd{{fill:#1d1d1d;stroke:#555}}
  .reject{{fill:#222;stroke:#666}}
}}
'''


def write_svg(name, w, h, label, body, extra_css=''):
    style = f'<style>{BASE_STYLE}{extra_css}</style>'
    doc = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" role="img" aria-label="{html.escape(label)}">',
        style,
        *body,
        '</svg>',
    ]
    with open(f'{out}/{name}.svg', 'w') as f:
        f.write('\n'.join(doc) + '\n')


def draw_memory():
    w, h = 840, 380
    left, right, top, bottom = 270, 800, 56, 318
    max_gb = 40.0
    ceiling_gb = 19.33

    def x(gb):
        return left + (gb / max_gb) * (right - left)

    rows = [
        ('Full in-RAM load', 34.44, 'bar-over', '34.44 GB (blocked, 507)'),
        ('+ PLE SSD offload', 21.92, 'bar-over', '21.92 GB (2.6 GB short)'),
        ('+ MoE offload (80%)', 17.70, 'bar-fit', '17.70 GB (fits, 49.7 tok/s)'),
        ('+ MoE offload (60%)', 14.45, 'bar', '14.45 GB (fits, 47.3 tok/s)'),
    ]

    b = []
    for gb in (0, 10, 20, 30, 40):
        gx = x(gb)
        b.append(f'<line class="grid" x1="{gx:.1f}" x2="{gx:.1f}" y1="{top}" y2="{bottom}"/>')
        b.append(f'<text class="muted sm" x="{gx:.1f}" y="{bottom + 26}" text-anchor="middle">{gb} GB</text>')
    b.append(f'<line class="axis" x1="{left}" x2="{right}" y1="{bottom}" y2="{bottom}"/>')

    row_h = (bottom - top) / len(rows)
    bar_h = 32
    cx = x(ceiling_gb)
    for i, (label, gb, cls, note) in enumerate(rows):
        cy = top + i * row_h + row_h / 2
        by = cy - bar_h / 2
        bw = x(gb) - left
        lbl_cls = 'accent' if cls == 'bar-fit' else 'ink'
        b.append(f'<text class="{lbl_cls}" x="{left - 14}" y="{cy + 6:.1f}" text-anchor="end">{html.escape(label)}</text>')
        b.append(f'<rect class="{cls}" x="{left}" y="{by:.1f}" width="{bw:.1f}" height="{bar_h}" rx="3"/>')
        if gb > 30:
            tx = left + bw - 12
            anchor = 'end'
            note_cls = 'ink sm'
        else:
            tx = max(left + bw + 12, cx + 12)
            anchor = 'start'
            note_cls = 'accent sm' if cls == 'bar-fit' else 'muted sm'
        b.append(f'<text class="{note_cls}" x="{tx:.1f}" y="{cy + 6:.1f}" text-anchor="{anchor}">{html.escape(note)}</text>')

    b.append(f'<line class="limit" x1="{cx:.1f}" x2="{cx:.1f}" y1="{top - 8}" y2="{bottom + 4}"/>')
    b.append(
        f'<text class="accent sm" x="{cx:.1f}" y="{top - 16}" text-anchor="middle">'
        f'19.33 GB free ceiling (27 GB used by macOS + apps)</text>'
    )
    b.append(
        f'<text class="muted xs" x="{left}" y="{h - 10}">'
        f'Qwen4-35B-A3B-oQ4e-mtp memory footprint on M5 Pro 48 GB</text>'
    )

    write_svg(
        'memory', w, h,
        'Horizontal bar chart comparing Qwen4-35B-A3B-oQ4e-mtp memory footprints against the 19.33 GB oMLX dynamic ceiling on a busy 48 GB M5 Pro: full RAM takes 34.44 GB and fails, PLE SSD offload drops it to 21.92 GB and is still 2.6 GB short, adding MoE expert offload at 80 percent resident drops it to 17.70 GB at 49.7 tokens per second, and 60 percent resident uses 14.45 GB at 47.3 tokens per second.',
        b,
    )


def draw_settings_ui():
    w, h = 840, 520
    b = []
    b.append(f'<rect class="panel" x="10" y="10" width="{w - 20}" height="{h - 20}" rx="10"/>')
    b.append('<text class="ink title" x="30" y="48">Model Settings — Qwen4-35B-A3B-oQ4e-mtp</text>')
    b.append('<text class="muted xs" x="30" y="70">oMLX 0.8.6rc1 · http://127.0.0.1:8000/admin · Settings → Model Settings</text>')
    b.append(f'<line class="divider" x1="22" y1="86" x2="{w - 22}" y2="86"/>')

    rail_x, rail_w = 26, 168
    sections = [
        ('Basic', False),
        ('Generation', True),
        ('Acceleration', True),
        ('Memory', True),
        ('Advanced', True),
    ]
    for i, (sec, active) in enumerate(sections):
        sy = 114 + i * 40
        if active:
            b.append(f'<rect class="card-hi" x="{rail_x}" y="{sy - 20}" width="{rail_w}" height="30" rx="6"/>')
            b.append(f'<text class="accent sm" x="{rail_x + 12}" y="{sy}">{html.escape(sec)}</text>')
        else:
            b.append(f'<text class="muted sm" x="{rail_x + 12}" y="{sy}">{html.escape(sec)}</text>')
    b.append('<text class="muted xs" x="30" y="346">Global settings:</text>')
    b.append('<text class="ink xs" x="30" y="368">Prefill Memory Guard</text>')
    b.append('<text class="accent xs" x="30" y="388">tier: aggressive</text>')
    b.append('<text class="muted xs" x="30" y="420">SSD Prefix Cache</text>')
    b.append('<text class="ink xs" x="30" y="440">enabled (hot: 0)</text>')

    px, pw = 214, w - 238
    items = [
        ('Memory', 'SSD N-gram Offload', 'qwen4_ple_ssd_offload — keeps ~12.5 GB table on SSD', 'ON'),
        ('Memory', 'MoE Expert Offload', 'moe_expert_offload_enabled — 80% resident in RAM', '80%'),
        ('Acceleration', 'Lightning MTP', 'mtp_enabled — native 1-layer multi-token drafter', 'ON'),
        ('Acceleration', 'A8 Prefill', 'a8_prefill_enabled (min 128 tokens) — faster prefill', 'ON'),
        ('Generation', 'Max Context Window', 'max_context_window — bounds KV cache on 48 GB', '65536'),
        ('Advanced', 'Trust Remote Code', 'trust_remote_code — loads Qwen4 tokenizer and processor', 'ON'),
    ]

    row_h = 62
    for i, (sec, title, desc, val) in enumerate(items):
        ry = 100 + i * (row_h + 4)
        b.append(f'<rect class="card-hi" x="{px}" y="{ry}" width="{pw}" height="{row_h - 2}" rx="8"/>')
        b.append(f'<text class="muted xs" x="{px + 14}" y="{ry + 21}">{html.escape(sec)}</text>')
        b.append(f'<text class="ink" x="{px + 124}" y="{ry + 22}">{html.escape(title)}</text>')
        b.append(f'<text class="muted xs" x="{px + 14}" y="{ry + 45}">{html.escape(desc)}</text>')
        bw = 74
        bx = px + pw - bw - 14
        by = ry + 14
        b.append(f'<rect class="pill-on" x="{bx}" y="{by}" width="{bw}" height="30" rx="15"/>')
        b.append(f'<text class="pill-txt sm" x="{bx + bw / 2:.1f}" y="{by + 20}" text-anchor="middle">{html.escape(val)}</text>')

    write_svg(
        'settings-ui', w, h,
        'Mockup of the oMLX Model Settings panel for Qwen4-35B-A3B-oQ4e-mtp showing six active settings: SSD N-gram Offload on, MoE Expert Offload at 80 percent, Lightning MTP on, A8 Prefill on, Max Context Window at 65536, and Trust Remote Code on, with global Prefill Memory Guard set to aggressive.',
        b,
    )


def draw_moe_routing():
    """Animated MoE expert routing + 80% RAM / 20% SSD offload diagram.

    Cycles across 3 tokens (def, http, sort) over a 7.5s loop. For each token,
    a small subset of experts lights up in blue while the rest stay idle.
    """
    w, h = 840, 410
    css = '''
    @keyframes slot0 { 0%, 30% { opacity: 1 } 33%, 97% { opacity: 0 } 100% { opacity: 1 } }
    @keyframes slot1 { 0%, 30% { opacity: 0 } 33%, 63% { opacity: 1 } 66%, 100% { opacity: 0 } }
    @keyframes slot2 { 0%, 63% { opacity: 0 } 66%, 97% { opacity: 1 } 100% { opacity: 0 } }
    .s0 { animation: slot0 7.5s infinite; }
    .s1 { animation: slot1 7.5s infinite; opacity: 0; }
    .s2 { animation: slot2 7.5s infinite; opacity: 0; }
    @media (prefers-reduced-motion: reduce) {
      .s0 { animation: none; opacity: 1; }
      .s1, .s2 { animation: none; opacity: 0; }
    }
    '''

    b = []
    # Title
    b.append('<text class="ink title" x="20" y="34">Mixture of Experts (35B-A3B): only a few specialists wake per token</text>')
    b.append('<text class="muted xs" x="20" y="56">Each layer has 256 experts (shown scaled to 20); each token activates 8 (~3B active of 35B total).</text>')

    # Left: Token input box and Router box
    tok_x, tok_y, tok_w, tok_h = 20, 150, 118, 64
    rtr_x, rtr_y, rtr_w, rtr_h = 182, 146, 108, 72
    b.append(f'<text class="muted xs" x="{tok_x + tok_w/2:.1f}" y="{tok_y - 12}" text-anchor="middle">Current token</text>')
    b.append(f'<rect class="card-hi" x="{tok_x}" y="{tok_y}" width="{tok_w}" height="{tok_h}" rx="8"/>')
    b.append(f'<line class="wire-hi" x1="{tok_x + tok_w}" y1="{tok_y + tok_h/2:.1f}" x2="{rtr_x}" y2="{rtr_y + rtr_h/2:.1f}"/>')

    b.append(f'<rect class="panel" x="{rtr_x}" y="{rtr_y}" width="{rtr_w}" height="{rtr_h}" rx="8"/>')
    b.append(f'<text class="ink sm" x="{rtr_x + rtr_w/2:.1f}" y="{rtr_y + 32}" text-anchor="middle">Router</text>')
    b.append(f'<text class="muted xs" x="{rtr_x + rtr_w/2:.1f}" y="{rtr_y + 52}" text-anchor="middle">picks top 8</text>')

    # Right: RAM zone (4 cols x 4 rows = 16 experts = 80%) and SSD zone (1 col x 4 rows = 4 experts = 20%)
    ram_x, ram_y, ram_w, ram_h = 356, 82, 330, 266
    ssd_x, ssd_y, ssd_w, ssd_h = 702, 82, 118, 266
    b.append(f'<rect class="zone-ram" x="{ram_x}" y="{ram_y}" width="{ram_w}" height="{ram_h}" rx="8"/>')
    b.append(f'<text class="ink sm" x="{ram_x + 12}" y="{ram_y + 24}">Unified memory (80% resident)</text>')

    b.append(f'<rect class="zone-ssd" x="{ssd_x}" y="{ssd_y}" width="{ssd_w}" height="{ssd_h}" rx="8"/>')
    b.append(f'<text class="muted sm" x="{ssd_x + ssd_w/2:.1f}" y="{ssd_y + 24}" text-anchor="middle">SSD (20%)</text>')

    # Compute expert tile coordinates (20 tiles: 0..15 in RAM, 16..19 in SSD)
    tiles = []
    tw, th = 64, 42
    for row in range(4):
        for col in range(4):
            tx = ram_x + 16 + col * 76
            ty = ram_y + 42 + row * 54
            tiles.append((tx, ty, False))
    for row in range(4):
        tx = ssd_x + 27
        ty = ssd_y + 42 + row * 54
        tiles.append((tx, ty, True))

    # Draw static idle tiles first
    for idx, (tx, ty, is_ssd) in enumerate(tiles):
        cls = 'tile-ssd' if is_ssd else 'tile'
        b.append(f'<rect class="{cls}" x="{tx}" y="{ty}" width="{tw}" height="{th}" rx="5"/>')
        b.append(f'<text class="muted xs" x="{tx + tw/2:.1f}" y="{ty + 26}" text-anchor="middle">E{idx + 1}</text>')

    # 3 animated token frames
    frames = [
        ('s0', '"def"', [1, 6, 11, 17], '3 experts in RAM + 1 streamed from SSD'),
        ('s1', '"http"', [2, 5, 9, 14], 'all active experts hit RAM (zero SSD read)'),
        ('s2', '"sort"', [0, 7, 13, 18], '3 experts in RAM + 1 streamed from SSD'),
    ]
    rtr_rx = rtr_x + rtr_w
    rtr_cy = rtr_y + rtr_h / 2

    for cls, tok_label, active_ids, caption in frames:
        g = [f'<g class="{cls}">']
        # Active token label
        g.append(f'<text class="accent mono-lg" x="{tok_x + tok_w/2:.1f}" y="{tok_y + 38}" text-anchor="middle">{html.escape(tok_label)}</text>')
        # Connecting curves from router to each active expert
        for idx in active_ids:
            tx, ty, is_ssd = tiles[idx]
            target_x = tx
            target_y = ty + th / 2
            mid_x = (rtr_rx + target_x) / 2
            if is_ssd:
                g.append(
                    f'<path class="wire-hi" stroke-dasharray="6 4" '
                    f'd="M {rtr_rx} {rtr_cy:.1f} C {mid_x:.1f} {rtr_cy:.1f}, {mid_x:.1f} {target_y:.1f}, {target_x} {target_y:.1f}"/>'
                )
            else:
                g.append(
                    f'<path class="wire-hi" '
                    f'd="M {rtr_rx} {rtr_cy:.1f} C {mid_x:.1f} {rtr_cy:.1f}, {mid_x:.1f} {target_y:.1f}, {target_x} {target_y:.1f}"/>'
                )
        # Active expert tiles on top of wires
        for idx in active_ids:
            tx, ty, is_ssd = tiles[idx]
            g.append(f'<rect class="tile-on" x="{tx}" y="{ty}" width="{tw}" height="{th}" rx="5"/>')
            g.append(f'<text class="pill-txt xs" x="{tx + tw/2:.1f}" y="{ty + 26}" text-anchor="middle">E{idx + 1}</text>')
        # Frame status caption
        g.append(f'<text class="accent sm" x="20" y="384">{html.escape(tok_label)}: {html.escape(caption)}</text>')
        g.append('</g>')
        b.extend(g)

    write_svg(
        'moe-routing', w, h,
        'Animated illustration of Mixture of Experts routing with SSD offload. As tokens def, http, and sort arrive, the router wakes only a small subset of experts in blue while most stay idle. Eighty percent of experts stay in unified memory and twenty percent live on SSD, streamed only when selected.',
        b,
        extra_css=css,
    )


def draw_ple_lookup():
    """Animated PLE N-gram SSD lookup diagram.

    Shows how a 3-token phrase hashes to a single row in a 128-shard 12.5 GB
    SSD table, pulling only a few kilobytes into unified memory.
    """
    w, h = 840, 355
    css = '''
    @keyframes ple0 { 0%, 47% { opacity: 1 } 50%, 97% { opacity: 0 } 100% { opacity: 1 } }
    @keyframes ple1 { 0%, 47% { opacity: 0 } 50%, 97% { opacity: 1 } 100% { opacity: 0 } }
    .p0 { animation: ple0 7s infinite; }
    .p1 { animation: ple1 7s infinite; opacity: 0; }
    @media (prefers-reduced-motion: reduce) {
      .p0 { animation: none; opacity: 1; }
      .p1 { animation: none; opacity: 0; }
    }
    '''

    b = []
    b.append('<text class="ink title" x="20" y="34">PLE N-gram offload: read 1 row per token, not all 12.5 GB</text>')
    b.append('<text class="muted xs" x="20" y="56">The 10M-row table lives in 128 shards on NVMe SSD; each 3-token phrase hashes to one lookup.</text>')

    # Left: 3-token phrase + hash box
    ph_x, ph_y, ph_w, ph_h = 20, 126, 204, 62
    hs_x, hs_y, hs_w, hs_h = 258, 126, 102, 62
    b.append(f'<text class="muted xs" x="{ph_x + ph_w/2:.1f}" y="{ph_y - 12}" text-anchor="middle">Recent 3-token phrase</text>')
    b.append(f'<rect class="card-hi" x="{ph_x}" y="{ph_y}" width="{ph_w}" height="{ph_h}" rx="8"/>')
    b.append(f'<line class="wire-hi" x1="{ph_x + ph_w}" y1="{ph_y + ph_h/2:.1f}" x2="{hs_x}" y2="{hs_y + hs_h/2:.1f}"/>')

    b.append(f'<rect class="panel" x="{hs_x}" y="{hs_y}" width="{hs_w}" height="{hs_h}" rx="8"/>')
    b.append(f'<text class="ink sm" x="{hs_x + hs_w/2:.1f}" y="{hs_y + 28}" text-anchor="middle">Hash</text>')
    b.append(f'<text class="muted xs" x="{hs_x + hs_w/2:.1f}" y="{hs_y + 47}" text-anchor="middle">→ row ID</text>')

    # Middle: SSD table (24 shard bars representing 128 shards, 12.5 GB)
    tb_x, tb_y, tb_w, tb_h = 406, 86, 212, 212
    b.append(f'<rect class="zone-ssd" x="{tb_x}" y="{tb_y}" width="{tb_w}" height="{tb_h}" rx="8"/>')
    b.append(f'<text class="ink sm" x="{tb_x + tb_w/2:.1f}" y="{tb_y + 24}" text-anchor="middle">NVMe SSD (12.5 GB)</text>')
    b.append(f'<text class="muted xs" x="{tb_x + tb_w/2:.1f}" y="{tb_y + 42}" text-anchor="middle">128 shards · 10M rows</text>')

    shards = []
    sw, sh = 40, 20
    for r in range(6):
        for c in range(4):
            sx = tb_x + 14 + c * 48
            sy = tb_y + 56 + r * 24
            shards.append((sx, sy))
            b.append(f'<rect class="tile-ssd" x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="3"/>')

    # Right: Unified memory destination
    rm_x, rm_y, rm_w, rm_h = 666, 118, 154, 148
    b.append(f'<rect class="zone-ram" x="{rm_x}" y="{rm_y}" width="{rm_w}" height="{rm_h}" rx="8"/>')
    b.append(f'<text class="ink sm" x="{rm_x + rm_w/2:.1f}" y="{rm_y + 28}" text-anchor="middle">Unified memory</text>')
    b.append(f'<text class="muted xs" x="{rm_x + rm_w/2:.1f}" y="{rm_y + 50}" text-anchor="middle">Layer 1 embedding</text>')
    b.append(f'<rect class="card-hi" x="{rm_x + 16}" y="{rm_y + 68}" width="{rm_w - 32}" height="58" rx="6"/>')
    b.append(f'<text class="accent sm" x="{rm_x + rm_w/2:.1f}" y="{rm_y + 93}" text-anchor="middle">1 tiny vector</text>')
    b.append(f'<text class="muted xs" x="{rm_x + rm_w/2:.1f}" y="{rm_y + 113}" text-anchor="middle">a few KB read</text>')

    # 2 animated lookup frames
    lookups = [
        ('p0', 'def merge (', 5, 'Shard 19 · row #4,812,031 → saves 12.5 GB of RAM'),
        ('p1', 'http :// 127', 18, 'Shard 94 · row #8,205,419 → saves 12.5 GB of RAM'),
    ]
    for cls, phrase, shard_idx, status in lookups:
        sx, sy = shards[shard_idx]
        g = [f'<g class="{cls}">']
        g.append(f'<text class="accent mono-lg" x="{ph_x + ph_w/2:.1f}" y="{ph_y + 37}" text-anchor="middle">{html.escape(phrase)}</text>')
        # Wire from Hash to chosen shard
        g.append(
            f'<path class="wire-hi" d="M {hs_x + hs_w} {hs_y + hs_h/2:.1f} '
            f'C {tb_x - 16} {hs_y + hs_h/2:.1f}, {tb_x - 16} {sy + sh/2:.1f}, {sx} {sy + sh/2:.1f}"/>'
        )
        # Highlighted shard
        g.append(f'<rect class="tile-on" x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="3"/>')
        # Wire from chosen shard to Unified memory vector
        g.append(
            f'<path class="wire-hi" d="M {sx + sw} {sy + sh/2:.1f} '
            f'C {rm_x - 20} {sy + sh/2:.1f}, {rm_x - 20} {rm_y + 97}, {rm_x + 16} {rm_y + 97}"/>'
        )
        g.append(f'<text class="accent sm" x="20" y="332">{html.escape(status)}</text>')
        g.append('</g>')
        b.extend(g)

    write_svg(
        'ple-lookup', w, h,
        'Animated illustration of PLE N-gram SSD offload. A 3-token phrase hashes to one row ID inside a 128-shard 12.5 GB table on NVMe SSD, pulling only a single small embedding vector into unified memory instead of loading all 12.5 GB into RAM.',
        b,
        extra_css=css,
    )


def draw_mtp_speculative():
    """Animated MTP speculative decoding diagram.

    Compares normal 1-token-per-pass decoding against Qwen4's 1-layer MTP
    drafter guessing 3 tokens ahead and verifying them together in one pass.
    """
    w, h = 840, 385
    css = '''
    @keyframes step1 { 0%, 92% { opacity: 1 } 96%, 100% { opacity: 0.35 } }
    @keyframes step2 { 0%, 22% { opacity: 0.25 } 28%, 92% { opacity: 1 } 96%, 100% { opacity: 0.25 } }
    @keyframes step3 { 0%, 52% { opacity: 0.25 } 58%, 92% { opacity: 1 } 96%, 100% { opacity: 0.25 } }
    .m1 { animation: step1 6.5s infinite; }
    .m2 { animation: step2 6.5s infinite; }
    .m3 { animation: step3 6.5s infinite; }
    @media (prefers-reduced-motion: reduce) {
      .m1, .m2, .m3 { animation: none; opacity: 1; }
    }
    '''

    b = []
    b.append('<text class="ink title" x="20" y="34">Multi-Token Prediction (MTP): guess ahead, verify in 1 pass</text>')
    b.append('<text class="muted xs" x="20" y="56">Reading model weights from RAM is the bottleneck; verifying several drafted tokens costs almost the same as one.</text>')

    # Top row: Normal decoding
    b.append('<rect class="panel" x="20" y="76" width="800" height="82" rx="8"/>')
    b.append('<text class="muted sm" x="36" y="102">Normal decode — 1 full 40-layer pass per token:</text>')
    norm_toks = [('def merge(a, b):', 180, 'card', 'ink'), ('return', 92, 'card', 'ink'), ('sorted', 92, 'card', 'ink'), ('(a + b)', 96, 'card', 'ink')]
    nx = 36
    for i, (txt, tw, cls, tcls) in enumerate(norm_toks):
        b.append(f'<rect class="{cls}" x="{nx}" y="114" width="{tw}" height="32" rx="6"/>')
        b.append(f'<text class="{tcls} mono" x="{nx + tw/2:.1f}" y="135" text-anchor="middle">{html.escape(txt)}</text>')
        if i > 0 and i < len(norm_toks) - 1:
            b.append(f'<text class="muted xs" x="{nx + tw + 18}" y="135" text-anchor="middle">→</text>')
            nx += tw + 36
        else:
            nx += tw + 14
    b.append('<text class="muted xs" x="625" y="135">3 passes = 3 full weight reads</text>')

    # Bottom panel: MTP 3-step pipeline
    b.append('<rect class="panel" x="20" y="176" width="800" height="190" rx="8"/>')
    b.append('<text class="accent sm" x="36" y="202">With Qwen4 MTP — draft 3 cheaply, verify all 3 in one pass:</text>')

    # Step 1: Draft box
    b.append('<g class="m1">')
    b.append('<rect class="card-hi" x="36" y="218" width="236" height="130" rx="8"/>')
    b.append('<text class="accent sm" x="50" y="242">1. Draft (1-layer MTP head)</text>')
    b.append('<text class="muted xs" x="50" y="262">Guesses next 3 tokens fast:</text>')
    dx = 50
    for txt, tw in [('return', 66), ('sorted', 66), ('(a', 48)]:
        b.append(f'<rect class="card-hi" x="{dx}" y="278" width="{tw}" height="32" rx="6"/>')
        b.append(f'<text class="accent mono" x="{dx + tw/2:.1f}" y="299" text-anchor="middle">{html.escape(txt)}</text>')
        dx += tw + 10
    b.append('<text class="muted xs" x="50" y="332">Tiny cost compared to 40 layers</text>')
    b.append('</g>')

    b.append('<text class="accent" x="286" y="290" text-anchor="middle">→</text>')

    # Step 2: Verify box
    b.append('<g class="m2">')
    b.append('<rect class="card-hi" x="300" y="218" width="254" height="130" rx="8"/>')
    b.append('<text class="accent sm" x="314" y="242">2. Verify in 1 main pass</text>')
    b.append('<text class="muted xs" x="314" y="262">40-layer model checks all 3 at once:</text>')
    vx = 314
    for txt, tw, ok in [('return ✓', 78, True), ('sorted ✓', 78, True), ('(a ✗', 54, False)]:
        if ok:
            b.append(f'<rect class="tile-on" x="{vx}" y="278" width="{tw}" height="32" rx="6"/>')
            b.append(f'<text class="pill-txt xs" x="{vx + tw/2:.1f}" y="299" text-anchor="middle">{html.escape(txt)}</text>')
        else:
            b.append(f'<rect class="reject" x="{vx}" y="278" width="{tw}" height="32" rx="6"/>')
            b.append(f'<text class="muted xs" x="{vx + tw/2:.1f}" y="299" text-anchor="middle">{html.escape(txt)}</text>')
        vx += tw + 8
    b.append('<text class="muted xs" x="314" y="332">2 matches kept; 3rd fixed to (a + b)</text>')
    b.append('</g>')

    b.append('<text class="accent" x="568" y="290" text-anchor="middle">→</text>')

    # Step 3: Commit output
    b.append('<g class="m3">')
    b.append('<rect class="card-hi" x="582" y="218" width="222" height="130" rx="8"/>')
    b.append('<text class="accent sm" x="596" y="242">3. Emit together</text>')
    b.append('<text class="muted xs" x="596" y="262">Output from 1 main pass:</text>')
    b.append('<rect class="tile-on" x="592" y="278" width="202" height="34" rx="6"/>')
    b.append('<text class="pill-txt xs" style="font-family:&quot;JetBrains Mono&quot;,Menlo,Consolas,monospace" x="693" y="300" text-anchor="middle">return sorted(a + b)</text>')
    b.append('<text class="accent xs" x="596" y="332">Same output, often 2–3x faster on code</text>')
    b.append('</g>')

    write_svg(
        'mtp-speculative', w, h,
        'Animated diagram comparing normal 1-token-per-pass decoding against Qwen4 Multi-Token Prediction. First a small 1-layer MTP head drafts 3 tokens, next the main 40-layer model verifies all 3 in one parallel pass accepting the matches and fixing the mismatch, and finally the accepted tokens emit together for roughly 2 to 3 times the decode speed with the same output.',
        b,
        extra_css=css,
    )


def draw_where_we_stand():
    """Two clean log-scale rulers showing where our setup sits on decode speed
    and working context window relative to human reading, full-RAM M5 Pro,
    and cloud coding agents.
    """
    w, h = 840, 340
    left, right = 48, 792

    def ruler(y, title, vmin, vmax, points):
        def x(v):
            t = (math.log10(v) - math.log10(vmin)) / (math.log10(vmax) - math.log10(vmin))
            return left + t * (right - left)

        g = []
        g.append(f'<text class="ink title" x="{left}" y="{y - 42}">{html.escape(title)}</text>')
        g.append(f'<line class="axis" x1="{left}" x2="{right}" y1="{y}" y2="{y}"/>')
        for val, top_lbl, bot_lbl, hi in points:
            px = x(val)
            if hi:
                g.append(f'<line class="limit" x1="{px:.1f}" x2="{px:.1f}" y1="{y - 16}" y2="{y + 16}"/>')
                g.append(f'<circle class="pill-on" cx="{px:.1f}" cy="{y}" r="8"/>')
                g.append(f'<text class="accent sm" style="font-weight:600" x="{px:.1f}" y="{y - 20}" text-anchor="middle">{html.escape(top_lbl)}</text>')
                g.append(f'<text class="accent xs" x="{px:.1f}" y="{y + 32}" text-anchor="middle">{html.escape(bot_lbl)}</text>')
            else:
                g.append(f'<circle class="card" cx="{px:.1f}" cy="{y}" r="6"/>')
                g.append(f'<text class="ink xs" x="{px:.1f}" y="{y - 16}" text-anchor="middle">{html.escape(top_lbl)}</text>')
                g.append(f'<text class="muted xs" x="{px:.1f}" y="{y + 30}" text-anchor="middle">{html.escape(bot_lbl)}</text>')
        return g

    b = []
    b.extend(ruler(
        98,
        'Decode speed (tokens/sec, log scale)',
        3.2, 340,
        [
            (5, '5 tok/s', 'human reading speed', False),
            (18, '15–20', 'usable chat', False),
            (50, '~50 tok/s (us)', 'offloaded + apps open', True),
            (115, '90–139', 'M5 Pro full RAM', False),
            (220, '150–250+', 'fast cloud', False),
        ],
    ))
    b.extend(ruler(
        258,
        'Working context window (tokens, log scale)',
        4096, 2000000,
        [
            (8192, '8K', '1–2 files', False),
            (24576, '24–32K', 'focused task', False),
            (65536, '64K (us)', '4–6K lines of code', True),
            (200000, '200K', 'cloud agents', False),
            (1048576, '1M', 'model max', False),
        ],
    ))

    write_svg(
        'where-we-stand', w, h,
        'Two log-scale rulers showing where this local setup sits. On decode speed, 50 tokens per second sits well above human reading speed at 5 tokens per second and usable chat at 15 to 20, roughly half of full-RAM M5 Pro speed at 90 to 139 and below fast cloud APIs at 150 to 250 plus. On working context, 64K tokens holds 4 to 6 thousand lines of code, above 8K and 32K single-task windows and below 200K cloud coding agents and the 1M native model maximum.',
        b,
    )


draw_memory()
draw_settings_ui()
draw_moe_routing()
draw_ple_lookup()
draw_mtp_speculative()
draw_where_we_stand()

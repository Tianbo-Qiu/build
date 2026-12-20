"""Draws the figures in content/linux/history:
lineage.svg and mix-and-match.svg.

Usage: python3 scripts/unix-history.py content/linux/history

Plain SVG in the site's greys and link blue (#0645ad / #8ab4f8), with
dark-mode styles. lineage.svg is 1004px wide so it scrolls sideways on phones
instead of shrinking to unreadable text.
"""
import html
import os
import sys
import xml.etree.ElementTree as ET

out = sys.argv[1]
os.makedirs(out, exist_ok=True)

MONO = '"JetBrains Mono",Menlo,Consolas,monospace'
SANS = '"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif'

BASE_STYLE = f'''
.ink{{fill:#222}} .muted{{fill:#666}} .accent{{fill:#0645ad}}
.paper{{fill:#fff}} .band{{fill:#f7f7f7}} .band-alt{{fill:#fff}}
.panel{{fill:#f6f6f6;stroke:#ccc;stroke-width:1.4}}
.card{{fill:#fff;stroke:#bbb;stroke-width:1.3}}
.card-hi{{fill:#fff;stroke:#0645ad;stroke-width:1.8}}
.fight-box{{fill:#fff;stroke:#0645ad;stroke-width:1.5;stroke-dasharray:5 3}}
.hdr-box{{fill:#f2f2f2;stroke:#bbb;stroke-width:1.3}}
.hdr-hi{{fill:#0645ad;stroke:#0645ad;stroke-width:1.3}}
.hdr-hi-txt{{fill:#fff;font-weight:600}}
.track{{fill:none;stroke:#444;stroke-width:3;stroke-linecap:round}}
.track-sub{{fill:none;stroke:#777;stroke-width:2.6;stroke-linecap:round}}
.track-hi{{fill:none;stroke:#0645ad;stroke-width:3.4;stroke-linecap:round}}
.track-dash{{fill:none;stroke:#777;stroke-width:2.0;stroke-dasharray:5 4;stroke-linecap:round}}
.track-hi-dash{{fill:none;stroke:#0645ad;stroke-width:2.4;stroke-dasharray:5 4;stroke-linecap:round}}
.rule{{stroke:#e2e2e2;stroke-width:1}}
.dot{{fill:#222;stroke:#fff;stroke-width:2}}
.dot-sub{{fill:#666;stroke:#fff;stroke-width:2}}
.dot-hi{{fill:#0645ad;stroke:#fff;stroke-width:2}}
.ring{{fill:#fff;stroke:#555;stroke-width:2.4}}
.ring-hi{{fill:#fff;stroke:#0645ad;stroke-width:2.6}}
text{{font-family:{SANS};font-size:15px}}
.title{{font-size:23px;font-weight:600}}
.subtitle{{font-size:15.5px}}
.colhdr{{font-size:15px;font-weight:600}}
.yr{{font-family:{MONO};font-size:13px;font-weight:600}}
.era{{font-size:12.5px;font-weight:600;letter-spacing:0.04em}}
.node-t{{font-size:15px;font-weight:600}}
.node-s{{font-size:13px}}
.badge{{font-size:11.5px;font-weight:600}}
.mono{{font-family:{MONO};font-size:12.5px}}
@media (prefers-color-scheme: dark){{
  .ink{{fill:#ddd}} .muted{{fill:#aaa}} .accent{{fill:#8ab4f8}}
  .paper{{fill:#111}} .band{{fill:#181818}} .band-alt{{fill:#111}}
  .panel{{fill:#1a1a1a;stroke:#444}}
  .card{{fill:#161616;stroke:#555}} .card-hi{{fill:#161616;stroke:#8ab4f8}}
  .fight-box{{fill:#161616;stroke:#8ab4f8}}
  .hdr-box{{fill:#1f1f1f;stroke:#555}}
  .hdr-hi{{fill:#8ab4f8;stroke:#8ab4f8}}
  .hdr-hi-txt{{fill:#111}}
  .track{{stroke:#bbb}} .track-sub{{stroke:#888}} .track-hi{{stroke:#8ab4f8}}
  .track-dash{{stroke:#888}} .track-hi-dash{{stroke:#8ab4f8}}
  .rule{{stroke:#2b2b2b}}
  .dot{{fill:#ddd;stroke:#111}} .dot-sub{{fill:#999;stroke:#111}}
  .dot-hi{{fill:#8ab4f8;stroke:#111}}
  .ring{{fill:#111;stroke:#aaa}} .ring-hi{{fill:#111;stroke:#8ab4f8}}
}}
'''


def write_svg(name, w, h, label, body):
    doc = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" role="img" aria-label="{html.escape(label)}">',
        f'<style>{BASE_STYLE}</style>',
        *body,
        '</svg>',
    ]
    svg_text = '\n'.join(doc) + '\n'
    ET.fromstring(svg_text)  # Validate well-formed XML
    path = os.path.join(out, f'{name}.svg')
    with open(path, 'w') as f:
        f.write(svg_text)
    print(f'wrote {path} ({w}x{h})')


def draw_lineage():
    """Draws the 5-track Unix and Linux lineage map from 1969 to 2024."""
    w, h = 1004, 1320
    b = []

    # Background paper
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')

    # Title and subtitle
    b.append('<text class="ink title" x="20" y="34">Five parallel tracks of Unix and Linux history, 1969 to 2024</text>')
    b.append('<text class="muted subtitle" x="20" y="58">Codebases split over portability, antitrust law, and licensing; standards and GNU+Linux pulled the ecosystem back together.</text>')

    # Track X coordinates (178px spacing between every pair of tracks)
    X_BEL = 104   # Bell Labs / System V
    X_BSD = 282   # BSD / macOS
    X_STD = 460   # C & Standards
    X_GNU = 638   # GNU Userspace
    X_LIN = 816   # Linux Kernel (highlighted in link blue)

    # Era horizontal bands (backgrounds drawn first)
    eras = [
        (124, 340, 'band', 'ERA 1  ·  BIRTH & PORTABILITY (1969–1979)', 318, 'HW: PDP-7, PDP-11, VAX'),
        (340, 520, 'band-alt', 'ERA 2  ·  COMMERCIAL SPLIT & GNU (1980–1987)', 360, 'HW: RISC vs. Intel 386'),
        (520, 834, 'band', 'ERA 3  ·  UNIX WARS, LAWSUITS & LINUX (1988–1994)', 390, 'HW: Commodity x86 PCs'),
        (834, 1084, 'band-alt', 'ERA 4  ·  STANDARDS PEACE & SCALE (1995–2008)', 366, 'HW: x86_64 servers, ARM'),
        (1084, 1248, 'band', 'ERA 5  ·  CLOUD, MOBILE & MODERN ERA (2010–2024)', 390, 'HW: Cloud, ARM64, GPUs'),
    ]
    for y0, y1, cls, _, _, _ in eras:
        b.append(f'<rect class="{cls}" x="16" y="{y0}" width="{w - 32}" height="{y1 - y0}" rx="4"/>')
        b.append(f'<line class="rule" x1="16" y1="{y0}" x2="{w - 16}" y2="{y0}"/>')
    b.append(f'<line class="rule" x1="16" y1="1248" x2="{w - 16}" y2="1248"/>')

    # Column header pills
    headers = [
        (X_BEL - 12, 166, 'hdr-box', 'ink', '1. Bell Labs & SysV'),
        (X_BSD - 12, 166, 'hdr-box', 'ink', '2. BSD & macOS'),
        (X_STD - 12, 166, 'hdr-box', 'ink', '3. C & Standards'),
        (X_GNU - 12, 166, 'hdr-box', 'ink', '4. GNU Userspace'),
        (X_LIN - 12, 170, 'hdr-hi', 'hdr-hi-txt', '5. Linux Kernel'),
    ]
    for hx, hw, rcls, tcls, htxt in headers:
        b.append(f'<rect class="{rcls}" x="{hx}" y="76" width="{hw}" height="34" rx="6"/>')
        b.append(f'<text class="{tcls} colhdr" x="{hx + hw / 2:.1f}" y="98" text-anchor="middle">{html.escape(htxt)}</text>')

    def scurve(x1, y1, x2, y2, cls='track-sub'):
        ym = (y1 + y2) / 2
        b.append(f'<path class="{cls}" d="M {x1} {y1} C {x1} {ym:.1f}, {x2} {ym:.1f}, {x2} {y2}"/>')

    # --- TRACK SPINES (drawn under nodes and era masks) ---

    # Track 1: Bell Labs & System V
    b.append(f'<line class="track-dash" x1="{X_BEL}" y1="150" x2="{X_BEL}" y2="174"/>')
    b.append(f'<line class="track" x1="{X_BEL}" y1="174" x2="{X_BEL}" y2="770"/>')
    b.append(f'<line class="track-dash" x1="{X_BEL}" y1="770" x2="{X_BEL}" y2="812"/>')

    # Track 2: BSD (forks cleanly below Unix V7 label)
    b.append(f'<line class="track" x1="{X_BSD}" y1="312" x2="{X_BSD}" y2="646"/>')
    b.append(f'<line class="track-hi-dash" x1="{X_BSD}" y1="646" x2="{X_BSD}" y2="770"/>')
    b.append(f'<line class="track" x1="{X_BSD}" y1="770" x2="{X_BSD}" y2="1208"/>')

    # Track 3: C & Standards (starts at C language y=236)
    b.append(f'<line class="track-sub" x1="{X_STD}" y1="236" x2="{X_STD}" y2="1208"/>')

    # Track 4: GNU (starts 1983 y=390 -> OSI 1998 -> GPLv3 split 2007)
    b.append(f'<line class="track-sub" x1="{X_GNU}" y1="390" x2="{X_GNU}" y2="952"/>')
    b.append(f'<line class="track-dash" x1="{X_GNU}" y1="952" x2="{X_GNU}" y2="988"/>')

    # Track 5: Linux (MINIX inspiration y=474 -> dashed to Linux 0.01 y=646 -> solid blue)
    b.append(f'<line class="track-hi-dash" x1="{X_LIN}" y1="474" x2="{X_LIN}" y2="646"/>')
    b.append(f'<line class="track-hi" x1="{X_LIN}" y1="646" x2="{X_LIN}" y2="1208"/>')

    # --- CROSS-TRACK CONNECTORS (routed through open whitespace bands) ---

    # 1973: V4 in C connects along y=206 (between PDP-7 and V4/C) to Track 3
    b.append(f'<path class="track-dash" d="M {X_BEL} 220 Q {X_BEL} 206, {X_BEL + 16} 206 L {X_STD - 16} 206 Q {X_STD} 206, {X_STD} 224"/>')

    # 1978-79: BSD forks from V6/V7 cleanly below Unix V7 label (y=316)
    b.append(f'<path class="track" d="M {X_BEL} 302 Q {X_BEL} 318, {X_BEL + 18} 318 L {X_BSD - 18} 318 Q {X_BSD} 318, {X_BSD} 312"/>')

    # 1992: GNU userspace merges into Linux kernel -> GNU/Linux
    scurve(X_GNU, 666, X_LIN, 710, 'track-hi')

    # 1993-94: Novell transfers UNIX trademark from Track 1 to X/Open on Track 3 (open band y=812)
    b.append(f'<path class="track-dash" d="M {X_BEL} 792 Q {X_BEL} 812, {X_BEL + 20} 812 L {X_STD - 20} 812 Q {X_STD} 812, {X_STD} 792"/>')
    # Centered pill between Track 2 and Track 3 so no vertical line crosses the text
    cx_tm = (X_BSD + X_STD) / 2
    b.append(f'<rect class="band" x="{cx_tm - 80:.1f}" y="801" width="160" height="18" rx="3"/>')
    b.append(f'<text class="muted badge" x="{cx_tm:.1f}" y="814" text-anchor="middle">UNIX mark → X/Open (1993)</text>')

    # 2007: macOS certified UNIX 03 against SUSv3 on Track 3 (open band y=986, well below 938+15=953)
    b.append(f'<path class="track-dash" d="M {X_BSD} 968 Q {X_BSD} 984, {X_BSD + 16} 984 L {X_STD - 16} 984 Q {X_STD} 984, {X_STD} 968"/>')
    cx_u3 = (X_BSD + X_STD) / 2
    b.append(f'<rect class="band-alt" x="{cx_u3 - 54:.1f}" y="974" width="108" height="17" rx="3"/>')
    b.append(f'<text class="muted badge" x="{cx_u3:.1f}" y="986" text-anchor="middle">UNIX 03 certified</text>')

    # 2008: Android combines Linux kernel + BSD-derived Bionic libc (open band y=1064)
    b.append(f'<path class="track-dash" d="M {X_BSD} 1046 Q {X_BSD} 1064, {X_BSD + 22} 1064 L {X_LIN - 22} 1064 Q {X_LIN} 1064, {X_LIN} 1044"/>')
    cx_bio = (X_STD + X_LIN) / 2
    b.append(f'<rect class="band-alt" x="{cx_bio - 92:.1f}" y="1054" width="184" height="17" rx="3"/>')
    b.append(f'<text class="muted badge" x="{cx_bio:.1f}" y="1066" text-anchor="middle">Bionic libc derived from BSD</text>')

    # --- ERA HEADING LABELS & HARDWARE TAGS (masked cleanly above vertical track lines) ---
    for y0, _, cls, elabel, ew, hw_tag in eras:
        b.append(f'<rect class="{cls}" x="22" y="{y0 + 4}" width="{ew}" height="20" rx="3"/>')
        b.append(f'<text class="muted era" x="26" y="{y0 + 19}">{html.escape(elabel)}</text>')
        b.append(f'<rect class="{cls}" x="{w - 182}" y="{y0 + 4}" width="160" height="20" rx="3"/>')
        b.append(f'<text class="muted badge" x="{w - 26}" y="{y0 + 18}" text-anchor="end">{html.escape(hw_tag)}</text>')

    # --- YEAR MARKERS (left gutter) ---
    years = [
        (174, '1969'),
        (236, '1973'),
        (286, '1979'),
        (390, '1983'),
        (474, '1987'),
        (576, '1988–89'),
        (646, '1991'),
        (710, '1992'),
        (770, '1993–94'),
        (888, '1998–01'),
        (952, '2005–07'),
        (1024, '2008'),
        (1134, '2013'),
        (1208, '2022–24'),
    ]
    for yy, ytxt in years:
        b.append(f'<text class="muted yr" x="80" y="{yy + 4}" text-anchor="end">{ytxt}</text>')
        b.append(f'<line class="rule" x1="86" y1="{yy}" x2="94" y2="{yy}"/>')

    def node(x, y, title, sub='', dot_cls='dot', title_cls='ink', box=False, box_w=154):
        if box:
            b.append(f'<rect class="fight-box" x="{x + 10}" y="{y - 20}" width="{box_w}" height="42" rx="5"/>')
            tx = x + 17
        else:
            tx = x + 13
        b.append(f'<circle class="{dot_cls}" cx="{x}" cy="{y}" r="6.5"/>')
        if sub:
            b.append(f'<text class="{title_cls} node-t" x="{tx}" y="{y - 2}">{html.escape(title)}</text>')
            b.append(f'<text class="muted node-s" x="{tx}" y="{y + 15}">{html.escape(sub)}</text>')
        else:
            b.append(f'<text class="{title_cls} node-t" x="{tx}" y="{y + 5}">{html.escape(title)}</text>')

    # --- ERA 1 NODES ---
    node(X_BEL, 174, 'Unix on PDP-7', 'Thompson & Ritchie')
    node(X_BEL, 236, 'Unix V4 in C', 'portable kernel')
    node(X_STD, 236, 'C language', 'Dennis Ritchie', dot_cls='dot-sub')
    node(X_BEL, 286, 'Unix V7', 'last shared base')
    node(X_BSD, 312, '1BSD – 3BSD', 'UC Berkeley, Bill Joy')

    # --- ERA 2 NODES ---
    node(X_BEL, 390, 'System V', 'AT&T breaks up (1984)')
    node(X_BSD, 390, '4.2BSD', 'TCP/IP sockets, FFS')
    node(X_GNU, 390, 'GNU project', 'Stallman, free OS', dot_cls='dot-sub')
    node(X_GNU, 474, 'FSF, GCC, Bash', 'userspace, no kernel', dot_cls='dot-sub')
    node(X_LIN, 474, 'MINIX (1987)', 'Tanenbaum, inspiration', dot_cls='ring')

    # --- ERA 3 NODES ---
    node(X_BEL, 576, 'Unix Wars, SVR4', 'UI vs. OSF (1988–93)', dot_cls='dot-hi', title_cls='accent', box=True, box_w=154)
    node(X_STD, 576, 'POSIX.1 & C89', 'IEEE 1003.1 (1988)', dot_cls='dot-sub')
    node(X_GNU, 576, 'GPLv1 (1989)', 'copyleft license', dot_cls='dot-sub')

    node(X_BSD, 646, 'USL v. BSDi', 'lawsuit stalls BSD', dot_cls='ring-hi', title_cls='accent', box=True, box_w=154)
    node(X_LIN, 646, 'Linux 0.01', 'Torvalds, 386 kernel', dot_cls='dot-hi', title_cls='accent')

    node(X_LIN, 710, 'GNU + Linux', 'GPLv2, microkernel fight', dot_cls='dot-hi', title_cls='accent', box=True, box_w=154)

    node(X_BEL, 770, 'Novell buys USL', 'SVR4 era ends (1993)', dot_cls='ring')
    node(X_BSD, 770, '4.4BSD-Lite', 'FreeBSD, NetBSD')
    node(X_STD, 770, 'SUS v1 (1994)', 'UNIX = spec + mark', dot_cls='dot-sub')
    node(X_GNU, 770, 'First distros', 'Slackware, Debian, RH', dot_cls='dot-sub')
    node(X_LIN, 770, 'Linux 1.0', 'March 1994', dot_cls='dot-hi', title_cls='accent')

    # --- ERA 4 NODES ---
    node(X_BSD, 888, 'OpenBSD, Darwin', 'NeXTSTEP → OS X')
    node(X_STD, 888, 'Austin Group', 'POSIX + SUSv3 (2001)', dot_cls='ring-hi', title_cls='accent')
    node(X_GNU, 888, 'OSI founded (1998)', 'Free vs. Open Source', dot_cls='dot-sub')
    node(X_LIN, 888, 'Linux 2.0 – 2.6', 'SMP, epoll, NPTL', dot_cls='dot-hi', title_cls='accent')

    node(X_BSD, 952, 'macOS UNIX 03', 'certified UNIX (2007)')
    node(X_GNU, 952, 'GPLv3 split (2007)', 'Linux stays GPLv2', dot_cls='dot-hi', title_cls='accent', box=True, box_w=154)
    node(X_LIN, 952, 'SCO suit & Git', 'BitKeeper split (2005)', dot_cls='dot-hi', title_cls='accent', box=True, box_w=154)

    node(X_STD, 1024, 'POSIX.1-2008', 'SUSv4 (16-year spec)', dot_cls='dot-sub')
    node(X_LIN, 1024, 'cgroups, Android', 'kernel + Bionic/Apache', dot_cls='dot-hi', title_cls='accent')

    # --- ERA 5 NODES ---
    node(X_LIN, 1134, 'systemd, Docker', 'containers, K8s, eBPF', dot_cls='dot-hi', title_cls='accent')

    node(X_BSD, 1208, 'FreeBSD & macOS', 'BSD lineage today')
    node(X_STD, 1208, 'POSIX.1-2024', 'SUSv5 (June 2024)', dot_cls='dot-sub')
    node(X_LIN, 1208, 'Linux 6.1+', 'Rust joins C (2022)', dot_cls='dot-hi', title_cls='accent')

    # Legend at bottom
    ly = 1286
    b.append(f'<line class="track" x1="24" y1="{ly}" x2="54" y2="{ly}"/>')
    b.append(f'<text class="muted node-s" x="62" y="{ly + 4}">Direct code lineage</text>')

    b.append(f'<line class="track-dash" x1="205" y1="{ly}" x2="235" y2="{ly}"/>')
    b.append(f'<text class="muted node-s" x="243" y="{ly + 4}">Inspiration, standard, or trademark link</text>')

    b.append(f'<rect class="fight-box" x="520" y="{ly - 10}" width="26" height="18" rx="4"/>')
    b.append(f'<text class="muted node-s" x="554" y="{ly + 4}">Major fight or lawsuit</text>')

    b.append(f'<line class="track-hi" x1="722" y1="{ly}" x2="752" y2="{ly}"/>')
    b.append(f'<text class="accent node-s" x="760" y="{ly + 4}">Linux path (clean-room kernel)</text>')

    write_svg(
        'lineage', w, h,
        'Five-track vertical timeline of Unix and Linux history from 1969 to 2024 across five eras: Bell Labs and System V, BSD and macOS, C and Standards, GNU Userspace, and Linux Kernel. Shows Unix V4 rewritten in C in 1973, Unix V7 forking into System V and BSD in 1979, Stallman starting GNU in 1983, the 1988 to 1993 Unix Wars, the 1992 to 1994 USL v. BSDi lawsuit stalling BSD as Linux 0.01 appears and merges with GNU under GPLv2, Novell transferring the UNIX trademark to X/Open in 1993, Austin Group unifying POSIX and the Single UNIX Specification in 2001, macOS earning UNIX 03 certification in 2007, Linux spawning Git in 2005 and Android and cgroups in 2008, containers and eBPF in the 2010s, Rust in Linux 6.1 in 2022, and POSIX.1-2024 in 2024.',
        b,
    )


def draw_mix_and_match():
    """Shows how GNU/Linux, Android, and macOS recombine the historical pieces."""
    w, h = 860, 392
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" style="font-size:20px" x="20" y="32">How modern systems recombine the five historical tracks</text>')
    b.append('<text class="muted subtitle" style="font-size:14.5px" x="20" y="54">No modern OS comes from a single branch; each mixes a different kernel, userspace, license, and standard.</text>')

    cols = [
        {
            'x': 20, 'hi': True,
            'name': 'GNU/Linux', 'where': 'Servers, cloud, containers',
            'rows': [
                ('Kernel', 'Linux (clean-room)', 'GPLv2'),
                ('C library & tools', 'GNU (glibc, Bash, coreutils)', 'GPL / LGPL'),
                ('Standards', 'Targets POSIX', 'Not certified UNIX'),
            ],
        },
        {
            'x': 300, 'hi': False,
            'name': 'Android', 'where': 'Smartphones & embedded',
            'rows': [
                ('Kernel', 'Linux (clean-room)', 'GPLv2'),
                ('C library & tools', 'Bionic (BSD) + ART (no GNU)', 'BSD / Apache 2.0'),
                ('Standards', 'Partial POSIX + mobile APIs', 'Not certified UNIX'),
            ],
        },
        {
            'x': 580, 'hi': False,
            'name': 'macOS', 'where': 'Desktops & laptops',
            'rows': [
                ('Kernel', 'XNU (Mach + 4.4BSD-Lite)', 'APSL / BSD'),
                ('C library & tools', 'BSD userspace (FreeBSD)', 'BSD / proprietary'),
                ('Standards', 'Certified UNIX 03 (SUSv3)', 'Holds UNIX mark'),
            ],
        },
    ]

    cw = 260
    for c in cols:
        x = c['x']
        card_cls = 'card-hi' if c['hi'] else 'card'
        hdr_cls = 'hdr-hi' if c['hi'] else 'hdr-box'
        hdr_txt = 'hdr-hi-txt' if c['hi'] else 'ink'
        b.append(f'<rect class="{card_cls}" x="{x}" y="72" width="{cw}" height="288" rx="8"/>')
        b.append(f'<rect class="{hdr_cls}" x="{x + 12}" y="84" width="{cw - 24}" height="48" rx="6"/>')
        b.append(f'<text class="{hdr_txt} colhdr" x="{x + cw / 2:.1f}" y="105" text-anchor="middle">{html.escape(c["name"])}</text>')
        b.append(f'<text class="{"hdr-hi-txt" if c["hi"] else "muted"} badge" style="font-weight:400" x="{x + cw / 2:.1f}" y="123" text-anchor="middle">{html.escape(c["where"])}</text>')

        ry = 148
        for k, val, sub in c['rows']:
            b.append(f'<rect class="panel" x="{x + 12}" y="{ry}" width="{cw - 24}" height="60" rx="5"/>')
            b.append(f'<text class="muted badge" x="{x + 22}" y="{ry + 17}">{html.escape(k.upper())}</text>')
            b.append(f'<text class="ink node-s" style="font-weight:600" x="{x + 22}" y="{ry + 36}">{html.escape(val)}</text>')
            b.append(f'<text class="muted badge" style="font-weight:400" x="{x + 22}" y="{ry + 52}">{html.escape(sub)}</text>')
            ry += 68

    b.append('<text class="muted node-s" x="20" y="382">FreeBSD, NetBSD, and OpenBSD sit beside macOS on the BSD track: BSD kernel, BSD userspace, permissive BSD license.</text>')

    write_svg(
        'mix-and-match', w, h,
        'Three-column comparison showing how GNU/Linux, Android, and macOS recombine historical components. GNU/Linux combines the GPLv2 Linux kernel with GNU userspace and targets POSIX without formal UNIX certification. Android combines the GPLv2 Linux kernel with BSD-derived Bionic libc and Apache 2.0 userspace, avoiding GNU. macOS combines the XNU kernel (Mach plus 4.4BSD-Lite) with BSD userspace and holds official UNIX 03 certification.',
        b,
    )


if __name__ == '__main__':
    draw_lineage()
    draw_mix_and_match()

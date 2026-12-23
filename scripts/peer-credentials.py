"""Draws the figures in content/linux/peer-credentials:
handshake.svg and pid-toctou.svg.

Usage: python3 scripts/peer-credentials.py content/linux/peer-credentials

Plain SVG in the site's greys and link blue (#0645ad / #8ab4f8), with
dark-mode styles.
"""
import html
import os
import sys
import xml.etree.ElementTree as ET

out = sys.argv[1] if len(sys.argv) > 1 else 'content/linux/peer-credentials'
os.makedirs(out, exist_ok=True)

MONO = '"JetBrains Mono",Menlo,Consolas,monospace'
SANS = '"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif'

BASE_STYLE = f'''
.ink{{fill:#222}} .muted{{fill:#666}} .accent{{fill:#0645ad}}
.paper{{fill:#fff}} .band{{fill:#f7f7f7}} .band-hi{{fill:#f2f6fc}}
.panel{{fill:#f6f6f6;stroke:#ccc;stroke-width:1.3}}
.panel-hi{{fill:#f2f6fc;stroke:#0645ad;stroke-width:1.5}}
.card{{fill:#fff;stroke:#bbb;stroke-width:1.3}}
.card-hi{{fill:#fff;stroke:#0645ad;stroke-width:1.8}}
.card-dash{{fill:#fff;stroke:#999;stroke-width:1.2;stroke-dasharray:5 4}}
.box-hi{{fill:#dce8fb;stroke:#0645ad;stroke-width:1.4}}
.pill-hi{{fill:#0645ad}} .pill-sub{{fill:#eee;stroke:#bbb;stroke-width:1.1}}
.line{{fill:none;stroke:#666;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.line-hi{{fill:none;stroke:#0645ad;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}}
.line-dash{{fill:none;stroke:#0645ad;stroke-width:1.6;stroke-dasharray:5 4;stroke-linecap:round}}
.wall{{fill:none;stroke:#999;stroke-width:1.3;stroke-dasharray:6 4}}
.arrow{{fill:#666}} .arrow-hi{{fill:#0645ad}}
text{{font-family:{SANS};font-size:14px}}
.title{{font-size:19.5px;font-weight:600}}
.subtitle{{font-size:13.5px}}
.sec{{font-size:12px;font-weight:600;letter-spacing:0.05em}}
.hdr{{font-size:14.5px;font-weight:600}}
.node-t{{font-size:13.5px;font-weight:600}}
.node-s{{font-size:12px}}
.mono{{font-family:{MONO};font-size:11.6px}}
.step-num{{font-family:{MONO};font-size:11.5px;font-weight:700;fill:#fff}}
@media (prefers-color-scheme: dark){{
  .ink{{fill:#ddd}} .muted{{fill:#aaa}} .accent{{fill:#8ab4f8}}
  .paper{{fill:#111}} .band{{fill:#181818}} .band-hi{{fill:#151d2b}}
  .panel{{fill:#1a1a1a;stroke:#444}}
  .panel-hi{{fill:#151d2b;stroke:#8ab4f8}}
  .card{{fill:#161616;stroke:#555}} .card-hi{{fill:#161616;stroke:#8ab4f8}}
  .card-dash{{fill:#161616;stroke:#666}}
  .box-hi{{fill:#1a2b49;stroke:#8ab4f8}}
  .pill-hi{{fill:#8ab4f8}} .pill-sub{{fill:#222;stroke:#555}}
  .line{{stroke:#aaa}} .line-hi{{stroke:#8ab4f8}} .line-dash{{stroke:#8ab4f8}}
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


def draw_handshake():
    """Shows how SO_PEERCRED authenticates a local client (psql -> postgres)
    by snapshotting kernel process credentials at connect() time."""
    w, h = 860, 476
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">Peer credentials: the kernel vouches for the caller</text>')
    b.append('<text class="muted subtitle" x="20" y="54">No password or token crosses the socket; the server reads the identity the kernel stamped at connect().</text>')

    # Userspace band (top)
    b.append('<rect class="band" x="20" y="72" width="820" height="148" rx="8"/>')
    b.append('<text class="muted sec" x="36" y="92">USERSPACE (SEPARATE PROCESSES)</text>')

    # Client box
    b.append('<rect class="card" x="36" y="106" width="246" height="98" rx="6"/>')
    b.append('<text class="ink hdr" x="52" y="128">Client process (psql)</text>')
    b.append('<text class="muted mono" x="52" y="149">PID 4120 · UID 1000 (alice)</text>')
    b.append('<text class="muted mono" x="52" y="167">GID 1000 · sends no password</text>')
    b.append('<text class="accent mono" x="52" y="191">connect("/run/postgresql/...")</text>')

    # Server box
    b.append('<rect class="card-hi" x="536" y="106" width="288" height="98" rx="6"/>')
    b.append('<text class="ink hdr" x="552" y="128">Server daemon (postgres)</text>')
    b.append('<text class="muted mono" x="552" y="149">PID 812 · UID 114 (postgres)</text>')
    b.append('<text class="accent mono" x="552" y="170">getsockopt(fd, SO_PEERCRED)</text>')
    b.append('<text class="ink node-s" x="552" y="191">Maps UID 1000 → role "alice"</text>')

    # Subtle note between processes: no auth secret on wire
    b.append('<rect class="card-dash" x="304" y="124" width="210" height="58" rx="6"/>')
    b.append('<text class="ink node-s" x="409" y="147" text-anchor="middle">Application payload</text>')
    b.append('<text class="muted node-s" x="409" y="167" text-anchor="middle">Carries SQL only, no secret</text>')

    # Kernel boundary line in clean middle band (y=248)
    b.append('<line class="wall" x1="20" y1="248" x2="840" y2="248"/>')
    b.append('<rect class="paper" x="309" y="238" width="200" height="20"/>')
    b.append('<text class="muted sec" x="409" y="252" text-anchor="middle">SYSTEM CALL BOUNDARY</text>')

    # Kernel space panel (bottom)
    b.append('<rect class="panel-hi" x="20" y="276" width="820" height="180" rx="8"/>')
    b.append('<text class="accent sec" x="358" y="298" text-anchor="middle">LINUX KERNEL (SHARED TRUSTED AUTHORITY)</text>')

    # Kernel Process Table card (left)
    b.append('<rect class="card" x="36" y="314" width="234" height="124" rx="6"/>')
    b.append('<text class="ink node-t" x="52" y="336">Process credential table</text>')
    b.append('<text class="muted node-s" x="52" y="356">Kernel-owned struct cred:</text>')
    b.append('<text class="mono ink" x="52" y="379">pid  = 4120</text>')
    b.append('<text class="mono ink" x="52" y="398">euid = 1000</text>')
    b.append('<text class="mono ink" x="52" y="417">egid = 1000</text>')

    # Kernel AF_UNIX Socket State card (center)
    b.append('<rect class="box-hi" x="328" y="314" width="286" height="124" rx="6"/>')
    b.append('<text class="accent node-t" x="344" y="336">Connected AF_UNIX socket</text>')
    b.append('<text class="muted node-s" x="344" y="356">Snapshot saved at connect():</text>')
    b.append('<text class="accent mono" x="344" y="379">sk_peer_pid  = 4120</text>')
    b.append('<text class="accent mono" x="344" y="398">sk_peer_cred = {1000, 1000}</text>')
    b.append('<text class="muted node-s" x="344" y="422">Unforgeable by unprivileged client</text>')

    # Reverse direction note card (right)
    b.append('<rect class="card" x="636" y="314" width="188" height="124" rx="6"/>')
    b.append('<text class="ink node-t" x="650" y="336">Works both ways</text>')
    b.append('<text class="muted node-s" x="650" y="358">Client can also query</text>')
    b.append('<text class="muted node-s" x="650" y="375">SO_PEERCRED to verify</text>')
    b.append('<text class="muted node-s" x="650" y="392">who called listen()</text>')
    b.append('<text class="mono muted" x="650" y="418">(pid=812, uid=114)</text>')

    # Arrows + numbered badges cleanly in the middle gap (y=248)
    # Step 1: Client connect() down into kernel process table
    b.append('<path class="line-hi" d="M 153 204 L 153 308"/>')
    b.append(arrow_head(153, 314, 'down', 'arrow-hi'))
    b.append('<rect class="paper" x="112" y="234" width="128" height="28" rx="4"/>')
    b.append('<path class="line-hi" d="M 153 234 L 153 262"/>')
    b.append(step_badge(132, 248, 1))
    b.append('<text class="accent mono" x="164" y="252">connect()</text>')

    # Step 2: Kernel copies struct cred -> AF_UNIX socket snapshot
    b.append('<path class="line-hi" d="M 270 376 L 322 376"/>')
    b.append(arrow_head(328, 376, 'right', 'arrow-hi'))
    b.append(step_badge(299, 353, 2))

    # Step 3: AF_UNIX socket -> Server getsockopt(SO_PEERCRED)
    b.append('<path class="line-hi" d="M 564 314 L 564 210"/>')
    b.append(arrow_head(564, 204, 'up', 'arrow-hi'))
    b.append('<rect class="paper" x="550" y="234" width="160" height="28" rx="4"/>')
    b.append('<path class="line-hi" d="M 564 234 L 564 262"/>')
    b.append(step_badge(586, 248, 3))
    b.append('<text class="accent mono" x="604" y="252">struct ucred</text>')

    write_svg(
        'handshake',
        w,
        h,
        (
            'Diagram of peer credential verification over a Unix domain socket. '
            'Step 1: client process psql (PID 4120, UID 1000 alice, GID 1000) calls connect() on the PostgreSQL socket without sending a password. '
            'Step 2: the Linux kernel copies the caller\'s PID, effective UID, and effective GID from its own process credential table into the connected AF_UNIX socket state. '
            'Step 3: server process postgres (PID 812, UID 114) calls getsockopt(SO_PEERCRED), receives struct ucred {4120, 1000, 1000} from the kernel, and maps UID 1000 to role alice. '
            'A note on the right shows the mechanism is mutual: the client can also verify the server\'s listen() credentials.'
        ),
        b,
    )


def draw_pid_toctou():
    """Compares raw PID lookup via SO_PEERCRED + /proc/<pid> (vulnerable to
    PID reuse TOCTOU) against SO_PEERPIDFD (race-free pidfd handle)."""
    w, h = 860, 480
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">Why a raw PID races—and how SO_PEERPIDFD closes the window</text>')
    b.append('<text class="muted subtitle" x="20" y="54">Inspecting /proc/&lt;pid&gt; after SO_PEERCRED trusts a recyclable number; a pidfd pins the exact process instance.</text>')

    # ── Top panel: Raw PID TOCTOU race ──────────────────────────────────────
    b.append('<rect class="panel" x="20" y="72" width="820" height="186" rx="8"/>')
    b.append('<text class="ink hdr" x="36" y="96">Raw PID lookup (SO_PEERCRED + /proc/&lt;pid&gt;)</text>')
    b.append('<text class="muted mono" x="386" y="96">TOCTOU race window</text>')

    # Step 1 card
    b.append('<rect class="card" x="36" y="112" width="224" height="106" rx="6"/>')
    b.append(step_badge(56, 132, 1))
    b.append('<text class="ink node-t" x="74" y="137">Client connects &amp; exits</text>')
    b.append('<text class="muted node-s" x="48" y="159">Untrusted process (PID 4120)</text>')
    b.append('<text class="muted node-s" x="48" y="177">connects, sends request, exits,</text>')
    b.append('<text class="muted node-s" x="48" y="195">and is reaped by its parent.</text>')

    # Arrow 1 -> 2
    b.append('<path class="line" d="M 260 165 L 298 165"/>')
    b.append(arrow_head(304, 165, 'right', 'arrow'))

    # Step 2 card
    b.append('<rect class="card-dash" x="304" y="112" width="234" height="106" rx="6"/>')
    b.append(step_badge(324, 132, 2))
    b.append('<text class="ink node-t" x="342" y="137">Kernel recycles PID 4120</text>')
    b.append('<text class="muted node-s" x="316" y="159">An unrelated privileged process</text>')
    b.append('<text class="muted node-s" x="316" y="177">starts and receives the same</text>')
    b.append('<text class="mono ink" x="316" y="197">PID 4120 → /proc/4120/...</text>')

    # Arrow 2 -> 3
    b.append('<path class="line" d="M 538 165 L 576 165"/>')
    b.append(arrow_head(582, 165, 'right', 'arrow'))

    # Step 3 card
    b.append('<rect class="card" x="582" y="112" width="242" height="106" rx="6"/>')
    b.append(step_badge(602, 132, 3))
    b.append('<text class="ink node-t" x="620" y="137">Wrong process checked</text>')
    b.append('<text class="muted node-s" x="594" y="159">Server gets pid=4120, opens</text>')
    b.append('<text class="mono ink" x="594" y="178">/proc/4120/cgroup</text>')
    b.append('<text class="muted node-s" x="594" y="198">and reads the newcomer\'s metadata.</text>')

    b.append('<text class="muted node-s" x="430" y="242" text-anchor="middle">A numeric PID identifies a slot in the process table, not a single process lifetime.</text>')

    # ── Bottom panel: SO_PEERPIDFD (race-free) ──────────────────────────────
    b.append('<rect class="panel-hi" x="20" y="274" width="820" height="186" rx="8"/>')
    b.append('<text class="accent hdr" x="36" y="298">Process file descriptor (SO_PEERPIDFD, Linux 6.5+)</text>')
    b.append('<text class="muted mono" x="434" y="298">Pinned to original instance</text>')

    # Step 1 card
    b.append('<rect class="card" x="36" y="314" width="224" height="106" rx="6"/>')
    b.append(step_badge(56, 334, 1))
    b.append('<text class="ink node-t" x="74" y="339">Kernel pins struct pid</text>')
    b.append('<text class="muted node-s" x="48" y="361">At connect(), the socket holds a</text>')
    b.append('<text class="muted node-s" x="48" y="379">reference to the caller\'s kernel</text>')
    b.append('<text class="mono accent" x="48" y="399">struct pid (instance A)</text>')

    # Arrow 1 -> 2
    b.append('<path class="line-hi" d="M 260 367 L 298 367"/>')
    b.append(arrow_head(304, 367, 'right', 'arrow-hi'))

    # Step 2 card
    b.append('<rect class="box-hi" x="304" y="314" width="234" height="106" rx="6"/>')
    b.append(step_badge(324, 334, 2))
    b.append('<text class="accent node-t" x="342" y="339">Server fetches pidfd</text>')
    b.append('<text class="mono accent" x="316" y="361">getsockopt(SO_PEERPIDFD)</text>')
    b.append('<text class="muted node-s" x="316" y="381">Returns a file descriptor bound</text>')
    b.append('<text class="muted node-s" x="316" y="399">strictly to instance A, not "4120".</text>')

    # Arrow 2 -> 3
    b.append('<path class="line-hi" d="M 538 367 L 576 367"/>')
    b.append(arrow_head(582, 367, 'right', 'arrow-hi'))

    # Step 3 card
    b.append('<rect class="card-hi" x="582" y="314" width="242" height="106" rx="6"/>')
    b.append(step_badge(602, 334, 3))
    b.append('<text class="ink node-t" x="620" y="339">Checks original process</text>')
    b.append('<text class="muted node-s" x="594" y="361">Even if PID 4120 is reused,</text>')
    b.append('<text class="mono accent" x="594" y="380">PIDFD_GET_INFO / poll()</text>')
    b.append('<text class="muted node-s" x="594" y="399">sees instance A exited—never B.</text>')

    b.append('<text class="muted node-s" x="430" y="444" text-anchor="middle">For datagram sockets, SO_PASSPIDFD delivers the same race-free pidfd per message via SCM_PIDFD.</text>')

    write_svg(
        'pid-toctou',
        w,
        h,
        (
            'Two-panel comparison of raw PID lookup versus SO_PEERPIDFD. '
            'Top panel (unsafe TOCTOU race): Step 1, untrusted client PID 4120 connects, sends a request, exits, and is reaped; '
            'Step 2, the kernel recycles PID 4120 to an unrelated privileged process; '
            'Step 3, the server reads /proc/4120/cgroup using the raw integer from SO_PEERCRED and inspects the wrong process. '
            'Bottom panel (race-free with SO_PEERPIDFD on Linux 6.5+): Step 1, the socket holds a kernel reference to the caller\'s struct pid instance A; '
            'Step 2, getsockopt(SO_PEERPIDFD) returns a file descriptor pinned to instance A; '
            'Step 3, even if PID 4120 is recycled, PIDFD_GET_INFO or poll() on the pidfd reports instance A\'s state and never switches to the new process.'
        ),
        b,
    )


if __name__ == '__main__':
    draw_handshake()
    draw_pid_toctou()

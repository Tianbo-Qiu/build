"""Draws the figures in content/networking/unix-domain-sockets:
paths.svg and fd-passing.svg.

Usage: python3 scripts/unix-domain-sockets.py content/networking/unix-domain-sockets

Plain SVG in the site's greys and link blue (#0645ad / #8ab4f8), with
dark-mode styles.
"""
import html
import os
import sys
import xml.etree.ElementTree as ET

out = sys.argv[1] if len(sys.argv) > 1 else 'content/networking/unix-domain-sockets'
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
.line-hi{{fill:none;stroke:#0645ad;stroke-width:2.3;stroke-linecap:round;stroke-linejoin:round}}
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
.mono{{font-family:{MONO};font-size:11.8px}}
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


def draw_paths():
    """Compares TCP over loopback (127.0.0.1) vs. Unix domain socket (AF_UNIX)
    between two processes on the same host."""
    w, h = 860, 504
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">Same socket API, different path inside the kernel</text>')
    b.append('<text class="muted subtitle" x="20" y="54">Both use socket(), connect(), send(), and recv(), but AF_UNIX skips TCP, IP, routing, and loopback.</text>')

    # ── Top panel: TCP over loopback ────────────────────────────────────────
    b.append('<rect class="panel" x="20" y="72" width="820" height="200" rx="8"/>')
    b.append('<text class="ink hdr" x="36" y="96">TCP over loopback (AF_INET)</text>')
    b.append('<text class="muted mono" x="242" y="96">127.0.0.1:5432</text>')

    # Left & Right process boxes
    b.append('<rect class="card" x="36" y="110" width="150" height="72" rx="6"/>')
    b.append('<text class="ink node-t" x="111" y="132" text-anchor="middle">App process</text>')
    b.append('<text class="muted mono" x="111" y="151" text-anchor="middle">connect(127.0.0.1)</text>')
    b.append('<text class="muted mono" x="111" y="168" text-anchor="middle">send() / recv()</text>')

    b.append('<rect class="card" x="674" y="110" width="150" height="72" rx="6"/>')
    b.append('<text class="ink node-t" x="749" y="132" text-anchor="middle">DB process</text>')
    b.append('<text class="muted mono" x="749" y="151" text-anchor="middle">listen(:5432)</text>')
    b.append('<text class="muted mono" x="749" y="168" text-anchor="middle">accept() / recv()</text>')

    # Kernel box for TCP
    b.append('<rect class="band" x="206" y="108" width="448" height="150" rx="6" stroke="#ccc" stroke-width="1.1"/>')
    b.append('<text class="muted sec" x="220" y="126">KERNEL NETWORK STACK</text>')

    # Five stages inside kernel: Sock -> TCP -> IP/lo -> TCP -> Sock
    # Clean horizontal pipeline inside kernel:
    # Row 1 (y=138..182): Sock buf -> TCP -> IP + loopback -> TCP -> Sock buf
    stages = [
        (218, 72, 'Socket', 'send buf'),
        (304, 70, 'TCP', 'headers'),
        (388, 84, 'IP & lo', 'routing'),
        (486, 70, 'TCP', 'ACKs'),
        (570, 72, 'Socket', 'recv buf'),
    ]
    for sx, sw, t1, t2 in stages:
        b.append(f'<rect class="card" x="{sx}" y="138" width="{sw}" height="52" rx="5"/>')
        b.append(f'<text class="ink node-t" x="{sx + sw / 2}" y="160" text-anchor="middle">{esc(t1)}</text>')
        b.append(f'<text class="muted node-s" x="{sx + sw / 2}" y="177" text-anchor="middle">{esc(t2)}</text>')

    # Arrows between stages
    for (x1, w1, _, _), (x2, _, _, _) in zip(stages, stages[1:]):
        b.append(f'<line class="line" x1="{x1 + w1}" y1="164" x2="{x2 - 2}" y2="164"/>')
        b.append(arrow_head(x2, 164, 'right', 'arrow'))

    # Arrows from App -> Socket and Socket -> DB
    b.append('<line class="line" x1="186" y1="154" x2="216" y2="154"/>')
    b.append(arrow_head(218, 154, 'right', 'arrow'))
    b.append('<line class="line" x1="642" y1="154" x2="672" y2="154"/>')
    b.append(arrow_head(674, 154, 'right', 'arrow'))

    # Annotation under TCP stack
    b.append('<text class="muted node-s" x="430" y="214" text-anchor="middle">3-way handshake, sequence numbers, flow control, netfilter, ports</text>')
    b.append('<text class="muted node-s" x="430" y="236" text-anchor="middle">Scope: network namespace · Access: firewall or app auth</text>')

    # ── Bottom panel: Unix domain socket ────────────────────────────────────
    b.append('<rect class="panel-hi" x="20" y="290" width="820" height="196" rx="8"/>')
    b.append('<text class="accent hdr" x="36" y="314">Unix domain socket (AF_UNIX)</text>')
    b.append('<text class="accent mono" x="276" y="314">/run/postgresql/.s.PGSQL.5432</text>')

    # Left & Right process boxes
    b.append('<rect class="card" x="36" y="330" width="150" height="72" rx="6"/>')
    b.append('<text class="ink node-t" x="111" y="352" text-anchor="middle">App process</text>')
    b.append('<text class="muted mono" x="111" y="371" text-anchor="middle">connect(path)</text>')
    b.append('<text class="muted mono" x="111" y="388" text-anchor="middle">send() / recv()</text>')

    b.append('<rect class="card" x="674" y="330" width="150" height="72" rx="6"/>')
    b.append('<text class="ink node-t" x="749" y="352" text-anchor="middle">DB process</text>')
    b.append('<text class="muted mono" x="749" y="371" text-anchor="middle">listen(path)</text>')
    b.append('<text class="muted mono" x="749" y="388" text-anchor="middle">accept() / recv()</text>')

    # Kernel box for AF_UNIX
    b.append('<rect class="card-hi" x="206" y="328" width="448" height="144" rx="6"/>')
    b.append('<text class="accent sec" x="220" y="346">KERNEL RAM (DIRECT BUFFER COPY)</text>')

    # Two socket buffers directly linked
    b.append('<rect class="box-hi" x="222" y="358" width="112" height="52" rx="5"/>')
    b.append('<text class="ink node-t" x="278" y="380" text-anchor="middle">Peer A socket</text>')
    b.append('<text class="muted node-s" x="278" y="397" text-anchor="middle">kernel buffer</text>')

    b.append('<rect class="box-hi" x="526" y="358" width="112" height="52" rx="5"/>')
    b.append('<text class="ink node-t" x="582" y="380" text-anchor="middle">Peer B socket</text>')
    b.append('<text class="muted node-s" x="582" y="397" text-anchor="middle">kernel buffer</text>')

    # Direct blue arrow between Peer A and Peer B
    b.append('<line class="line-hi" x1="334" y1="384" x2="524" y2="384"/>')
    b.append(arrow_head(526, 384, 'right', 'arrow-hi'))
    b.append('<text class="accent node-t" x="430" y="376" text-anchor="middle">direct memory copy</text>')
    b.append('<text class="muted node-s" x="430" y="401" text-anchor="middle">no headers, routing, or ports</text>')

    # Arrows from App -> Socket and Socket -> DB
    b.append('<line class="line-hi" x1="186" y1="376" x2="220" y2="376"/>')
    b.append(arrow_head(222, 376, 'right', 'arrow-hi'))
    b.append('<line class="line-hi" x1="638" y1="376" x2="672" y2="376"/>')
    b.append(arrow_head(674, 376, 'right', 'arrow-hi'))

    # Filesystem rendezvous note inside bottom box
    b.append('<rect class="card-dash" x="222" y="422" width="416" height="38" rx="5"/>')
    b.append('<text class="ink node-s" x="430" y="438" text-anchor="middle">Filesystem entry (<tspan class="mono">srw-rw----</tspan>): lookup &amp; permissions only</text>')
    b.append('<text class="muted node-s" x="430" y="454" text-anchor="middle">Bytes never touch disk · supports SO_PEERCRED &amp; SCM_RIGHTS</text>')

    write_svg(
        'paths',
        w,
        h,
        'Comparison of two local communication paths between an application process and a database process on the same host. Top: TCP over loopback (127.0.0.1:5432) sends bytes through socket buffers, TCP headers and ACKs, IP routing, and the loopback interface. Bottom: a Unix domain socket (/run/postgresql/.s.PGSQL.5432) copies bytes directly between kernel socket buffers in RAM, using the filesystem entry only at bind and connect time for lookup and permission checks.',
        b,
    )


def draw_fd_passing():
    """Shows how SCM_RIGHTS passes an open file descriptor from Process A
    to Process B by referencing the same kernel open file description."""
    w, h = 860, 444
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">Passing an open file descriptor with SCM_RIGHTS</text>')
    b.append('<text class="muted subtitle" x="20" y="54">The kernel does not send a raw integer or copy file bytes; it wires a new descriptor in Process B to the same open file.</text>')

    # Userspace band
    b.append('<rect class="panel" x="20" y="72" width="820" height="148" rx="8"/>')
    b.append('<text class="muted sec" x="36" y="92">USERSPACE</text>')

    # Process A card (call label above pills so arrows exit cleanly from bottom edge)
    b.append('<rect class="card" x="36" y="102" width="332" height="104" rx="6"/>')
    b.append('<text class="ink hdr" x="52" y="124">Process A (sender)</text>')
    b.append('<text class="muted node-s" x="206" y="124">privileged helper</text>')
    b.append('<text class="muted mono" x="52" y="148">sendmsg(fd 3, SCM_RIGHTS [8])</text>')
    b.append('<rect class="box-hi" x="52" y="164" width="144" height="28" rx="4"/>')
    b.append('<text class="accent mono" x="124" y="182" text-anchor="middle">fd 8 -&gt; secret.txt</text>')
    b.append('<rect class="pill-sub" x="208" y="164" width="144" height="28" rx="4"/>')
    b.append('<text class="ink mono" x="280" y="182" text-anchor="middle">fd 3 -&gt; AF_UNIX</text>')

    # Process B card
    b.append('<rect class="card-hi" x="492" y="102" width="332" height="104" rx="6"/>')
    b.append('<text class="ink hdr" x="508" y="124">Process B (receiver)</text>')
    b.append('<text class="muted node-s" x="676" y="124">unprivileged worker</text>')
    b.append('<text class="accent mono" x="508" y="148">recvmsg(fd 4) -&gt; new fd 9</text>')
    b.append('<rect class="pill-sub" x="508" y="164" width="144" height="28" rx="4"/>')
    b.append('<text class="ink mono" x="580" y="182" text-anchor="middle">fd 4 -&gt; AF_UNIX</text>')
    b.append('<rect class="box-hi" x="664" y="164" width="144" height="28" rx="4"/>')
    b.append('<text class="accent mono" x="736" y="182" text-anchor="middle">fd 9 -&gt; secret.txt</text>')

    # Kernel band
    b.append('<rect class="band-hi" x="20" y="240" width="820" height="186" rx="8" stroke="#0645ad" stroke-width="1.4"/>')
    b.append('<text class="accent sec" x="36" y="262">KERNEL</text>')

    # Ancillary queue box (centered, x=228..632, y=260..312)
    b.append('<rect class="card" x="228" y="260" width="404" height="52" rx="6"/>')
    b.append('<text class="ink node-t" x="430" y="282" text-anchor="middle">AF_UNIX ancillary message (SCM_RIGHTS)</text>')
    b.append('<text class="muted node-s" x="430" y="300" text-anchor="middle">Queues a kernel file reference, not the integer 8</text>')

    # Shared open file description box (centered bottom, x=228..632, y=354..408)
    b.append('<rect class="box-hi" x="228" y="354" width="404" height="54" rx="6"/>')
    b.append('<text class="accent node-t" x="430" y="376" text-anchor="middle">Open file description (secret.txt)</text>')
    b.append('<text class="ink node-s" x="430" y="395" text-anchor="middle">Shared file offset, status flags, and kernel inode · refcount = 2</text>')

    # Step 1 arrow: Process A fd 3 (x=280, y=192) straight down to Ancillary box (x=280, y=260)
    b.append('<line class="line-hi" x1="280" y1="192" x2="280" y2="258"/>')
    b.append(arrow_head(280, 260, 'down', 'arrow-hi'))
    b.append(step_badge(280, 228, '1'))
    b.append('<text class="muted node-s" x="296" y="232">sendmsg()</text>')

    # Step 2 badge in open gap (y=312..354 -> center y=333)
    b.append('<line class="line-dash" x1="430" y1="312" x2="430" y2="352"/>')
    b.append(arrow_head(430, 354, 'down', 'arrow-hi'))
    b.append(step_badge(430, 330, '2'))
    b.append('<text class="muted node-s" x="448" y="334">resolve &amp; ref</text>')

    # Step 3 arrow: Ancillary box (x=580, y=260) straight up to Process B fd 4 (x=580, y=192)
    b.append('<line class="line-hi" x1="580" y1="260" x2="580" y2="194"/>')
    b.append(arrow_head(580, 192, 'up', 'arrow-hi'))
    b.append(step_badge(580, 228, '3'))
    b.append('<text class="muted node-s" x="596" y="232">recvmsg()</text>')

    # Left outer pointer: Process A fd 8 (x=124, y=192) down and right to Open file description (x=228, y=381)
    b.append('<path class="line" d="M 124 192 L 124 381 L 226 381"/>')
    b.append(arrow_head(228, 381, 'right', 'arrow'))
    b.append('<text class="muted node-s" x="114" y="316" text-anchor="end">existing ref</text>')

    # Right outer pointer: Process B fd 9 (x=736, y=192) down and left to Open file description (x=632, y=381)
    b.append('<path class="line-hi" d="M 736 192 L 736 381 L 634 381"/>')
    b.append(arrow_head(632, 381, 'left', 'arrow-hi'))
    b.append('<text class="accent node-s" x="726" y="312" text-anchor="end">new ref</text>')
    b.append('<text class="muted node-s" x="726" y="328" text-anchor="end">same open file</text>')

    write_svg(
        'fd-passing',
        w,
        h,
        'Diagram of file descriptor passing via SCM_RIGHTS. Process A holds fd 8 pointing to an open file description for secret.txt and fd 3 on a Unix domain socket. Step 1: Process A calls sendmsg on fd 3 with SCM_RIGHTS for fd 8. Step 2: the kernel queues a reference to the open file description rather than the raw integer 8. Step 3: Process B calls recvmsg on fd 4, and the kernel allocates a free descriptor fd 9 in Process B pointing to the exact same kernel open file description, raising its reference count to 2.',
        b,
    )


if __name__ == '__main__':
    draw_paths()
    draw_fd_passing()

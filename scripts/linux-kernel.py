"""Draws the figures in content/linux/kernel:
architecture.svg, mode-switch.svg, and views.svg.

Usage: python3 scripts/linux-kernel.py content/linux/kernel

Plain SVG in the site's greys and link blue (#0645ad / #8ab4f8), with
dark-mode styles.
"""
import html
import os
import sys
import xml.etree.ElementTree as ET

out = sys.argv[1] if len(sys.argv) > 1 else 'content/linux/kernel'
os.makedirs(out, exist_ok=True)

MONO = '"JetBrains Mono",Menlo,Consolas,monospace'
SANS = '"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif'

BASE_STYLE = f'''
.ink{{fill:#222}} .muted{{fill:#666}} .accent{{fill:#0645ad}}
.paper{{fill:#fff}} .band{{fill:#f7f7f7}} .band-hi{{fill:#f2f6fc}}
.panel{{fill:#f6f6f6;stroke:#ccc;stroke-width:1.3}}
.card{{fill:#fff;stroke:#bbb;stroke-width:1.3}}
.card-hi{{fill:#fff;stroke:#0645ad;stroke-width:1.8}}
.box-hi{{fill:#f2f6fc;stroke:#0645ad;stroke-width:1.2}}
.pill-hi{{fill:#0645ad}} .pill-hi-txt{{fill:#fff;font-weight:600}}
.pill-sub{{fill:#eee;stroke:#bbb;stroke-width:1.1}}
.line{{fill:none;stroke:#555;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}}
.line-hi{{fill:none;stroke:#0645ad;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}}
.wall{{fill:none;stroke:#0645ad;stroke-width:2.2;stroke-dasharray:7 5}}
.rule{{stroke:#e0e0e0;stroke-width:1}}
.arrow{{fill:#555}} .arrow-hi{{fill:#0645ad}}
.seg-a{{fill:#dce8fb;stroke:#0645ad;stroke-width:1.3}}
.seg-b{{fill:#efefef;stroke:#999;stroke-width:1.2}}
.seg-k{{fill:#0645ad;stroke:#0645ad;stroke-width:1.2}}
.seg-f{{fill:#fff;stroke:#ccc;stroke-width:1.2;stroke-dasharray:3 2}}
text{{font-family:{SANS};font-size:14.5px}}
.title{{font-size:20px;font-weight:600}}
.subtitle{{font-size:14px}}
.sec{{font-size:12px;font-weight:600;letter-spacing:0.05em}}
.hdr{{font-size:15px;font-weight:600}}
.node-t{{font-size:14px;font-weight:600}}
.node-s{{font-size:12.5px}}
.mono{{font-family:{MONO};font-size:12px}}
.step-num{{font-family:{MONO};font-size:12px;font-weight:700;fill:#fff}}
@media (prefers-color-scheme: dark){{
  .ink{{fill:#ddd}} .muted{{fill:#aaa}} .accent{{fill:#8ab4f8}}
  .paper{{fill:#111}} .band{{fill:#181818}} .band-hi{{fill:#151d2b}}
  .panel{{fill:#1a1a1a;stroke:#444}}
  .card{{fill:#161616;stroke:#555}} .card-hi{{fill:#161616;stroke:#8ab4f8}}
  .box-hi{{fill:#151d2b;stroke:#8ab4f8}}
  .pill-hi{{fill:#8ab4f8}} .pill-hi-txt{{fill:#111}}
  .pill-sub{{fill:#222;stroke:#555}}
  .line{{stroke:#aaa}} .line-hi{{stroke:#8ab4f8}}
  .wall{{stroke:#8ab4f8}} .rule{{stroke:#2c2c2c}}
  .arrow{{fill:#aaa}} .arrow-hi{{fill:#8ab4f8}}
  .seg-a{{fill:#1a2b49;stroke:#8ab4f8}}
  .seg-b{{fill:#222;stroke:#777}}
  .seg-k{{fill:#8ab4f8;stroke:#8ab4f8}}
  .seg-f{{fill:#141414;stroke:#444}}
  .step-num{{fill:#111}}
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
    ET.fromstring(svg_text)
    path = os.path.join(out, f'{name}.svg')
    with open(path, 'w') as f:
        f.write(svg_text)
    print(f'wrote {path} ({w}x{h})')


def arrow_head(x, y, direction='down', cls='arrow'):
    """Returns a small filled triangle pointing up, down, left, or right."""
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
        f'<circle class="pill-hi" cx="{cx}" cy="{cy}" r="11"/>'
        f'<text class="step-num" x="{cx}" y="{cy + 4}" text-anchor="middle">{num}</text>'
    )


def draw_architecture():
    """Big-picture stack: userspace, hardware privilege boundary, kernel subsystems, hardware."""
    w, h = 860, 588
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">How the Linux kernel sits between userspace and hardware</text>')
    b.append('<text class="muted subtitle" x="20" y="54">User programs run without hardware privileges and reach the kernel only through controlled CPU traps.</text>')

    # 1. Userspace container
    b.append('<rect class="panel" x="20" y="72" width="820" height="146" rx="8"/>')
    b.append('<text class="ink sec" x="34" y="92">USERSPACE</text>')
    b.append('<text class="muted node-s" x="128" y="92">User mode (x86-64 Ring 3 / ARM64 EL0) · unprivileged</text>')

    apps = [
        ('Shells & utilities', 'bash, ls, grep, curl'),
        ('Applications', 'web servers, databases, editors'),
        ('System daemons', 'systemd, sshd, kubelet'),
        ('Containers', 'isolated user processes'),
    ]
    ax = 34
    aw = 186
    for title, sub in apps:
        b.append(f'<rect class="card" x="{ax}" y="104" width="{aw}" height="48" rx="6"/>')
        b.append(f'<text class="ink node-t" x="{ax + aw / 2:.1f}" y="124" text-anchor="middle">{html.escape(title)}</text>')
        b.append(f'<text class="muted node-s" x="{ax + aw / 2:.1f}" y="142" text-anchor="middle">{html.escape(sub)}</text>')
        ax += aw + 16

    # C library bar inside userspace
    b.append('<rect class="card" x="34" y="164" width="792" height="42" rx="6"/>')
    b.append('<text class="ink node-t" x="430" y="182" text-anchor="middle">C library (glibc, musl, Bionic)</text>')
    b.append('<text class="muted node-s" x="430" y="198" text-anchor="middle">Wraps system calls as C functions (open, read, write, fork); Go and static binaries can also invoke traps directly</text>')

    # 2. Hardware privilege boundary (highlighted in link blue)
    b.append('<line class="wall" x1="20" y1="248" x2="840" y2="248"/>')
    b.append('<rect class="card-hi" x="172" y="230" width="516" height="36" rx="18"/>')
    b.append('<text class="accent node-t" x="430" y="253" text-anchor="middle">Hardware privilege boundary · syscalls, exceptions, &amp; interrupts</text>')

    # Arrows crossing boundary (between Userspace y=218 and Kernel y=278, never overlapping borders)
    for cx in (96, 764):
        b.append(f'<line class="line-hi" x1="{cx}" y1="224" x2="{cx}" y2="272"/>')
        b.append(arrow_head(cx, 276, 'down', 'arrow-hi'))
        b.append(arrow_head(cx, 220, 'up', 'arrow-hi'))

    # 3. Kernel space container
    b.append('<rect class="band-hi" x="20" y="278" width="820" height="206" rx="8"/>')
    b.append('<rect class="card-hi" style="fill:none" x="20" y="278" width="820" height="206" rx="8"/>')
    b.append('<text class="accent sec" x="34" y="298">LINUX KERNEL</text>')
    b.append('<text class="muted node-s" x="152" y="298">Kernel mode (x86-64 Ring 0 / ARM64 EL1) · full hardware privilege</text>')

    subsystems = [
        ('Process scheduler', 'Time-slices CPU cores, context switches'),
        ('Memory management', 'Virtual memory, page tables, page cache'),
        ('Virtual filesystem (VFS)', 'Unified tree (/), ext4, XFS, /proc, /sys'),
        ('Process lifecycle & IPC', 'clone, execve, signals, pipes, futex'),
        ('Networking stack', 'BSD sockets, TCP/IP, routing, netfilter'),
        ('Device drivers', 'Block, char, NIC, USB, interrupts, DMA'),
    ]
    cw = 254
    ch = 56
    for i, (title, sub) in enumerate(subsystems):
        col = i % 3
        row = i // 3
        cx = 34 + col * (cw + 15)
        cy = 310 + row * (ch + 12)
        b.append(f'<rect class="card" x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="6"/>')
        b.append(f'<text class="ink node-t" x="{cx + 12}" y="{cy + 23}">{html.escape(title)}</text>')
        b.append(f'<text class="muted node-s" x="{cx + 12}" y="{cy + 42}">{html.escape(sub)}</text>')

    # Security & extensibility strip inside kernel
    b.append('<rect class="card" x="34" y="444" width="388" height="28" rx="5"/>')
    b.append('<text class="ink node-s" x="228" y="462" text-anchor="middle">Security &amp; isolation: UID/GID, capabilities, namespaces, cgroups</text>')
    b.append('<rect class="card" x="438" y="444" width="388" height="28" rx="5"/>')
    b.append('<text class="ink node-s" x="632" y="462" text-anchor="middle">Extensibility: loadable kernel modules (.ko) &amp; verified eBPF</text>')

    # Arrows between kernel and hardware
    for cx in (128, 329, 531, 732):
        b.append(f'<line class="line" x1="{cx}" y1="484" x2="{cx}" y2="510"/>')
        b.append(arrow_head(cx, 512, 'down', 'arrow'))

    # 4. Hardware layer
    b.append('<rect class="panel" x="20" y="514" width="820" height="58" rx="8"/>')
    hw = [
        ('CPU cores & MMU', 'Registers, timer, paging'),
        ('Physical RAM', 'DRAM frames'),
        ('Storage devices', 'NVMe, SSD, block I/O'),
        ('Network & peripherals', 'NIC, USB, keyboard'),
    ]
    hx = 34
    hw_w = 186
    for title, sub in hw:
        b.append(f'<rect class="card" x="{hx}" y="522" width="{hw_w}" height="42" rx="5"/>')
        b.append(f'<text class="ink node-t" x="{hx + hw_w / 2:.1f}" y="540" text-anchor="middle">{html.escape(title)}</text>')
        b.append(f'<text class="muted node-s" x="{hx + hw_w / 2:.1f}" y="556" text-anchor="middle">{html.escape(sub)}</text>')
        hx += hw_w + 16

    write_svg(
        'architecture', w, h,
        'Layered diagram of a Linux system. At the top, Userspace in user mode (x86-64 Ring 3 or ARM64 EL0) holds shells, applications, system daemons, containers, and the C library. A highlighted hardware privilege boundary separates userspace from the Linux kernel, crossed only by system calls, exceptions, and hardware interrupts. Inside the Linux kernel in kernel mode (Ring 0 or EL1) sit six core subsystems—process scheduler, memory management, virtual filesystem, process lifecycle and IPC, networking stack, and device drivers—plus security and isolation primitives and loadable modules and eBPF. At the bottom sits physical hardware: CPU cores and MMU, physical RAM, storage devices, and network and peripherals.',
        b,
    )


def draw_mode_switch():
    """Numbered 8-step crossing diagram tracing a blocking read() from disk."""
    w, h = 960, 492
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">Crossing the privilege boundary: one read() from disk</text>')
    b.append('<text class="muted subtitle" x="20" y="54">A blocking system call switches CPU modes, lets another process run during disk I/O, and wakes on a hardware interrupt.</text>')

    # Time arrow across top
    b.append('<text class="muted sec" x="20" y="82">TIME</text>')
    b.append('<line class="line" x1="66" y1="78" x2="932" y2="78"/>')
    b.append(arrow_head(936, 78, 'right', 'arrow'))

    # User mode lane background
    b.append('<rect class="band" x="20" y="96" width="920" height="128" rx="8"/>')
    b.append('<text class="ink sec" x="34" y="116">USER MODE (Ring 3 / EL0)</text>')

    # Privilege boundary dashed blue line
    BOUNDARY_Y = 246
    b.append(f'<line class="wall" x1="20" y1="{BOUNDARY_Y}" x2="940" y2="{BOUNDARY_Y}"/>')
    b.append('<rect class="paper" x="344" y="234" width="272" height="24"/>')
    b.append('<text class="accent sec" x="480" y="250" text-anchor="middle">CPU PRIVILEGE BOUNDARY</text>')

    # Kernel mode lane background
    b.append('<rect class="band-hi" x="20" y="268" width="920" height="196" rx="8"/>')
    b.append('<text class="accent sec" x="34" y="288">KERNEL MODE (Ring 0 / EL1)</text>')

    # Helper to draw a step card
    def box(x, y, bw, bh, num, title, line1, line2='', hi=False):
        cls = 'card-hi' if hi else 'card'
        b.append(f'<rect class="{cls}" x="{x}" y="{y}" width="{bw}" height="{bh}" rx="6"/>')
        b.append(step_badge(x + 18, y + 20, num))
        b.append(f'<text class="ink node-t" x="{x + 36}" y="{y + 25}">{html.escape(title)}</text>')
        b.append(f'<text class="muted node-s" x="{x + 14}" y="{y + 47}">{html.escape(line1)}</text>')
        if line2:
            b.append(f'<text class="muted node-s" x="{x + 14}" y="{y + 64}">{html.escape(line2)}</text>')

    # Step 1 (User mode, left): Process A calls read()
    box(36, 130, 214, 78, 1, 'Process A calls read', 'libc puts syscall number &', 'args in registers, runs trap')

    # Step 2 (Kernel mode, left): Trap entry
    box(36, 304, 198, 78, 2, 'CPU enters kernel', 'syscall / svc switches mode', 'and jumps to kernel handler', hi=True)

    # Step 3 (Kernel mode, middle-left): VFS & page cache
    box(258, 304, 198, 78, 3, 'VFS & page cache', 'Checks fd & permissions;', 'blocks not in RAM yet')

    # Step 4 (Kernel mode, center): Disk I/O & sleep
    box(480, 304, 198, 78, 4, 'Start I/O & sleep', 'Driver queues DMA read;', 'A sleeps, scheduler picks B')

    # Step 5 (User mode, center-right): Process B runs on CPU
    box(462, 130, 234, 78, 5, 'Process B runs on CPU', 'CPU returns to user mode;', 'no cycles wasted waiting')

    # Step 6 (Kernel mode, right-bottom): Hardware interrupt
    box(702, 304, 222, 78, 6, 'Hardware interrupt', 'Disk signals DMA done;', 'CPU preempts B into kernel', hi=True)

    # Step 7 (Kernel mode, bottom bar): Copy & return
    box(702, 396, 222, 56, 7, 'Copy & return', 'Copies bytes to A; sysret / eret', hi=True)

    # Step 8 (User mode, right): Process A resumes
    box(720, 130, 204, 78, 8, 'Process A resumes', 'read() returns byte count;', 'data is ready in buf')

    # --- Connectors (all orthogonal, never crossing boxes or labels) ---
    # 1 -> 2 (down across boundary)
    b.append('<line class="line-hi" x1="135" y1="208" x2="135" y2="300"/>')
    b.append(arrow_head(135, 303, 'down', 'arrow-hi'))
    b.append('<rect class="paper" x="142" y="236" width="84" height="18" rx="3"/>')
    b.append('<text class="accent mono" x="146" y="249">syscall/svc</text>')

    # 2 -> 3 (right in kernel)
    b.append('<line class="line" x1="234" y1="343" x2="254" y2="343"/>')
    b.append(arrow_head(257, 343, 'right', 'arrow'))

    # 3 -> 4 (right in kernel)
    b.append('<line class="line" x1="456" y1="343" x2="476" y2="343"/>')
    b.append(arrow_head(479, 343, 'right', 'arrow'))

    # 4 -> 5 (up across boundary into Process B)
    b.append('<line class="line-hi" x1="579" y1="304" x2="579" y2="212"/>')
    b.append(arrow_head(579, 209, 'up', 'arrow-hi'))

    # 5 -> 6 (down from Process B across boundary into interrupt handler)
    b.append('<path class="line-hi" d="M 656 208 L 656 232 L 748 232 L 748 300"/>')
    b.append(arrow_head(748, 303, 'down', 'arrow-hi'))
    b.append('<rect class="paper" x="688" y="216" width="46" height="16" rx="3"/>')
    b.append('<text class="accent mono" x="711" y="228" text-anchor="middle">IRQ</text>')

    # 6 -> 7 (down inside kernel)
    b.append('<line class="line-hi" x1="813" y1="382" x2="813" y2="393"/>')
    b.append(arrow_head(813, 395, 'down', 'arrow-hi'))

    # 7 -> 8 (right edge around to Process A resumes in user mode)
    b.append('<path class="line-hi" d="M 924 424 L 934 424 L 934 169 L 928 169"/>')
    # Better: come out the top-right of step 6/7 cleanly at x=872? Wait, step 6 is right above step 7!
    # Let's route 7 -> 8 from right side cleanly by giving right margin or placing step 7 to the right?
    # Even better: pull step 6 left slightly or route up at x=934 into top of step 8?
    # Let's check: step 6 ends at x=924, panel ends at x=940 (16px gap). Let's make step 6 & 7 end at x=910 so there is a clean 30px channel, or let's put step 7 as a separate column? Wait—let's check!
    # If we shift step 6 & 7 slightly left (width 206, x=698 -> right edge 904), then x=924 is right in the middle of a generous channel up to y=169, turning left into step 8! Let's adjust cleanly below.
    b.pop()  # remove the tentative path

    # Wait—let's redraw cleanly with exact non-overlapping channel by rewriting the boxes above in one clean pass.
    b.clear()
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">Crossing the privilege boundary: one read() from disk</text>')
    b.append('<text class="muted subtitle" x="20" y="54">A blocking system call switches CPU modes, lets another process run during disk I/O, and wakes on a hardware interrupt.</text>')

    b.append('<text class="muted sec" x="20" y="82">TIME</text>')
    b.append('<line class="line" x1="66" y1="78" x2="932" y2="78"/>')
    b.append(arrow_head(936, 78, 'right', 'arrow'))

    # User mode lane
    b.append('<rect class="band" x="20" y="96" width="920" height="128" rx="8"/>')
    b.append('<text class="ink sec" x="34" y="116">USER MODE (Ring 3 / EL0)</text>')

    # Boundary line
    b.append(f'<line class="wall" x1="20" y1="{BOUNDARY_Y}" x2="940" y2="{BOUNDARY_Y}"/>')
    b.append('<rect class="paper" x="292" y="234" width="240" height="24"/>')
    b.append('<text class="accent sec" x="412" y="250" text-anchor="middle">CPU PRIVILEGE BOUNDARY</text>')

    # Kernel mode lane
    b.append('<rect class="band-hi" x="20" y="268" width="920" height="204" rx="8"/>')
    b.append('<text class="accent sec" x="34" y="288">KERNEL MODE (Ring 0 / EL1)</text>')

    # 8 boxes with clean spacing
    box(34, 130, 212, 78, 1, 'Process A calls read', 'libc loads syscall number &', 'args into registers, runs trap')
    box(34, 304, 196, 78, 2, 'CPU enters kernel', 'syscall / svc switches mode', 'and jumps to kernel handler', hi=True)
    box(252, 304, 196, 78, 3, 'VFS & page cache', 'Checks fd & permissions;', 'blocks not in RAM yet')
    box(470, 304, 196, 78, 4, 'Start I/O & sleep', 'Driver queues DMA read;', 'A sleeps, scheduler picks B')
    box(454, 130, 226, 78, 5, 'Process B runs on CPU', 'CPU returns to user mode;', 'no cycles wasted waiting')
    box(688, 304, 212, 78, 6, 'Hardware interrupt', 'Disk signals DMA done;', 'CPU preempts B into kernel', hi=True)
    box(688, 400, 212, 58, 7, 'Copy & return', 'Fills buf; sysret / eret', hi=True)
    box(712, 130, 194, 78, 8, 'Process A resumes', 'read() returns byte count;', 'data is ready in buf')

    # 1 -> 2
    b.append('<line class="line-hi" x1="132" y1="208" x2="132" y2="300"/>')
    b.append(arrow_head(132, 303, 'down', 'arrow-hi'))
    b.append('<rect class="paper" x="140" y="236" width="96" height="18" rx="3"/>')
    b.append('<text class="accent mono" x="188" y="249" text-anchor="middle">syscall/svc</text>')

    # 2 -> 3
    b.append('<line class="line" x1="230" y1="343" x2="248" y2="343"/>')
    b.append(arrow_head(251, 343, 'right', 'arrow'))

    # 3 -> 4
    b.append('<line class="line" x1="448" y1="343" x2="466" y2="343"/>')
    b.append(arrow_head(469, 343, 'right', 'arrow'))

    # 4 -> 5 (up across boundary)
    b.append('<line class="line-hi" x1="568" y1="304" x2="568" y2="212"/>')
    b.append(arrow_head(568, 209, 'up', 'arrow-hi'))
    b.append('<rect class="paper" x="576" y="236" width="88" height="18" rx="3"/>')
    b.append('<text class="accent mono" x="620" y="249" text-anchor="middle">ctx switch</text>')

    # 5 -> 6 (preempt B on IRQ, down across boundary cleanly at x=696)
    b.append('<path class="line-hi" d="M 680 169 L 696 169 L 696 300"/>')
    b.append(arrow_head(696, 303, 'down', 'arrow-hi'))
    b.append('<rect class="paper" x="676" y="236" width="40" height="18" rx="3"/>')
    b.append('<text class="accent mono" x="696" y="249" text-anchor="middle">IRQ</text>')

    # 6 -> 7 (down inside kernel)
    b.append('<line class="line-hi" x1="794" y1="382" x2="794" y2="396"/>')
    b.append(arrow_head(794, 399, 'down', 'arrow-hi'))

    # 7 -> 8 (right channel at x=924 up to Process A resumes)
    b.append('<path class="line-hi" d="M 900 429 L 924 429 L 924 169 L 910 169"/>')
    b.append(arrow_head(907, 169, 'left', 'arrow-hi'))
    b.append('<rect class="paper" x="822" y="236" width="92" height="18" rx="3"/>')
    b.append('<text class="accent mono" x="868" y="249" text-anchor="middle">sysret/eret</text>')

    # Small disk wait annotation under steps 4-6
    b.append('<line class="line" style="stroke-dasharray:4 3" x1="568" y1="382" x2="568" y2="429"/>')
    b.append('<line class="line" style="stroke-dasharray:4 3" x1="568" y1="429" x2="684" y2="429"/>')
    b.append('<text class="muted node-s" x="560" y="423" text-anchor="end">Disk DMA in flight</text>')
    b.append('<text class="muted node-s" x="560" y="440" text-anchor="end">(µs–ms vs. ns CPU)</text>')

    write_svg(
        'mode-switch', w, h,
        'Eight-step timeline across the CPU privilege boundary tracing a blocking read() from disk. Step 1: Process A calls read() in user mode via libc. Step 2: syscall or svc traps into kernel mode. Step 3: VFS checks permissions and misses the page cache. Step 4: the block driver starts a DMA disk read, puts Process A to sleep, and schedules Process B. Step 5: Process B runs in user mode on the CPU while the disk DMA is in flight. Step 6: the disk raises a hardware interrupt (IRQ), preempting Process B into kernel mode. Step 7: the kernel copies the read bytes into Process A buffer and executes sysret or eret. Step 8: Process A resumes in user mode with the bytes ready in its buffer.',
        b,
    )


def draw_views():
    """Side-by-side comparison: what a single process sees vs. what the kernel manages."""
    w, h = 860, 412
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">Two views of the same running machine</text>')
    b.append('<text class="muted subtitle" x="20" y="54">Each process sees a private, sequential computer; the kernel multiplexes shared hardware underneath.</text>')

    # Left panel: Process view
    lx, lw = 20, 398
    b.append(f'<rect class="card" x="{lx}" y="72" width="{lw}" height="320" rx="8"/>')
    b.append(f'<rect class="panel" x="{lx + 12}" y="84" width="{lw - 24}" height="40" rx="6"/>')
    b.append(f'<text class="ink hdr" x="{lx + lw / 2:.1f}" y="109" text-anchor="middle">Process view (Process A)</text>')

    # Left Row 1: CPU
    b.append(f'<text class="muted sec" x="{lx + 18}" y="148">CPU EXECUTION</text>')
    b.append(f'<rect class="seg-a" x="{lx + 18}" y="158" width="{lw - 36}" height="34" rx="5"/>')
    b.append(f'<text class="accent node-t" x="{lx + lw / 2:.1f}" y="180" text-anchor="middle">Continuous private stream: A running alone</text>')
    b.append(f'<text class="muted node-s" x="{lx + 18}" y="209">Unaware of timer pauses or other processes</text>')

    # Left Row 2: Memory
    b.append(f'<line class="rule" x1="{lx + 18}" y1="224" x2="{lx + lw - 18}" y2="224"/>')
    b.append(f'<text class="muted sec" x="{lx + 18}" y="244">MEMORY</text>')
    # Contiguous virtual address bar
    vx = lx + 18
    parts = [('code', 82), ('heap', 94), ('free gap', 100), ('stack', 86)]
    for label, pw in parts:
        cls = 'seg-f' if label == 'free gap' else 'seg-a'
        tcls = 'muted' if label == 'free gap' else 'accent'
        b.append(f'<rect class="{cls}" x="{vx}" y="254" width="{pw}" height="34" rx="4"/>')
        b.append(f'<text class="{tcls} mono" x="{vx + pw / 2:.1f}" y="275" text-anchor="middle">{label}</text>')
        vx += pw
    b.append(f'<text class="muted node-s" x="{lx + 18}" y="305">Private virtual addresses, isolated from every other process</text>')

    # Left Row 3: Files & I/O
    b.append(f'<line class="rule" x1="{lx + 18}" y1="320" x2="{lx + lw - 18}" y2="320"/>')
    b.append(f'<text class="muted sec" x="{lx + 18}" y="340">FILES &amp; DEVICES</text>')
    b.append(f'<rect class="panel" x="{lx + 18}" y="350" width="{lw - 36}" height="28" rx="5"/>')
    b.append(f'<text class="ink mono" x="{lx + lw / 2:.1f}" y="369" text-anchor="middle">/etc/hostname · fd 3 · read() / write()</text>')

    # Right panel: Kernel view (highlighted)
    rx, rw = 442, 398
    b.append(f'<rect class="card-hi" x="{rx}" y="72" width="{rw}" height="320" rx="8"/>')
    b.append(f'<rect class="pill-hi" x="{rx + 12}" y="84" width="{rw - 24}" height="40" rx="6"/>')
    b.append(f'<text class="pill-hi-txt hdr" x="{rx + rw / 2:.1f}" y="109" text-anchor="middle">Kernel view (shared hardware)</text>')

    # Right Row 1: CPU time slices
    b.append(f'<text class="accent sec" x="{rx + 18}" y="148">CPU CORES</text>')
    sx = rx + 18
    slices = [
        ('A', 68, 'seg-a', 'accent'),
        ('K', 26, 'seg-k', 'pill-hi-txt'),
        ('B', 74, 'seg-b', 'ink'),
        ('IRQ', 34, 'seg-k', 'pill-hi-txt'),
        ('C', 66, 'seg-b', 'ink'),
        ('K', 26, 'seg-k', 'pill-hi-txt'),
        ('A', 68, 'seg-a', 'accent'),
    ]
    for label, sw, cls, tcls in slices:
        b.append(f'<rect class="{cls}" x="{sx}" y="158" width="{sw}" height="34" rx="3"/>')
        b.append(f'<text class="{tcls} mono" x="{sx + sw / 2:.1f}" y="179" text-anchor="middle">{label}</text>')
        sx += sw
    b.append(f'<text class="muted node-s" x="{rx + 18}" y="209">Rapid time slices across A, B, C with kernel (K) &amp; IRQ stops</text>')

    # Right Row 2: Physical RAM frames
    b.append(f'<line class="rule" x1="{rx + 18}" y1="224" x2="{rx + rw - 18}" y2="224"/>')
    b.append(f'<text class="accent sec" x="{rx + 18}" y="244">PHYSICAL RAM FRAMES</text>')
    frames = [
        ('A', 'seg-a', 'accent'),
        ('B', 'seg-b', 'ink'),
        ('K', 'seg-k', 'pill-hi-txt'),
        ('A', 'seg-a', 'accent'),
        ('cache', 'seg-b', 'muted'),
        ('C', 'seg-b', 'ink'),
        ('A', 'seg-a', 'accent'),
        ('free', 'seg-f', 'muted'),
    ]
    fx = rx + 18
    fw = 42
    for label, cls, tcls in frames:
        b.append(f'<rect class="{cls}" x="{fx}" y="254" width="{fw}" height="34" rx="4"/>')
        b.append(f'<text class="{tcls} mono" style="font-size:11px" x="{fx + fw / 2:.1f}" y="275" text-anchor="middle">{label}</text>')
        fx += fw + 3.7
    b.append(f'<text class="muted node-s" x="{rx + 18}" y="305">Scattered RAM frames mapped per process by page tables</text>')

    # Right Row 3: Shared I/O stack
    b.append(f'<line class="rule" x1="{rx + 18}" y1="320" x2="{rx + rw - 18}" y2="320"/>')
    b.append(f'<text class="accent sec" x="{rx + 18}" y="340">SHARED I/O STACK</text>')
    b.append(f'<rect class="box-hi" x="{rx + 18}" y="350" width="{rw - 36}" height="28" rx="5"/>')
    b.append(f'<text class="accent mono" x="{rx + rw / 2:.1f}" y="369" text-anchor="middle">VFS → ext4 → page cache → NVMe driver → DMA</text>')

    write_svg(
        'views', w, h,
        'Side-by-side comparison of the process view and the kernel view of the same running machine. On the left, Process A sees a continuous private CPU stream, a private contiguous virtual address space (code, heap, gap, stack), and simple file paths and descriptors like /etc/hostname and fd 3. On the right, the kernel multiplexes physical hardware: CPU cores alternate rapidly between processes A, B, and C with kernel and interrupt stops; physical RAM holds scattered page frames belonging to A, B, C, the kernel, page cache, and free memory mapped through page tables; and I/O passes through VFS, ext4, page cache, the NVMe driver, and DMA.',
        b,
    )


if __name__ == '__main__':
    draw_architecture()
    draw_mode_switch()
    draw_views()

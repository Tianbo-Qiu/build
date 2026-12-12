"""Draws the figures in content/networking/quic:
packet-anatomy.svg, pn-vs-offset.svg, and path-validation.svg.

Usage: python3 scripts/quic-charts.py content/networking/quic

Plain SVG in the site's greys and link blue (#0645ad / #8ab4f8), with
dark-mode styles and pure CSS @keyframes animations (frozen cleanly under
prefers-reduced-motion: reduce).
"""
import html
import sys

out = sys.argv[1]
MONO = '"JetBrains Mono",Menlo,Consolas,monospace'
SANS = '"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif'

BASE_STYLE = f'''
.ink{{fill:#222}} .muted{{fill:#666}} .accent{{fill:#0645ad}}
.paper{{fill:#fff}} .panel{{fill:#f6f6f6;stroke:#ccc;stroke-width:1.4}}
.card{{fill:#fff;stroke:#bbb;stroke-width:1.2}}
.card-hi{{fill:#fff;stroke:#0645ad;stroke-width:1.7}}
.card-dash{{fill:#fff;stroke:#0645ad;stroke-width:1.5;stroke-dasharray:5 4}}
.pill-on{{fill:#0645ad;stroke:#0645ad;stroke-width:1.4}}
.pill-dim{{fill:#555;stroke:#555;stroke-width:1.4}}
.pill-drop{{fill:#fff;stroke:#0645ad;stroke-width:1.7;stroke-dasharray:5 4}}
.pill-txt{{fill:#fff;font-weight:600}}
.wire{{fill:none;stroke:#888;stroke-width:1.6}}
.wire-hi{{fill:none;stroke:#0645ad;stroke-width:2.3}}
.wire-dash{{fill:none;stroke:#0645ad;stroke-width:2.0;stroke-dasharray:6 4}}
text{{font-family:{SANS};font-size:18px}}
.sm{{font-size:15.5px}} .xs{{font-size:13.5px}} .xxs{{font-size:12px}}
.title{{font-size:19.5px;font-weight:600}}
.mono{{font-family:{MONO};font-size:13px}}
@media (prefers-color-scheme: dark){{
  .ink{{fill:#ddd}} .muted{{fill:#aaa}} .accent{{fill:#8ab4f8}}
  .paper{{fill:#111}} .panel{{fill:#1a1a1a;stroke:#444}}
  .card{{fill:#161616;stroke:#555}} .card-hi{{fill:#161616;stroke:#8ab4f8}}
  .card-dash{{fill:#161616;stroke:#8ab4f8}}
  .pill-on{{fill:#8ab4f8;stroke:#8ab4f8}} .pill-dim{{fill:#777;stroke:#777}}
  .pill-drop{{fill:#161616;stroke:#8ab4f8}}
  .pill-txt{{fill:#111}}
  .wire{{stroke:#666}} .wire-hi,.wire-dash{{stroke:#8ab4f8}}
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


def draw_packet_anatomy():
    """Anatomy of a QUIC 1-RTT Short Header packet: visible header, masked PN,
    and AEAD-encrypted frames packed inside one UDP datagram."""
    w, h = 840, 395
    b = []
    b.append('<text class="ink title" x="20" y="34">Inside one QUIC 1-RTT packet (Short Header)</text>')
    b.append('<text class="muted xs" x="20" y="56">Routers see only UDP ports, top flag bits, and Destination CID; everything else is masked or encrypted.</text>')

    # Outer container: UDP datagram
    b.append('<rect class="panel" x="20" y="76" width="800" height="296" rx="8"/>')

    # Zone labels above packet strip
    b.append('<text class="muted xs" style="font-weight:600" x="152" y="102" text-anchor="middle">Visible to routers</text>')
    b.append('<line class="wire" x1="36" y1="109" x2="268" y2="109"/>')

    b.append('<text class="accent xs" style="font-weight:600" x="342" y="102" text-anchor="middle">Header-protected</text>')
    b.append('<line class="wire-dash" x1="278" y1="109" x2="406" y2="109"/>')

    b.append('<text class="accent xs" style="font-weight:600" x="610" y="102" text-anchor="middle">AEAD encrypted + authenticated</text>')
    b.append('<line class="wire-hi" x1="416" y1="109" x2="804" y2="109"/>')

    # Main packet strip (y=120..186)
    boxes = [
        (36, 98, 'card', 'ink', 'UDP hdr', 'ports + len'),
        (140, 128, 'card', 'ink', 'Flags + Dest CID', 'spin bit · 0–20 B'),
        (278, 128, 'card-dash', 'accent', 'Packet # (1–4 B)', 'key phase · masked'),
        (416, 272, 'pill-on', 'pill-txt', 'Encrypted payload (frames)', 'STREAM · ACK · MAX_DATA'),
        (694, 110, 'card-hi', 'accent', 'AEAD tag', '16-byte MAC'),
    ]
    for bx, bw, cls, tcls, top_t, bot_t in boxes:
        b.append(f'<rect class="{cls}" x="{bx}" y="120" width="{bw}" height="64" rx="6"/>')
        b.append(f'<text class="{tcls} xs" style="font-weight:600" x="{bx + bw/2:.1f}" y="146" text-anchor="middle">{html.escape(top_t)}</text>')
        sub_cls = 'pill-txt xxs' if cls == 'pill-on' else 'muted xxs'
        b.append(f'<text class="{sub_cls}" x="{bx + bw/2:.1f}" y="168" text-anchor="middle">{html.escape(bot_t)}</text>')

    # Zoom-in connector from Encrypted payload down to Frames panel
    b.append('<line class="wire-hi" x1="422" y1="184" x2="72" y2="226"/>')
    b.append('<line class="wire-hi" x1="682" y1="184" x2="778" y2="226"/>')

    # Frames breakdown box
    b.append('<rect class="card-hi" x="36" y="226" width="768" height="128" rx="8"/>')
    b.append('<text class="accent sm" style="font-weight:600" x="52" y="252">Decrypted payload: typed frames packed into one datagram</text>')

    frames = [
        (52, 206, 'STREAM', 'id=4 · off=1000 · len=900'),
        (268, 180, 'STREAM', 'id=8 · off=0 · FIN'),
        (458, 174, 'ACK', 'largest=42 · delay=4ms'),
        (642, 146, 'MAX_DATA', 'limit=1,048,576'),
    ]
    for fx, fw, ftype, fdet in frames:
        b.append(f'<rect class="card" x="{fx}" y="266" width="{fw}" height="52" rx="5"/>')
        b.append(f'<text class="accent mono" style="font-weight:600" x="{fx + fw/2:.1f}" y="287" text-anchor="middle">{html.escape(ftype)}</text>')
        b.append(f'<text class="muted xxs" x="{fx + fw/2:.1f}" y="307" text-anchor="middle">{html.escape(fdet)}</text>')

    b.append('<text class="muted xs" x="52" y="341">A 16-byte ciphertext sample derives a 5-byte mask (RFC 9001) that hides Packet # on the wire.</text>')

    write_svg(
        'packet-anatomy', w, h,
        'Anatomy of a QUIC 1-RTT Short Header packet. Routers see only the UDP header, unmasked flags, and Destination Connection ID. The Packet Number and key phase are XOR-masked using header protection derived from a 16-byte ciphertext sample. Inside the AEAD-encrypted payload, typed frames such as two STREAM frames, an ACK frame, and a MAX_DATA frame are packed together before a 16-byte authentication tag.',
        b,
    )


def draw_pn_vs_offset():
    """Animated 3-step diagram showing how QUIC separates monotonic Packet Number
    from Stream Offset to eliminate TCP retransmission ambiguity."""
    w, h = 840, 390
    css = '''
    @keyframes pn0 { 0%, 30% { opacity: 1 } 34%, 96% { opacity: 0 } 100% { opacity: 1 } }
    @keyframes pn1 { 0%, 30% { opacity: 0 } 34%, 63% { opacity: 1 } 67%, 100% { opacity: 0 } }
    @keyframes pn2 { 0%, 63% { opacity: 0 } 67%, 96% { opacity: 1 } 100% { opacity: 0 } }
    .p0 { animation: pn0 9.0s infinite; }
    .p1 { animation: pn1 9.0s infinite; opacity: 0; }
    .p2 { animation: pn2 9.0s infinite; opacity: 0; }
    @media (prefers-reduced-motion: reduce) {
      .p0 { animation: none; opacity: 1; }
      .p1, .p2 { animation: none; opacity: 0; }
    }
    '''

    b = []
    b.append('<text class="ink title" x="20" y="34">Packet number vs. stream offset: zero retransmission ambiguity</text>')
    b.append('<text class="muted xs" x="20" y="56">QUIC never reuses a packet number. Retransmitted bytes keep their stream offset inside a brand-new packet number.</text>')
    b.append('<rect class="panel" x="20" y="74" width="800" height="296" rx="8"/>')

    # Fixed endpoints
    b.append('<rect class="card" x="36" y="138" width="124" height="148" rx="8"/>')
    b.append('<text class="ink sm" style="font-weight:600" x="98" y="206" text-anchor="middle">Sender</text>')
    b.append('<text class="muted xxs" x="98" y="228" text-anchor="middle">monotonic PN</text>')

    b.append('<rect class="card" x="680" y="138" width="124" height="148" rx="8"/>')
    b.append('<text class="ink sm" style="font-weight:600" x="742" y="206" text-anchor="middle">Receiver</text>')
    b.append('<text class="muted xxs" x="742" y="228" text-anchor="middle">Stream 4 buffer</text>')

    # Frame 0: Pkt #4 drops while #5, #6, #7 arrive
    f0 = ['<g class="p0">']
    f0.append('<text class="accent sm" style="font-weight:600" x="36" y="106">Step 1 of 3 · Pkt #4 drops; later packets #5, #6, #7 arrive and are ACKed</text>')
    # Packet pills along lanes
    f0.append('<rect class="pill-drop" x="190" y="140" width="224" height="36" rx="6"/>')
    f0.append('<text class="accent mono" x="302" y="163" text-anchor="middle">Pkt #4 · off 1000 (LOST)</text>')
    f0.append('<line class="wire-dash" x1="160" y1="158" x2="190" y2="158"/>')

    for idx, (pn, off, yy) in enumerate([(5, 2000, 188), (6, 3000, 232)]):
        f0.append(f'<line class="wire" x1="160" y1="{yy+16}" x2="680" y2="{yy+16}"/>')
        f0.append(f'<rect class="pill-dim" x="260" y="{yy}" width="224" height="32" rx="6"/>')
        f0.append(f'<text class="pill-txt mono" x="372" y="{yy+21}" text-anchor="middle">Pkt #{pn} · off {off}</text>')
    f0.append('<text class="muted xs" x="498" y="274">+ Pkt #7 · off 4000 →</text>')

    f0.append('<text class="muted xs" x="36" y="324">Receiver sees offsets 2000–4999 on Stream 4 and ACKs Pkt #5, #6, #7. Gap of 3 packets triggers RFC 9002 loss.</text>')
    f0.append('<text class="muted xs" x="36" y="348">Unlike TCP, the sender does not resend "Pkt #4" — packet number #4 is retired forever.</text>')
    f0.append('</g>')

    # Frame 1: Sender wraps off 1000 inside brand-new Pkt #9
    f1 = ['<g class="p1">']
    f1.append('<text class="accent sm" style="font-weight:600" x="36" y="106">Step 2 of 3 · Sender declares #4 lost (kPacketThreshold = 3) and sends Pkt #9</text>')
    f1.append('<line class="wire" x1="680" y1="166" x2="160" y2="166"/>')
    f1.append('<rect class="card" x="292" y="148" width="256" height="34" rx="6"/>')
    f1.append('<text class="ink mono" x="420" y="170" text-anchor="middle">← ACK [5..7] (largest=7)</text>')

    f1.append('<line class="wire-hi" x1="160" y1="234" x2="680" y2="234"/>')
    f1.append('<rect class="pill-on" x="242" y="214" width="356" height="40" rx="6"/>')
    f1.append('<text class="pill-txt mono" x="420" y="239" text-anchor="middle">Pkt #9 (new PN!) · Stream 4 off 1000 →</text>')

    f1.append('<text class="muted xs" x="36" y="324">Same payload bytes (Stream 4, offset 1000..1999), wrapped in a fresh packet number #9.</text>')
    f1.append('<text class="muted xs" x="36" y="348">Packet numbers track transmission order on the wire; stream offsets track byte order in the app.</text>')
    f1.append('</g>')

    # Frame 2: Receiver ACKs #9 -> clean RTT + Stream 4 complete
    f2 = ['<g class="p2">']
    f2.append('<text class="accent sm" style="font-weight:600" x="36" y="106">Step 3 of 3 · Receiver ACKs Pkt #9 → exact RTT sample, Stream 4 delivered</text>')
    f2.append('<line class="wire-hi" x1="680" y1="184" x2="160" y2="184"/>')
    f2.append('<rect class="pill-on" x="266" y="164" width="308" height="40" rx="6"/>')
    f2.append('<text class="pill-txt mono" x="420" y="189" text-anchor="middle">← ACK #9 (delay = 2 ms)</text>')

    f2.append('<rect class="card-hi" x="220" y="226" width="400" height="52" rx="6"/>')
    f2.append('<text class="accent xs" style="font-weight:600" x="420" y="248" text-anchor="middle">RTT = now − send_time(#9) − ack_delay</text>')
    f2.append('<text class="muted xxs" x="420" y="267" text-anchor="middle">Unambiguous: ACK #9 could only refer to the retry, never #4.</text>')

    f2.append('<text class="muted xs" x="36" y="324">Receiver fills Stream 4 offset 1000..1999 and hands bytes 1000–4999 in order to the application.</text>')
    f2.append('<text class="muted xs" x="36" y="348">Even if #4 showed up late, ACKing #4 vs #9 would still tell the sender exactly which copy arrived.</text>')
    f2.append('</g>')

    b.extend(f0 + f1 + f2)

    write_svg(
        'pn-vs-offset', w, h,
        'Animated three-step diagram showing how QUIC separates monotonic packet numbers from stream offsets. Step 1: Packet 4 carrying Stream 4 offset 1000 drops while packets 5, 6, and 7 arrive. Step 2: Three later acknowledgments trigger loss detection and the sender retransmits Stream 4 offset 1000 inside a brand-new Packet 9. Step 3: The receiver acknowledges Packet 9, giving an unambiguous RTT measurement and completing Stream 4 in order.',
        b,
        extra_css=css,
    )


def draw_path_validation():
    """Animated 2-step diagram of QUIC connection migration with Connection ID
    rotation and PATH_CHALLENGE / PATH_RESPONSE validation."""
    w, h = 840, 385
    css = '''
    @keyframes pv0 { 0%, 48% { opacity: 1 } 52%, 96% { opacity: 0 } 100% { opacity: 1 } }
    @keyframes pv1 { 0%, 48% { opacity: 0 } 52%, 96% { opacity: 1 } 100% { opacity: 0 } }
    .v0 { animation: pv0 8.0s infinite; }
    .v1 { animation: pv1 8.0s infinite; opacity: 0; }
    @media (prefers-reduced-motion: reduce) {
      .v0 { animation: none; opacity: 1; }
      .v1 { animation: none; opacity: 0; }
    }
    '''

    b = []
    b.append('<text class="ink title" x="20" y="34">Connection migration and path validation (RFC 9000)</text>')
    b.append('<text class="muted xs" x="20" y="56">Switching networks rotates to a fresh Connection ID and proves IP ownership before sending at full rate.</text>')
    b.append('<rect class="panel" x="20" y="74" width="800" height="292" rx="8"/>')

    # Fixed Server box on right
    b.append('<rect class="card-hi" x="614" y="138" width="190" height="120" rx="8"/>')
    b.append('<text class="ink sm" style="font-weight:600" x="709" y="182" text-anchor="middle">QUIC Server</text>')
    b.append('<text class="muted mono" x="709" y="206" text-anchor="middle">CIDs: 0x7a3f, 0x9c12</text>')
    b.append('<text class="muted xxs" x="709" y="232" text-anchor="middle">maps both to 1 session</text>')

    # Step 1: Client moves to cellular + rotates CID -> Server sends PATH_CHALLENGE (3x cap active)
    b.append('<g class="v0">')
    b.append('<text class="accent sm" style="font-weight:600" x="36" y="106">Step 1 of 2 · Phone leaves Wi-Fi, rotates CID to 0x9c12, and server challenges new IP</text>')
    b.append('<rect class="card" x="36" y="138" width="196" height="50" rx="6"/>')
    b.append('<text class="muted xs" x="134" y="160" text-anchor="middle">Old Wi-Fi · CID 0x7a3f</text>')
    b.append('<text class="muted mono" x="134" y="178" text-anchor="middle">192.168.1.5:51000</text>')

    b.append('<rect class="card-hi" x="36" y="206" width="196" height="54" rx="6"/>')
    b.append('<text class="accent xs" style="font-weight:600" x="134" y="228" text-anchor="middle">New Cellular · CID 0x9c12</text>')
    b.append('<text class="ink mono" x="134" y="248" text-anchor="middle">100.64.2.9:62000</text>')

    b.append('<line class="wire-hi" x1="232" y1="220" x2="614" y2="178"/>')
    b.append('<rect class="pill-on" x="280" y="182" width="286" height="28" rx="5"/>')
    b.append('<text class="pill-txt mono" x="423" y="201" text-anchor="middle">1-RTT (DCID 0x9c12) + data →</text>')

    b.append('<line class="wire-dash" x1="614" y1="234" x2="232" y2="246"/>')
    b.append('<rect class="card-hi" x="274" y="224" width="298" height="30" rx="5"/>')
    b.append('<text class="accent mono" x="423" y="244" text-anchor="middle">← PATH_CHALLENGE (8 B random)</text>')

    b.append('<text class="muted xs" x="36" y="308">Client switches to a pre-issued CID (NEW_CONNECTION_ID) so observers cannot link the two IPs.</text>')
    b.append('<text class="muted xs" x="36" y="334">Until validated, the server enforces a 3× anti-amplification cap on the new address and probes path reachability.</text>')
    b.append('</g>')

    # Step 2: Client echoes PATH_RESPONSE -> Server lifts cap & resets congestion controller
    b.append('<g class="v1">')
    b.append('<text class="accent sm" style="font-weight:600" x="36" y="106">Step 2 of 2 · Client echoes PATH_RESPONSE → new path validated, stream resumes</text>')
    b.append('<rect class="card-hi" x="36" y="158" width="196" height="78" rx="8"/>')
    b.append('<text class="accent xs" style="font-weight:600" x="134" y="188" text-anchor="middle">Cellular (validated)</text>')
    b.append('<text class="ink mono" x="134" y="210" text-anchor="middle">100.64.2.9:62000</text>')
    b.append('<text class="muted xxs" x="134" y="226" text-anchor="middle">CID 0x9c12</text>')

    b.append('<line class="wire-hi" x1="232" y1="180" x2="614" y2="180"/>')
    b.append('<rect class="pill-on" x="272" y="164" width="302" height="32" rx="5"/>')
    b.append('<text class="pill-txt mono" x="423" y="185" text-anchor="middle">PATH_RESPONSE (same 8 B) →</text>')

    b.append('<line class="wire-hi" x1="614" y1="224" x2="232" y2="224"/>')
    b.append('<rect class="card-hi" x="266" y="208" width="314" height="32" rx="5"/>')
    b.append('<text class="accent xs" style="font-weight:600" x="423" y="229" text-anchor="middle">← 3× cap lifted · full streams continue</text>')

    b.append('<text class="muted xs" x="36" y="308">Echoing the 8-byte token proves the client controls 100.64.2.9:62000. TLS keys and open streams stay intact.</text>')
    b.append('<text class="muted xs" x="36" y="334">The server resets its congestion window and RTT estimate for the new cellular link, and retires old CID 0x7a3f.</text>')
    b.append('</g>')

    write_svg(
        'path-validation', w, h,
        'Animated two-step diagram of QUIC connection migration and path validation. Step 1: A phone switches from Wi-Fi to cellular, rotates to a pre-issued Connection ID 0x9c12 to prevent tracking, and sends 1-RTT traffic; the server matches the session and sends an 8-byte PATH_CHALLENGE while holding a 3x amplification cap. Step 2: The phone echoes PATH_RESPONSE, proving address ownership so the server lifts the cap, resets congestion state for the new link, and continues open streams without reconnecting.',
        b,
        extra_css=css,
    )


draw_packet_anatomy()
draw_pn_vs_offset()
draw_path_validation()

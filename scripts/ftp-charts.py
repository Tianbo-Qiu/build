"""Draws the figures in content/networking/ftp:
active-vs-passive.svg and ftp-ftps-sftp.svg.

Usage: python3 scripts/ftp-charts.py content/networking/ftp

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
.pill-rej{{fill:#efefef;stroke:#999;stroke-width:1.3;stroke-dasharray:4 3}}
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
  .pill-rej{{fill:#242424;stroke:#666}}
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


def draw_active_vs_passive():
    """Compares Active FTP (blocked by client NAT/firewall) vs. animated 2-step
    Passive FTP (PASV/EPSV, client opens both connections outbound)."""
    w, h = 840, 460
    css = '''
    @keyframes fp0 { 0%, 48% { opacity: 1 } 52%, 96% { opacity: 0 } 100% { opacity: 1 } }
    @keyframes fp1 { 0%, 48% { opacity: 0 } 52%, 96% { opacity: 1 } 100% { opacity: 0 } }
    .f0 { animation: fp0 8.0s infinite; }
    .f1 { animation: fp1 8.0s infinite; opacity: 0; }
    @media (prefers-reduced-motion: reduce) {
      .f0 { animation: none; opacity: 1; }
      .f1 { animation: none; opacity: 0; }
    }
    '''

    b = []
    b.append('<text class="ink title" x="20" y="34">Active vs. passive FTP: who opens the data connection</text>')
    b.append('<text class="muted xs" x="20" y="56">Active FTP requires the server to dial back into the client; passive FTP lets the client open both connections.</text>')

    # Top panel: Active FTP (broken by client NAT)
    b.append('<rect class="panel" x="20" y="74" width="800" height="170" rx="8"/>')
    b.append('<text class="ink sm" style="font-weight:600" x="36" y="100">Active mode (PORT) — server dials client, blocked by client NAT / firewall</text>')

    b.append('<rect class="card" x="36" y="114" width="150" height="84" rx="6"/>')
    b.append('<text class="ink xs" style="font-weight:600" x="111" y="142" text-anchor="middle">Client</text>')
    b.append('<text class="muted mono" x="111" y="162" text-anchor="middle">192.168.1.5</text>')
    b.append('<text class="muted xxs" x="111" y="182" text-anchor="middle">listens :51000</text>')

    b.append('<rect class="card-dash" x="234" y="114" width="116" height="84" rx="6"/>')
    b.append('<text class="accent xs" style="font-weight:600" x="292" y="146" text-anchor="middle">Client NAT</text>')
    b.append('<text class="muted xxs" x="292" y="166" text-anchor="middle">+ firewall</text>')
    b.append('<text class="accent xxs" x="292" y="184" text-anchor="middle">blocks inbound</text>')

    b.append('<rect class="card" x="650" y="114" width="154" height="84" rx="6"/>')
    b.append('<text class="ink xs" style="font-weight:600" x="727" y="142" text-anchor="middle">FTP Server</text>')
    b.append('<text class="muted mono" x="727" y="162" text-anchor="middle">203.0.113.10</text>')
    b.append('<text class="muted xxs" x="727" y="182" text-anchor="middle">:21 ctrl · :20 data</text>')

    # Control line top
    b.append('<line class="wire" x1="186" y1="134" x2="234" y2="134"/>')
    b.append('<line class="wire" x1="350" y1="134" x2="650" y2="134"/>')
    b.append('<rect class="card" x="378" y="118" width="244" height="28" rx="5"/>')
    b.append('<text class="ink mono" x="500" y="137" text-anchor="middle">1. PORT 192,168,1,5,199,56 →</text>')

    # Blocked inbound data SYN
    b.append('<line class="wire-dash" x1="650" y1="174" x2="354" y2="174"/>')
    b.append('<rect class="pill-drop" x="380" y="158" width="240" height="30" rx="5"/>')
    b.append('<text class="accent mono" x="500" y="178" text-anchor="middle">← 2. SYN from :20 (BLOCKED ✕)</text>')

    b.append('<text class="muted xs" x="36" y="226">192.168.1.5 is private, and the client firewall rejects unsolicited inbound TCP SYN packets from port 20.</text>')

    # Bottom panel: Passive FTP (animated 2 steps)
    b.append('<rect class="panel" x="20" y="260" width="800" height="182" rx="8"/>')

    # Fixed boxes in bottom panel
    b.append('<rect class="card-hi" x="36" y="302" width="150" height="84" rx="6"/>')
    b.append('<text class="ink xs" style="font-weight:600" x="111" y="330" text-anchor="middle">Client</text>')
    b.append('<text class="muted mono" x="111" y="350" text-anchor="middle">192.168.1.5</text>')
    b.append('<text class="muted xxs" x="111" y="370" text-anchor="middle">opens both out</text>')

    b.append('<rect class="card" x="234" y="302" width="116" height="84" rx="6"/>')
    b.append('<text class="ink xs" style="font-weight:600" x="292" y="334" text-anchor="middle">Client NAT</text>')
    b.append('<text class="muted xxs" x="292" y="354" text-anchor="middle">allows outbound</text>')
    b.append('<text class="accent xxs" x="292" y="372" text-anchor="middle">TCP cleanly ✓</text>')

    b.append('<rect class="card-hi" x="650" y="302" width="154" height="84" rx="6"/>')
    b.append('<text class="ink xs" style="font-weight:600" x="727" y="330" text-anchor="middle">FTP Server</text>')
    b.append('<text class="muted mono" x="727" y="350" text-anchor="middle">203.0.113.10</text>')
    b.append('<text class="muted xxs" x="727" y="370" text-anchor="middle">:21 · :50000–50100</text>')

    # Step 1: EPSV / PASV negotiation on port 21
    b.append('<g class="f0">')
    b.append('<text class="accent sm" style="font-weight:600" x="36" y="286">Passive mode · Step 1 of 2: Client asks server to open a data port (EPSV / PASV)</text>')
    b.append('<line class="wire-hi" x1="186" y1="324" x2="234" y2="324"/>')
    b.append('<line class="wire-hi" x1="350" y1="324" x2="650" y2="324"/>')
    b.append('<rect class="pill-on" x="412" y="308" width="176" height="28" rx="5"/>')
    b.append('<text class="pill-txt mono" x="500" y="327" text-anchor="middle">1. EPSV (on :21) →</text>')

    b.append('<line class="wire-dash" x1="650" y1="364" x2="350" y2="364"/>')
    b.append('<line class="wire-dash" x1="234" y1="364" x2="186" y2="364"/>')
    b.append('<rect class="card-hi" x="382" y="348" width="236" height="28" rx="5"/>')
    b.append('<text class="accent mono" x="500" y="367" text-anchor="middle">← 2. 229 (|||50004|)</text>')

    b.append('<text class="muted xs" x="36" y="422">EPSV (RFC 2428) returns only the port (50004), avoiding server-NAT bugs from IPv4 addresses embedded in PASV.</text>')
    b.append('</g>')

    # Step 2: Client opens outbound data connection to :50004
    b.append('<g class="f1">')
    b.append('<text class="accent sm" style="font-weight:600" x="36" y="286">Passive mode · Step 2 of 2: Client opens outbound TCP to :50004 and pulls file</text>')
    b.append('<line class="wire" x1="186" y1="324" x2="234" y2="324"/>')
    b.append('<line class="wire" x1="350" y1="324" x2="650" y2="324"/>')
    b.append('<rect class="card" x="394" y="308" width="212" height="28" rx="5"/>')
    b.append('<text class="ink mono" x="500" y="327" text-anchor="middle">3. RETR report.csv →</text>')

    b.append('<line class="wire-hi" x1="186" y1="364" x2="234" y2="364"/>')
    b.append('<line class="wire-hi" x1="350" y1="364" x2="650" y2="364"/>')
    b.append('<rect class="pill-on" x="368" y="348" width="264" height="30" rx="5"/>')
    b.append('<text class="pill-txt mono" x="500" y="368" text-anchor="middle">4. Outbound TCP :50004 → data ✓</text>')

    b.append('<text class="muted xs" x="36" y="422">Both connections start outbound from the client, so client NAT works; the server firewall opens TCP 50000–50100.</text>')
    b.append('</g>')

    write_svg(
        'active-vs-passive', w, h,
        'Comparison of Active and Passive FTP across a client NAT and firewall. Top: in Active mode, the client sends PORT with its private address 192.168.1.5:51000 and the server tries to open an inbound TCP connection from port 20, which the client NAT and firewall block. Bottom, animated: in Passive mode, the client sends EPSV on port 21, the server replies with port 50004, and the client initiates the data connection outbound to port 50004 cleanly through client NAT.',
        b,
        extra_css=css,
    )


def draw_ftp_ftps_sftp():
    """3-row comparison of Plain FTP, FTPS, and SFTP showing wire ports,
    encryption, and firewall/NAT footprint."""
    w, h = 840, 355
    b = []
    b.append('<text class="ink title" x="20" y="34">FTP vs. FTPS vs. SFTP on the wire</text>')
    b.append('<text class="muted xs" x="20" y="56">FTPS encrypts FTP\'s two connections with TLS; SFTP is a separate protocol inside one SSH tunnel.</text>')
    b.append('<rect class="panel" x="20" y="74" width="800" height="262" rx="8"/>')

    rows = [
        ('Plain FTP', 'RFC 959', False, [
            (204, 206, 'card', 'ink', 'TCP :21 (cleartext ctrl)'),
            (422, 198, 'card', 'ink', 'TCP :data (cleartext)'),
        ], ('Passwords exposed', 'NAT ALG can sniff')),
        ('FTPS', 'RFC 4217', False, [
            (204, 206, 'card-hi', 'accent', 'TCP :21 (AUTH TLS)'),
            (422, 198, 'card-hi', 'accent', 'TCP :data (TLS PROT P)'),
        ], ('TLS blinds NAT ALG', 'open passive range')),
        ('SFTP', 'SSH subsystem', True, [
            (204, 416, 'pill-on', 'pill-txt', 'Single TCP :22 (SSH tunnel: commands + files)'),
        ], ('One port only', 'zero NAT friction')),
    ]

    ry = 94
    for name, spec, highlight, pills, (note1, note2) in rows:
        lcls = 'card-hi' if highlight else 'card'
        ncls = 'accent' if highlight else 'ink'
        b.append(f'<rect class="{lcls}" x="36" y="{ry}" width="150" height="58" rx="6"/>')
        b.append(f'<text class="{ncls} sm" style="font-weight:600" x="111" y="{ry+26}" text-anchor="middle">{html.escape(name)}</text>')
        b.append(f'<text class="muted xxs" x="111" y="{ry+45}" text-anchor="middle">{html.escape(spec)}</text>')

        for px, pw, pcls, tcls, ptxt in pills:
            b.append(f'<rect class="{pcls}" x="{px}" y="{ry+9}" width="{pw}" height="40" rx="6"/>')
            b.append(f'<text class="{tcls} xxs" style="font-weight:600" x="{px + pw/2:.1f}" y="{ry+33}" text-anchor="middle">{html.escape(ptxt)}</text>')

        b.append(f'<text class="muted xxs" x="636" y="{ry+25}">{html.escape(note1)}</text>')
        b.append(f'<text class="muted xxs" x="636" y="{ry+43}">{html.escape(note2)}</text>')
        ry += 78

    write_svg(
        'ftp-ftps-sftp', w, h,
        'Three-row wire comparison of Plain FTP, FTPS, and SFTP. Plain FTP uses cleartext TCP port 21 plus a cleartext data port. FTPS wraps both port 21 (AUTH TLS) and the data port (PROT P) in TLS, which blinds router NAT helpers and requires an explicit passive port range. SFTP runs commands and file bytes inside a single encrypted SSH connection on TCP port 22.',
        b,
    )


draw_active_vs_passive()
draw_ftp_ftps_sftp()

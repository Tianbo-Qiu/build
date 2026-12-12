+++
title = 'FTP'
date = '2026-12-12T18:32:00Z'
+++

FTP (File Transfer Protocol, [RFC 959](https://www.rfc-editor.org/rfc/rfc959)) is a stateful application protocol over {{< term tcp "TCP" >}} for browsing directories and transferring files between a client and a server. Unlike HTTP, which sends commands and file bytes over the same connection, FTP splits every session across two separate TCP connections: a long-lived control connection on {{< term port >}} 21 and a fresh data connection opened for every single file transfer or directory listing. That dual-connection design, written in 1985 before home {{< term nat >}} routers and stateful firewalls existed, explains almost every quirk of FTP today—active versus passive mode, firewall helper hacks, and why modern systems prefer {{< term sftp "SFTP" >}} or HTTPS instead.

The mental model: FTP works like calling a warehouse on a phone line (port 21) to give instructions, while every box or packing list arrives through a brand-new delivery door (the data connection) opened on a separate port just for that one item.

The key ideas:

- Commands (`USER`, `PASS`, `LIST`, `RETR`, `STOR`) and three-digit status replies (`220`, `230`, `150`, `226`) stay on TCP port 21 while each transfer opens and closes its own TCP data connection.
- Active mode makes the server dial back into the client—breaking behind client-side NAT and firewalls—so passive mode (`PASV` / `EPSV`) flips the direction so the client initiates both connections.
- Plain FTP transmits usernames, passwords, and files in cleartext; {{< term ftps "FTPS" >}} wraps FTP in TLS (blinding router NAT helpers), whereas SFTP is an unrelated protocol over SSH on a single port.
- Because of its multi-port state and NAT friction, FTP survives mainly in legacy business-to-business feeds and embedded devices, replaced on the web by HTTPS and SFTP.

![Diagram of FTP's dual-connection architecture. An FTP client holding login state and current working directory connects to an FTP server over two parallel TCP channels: a persistent control connection on port 21 carrying commands and replies such as USER, PASS, TYPE I, PASV, RETR, and 226, and a separate ephemeral data connection opened and closed per transfer for directory listings and file bytes.](two-channels.svg)

This note builds on [TCP]({{< ref "/networking/tcp" >}}), [NAT]({{< ref "/networking/nat" >}}), and [TLS]({{< ref "/networking/tls" >}}).

## Control channel, state, and reply codes

An FTP control connection runs a line-oriented text conversation on TCP port 21 (terminated with `\r\n`). Unlike stateless HTTP requests, the server remembers per-connection state for the whole session: who logged in, the current working directory (`CWD`), and the transfer representation (`TYPE A` for ASCII text or `TYPE I` for raw binary image). Leaving a client in `TYPE A` translates line endings (`\n` to `\r\n`) on the fly, which silently corrupts compressed archives, images, or executables.

| Command | Meaning | Typical server reply |
| --- | --- | --- |
| `USER alice` / `PASS secret` | Authenticate session | `331 Password required`, then `230 Login successful` |
| `TYPE I` | Switch to binary mode (no newline translation) | `200 Switching to Binary mode` |
| `CWD /reports` / `PWD` | Change or print server working directory | `250 Directory successfully changed` |
| `PASV` or `EPSV` | Ask server to open a passive listening data port | `227 Entering Passive Mode (...)` or `229 (|||50004|)` |
| `LIST` | Send directory listing over data connection | `150 Opening data connection`, then `226 Transfer complete` |
| `RETR report.csv` / `STOR out.csv` | Download or upload one file over data connection | `150` on start, `226` when data socket closes |
| `QUIT` | Close session cleanly | `221 Goodbye` |

Three-digit reply codes follow a consistent first-digit convention that HTTP later borrowed: `1xx` means an action started and another reply will follow (`150`), `2xx` means success (`220` greeting, `226` transfer complete), `3xx` asks for more input (`331` password needed), `4xx` signals a temporary failure (`425` cannot open data connection), and `5xx` signals a permanent error (`530` bad login, `550` file not found). Even `LIST` requires opening a full data connection—the server closes that TCP socket to mark end-of-file, then writes `226` on port 21.

## Active vs. passive mode

Because FTP uses a second TCP connection for every transfer, the two peers have to agree on who listens and who dials.

In active mode (the original 1985 default), the client opens a local listening port—say `51000`—and advertises its own IPv4 address and port on the control channel using `PORT 192,168,1,5,199,56` (the last two bytes encode the port as `199 × 256 + 56 = 51000`). The server then initiates an inbound TCP connection from its port 20 back to `192.168.1.5:51000`. That design breaks almost everywhere on the modern Internet: `192.168.1.5` is a private address unreachable outside the client's local network, and home or corporate firewalls drop unsolicited inbound TCP `SYN` packets.

Passive mode (`PASV`, and its IPv6-capable successor `EPSV` in [RFC 2428](https://www.rfc-editor.org/rfc/rfc2428)) flips who dials. The client sends `EPSV` on port 21; the server opens a high listening port such as `50004` and replies `229 Entering Extended Passive Mode (|||50004|)`. The client then opens a second outbound TCP connection to the server's port `50004`. Because both connections originate outbound from the client, client-side NAT and firewalls pass them cleanly, while `EPSV` omits any embedded IP address—avoiding the classic `PASV` bug where a server behind its own NAT advertises a private IPv4 address inside its `227` reply. The remaining operational cost sits on the server side: its firewall must keep a configured range of passive TCP ports open (for example, `50000–50100`).

![Comparison of Active and Passive FTP across a client NAT and firewall. Top: in Active mode, the client sends PORT with its private address 192.168.1.5:51000 and the server tries to open an inbound TCP connection from port 20, which the client NAT and firewall block. Bottom, animated: in Passive mode, the client sends EPSV on port 21, the server replies with port 50004, and the client initiates the data connection outbound to port 50004 cleanly through client NAT.](active-vs-passive.svg)

## FTP, FTPS, SFTP, and HTTPS compared

Three names that look nearly identical represent very different wire protocols, with sharply different firewall footprints.

![Three-row wire comparison of Plain FTP, FTPS, and SFTP. Plain FTP uses cleartext TCP port 21 plus a cleartext data port. FTPS wraps both port 21 (AUTH TLS) and the data port (PROT P) in TLS, which blinds router NAT helpers and requires an explicit passive port range. SFTP runs commands and file bytes inside a single encrypted SSH connection on TCP port 22.](ftp-ftps-sftp.svg)

Plain FTP transmits passwords and payloads in cleartext, so on-path observers can read or modify them. Routers historically worked around FTP's dual-port NAT problems with an Application Layer Gateway (ALG)—a kernel helper that peeks inside cleartext port 21 traffic, rewrites embedded private IP addresses in `PORT` or `PASV` lines, and punches temporary firewall pinholes for the data port.

FTPS ([RFC 4217](https://www.rfc-editor.org/rfc/rfc4217)) keeps FTP's exact command set and dual connections while adding TLS. Explicit FTPS connects on port 21, sends `AUTH TLS` to upgrade the control channel, and sends `PBSZ 0` followed by `PROT P` so data connections are also encrypted with TLS (deprecated implicit FTPS ran TLS immediately on port 990). Because TLS encrypts the control channel, router NAT helpers can no longer inspect `PORT` or `PASV` commands—so FTPS requires passive mode, an explicit passive port range in the server firewall, and often TLS session resumption on the data channel to prove the data socket belongs to the authenticated control session.

SFTP (SSH File Transfer Protocol) shares no code, wire format, or RFC lineage with FTP. It runs as a binary subsystem inside a single encrypted SSH connection on TCP port 22, carrying directory lookups, permissions, byte-range reads, and file transfers over one socket with zero extra ports. On the public web, anonymous FTP downloads have been replaced by HTTPS (over HTTP/2 or {{< term http3 "HTTP/3" >}}); major web browsers removed built-in `ftp://` support in 2021.

| Protocol | Transport and ports | Encryption | NAT and firewall behavior | Typical use today |
| --- | --- | --- | --- | --- |
| Plain FTP ([RFC 959](https://www.rfc-editor.org/rfc/rfc959)) | TCP 21 + ephemeral data port | None (cleartext) | Breaks active mode; needs passive range or ALG | Isolated legacy devices, local lab transfers |
| FTPS ([RFC 4217](https://www.rfc-editor.org/rfc/rfc4217)) | TCP 21 (`AUTH TLS`) + passive data range | TLS on both channels | Blinds NAT ALGs; server opens fixed passive range | Legacy banking and enterprise batch feeds |
| SFTP (SSH subsystem) | Single TCP 22 | SSH (keys or password) | One outbound port; works cleanly behind NAT | Server file transfers, automated batch pipelines |
| HTTPS (HTTP/2, HTTP/3) | Single TCP/UDP 443 | TLS 1.3 | Passes almost every network; CDN-cacheable | Public downloads, APIs, cloud object storage |

## In a program

Go's standard library does not ship an FTP client. When integrating with a legacy FTPS server, programs use a library such as `github.com/jlaffaye/ftp`, which defaults to binary mode, tries `EPSV` before `PASV`, and handles explicit `AUTH TLS` plus `PROT P` automatically:

```go
tlsConf := &tls.Config{ServerName: "ftp.example.com", MinVersion: tls.VersionTLS12}

// Opens TCP :21, upgrades with AUTH TLS, and enables PROT P for data sockets.
conn, err := ftp.Dial("ftp.example.com:21",
    ftp.DialWithTimeout(10*time.Second),
    ftp.DialWithExplicitTLS(tlsConf),
)
if err != nil {
    return err
}
defer conn.Quit()

if err := conn.Login("alice", password); err != nil {
    return err
}

// Sends EPSV/PASV, opens the encrypted data TCP connection, and runs RETR.
resp, err := conn.Retr("/reports/daily.csv")
if err != nil {
    return err
}
defer resp.Close() // Closes data socket and reads the 226 reply on port 21.

_, err = io.Copy(dstFile, resp)
```

Calling `resp.Close()` matters in FTP clients: closing the data reader waits for the server's `226 Transfer complete` confirmation on the control connection so port 21 stays synchronized for the next command. For new deployments without a legacy FTP requirement, `golang.org/x/crypto/ssh` with `github.com/pkg/sftp` (or standard `net/http` over HTTPS) avoids FTP's dual-connection complexity altogether.

References: [RFC 959: File Transfer Protocol (FTP)](https://www.rfc-editor.org/rfc/rfc959), [RFC 2428: FTP Extensions for IPv6 and NATs (EPSV/EPRT)](https://www.rfc-editor.org/rfc/rfc2428), [RFC 4217: Securing FTP with TLS (FTPS)](https://www.rfc-editor.org/rfc/rfc4217), [RFC 2228: FTP Security Extensions](https://www.rfc-editor.org/rfc/rfc2228), [IETF draft-ietf-secsh-filexfer: SSH File Transfer Protocol (SFTP)](https://datatracker.ietf.org/doc/html/draft-ietf-secsh-filexfer-02), [jlaffaye/ftp](https://pkg.go.dev/github.com/jlaffaye/ftp).

+++
title = 'Unix domain sockets'
date = '2026-12-21T17:55:00Z'
+++

When an application talks to a database, cache, or system daemon on the same machine, it can connect over {{< term tcp "TCP" >}} to `127.0.0.1` and a {{< term port >}}, or it can use a Unix domain socket (`AF_UNIX`, defined in [POSIX](https://pubs.opengroup.org/onlinepubs/9799919799/basedefs/sys_socket.h.html) and aliased as `AF_LOCAL` on Linux and BSD). The BSD {{< term socket >}} API splits how bytes behave (stream or datagram) from where endpoints live (the communication domain, or address family: `AF_INET` for IPv4, `AF_INET6` for IPv6, `AF_UNIX` for the local host). A Unix domain socket is therefore local {{< term ipc "inter-process communication (IPC)" >}} wearing the same socket interface as TCP and UDP: endpoints are named by a filesystem path (or a Linux abstract name) instead of an {{< term ip-address >}} and port, and the {{< term kernel >}} copies bytes directly between socket buffers in RAM.

The mental model: an IP address and port work like a company phone number and an employee's extension, letting callers reach a specific service on a host. A Unix domain socket applies that addressing idea to the filesystem—a path such as `/run/postgresql/.s.PGSQL.5432` names the listening service—while skipping the network stack. The analogy stops at the host boundary: a phone number routes across networks, whereas a Unix domain socket stays inside one kernel, which also lets the kernel verify the caller's identity and transfer open files across it.

The key ideas:

- Same programming interface, shorter kernel path: both peers call `socket`, `bind`, `listen`, `accept`, `connect`, `send`, and `recv`, but `AF_UNIX` skips TCP headers, handshakes, checksums, IP routing, packet filtering, and the loopback interface.
- The filesystem entry is an address, not a data file: the path appears as a zero-byte socket node (`s` in `ls -l`), controls access through Unix ownership and permissions, and never stores data bytes on disk.
- Local-only guarantees and capabilities: datagrams stay reliable and ordered inside one kernel, and peers can exchange kernel-verified process credentials (`SO_PEERCRED`) and live open {{< term file-descriptor "file descriptors" >}} (`SCM_RIGHTS`).
- Single-host trade-off: a Unix domain socket cannot cross a network boundary, so moving a service onto another machine requires switching back to a network socket—though the shared socket API keeps that change small.

![Comparison of two local communication paths between an application process and a database process on the same host. Top: TCP over loopback (127.0.0.1:5432) sends bytes through socket buffers, TCP headers and ACKs, IP routing, and the loopback interface. Bottom: a Unix domain socket (/run/postgresql/.s.PGSQL.5432) copies bytes directly between kernel socket buffers in RAM, using the filesystem entry only at bind and connect time for lookup and permission checks.](paths.svg)

This note builds on [Networking basics]({{< ref "/networking/basics" >}}) and [TCP]({{< ref "/networking/tcp" >}}), and connects to how [The Linux kernel]({{< ref "/linux/kernel" >}}) isolates processes.

## Unix domain sockets vs. loopback TCP

Both mechanisms move bytes between two processes on one host using the same socket {{< term system-call "system calls" >}}. They differ in how they name endpoints, enforce access, cross container boundaries, and spend CPU inside the kernel.

| Property | Unix domain socket (`AF_UNIX`) | TCP over loopback (`127.0.0.1` / `::1`) |
| --- | --- | --- |
| Endpoint address | Filesystem path, unnamed pair, or Linux abstract name | IP address and 16-bit port |
| Kernel data path | Direct copy between peer socket buffers in RAM | Socket → TCP → IP → loopback interface → IP → TCP → socket |
| Connection setup | Kernel links two socket structs in one `connect()` call | Three-way handshake (`SYN`, `SYN-ACK`, `ACK`) |
| Access control | Filesystem ownership, mode bits, and parent directory permissions (pathname sockets) | Any process in the same network namespace can connect unless blocked by a firewall or app auth |
| Container boundary | Mount namespace for pathname sockets (a bind-mounted socket file crosses into a container without sharing its network) | {{< term network-namespace "Network namespace" >}}: each container has its own isolated `127.0.0.1` |
| Port and state limits | No ports and no `TIME_WAIT` sockets | Shares ephemeral port range; high churn can accumulate `TIME_WAIT` |
| Kernel-only features | Verified peer credentials (`SO_PEERCRED`) and FD passing (`SCM_RIGHTS`) | None |
| Remote reachability | Same host only | Works across hosts by changing the IP address |

Container runtimes rely on the namespace distinction. Bind-mounting `/var/run/docker.sock` or `/run/containerd/containerd.sock` into a container exposes one specific daemon through the filesystem without placing that container on the host's network stack.

## Unix domain sockets vs. other IPC

Unix domain sockets are one of several IPC primitives a kernel provides for local processes. Choosing among them depends on whether peers are unrelated processes, whether one server handles many clients, and whether data needs message framing or zero-copy memory sharing.

| Mechanism | Direction | Multi-client server | Message boundaries | Special strengths | Typical use |
| --- | --- | --- | --- | --- | --- |
| Anonymous pipe (`pipe`) | One-way | No (inherited by related processes) | Byte stream | Lowest setup cost; shell `\|` primitive | Connecting stdout of one process to stdin of another |
| Named pipe (FIFO, `mkfifo`) | One-way | No (all writers mix into one stream) | Byte stream | Pathname in filesystem; works with plain `open()` | Simple producer/consumer handoff between unrelated processes |
| Unix domain socket (`AF_UNIX`) | Full-duplex | Yes (`listen` / `accept` gives each client its own connection) | Stream, datagram, or sequenced packet | Permissions, `SO_PEERCRED`, `SCM_RIGHTS` FD passing, same API as TCP | Local databases, reverse proxies, Docker, `ssh-agent`, systemd |
| Shared memory (`shm_open` / `mmap`) | Shared RAM | Manual coordination | Application-defined | Zero kernel copies after mapping; highest throughput | Media frames, high-frequency queues, Wayland pixel buffers |

Pipes and FIFOs cannot separate concurrent clients: if three processes write to one FIFO, their bytes interleave into a single reader stream. A listening Unix domain socket hands each connecting client its own independent full-duplex connection via `accept()`, just like a TCP server.

## Addressing, permissions, and lifecycle

As Linux's [unix(7)](https://man7.org/linux/man-pages/man7/unix.7.html) manual documents, an `AF_UNIX` address (`struct sockaddr_un` in [POSIX sys/un.h](https://pubs.opengroup.org/onlinepubs/9799919799/basedefs/sys_un.h.html)) takes one of three forms.

| Address form | How it is named | Visible on disk | Cleanup on exit | Namespace scope |
| --- | --- | --- | --- | --- |
| Pathname | Null-terminated path such as `/tmp/app.sock` | Yes, {{< term inode >}} type `s` (`srw-rw----`), size 0 | Manual (`unlink()`); stays behind after a crash | Mount namespace |
| Unnamed | Created in pairs via [socketpair(2)](https://man7.org/linux/man-pages/man2/socketpair.2.html) | No | Automatic when all FDs close | Inherited across `fork()` or passed via `SCM_RIGHTS` |
| Abstract (Linux only) | `sun_path[0]` is a NUL byte (`\0name`) | No | Automatic when all references close | Network namespace |

Pathname sockets look like files in a directory listing, but they behave differently from regular files in four ways:

- You cannot `open()` a socket file. The directory entry exists only as a rendezvous address for `bind()` and `connect()`. Calling [open(2)](https://man7.org/linux/man-pages/man2/open.2.html) on a Unix domain socket fails with `ENXIO` on Linux and `EOPNOTSUPP` on macOS and BSD. Data stays in kernel RAM and never touches storage.
- Permission checks differ across operating systems. On Linux, `connect()` to a stream socket or `sendto()` to a datagram socket requires write permission on the socket file itself, plus search (execute) permission on every parent directory ([connect(2)](https://man7.org/linux/man-pages/man2/connect.2.html), [unix(7)](https://man7.org/linux/man-pages/man7/unix.7.html)). POSIX does not require checking permissions on the socket inode, and some BSD systems historically ignored them, so placing the socket inside a restricted directory (such as `0700` or `0750`) is the portable access control.
- Stale socket files block restarts. When a server dies without calling `unlink()` (such as after `SIGKILL`), the zero-byte socket entry remains on disk. Clients calling `connect()` get `ECONNREFUSED`, and a restarted server calling `bind()` on the same path fails with `EADDRINUSE` until the stale entry is removed.
- Path lengths are strictly capped. `sun_path` holds 108 bytes on Linux (107 characters plus NUL) and 104 bytes on macOS and BSD, while POSIX guarantees at least 92 bytes. Deep temporary paths under nested directories can overflow this limit and fail `bind()` or `connect()`.

Linux's abstract namespace avoids stale files by starting `sun_path` with a NUL byte (`\0`). Because abstract sockets have no filesystem entry, they carry no file ownership or mode bits—any process in the same network namespace can connect unless the server checks peer credentials.

## Socket types

IP networking pairs TCP (`SOCK_STREAM`) with UDP (`SOCK_DGRAM`). `AF_UNIX` supports three socket types whose local guarantees differ from their IP counterparts:

| Type | Connection-oriented | Preserves message boundaries | Reliability and order | Notes |
| --- | --- | --- | --- | --- |
| `SOCK_STREAM` | Yes | No (byte stream) | Reliable, ordered | Direct local equivalent of TCP; most common choice |
| `SOCK_DGRAM` | No | Yes (one `recv` per `send`) | Reliable and ordered inside the kernel | Unlike UDP over IP, local datagrams are not silently dropped or reordered; when the receiver queue is full, `send()` blocks (or returns `EAGAIN` if non-blocking) on Linux, and can fail with `ENOBUFS` on BSD/macOS |
| `SOCK_SEQPACKET` | Yes | Yes | Reliable, ordered | Combines `accept()` connections with preserved message boundaries; supported on Linux and BSDs, not supported for `AF_UNIX` on macOS |

Because local `SOCK_DGRAM` is reliable and ordered inside the kernel, services that want discrete messages without length-prefix framing—such as `syslog` (`/dev/log`) and `systemd-notify`—use it without building retransmission logic. A single datagram still cannot exceed the kernel's maximum datagram size (`EMSGSIZE`), and a client expecting replies must bind its own local address so the server has a return path.

## Peer credentials and file descriptor passing

Two kernel features work only on `AF_UNIX`, because both require the two peers to share one operating system kernel.

{{< term peer-credentials "Peer credentials" >}} let a server ask the kernel who is on the other end of a connection, with no password or token on the wire. On Linux, `getsockopt(fd, SOL_SOCKET, SO_PEERCRED, ...)` returns a `struct ucred` with the peer's PID, UID, and GID captured when `connect()` or `socketpair()` ran (macOS and BSD provide `LOCAL_PEERCRED` and `LOCAL_PEERPID`). Because the kernel reads those fields from its own process table, an unprivileged client cannot forge them. [PostgreSQL peer authentication](https://www.postgresql.org/docs/current/auth-peer.html), `systemd`, and D-Bus use this to authenticate local users automatically; see [Peer credentials]({{< ref "/linux/peer-credentials" >}}) for connection-time vs. per-message modes, `SO_PEERPIDFD`, and namespace behavior.

File descriptor passing transfers live kernel resources—an open file, a shared-memory handle, or an accepted TCP connection—between unrelated processes using ancillary control messages ([cmsg(3)](https://man7.org/linux/man-pages/man3/cmsg.3.html)) of type `SCM_RIGHTS` over `sendmsg()` and `recvmsg()`.

![Diagram of file descriptor passing via SCM_RIGHTS. Process A holds fd 8 pointing to an open file description for secret.txt and fd 3 on a Unix domain socket. Step 1: Process A calls sendmsg on fd 3 with SCM_RIGHTS for fd 8. Step 2: the kernel queues a reference to the open file description rather than the raw integer 8. Step 3: Process B calls recvmsg on fd 4, and the kernel allocates a free descriptor fd 9 in Process B pointing to the exact same kernel open file description, raising its reference count to 2.](fd-passing.svg)

1. Process A calls `sendmsg()` on its `AF_UNIX` socket (`fd 3`), attaching `SCM_RIGHTS` containing its local descriptor number (`fd 8`, pointing to an open `secret.txt`). Sending at least one byte of ordinary payload data alongside the control message keeps the call portable across Unix systems.
2. The kernel resolves `fd 8` in Process A's descriptor table to the underlying kernel open file description and queues a reference to that kernel object on the socket—not the integer `8`, which has no meaning in another process.
3. Process B calls `recvmsg()` on its end of the `AF_UNIX` socket (`fd 4`). The kernel allocates a free slot in Process B's descriptor table (`fd 9`) pointing to the exact same open file description and increments its reference count.

Both processes now share one open file description, including its file offset and status flags, even if Process B lacks filesystem permission to open `secret.txt` itself. Process A can close `fd 8` right away and Process B keeps reading. Unlike descriptor inheritance across `fork()`, `SCM_RIGHTS` works between already-running or unrelated processes: privilege-separated daemons such as OpenSSH hand open files or sockets from a privileged helper to an unprivileged worker, `systemd`'s file descriptor store (`FDSTORE=1` via `sd_pid_notify_with_fds`) holds a restarting service's open connections across restarts, proxies such as HAProxy and Envoy hand live listening sockets to a new process during hot reloads, and Wayland clients pass `memfd` pixel buffers to the compositor.

## Measured latency and throughput

A single Go benchmark (`Go 1.26.3`, two goroutines in one process on Apple Silicon macOS / Darwin 25.5.0) compared `AF_UNIX` `SOCK_STREAM`, TCP over `127.0.0.1` (`TCP_NODELAY` on, kernel-auto-tuned buffers), and anonymous pipes (`os.Pipe`):

| Workload | `AF_UNIX` stream | TCP `127.0.0.1` | Anonymous pipe |
| --- | --- | --- | --- |
| Connection setup (`connect()`, n = 1,000, median / p95) | 6.3 µs / 9.9 µs | 41.1 µs / 61.9 µs | — |
| 64 B ping-pong RTT (n = 5,000, median / p95) | 2.0 µs / 2.6 µs | 16.0 µs / 19.2 µs | 2.2 µs / 2.6 µs |
| 512 MiB bulk stream, 64 KiB writes (default buffers, median of 5) | 4.6 GiB/s (108 ms) | 12.1 GiB/s (41 ms) | 16.9 GiB/s (30 ms) |
| 512 MiB bulk stream, 256 KiB `SO_SNDBUF`/`SO_RCVBUF` (median of 5) | 17.1 GiB/s (29 ms) | — | — |

- Connection setup and 64-byte round trips were 6.5× and 8× faster on `AF_UNIX` than on loopback TCP (6.3 µs vs. 41.1 µs to connect; 2.0 µs vs. 16.0 µs per round trip), matching anonymous pipes (2.2 µs). Skipping the TCP handshake, header building, routing, and ACK path removes most of the per-message cost. Cross-process communication adds OS process-scheduling overhead on top of both.
- Default buffer sizes can invert bulk throughput. On macOS, `net.local.stream.sendspace` and `net.local.stream.recvspace` default to 8,192 bytes, forcing eight times as many kernel buffer handoffs per 64 KiB write and holding default `AF_UNIX` throughput to 4.6 GiB/s while auto-tuned loopback TCP reached 12.1 GiB/s. Raising `AF_UNIX` buffers to 256 KiB lifted throughput 3.7× to 17.1 GiB/s, matching an anonymous pipe (16.9 GiB/s). Linux defaults `net.core.rmem_default` and `net.core.wmem_default` ([socket(7)](https://man7.org/linux/man-pages/man7/socket.7.html)) much higher than 8 KiB, so Linux streams do not hit that small-buffer ceiling by default.

## Where they appear in practice

Dozens of services on a typical Linux or macOS host communicate over Unix domain sockets (listed by `ss -xlp` on Linux or `lsof -U` on macOS):

| Service | Typical socket path | Why it uses `AF_UNIX` |
| --- | --- | --- |
| Docker / containerd | `/var/run/docker.sock`, `/run/containerd/containerd.sock` | Group permissions (`docker` group) gate API access; bind-mountable into containers |
| PostgreSQL | `/var/run/postgresql/.s.PGSQL.5432` | Lower local latency and passwordless `peer` authentication via `SO_PEERCRED` |
| `ssh-agent` | `$SSH_AUTH_SOCK` (in a `0700` temp directory) | Only the owning user can ask the agent to sign SSH challenges without exposing private keys |
| nginx ↔ PHP-FPM / Gunicorn | `/run/php/php-fpm.sock` | High request rate between reverse proxy and local app workers with no ephemeral port pressure |
| `systemd` / `journald` | `/run/systemd/notify`, `/run/systemd/journal/socket` | Reliable local datagrams, peer PID/UID tagging, and holding open FDs across restarts (`FDSTORE`) |
| Wayland / D-Bus | `$XDG_RUNTIME_DIR/wayland-0`, `/run/dbus/system_bus_socket` | Passes shared-memory frame buffers (`SCM_RIGHTS`) and authenticates local desktop clients |

## In a program

Go's [net](https://pkg.go.dev/net) package implements `net.Listener` and `net.Conn` for Unix domain sockets. Switching a service between a Unix domain socket and loopback TCP changes only the network name and address; the `Accept`, `Read`, and `Write` code stays identical:

```go
// Server: swap "unix" + path for "tcp" + "127.0.0.1:5432" to move off-host.
ln, err := net.Listen("unix", "/tmp/echo.sock")
if err != nil {
	return err
}
defer ln.Close() // Unlinks /tmp/echo.sock when created by net.Listen.

// Client: identical net.Conn interface.
conn, err := net.Dial("unix", "/tmp/echo.sock")
```

- Network names map to the three socket types: `"unix"` (`SOCK_STREAM`), `"unixgram"` (`SOCK_DGRAM`, via `net.ListenUnixgram`), and `"unixpacket"` (`SOCK_SEQPACKET`, where the OS supports it).
- `UnixListener.Close()` unlinks the socket file when `net.Listen` or `net.ListenUnix` created it; `SetUnlinkOnClose(false)` disables that cleanup, and listeners created from an existing descriptor via `net.FileListener` default to not unlinking. Because `Close()` never runs after `SIGKILL`, servers typically remove a known stale socket path before `net.Listen`.
- `UnixConn.SetReadBuffer` and `SetWriteBuffer` wrap `SO_RCVBUF` and `SO_SNDBUF`, which raises bulk throughput on macOS above the 8 KiB default.
- Passing file descriptors uses `WriteMsgUnix` and `ReadMsgUnix` with `syscall.UnixRights`, `syscall.ParseSocketControlMessage`, and `syscall.ParseUnixRights` (while `golang.org/x/sys/unix` exposes `GetsockoptUcred` on Linux for `SO_PEERCRED`):

```go
rights := syscall.UnixRights(int(file.Fd()))
if _, _, err := senderConn.WriteMsgUnix([]byte{0}, rights, nil); err != nil {
	return err
}

msg := make([]byte, 1)
oob := make([]byte, syscall.CmsgSpace(4))
_, oobn, _, _, err := receiverConn.ReadMsgUnix(msg, oob)
if err != nil {
	return err
}
scms, err := syscall.ParseSocketControlMessage(oob[:oobn])
if err != nil || len(scms) == 0 {
	return err
}
fds, err := syscall.ParseUnixRights(&scms[0])
```

References: [unix(7)](https://man7.org/linux/man-pages/man7/unix.7.html), [socket(7)](https://man7.org/linux/man-pages/man7/socket.7.html), [socketpair(2)](https://man7.org/linux/man-pages/man2/socketpair.2.html), [connect(2)](https://man7.org/linux/man-pages/man2/connect.2.html), [open(2)](https://man7.org/linux/man-pages/man2/open.2.html), [cmsg(3)](https://man7.org/linux/man-pages/man3/cmsg.3.html), [POSIX sys/socket.h](https://pubs.opengroup.org/onlinepubs/9799919799/basedefs/sys_socket.h.html), [POSIX sys/un.h](https://pubs.opengroup.org/onlinepubs/9799919799/basedefs/sys_un.h.html), [sd_notify(3)](https://www.freedesktop.org/software/systemd/man/latest/sd_notify.html), [Go net package](https://pkg.go.dev/net), [PostgreSQL peer authentication](https://www.postgresql.org/docs/current/auth-peer.html)

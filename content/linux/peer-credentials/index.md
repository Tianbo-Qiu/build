+++
title = 'Peer credentials'
linkTitle = 'Peer credentials'
date = '2026-12-23T17:15:00Z'
weight = 5
+++

When a local tool connects to a database or system daemon on the same machine—such as `psql` talking to PostgreSQL, a desktop app talking to D-Bus, or a CLI talking to `tailscaled`—the daemon needs to know who is calling. Without help from the operating system, every local service must issue passwords, rotate tokens, maintain separate per-user sockets, or trust whatever username the client claims on the wire. Peer credentials solve this on {{< term unix-domain-socket "Unix domain sockets" >}} (`AF_UNIX`). Either side asks the {{< term kernel >}} directly for the identity of the process at the other end—typically its process ID (PID), effective user ID (UID), and effective group ID (GID)—with no secret sent in the application payload.

The mental model is a shared office building with a security desk. Across a network, [mTLS]({{< ref "/networking/mtls" >}}) requires a visitor to present a cryptographically signed passport because the two machines share no authority. On a single host, both processes live under one kernel, so the server asks the kernel who owns the other end of the connection. An unprivileged client cannot forge that badge because the kernel reads it from its own process table.

The analogy stops holding in two places. First, connection-time peer credentials are a snapshot taken when `connect()`, `listen()`, or `socketpair()` runs, not a live feed. If the client later drops privileges or passes the connected {{< term file-descriptor >}} to another process, `SO_PEERCRED` still reports the original connector. Second, the guarantee stops at the host boundary: once a client connects over TCP (even to `127.0.0.1`), the socket carries no kernel peer credentials.

Five ideas carry how peer credentials work:

- The kernel is the identity provider: on Linux, `getsockopt(fd, SOL_SOCKET, SO_PEERCRED, ...)` returns the peer's PID, effective UID, and effective GID directly from kernel memory, with zero credential bytes sent over the socket.
- Verification works in both directions: the server sees who called `connect()`, and the client can query the same option to verify who called `listen()`.
- Two modes cover streams and datagrams: `SO_PEERCRED` reads connection-time credentials on connected sockets, while `SO_PASSCRED` delivers per-message `SCM_CREDENTIALS` ancillary data on datagram and stream sockets.
- Raw PIDs can race if a peer exits: reading `/proc/<pid>` from `SO_PEERCRED` is vulnerable to PID recycling, which Linux 6.5 closed with {{< term pidfd "pidfd" >}}-based `SO_PEERPIDFD` and `SO_PASSPIDFD`.
- Namespaces translate every field into the receiver's view: across container boundaries, unmapped PIDs report `0` and unmapped UIDs or GIDs fall back to `overflowuid` or `overflowgid` (default `65534`).

![Diagram of peer credential verification over a Unix domain socket. Step 1: client process psql (PID 4120, UID 1000 alice, GID 1000) calls connect() on the PostgreSQL socket without sending a password. Step 2: the Linux kernel copies the caller's PID, effective UID, and effective GID from its own process credential table into the connected AF_UNIX socket state. Step 3: server process postgres (PID 812, UID 114) calls getsockopt(SO_PEERCRED), receives struct ucred {4120, 1000, 1000} from the kernel, and maps UID 1000 to role alice. A note on the right shows the mechanism is mutual: the client can also verify the server's listen() credentials.](handshake.svg)

1. The client (`psql`, PID 4120, UID 1000 `alice`, GID 1000) calls `connect()` on `/run/postgresql/.s.PGSQL.5432` and sends no password.
2. Inside the kernel, the `AF_UNIX` implementation reads the caller's kernel-owned `struct cred` and saves a snapshot (`sk_peer_pid`, `sk_peer_cred`) onto the connected socket.
3. The server (`postgres`, PID 812, UID 114) accepts the connection, calls `getsockopt(fd, SOL_SOCKET, SO_PEERCRED, ...)`, receives `{pid: 4120, uid: 1000, gid: 1000}`, resolves UID 1000 to `alice`, and authorizes the session as role `alice`.

This note builds on [Unix domain sockets]({{< ref "/networking/unix-domain-sockets" >}}), [The Linux kernel]({{< ref "/linux/kernel" >}}), and [umask]({{< ref "/linux/umask" >}}), and contrasts with [mTLS]({{< ref "/networking/mtls" >}}) for cross-host client authentication.

## Why socket file permissions are not enough

A pathname Unix domain socket already has filesystem ownership, mode bits, and a parent directory governed by {{< term umask >}}. Those permissions control whether a process may connect at all, but they leave three gaps that peer credentials close.

| Mechanism | Scope | Granularity | Mutual check | Works on abstract sockets | Works across hosts |
| --- | --- | --- | --- | --- | --- |
| Socket file permissions (`chmod` / `umask`) | Pathname `AF_UNIX` only | Binary allow or deny by owner, group, or others | No (gates client only) | No (no filesystem {{< term inode >}}) | No |
| Peer credentials (`SO_PEERCRED` / `LOCAL_PEERCRED`) | Local `AF_UNIX` | Exact per-connection UID, GID, PID, groups, or security label | Yes (server and client can check each other) | Yes | No |
| Network client auth (password, token, or mTLS) | Local or remote TCP / UDP | Application user, token claims, or X.509 certificate | With mTLS or mutual protocol | N/A | Yes |

First, file permissions collapse everyone allowed to connect into one anonymous bucket. A socket set to `0660` owned by `root:docker` lets every member of group `docker` connect, but the daemon cannot tell from the inode alone whether `alice` or `bob` opened a particular connection. By leaving a shared socket such as `/run/postgresql/.s.PGSQL.5432` or `/run/dbus/system_bus_socket` world-accessible (`0666` or `0777`) and reading peer credentials after `accept()`, one daemon serves every local user while giving each caller their own identity, policy, and audit record.

Second, Linux abstract sockets (`sun_path[0] == '\0'`) have no filesystem path and therefore no ownership or permission bits. Any process in the same {{< term network-namespace >}} can connect to an abstract socket unless the server checks peer credentials.

Third, peer credentials are mutual. On both Linux ([unix(7)](https://man7.org/linux/man-pages/man7/unix.7.html)) and macOS or BSD ([getpeereid(3)](https://man.freebsd.org/cgi/man.cgi?query=getpeereid)), the credentials returned to the server are those of the client at `connect()`, and the credentials returned to the client are those of the server at `listen()`. A client connecting to a socket in a shared directory such as `/tmp` can verify that the listener belongs to `root` or to its own UID before sending sensitive data.

## Connection-time vs. per-message credentials on Linux

Linux exposes two families of peer-credential APIs in [unix(7)](https://man7.org/linux/man-pages/man7/unix.7.html) and [socket(7)](https://man7.org/linux/man-pages/man7/socket.7.html): socket options queried via `getsockopt(2)` for connected sockets, and ancillary control messages delivered per `recvmsg(2)` call for datagram or stream messages.

| Linux API | Socket types | Captured when | Returns | Typical use |
| --- | --- | --- | --- | --- |
| `SO_PEERCRED` | Connected `SOCK_STREAM` and `SOCK_SEQPACKET`, or `socketpair(2)` | `connect(2)`, `listen(2)`, or `socketpair(2)` | `struct ucred` (`pid`, effective `uid`, effective `gid`) | Databases (`postgres`, `mysql`), D-Bus, local admin daemons |
| `SO_PEERGROUPS` (Linux 4.13+) | Same as `SO_PEERCRED` | Connection setup | Array of supplementary `gid_t` values | Checking secondary group membership without reading `/etc/group` |
| `SO_PEERSEC` (Linux 2.6.2+) | Connected `AF_UNIX` sockets | Socket creation or policy | {{< term selinux "SELinux" >}}, {{< term apparmor "AppArmor" >}}, or Smack security label string | Mandatory access control checks in `dbus-daemon` and system services |
| `SO_PEERPIDFD` (Linux 6.5+) | Same as `SO_PEERCRED` | Connection setup | Open `pidfd` referencing the peer process | Race-free inspection of peer metadata or exit state |
| `SO_PASSCRED` + `SCM_CREDENTIALS` | `SOCK_DGRAM` and `SOCK_STREAM` | Each `sendmsg(2)` | `struct ucred` attached to each message | `journald` and `sd_notify` over connectionless datagram sockets |
| `SO_PASSPIDFD` + `SCM_PIDFD` (Linux 6.5+) | `SOCK_DGRAM` and `SOCK_STREAM` | Each `sendmsg(2)` | Open `pidfd` attached to each message | Race-free per-datagram sender attribution |

`SO_PEERCRED` cannot work on an unconnected `SOCK_DGRAM` socket such as `/run/systemd/journal/socket`, because one server socket receives datagrams from hundreds of unrelated senders with no `connect()` or `accept()` per client. Those servers instead enable `SO_PASSCRED` via `setsockopt(2)`. The kernel then attaches an `SCM_CREDENTIALS` control message to every datagram read with `recvmsg(2)`.

Notice an important security difference in how `SCM_CREDENTIALS` handles explicit values. When a sender omits `SCM_CREDENTIALS`, the kernel fills in the sender's own PID, UID, and GID automatically. When a sender supplies an explicit `struct ucred` in `sendmsg(2)`, the kernel validates every field ([unix(7)](https://man7.org/linux/man-pages/man7/unix.7.html)). An unprivileged process may supply only its own PID and its real, effective, or saved UID and GID. A privileged process can override those checks: `CAP_SYS_ADMIN` permits any existing PID, `CAP_SETUID` permits any UID, and `CAP_SETGID` permits any GID. That override lets privileged helpers such as logging forwarders relay another process's identity, but it also means a container or daemon granted those capabilities can impersonate another user over `SCM_CREDENTIALS`.

## Common practical usages

Peer credentials sit behind passwordless local authentication, desktop privilege policies, structured system logging, and zero-secret workload identity on most Linux hosts.

| System | Typical socket path | Kernel API used | What peer credentials enable |
| --- | --- | --- | --- |
| PostgreSQL (`peer` auth) | `/run/postgresql/.s.PGSQL.5432` (Debian/Ubuntu; upstream default `/tmp`) | `SO_PEERCRED` / `getpeereid` | Maps the connecting OS UID directly to a database role with no password |
| MySQL / MariaDB (`auth_socket` / `unix_socket`) | `/run/mysqld/mysqld.sock` | `SO_PEERCRED` (and `LOCAL_PEERCRED` on MariaDB/BSD) | Lets `sudo mysql` authenticate `root` without storing a root password on disk |
| D-Bus & `polkit` | `/run/dbus/system_bus_socket` | `SO_PEERCRED`, `SO_PEERGROUPS`, `SO_PEERSEC`, `SO_PEERPIDFD` | Verifies callers during `EXTERNAL` auth and gates privileged desktop and system actions |
| `systemd` & `journald` | `/run/systemd/notify`, `/run/systemd/journal/socket` | `SO_PASSCRED` (`SCM_CREDENTIALS`), `SO_PASSPIDFD` | Tags every log entry and readiness notification with kernel-verified `_PID`, `_UID`, and `_GID` |
| `tailscaled` | `/run/tailscale/tailscaled.sock` | `SO_PEERCRED` / `LOCAL_PEERCRED` | Allows `root` or a configured `--operator` UID to change node state while restricting other local users |
| SPIRE Agent (SPIFFE) | `/run/spire/sockets/agent.sock` | `SO_PEERCRED` (+ `/proc` and cgroup inspection) | Attests which local process or container is asking and issues an X.509 certificate for network mTLS |

### PostgreSQL `peer` authentication

In PostgreSQL's `pg_hba.conf`, the default Debian and Ubuntu rule `local all all peer` instructs the server to read the connecting process's UID over the Unix socket, look up its OS username, and verify that it matches the requested database role ([PostgreSQL peer authentication](https://www.postgresql.org/docs/current/auth-peer.html)). That is why `sudo -u postgres psql` logs in with no password, while `psql -h 127.0.0.1 -U postgres` fails or prompts for a password: adding `-h 127.0.0.1` switches to TCP, where `peer` authentication cannot run.

When a service runs under an OS account whose name differs from its database role (for example, web worker `www-data` connecting as read-only role `app_ro`), `pg_ident.conf` maps the kernel-verified OS username to the allowed database role ([PostgreSQL user name maps](https://www.postgresql.org/docs/current/auth-username-maps.html)):

```text
# pg_hba.conf: accept local Unix socket connections using the web_map mapping
local   appdb   app_ro   peer map=web_map

# pg_ident.conf: map OS user www-data to PostgreSQL role app_ro
# MAPNAME  SYSTEM-USERNAME  PG-USERNAME
web_map    www-data         app_ro
```

### MySQL and MariaDB `auth_socket`

Ubuntu and Debian packages configure the local `root` database account with MySQL's `auth_socket` plugin (or MariaDB's `unix_socket` plugin) by default ([MySQL socket peer-credential authentication](https://dev.mysql.com/doc/refman/8.4/en/socket-pluggable-authentication.html)). Running `sudo mysql` connects over `/run/mysqld/mysqld.sock` with effective UID `0`, which the server verifies through `SO_PEERCRED`. Operators avoid storing a root password in `~/.my.cnf` or environment variables, and unprivileged local users cannot brute-force `root` even if they can reach the socket.

### D-Bus `EXTERNAL` authentication and `polkit`

The system bus socket (`/run/dbus/system_bus_socket`) is world-writable (`0666`) so every system service and desktop session can connect. During the initial authentication handshake, the client requests the `EXTERNAL` mechanism ([D-Bus specification](https://dbus.freedesktop.org/doc/dbus-specification.html)), and the bus (`dbus-daemon` or `dbus-broker`) verifies the client's UID with the kernel rather than accepting an unverified claim. Modern buses also fetch `SO_PEERGROUPS` and `SO_PEERPIDFD` so `polkit` can inspect the caller's UID, group membership, and login session before allowing a user to mount a drive, change network settings, or reboot.

### `systemd` and `journald` log attribution

Services send readiness notifications to `/run/systemd/notify` ([sd_notify(3)](https://www.freedesktop.org/software/systemd/man/latest/sd_notify.html)) and structured logs to `/run/systemd/journal/socket` ([systemd-journald.service(8)](https://www.freedesktop.org/software/systemd/man/latest/systemd-journald.service.html)) over `SOCK_DGRAM` sockets. Because `journald` reads kernel-stamped credentials on each datagram, fields prefixed with an underscore (`_PID`, `_UID`, `_GID`, `_SYSTEMD_UNIT`) are trusted metadata visible in verbose journal output that the logging process cannot spoof, unlike user-supplied fields such as `MESSAGE`.

### Workload attestation into network mTLS (SPIRE)

A fresh container or local service starts with no private key and no API token. It connects to the local SPIRE Agent over a Unix domain socket, where the agent reads the caller's PID, UID, and GID via `SO_PEERCRED`. Modular workload attestors then verify attributes of that process: the `unix` attestor checks UID, GID, and executable path ([SPIRE Unix workload attestor](https://spiffe.io/docs/latest/deploying/spire_agent/#workload-attestor-unix)), while the `docker` and `k8s` attestors read `/proc/<pid>/cgroup` ([cgroups]({{< ref "/k8s/container/cgroups" >}})) to resolve the container and Kubernetes pod before minting a short-lived X.509 certificate (SPIFFE Verifiable Identity Document, or SVID). Local kernel trust bootstraps cryptographic network trust with zero static secrets on disk.

## Linux vs. macOS and BSD

POSIX never standardized peer credentials, so each Unix family exposes its own socket option and struct layout.

| Platform | Socket option / function | Level | Struct or return type | Fields returned |
| --- | --- | --- | --- | --- |
| Linux | `SO_PEERCRED` | `SOL_SOCKET` | `struct ucred` | `pid`, effective `uid`, effective `gid` |
| Linux (4.13+) | `SO_PEERGROUPS` | `SOL_SOCKET` | `gid_t[]` | Full supplementary group ID list |
| Linux (6.5+) | `SO_PEERPIDFD` | `SOL_SOCKET` | `int` (pidfd) | Race-free file descriptor for peer process |
| macOS (XNU) | `LOCAL_PEERCRED` | `SOL_LOCAL` | `struct xucred` | Effective `cr_uid`, `cr_ngroups`, `cr_groups[]` (capped at 16 groups; no PID) |
| macOS (XNU) | `LOCAL_PEERPID` | `SOL_LOCAL` | `pid_t` | Peer PID (separate `getsockopt` call) |
| macOS (XNU) | `LOCAL_PEERTOKEN` | `SOL_LOCAL` | `audit_token_t` | Audit token (PID, UID/GID, and version counter) for macOS entitlement and sandbox checks |
| macOS & BSD | `getpeereid(fd, &euid, &egid)` | libc helper | `uid_t`, `gid_t` | Portable BSD wrapper over `LOCAL_PEERCRED` (no PID) |
| FreeBSD | `LOCAL_PEERCRED` | `SOL_LOCAL` | `struct xucred` | Effective UID, group list, and `cr_pid` (FreeBSD 13+) |

One practical difference shows up immediately in cross-platform daemons. On Linux, `SO_PEERCRED` returns PID, UID, and GID together in one `getsockopt` call from the connection-time snapshot, even if the client has already closed its end and exited. On macOS, `LOCAL_PEERCRED` returns only UID and groups, so fetching the PID requires a second call (`LOCAL_PEERPID`), and if the client closes the socket before the server calls `LOCAL_PEERPID`, macOS returns `ENOTCONN` (`Socket is not connected`). Querying peer credentials right after `accept()`—and having clients wait for the server's response before closing—avoids that race.

## In a program

The C program below listens on a Unix domain socket, forks a child process that connects to it, and has both sides print the kernel-verified identity of the other end. It compiles unchanged on Linux and macOS with zero external libraries:

```c
// peercred_demo.c
#define _GNU_SOURCE
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <unistd.h>
#if defined(__APPLE__)
#include <sys/ucred.h>
#endif

static int print_peer_creds(int fd) {
#if defined(__linux__)
    struct ucred cred;
    socklen_t len = sizeof(cred);
    if (getsockopt(fd, SOL_SOCKET, SO_PEERCRED, &cred, &len) < 0) {
        perror("getsockopt(SO_PEERCRED)");
        return -1;
    }
    printf("pid=%d uid=%u gid=%u\n",
           (int)cred.pid, (unsigned)cred.uid, (unsigned)cred.gid);
#elif defined(__APPLE__)
    struct xucred cred;
    socklen_t len = sizeof(cred);
    if (getsockopt(fd, SOL_LOCAL, LOCAL_PEERCRED, &cred, &len) < 0) {
        perror("getsockopt(LOCAL_PEERCRED)");
        return -1;
    }
    pid_t pid = 0;
    socklen_t plen = sizeof(pid);
    if (getsockopt(fd, SOL_LOCAL, LOCAL_PEERPID, &pid, &plen) < 0) {
        perror("getsockopt(LOCAL_PEERPID)");
        return -1;
    }
    printf("pid=%d uid=%u gid=%u (ngroups=%d)\n",
           (int)pid, (unsigned)cred.cr_uid, (unsigned)cred.cr_gid, cred.cr_ngroups);
#endif
    return 0;
}

int main(void) {
    const char *path = "/tmp/peercred_demo.sock";
    unlink(path);

    int srv = socket(AF_UNIX, SOCK_STREAM, 0);
    struct sockaddr_un addr = {0};
    addr.sun_family = AF_UNIX;
    strncpy(addr.sun_path, path, sizeof(addr.sun_path) - 1);

    if (bind(srv, (struct sockaddr *)&addr, sizeof(addr)) < 0 || listen(srv, 5) < 0) {
        perror("bind/listen");
        return 1;
    }

    pid_t child = fork();
    if (child == 0) {
        close(srv);
        int cli = socket(AF_UNIX, SOCK_STREAM, 0);
        if (connect(cli, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
            perror("connect");
            _exit(1);
        }
        printf("client (pid=%d) sees server: ", (int)getpid());
        print_peer_creds(cli);
        char b;
        (void)read(cli, &b, 1); // Wait for server close before exiting.
        close(cli);
        _exit(0);
    }

    int conn = accept(srv, NULL, NULL);
    printf("server (pid=%d) sees client: ", (int)getpid());
    print_peer_creds(conn);
    close(conn);
    waitpid(child, NULL, 0);
    close(srv);
    unlink(path);
    return 0;
}
```

Compile and run it with `cc -Wall -Wextra peercred_demo.c -o peercred_demo && ./peercred_demo`. On Ubuntu 24.04 (Linux 6.8), the parent and child report each other's PIDs along with `uid=1000 gid=1000`; on macOS (Darwin 25.5), they report each other's PIDs along with `uid=501 gid=20` and the caller's supplementary group count (`ngroups=16`). Neither side ever writes its PID or UID into the socket.

In Go, local daemons read peer credentials without leaving the `net` package by borrowing the underlying file descriptor through `SyscallConn().Control(...)` and calling [golang.org/x/sys/unix](https://pkg.go.dev/golang.org/x/sys/unix). Using `SyscallConn()` rather than `conn.File()` avoids duplicating the descriptor and keeps the socket non-blocking in Go's runtime poller:

```go
// Linux implementation (pair with a //go:build darwin file for macOS).
func peerCred(conn *net.UnixConn) (pid int, uid, gid uint32, err error) {
	raw, err := conn.SyscallConn()
	if err != nil {
		return 0, 0, 0, err
	}
	var cred *unix.Ucred
	var sockErr error
	if err := raw.Control(func(fd uintptr) {
		cred, sockErr = unix.GetsockoptUcred(int(fd), unix.SOL_SOCKET, unix.SO_PEERCRED)
	}); err != nil {
		return 0, 0, 0, err
	}
	if sockErr != nil {
		return 0, 0, 0, sockErr
	}
	return int(cred.Pid), cred.Uid, cred.Gid, nil
}

// Inside the server's accept loop (after net.Listen("unix", sockPath)):
conn, err := ln.Accept()
if err == nil {
	pid, uid, gid, err := peerCred(conn.(*net.UnixConn))
	// Authorize uid/gid before reading the request.
	_, _, _, _ = pid, uid, gid, err
}
```

Add `golang.org/x/sys/unix` to a Go module with `go get golang.org/x/sys/unix` and call `peerCred` on each accepted `*net.UnixConn`. On macOS (`//go:build darwin`), the same `raw.Control` callback calls `unix.GetsockoptXucred(int(fd), unix.SOL_LOCAL, unix.LOCAL_PEERCRED)` for `cred.Uid` and `cred.Groups[0]`, followed by `unix.GetsockoptInt(int(fd), unix.SOL_LOCAL, unix.LOCAL_PEERPID)` for the peer PID.

## Four traps and edge cases

Peer credentials look simple on the surface, but four traps cause real security bugs when daemons rely on them beyond basic UID matching.

### 1. PID reuse races and `SO_PEERPIDFD`

Reading `cred.uid` and `cred.gid` from `SO_PEERCRED` is race-free because those values are self-contained. Reading `cred.pid` and then opening `/proc/<pid>/exe`, `/proc/<pid>/cmdline`, or `/proc/<pid>/cgroup` creates a time-of-check to time-of-use (TOCTOU) race. Between the moment the client sends a request and the moment the server opens `/proc/<pid>`, the client can exit and be reaped, and the kernel can recycle that integer PID to an unrelated privileged process. The server then reads the newcomer's `/proc` metadata and grants the original caller the wrong permissions.

![Two-panel comparison of raw PID lookup versus SO_PEERPIDFD. Top panel (unsafe TOCTOU race): Step 1, untrusted client PID 4120 connects, sends a request, exits, and is reaped; Step 2, the kernel recycles PID 4120 to an unrelated privileged process; Step 3, the server reads /proc/4120/cgroup using the raw integer from SO_PEERCRED and inspects the wrong process. Bottom panel (race-free with SO_PEERPIDFD on Linux 6.5+): Step 1, the socket holds a kernel reference to the caller's struct pid instance A; Step 2, getsockopt(SO_PEERPIDFD) returns a file descriptor pinned to instance A; Step 3, even if PID 4120 is recycled, PIDFD_GET_INFO or poll() on the pidfd reports instance A's state and never switches to the new process.](pid-toctou.svg)

1. Without a pidfd, an untrusted client connects as PID 4120, writes its request, exits, and is reaped while a newly spawned privileged process receives PID 4120; the server opens `/proc/4120/cgroup` and reads the wrong process.
2. With `SO_PEERPIDFD` (added in Linux 6.5), `getsockopt(fd, SOL_SOCKET, SO_PEERPIDFD, &pidfd, &len)` returns a file descriptor bound directly to the peer's kernel `struct pid` instance rather than the recyclable integer ([pidfd_open(2)](https://man7.org/linux/man-pages/man2/pidfd_open.2.html)). If the peer already exited and was reaped before `getsockopt` runs, `SO_PEERPIDFD` fails rather than handing back a recycled PID.
3. Once held, the `pidfd` never switches targets even if PID 4120 is recycled. The server can detect exit with `poll()` or query credentials and cgroup ID without `/proc` via the `PIDFD_GET_INFO` ioctl (added in Linux 6.13).

> [!WARNING] Treat a raw PID from `SO_PEERCRED` as a hint unless anchored
> If a server must run on kernels older than 6.5 without `SO_PEERPIDFD`, rely on `uid`, `gid`, `SO_PEERGROUPS`, and `SO_PEERSEC` directly rather than `/proc` lookups. When `/proc/<pid>` is unavoidable, check that the client's socket is still open (or its start time in `/proc/<pid>/stat` is unchanged) after reading metadata.

### 2. Stale credentials after `setuid()` or file descriptor passing

Because `SO_PEERCRED` records the credentials active at `connect()` time, the snapshot never updates afterward. If a privileged helper connects to a daemon as `root`, then drops privileges with `setuid()` or hands the connected socket to an unprivileged worker via `SCM_RIGHTS`, the daemon still sees `uid=0` on every subsequent request over that connection. Do not connect to a peer-authenticated daemon before dropping privileges, and do not pass connected admin sockets across trust boundaries.

### 3. Container namespace translation

When a container connects to a bind-mounted host socket across [Linux namespaces]({{< ref "/k8s/container/namespace" >}}), the kernel translates `struct ucred` into the receiving process's PID and user namespaces ([pid_namespaces(7)](https://man7.org/linux/man-pages/man7/pid_namespaces.7.html), [user_namespaces(7)](https://man7.org/linux/man-pages/man7/user_namespaces.7.html)):

- Host server receiving from a container: the host's root PID namespace sees every descendant container process, so the host daemon receives the container process's real host PID (allowing tools such as `systemd` or SPIRE to inspect its cgroup).
- Container server receiving from the host or a sibling container: the peer has no PID inside the server's PID namespace, so the kernel reports `pid = 0`.
- Unmapped user-namespace IDs: if the peer's UID or GID has no mapping in the receiver's user namespace, the kernel substitutes `/proc/sys/kernel/overflowuid` or `/proc/sys/kernel/overflowgid` (default `65534`, conventionally `nobody`). Always treat UID `65534` as unprivileged and never map it to an administrative role.

### 4. Switching to TCP breaks peer credentials silently

Deployment changes often move a local service from a Unix domain socket to `127.0.0.1`, a TCP reverse proxy, or an SSH port forward (`ssh -L`). Over `AF_INET` or `AF_INET6`, the kernel has no peer process identity to attach—even when both ends are on the same machine. On Linux, `getsockopt(fd, SOL_SOCKET, SO_PEERCRED, ...)` on a TCP socket does not even return an error: it returns `0` with sentinel values `pid = 0`, `uid = 4294967295` (`(uid_t)-1`), and `gid = 4294967295`. Verify that every accepted socket is `AF_UNIX` and reject sentinel credentials. Whenever a service moves onto TCP, replace peer credentials with a network-layer mechanism such as passwords, bearer tokens, or [mTLS]({{< ref "/networking/mtls" >}}).

References: [unix(7)](https://man7.org/linux/man-pages/man7/unix.7.html), [socket(7)](https://man7.org/linux/man-pages/man7/socket.7.html), [pidfd_open(2)](https://man7.org/linux/man-pages/man2/pidfd_open.2.html), [pid_namespaces(7)](https://man7.org/linux/man-pages/man7/pid_namespaces.7.html), [user_namespaces(7)](https://man7.org/linux/man-pages/man7/user_namespaces.7.html), [PostgreSQL peer authentication](https://www.postgresql.org/docs/current/auth-peer.html), [PostgreSQL user name maps](https://www.postgresql.org/docs/current/auth-username-maps.html), [MySQL socket peer-credential authentication](https://dev.mysql.com/doc/refman/8.4/en/socket-pluggable-authentication.html), [D-Bus specification](https://dbus.freedesktop.org/doc/dbus-specification.html), [sd_notify(3)](https://www.freedesktop.org/software/systemd/man/latest/sd_notify.html), [systemd-journald.service(8)](https://www.freedesktop.org/software/systemd/man/latest/systemd-journald.service.html), [SPIRE Unix workload attestor](https://spiffe.io/docs/latest/deploying/spire_agent/#workload-attestor-unix), [FreeBSD getpeereid(3)](https://man.freebsd.org/cgi/man.cgi?query=getpeereid), [Go golang.org/x/sys/unix](https://pkg.go.dev/golang.org/x/sys/unix)

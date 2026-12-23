+++
title = 'umask'
linkTitle = 'umask'
date = '2026-12-23T04:43:00Z'
weight = 4
+++

When a program creates a new file or directory on a Unix-like system, two parties care about its permissions. The program knows what kind of object it is creating—a plain data file, a directory, a compiled binary, or a private key—while the user or operator knows how open or restricted the environment should be. Without a shared mechanism, every editor, compiler, shell, and daemon would need its own default-permission setting, and any tool that forgot would expose private data or block teammates from collaborating. `umask` (user file-creation mode mask) splits the two decisions: the program asks the {{< term kernel >}} for the broadest permissions that fit that object type, and the kernel strips off any bits set in the calling process's `umask` before creating the {{< term inode >}}.

The mental model is a spray-paint stencil held between a program and the filesystem. The program sprays the permissions it wants (`0666` for a data file, `0777` for a directory, `0600` for a private key). Every `1` bit in the `umask` covers that slot on the stencil so paint cannot land there, and every `0` bit leaves the slot open; a stencil can block permissions, never grant ones the program did not ask for.

The analogy stops holding in three places: the stencil runs only once, when a new object is created (not when an existing file is reopened or changed with `chmod(2)`); it covers only the 9 basic read, write, and execute bits; and on Linux filesystems where the parent directory carries a default access control list, the kernel bypasses `umask` altogether.

Five ideas carry how `umask` works:

- Two inputs decide every new object's mode: the program's requested `mode` and the process's `umask`, combined by the kernel with bitwise AND-NOT (`mode & ~umask`).
- Bitwise masking is not octal subtraction: clearing a bit that was already `0` leaves it `0`, so `umask` never borrows across bits or turns a data file executable.
- Per-process state flows downward only: `umask` lives inside the kernel's process state, passes to children across `fork()`, survives `execve()`, and never leaks back to a parent.
- Symbolic `umask -S` reverses the polarity of octal `umask`: octal names the bits blocked (`0022`), while `-S` names the bits allowed through (`u=rwx,g=rx,o=rx`).
- Secrets do not trust `umask`: programs creating private keys or credentials request `0600` directly at creation time so the file is private atomically even under a loose mask.

![Diagram showing how umask 0022 filters three file creation requests: a data file requesting 0666 becomes 0644, a directory or binary requesting 0777 becomes 0755, and a secret key requesting 0600 stays 0600.](stencil.svg)

This note builds on how [The Linux kernel]({{< ref "/linux/kernel" >}}) handles {{< term system-call "system calls" >}} and per-process state.

## How the kernel computes permissions

Unix file permissions are 9 bits split into three 3-bit groups: owner (`u`), group (`g`), and others (`o`). Within each group, read (`r`) has value `4` (`100` in binary), write (`w`) has value `2` (`010`), and execute (`x`) has value `1` (`001`). Adding the active bits in a group produces one octal digit from `0` to `7`, so `rw-r--r--` is `110 100 100`, or `0644`.

When a process creates a file, directory, FIFO, or pathname socket, the kernel computes the initial permission bits from the `mode` argument supplied by the program and the process's `umask`, as specified by [POSIX open](https://pubs.opengroup.org/onlinepubs/9799919799/functions/open.html) and [umask(2)](https://man7.org/linux/man-pages/man2/umask.2.html):

$$\text{final} = \text{mode} \mathbin{\&} (\sim \text{umask})$$

Here `mode` is the 9-bit permission set requested by the system call, `umask` is the process's 9-bit creation mask, `~` flips every bit in `umask`, and `&` keeps only bits that are `1` in both sides. In one sentence: a permission bit survives in `final` only when the program asked for it (`1` in `mode`) and the process did not block it (`0` in `umask`).

Start with the everyday case: creating a regular file (`mode = 0666`) under the classic `umask` of `0022`.

- `mode` `0666` in binary is `110 110 110` (`rw-rw-rw-`).
- `umask` `0022` in binary is `000 010 010` (blocks group write and other write).
- `~umask` flips those 9 bits to `111 101 101` (`0755`).
- `0666 & 0755` keeps `110 100 100`, which is `0644` (`rw-r--r--`).

For a directory, `mkdir()` requests `mode = 0777` (`111 111 111`). Running the same `0777 & 0755` produces `111 101 101`, which is `0755` (`rwxr-xr-x`).

A common shortcut says "subtract `umask` from `666` for files and from `777` for directories." That shortcut works only by accident when every `1` bit in `umask` happens to be `1` in `mode`, and it breaks down as soon as a masked bit is already `0`. Take two real counterexamples on a regular file (`mode = 0666`):

- With `umask 0011` (blocking execute for group and others): digit-by-digit subtraction predicts `666 - 011 = 655` (`rw-r-xr-x`), which would strip write permission and invent execute bits on a plain text file. Bitwise masking computes `110 110 110 & 111 110 110 = 110 110 110`, leaving `0666` (`rw-rw-rw-`) unchanged because the execute bits were already `0`.
- With `umask 0027` (blocking group write and all access for others): subtracting `7` from `6` in the last digit goes negative (`6 - 7 = -1`), and full octal subtraction `0666 - 0027` borrows across digits to give `0637`. Bitwise masking handles each bit independently: `110 & ~111 = 110 & 000 = 000`, giving `0640` (`rw-r-----`).

A mental shortcut that actually matches the kernel is crossing out letters instead of subtracting numbers. Translate each digit of `umask` into the letters it blocks (`2` blocks `w`, `1` blocks `x`, `7` blocks `rwx`, `0` blocks nothing), then cross those letters out of `rw-rw-rw-` (for files) or `rwxrwxrwx` (for directories). If a letter is already missing—like `x` on a regular file under `0011`—crossing it out does nothing; for `0027`, crossing out `g:w` and `o:rwx` from `rw-rw-rw-` immediately leaves `rw-r-----` (`0640`).

![Bitwise permission tables for two examples. Case 1: mode 0666 with umask 0022 clears group write and other write to produce 0644. Case 2: mode 0666 with umask 0011 targets group execute and other execute, which are already 0, leaving 0666 rather than 0655.](bitwise.svg)

## What programs ask for vs. what umask blocks

Because `umask` can only clear bits, the permissions a new object receives depend on both halves of the partnership: the `mode` the creating program passes to the kernel and the `umask` active in the process.

| Object created | Typical tools or calls | Requested `mode` | Result under `0022` | Result under `0077` | Why the program asks for that mode |
| --- | --- | --- | --- | --- | --- |
| Regular data file | `touch`, shell `>`, `fopen("w")`, editors | `0666` (`rw-rw-rw-`) | `0644` (`rw-r--r--`) | `0600` (`rw-------`) | Data files should never start executable; even `umask 0000` yields `0666`, not `0777`. |
| Directory | `mkdir`, [mkdir(2)](https://man7.org/linux/man-pages/man2/mkdir.2.html) | `0777` (`rwxrwxrwx`) | `0755` (`rwxr-xr-x`) | `0700` (`rwx------`) | Execute (`x`) on a directory means search and traverse; without it, processes cannot `cd` into or open paths inside it. |
| Compiled binary | `cc`, `ld` | `0777` (`rwxrwxrwx`) | `0755` (`rwxr-xr-x`) | `0700` (`rwx------`) | The linker produces an immediately runnable program while letting `umask` strip write or non-owner access. |
| Named pipe (FIFO) | `mkfifo`, [mkfifo(3)](https://man7.org/linux/man-pages/man3/mkfifo.3.html) | `0666` (`rw-rw-rw-`) | `0644` (`rw-r--r--`) | `0600` (`rw-------`) | FIFOs transfer bytes via `read()` and `write()`; execute has no meaning on them. |
| Pathname Unix socket | `bind(2)` on `AF_UNIX` | `0777` on Linux | `0755` (`rwxr-xr-x`) | `0700` (`rwx------`) | `bind(2)` takes no `mode` argument, so `umask` or a restricted parent directory is the only atomic creation-time restriction ([unix(7)](https://man7.org/linux/man-pages/man7/unix.7.html)). |
| Private key or temp file | `ssh-keygen`, [mkstemp(3)](https://man7.org/linux/man-pages/man3/mkstemp.3.html), TLS key tools | `0600` (`rw-------`) | `0600` (`rw-------`) | `0600` (`rw-------`) | Group and other bits are already `0`, so the file stays owner-only even if the user set `umask 0000`. |

Notice the last row. A program writing a secret must pass `0600` directly to [open(2)](https://man7.org/linux/man-pages/man2/open.2.html) rather than relying on the user's `umask` or tightening the permissions afterward.

> [!WARNING] Never create a secret with `0666` and `chmod` it later
> If a program calls `open("secret.key", O_CREAT | O_WRONLY, 0666)` under default `umask 0022` and then calls `chmod("secret.key", 0600)`, the file exists on disk as world-readable (`0644`) during the window between the two system calls. Another local user can open the file during that window and keep reading through their open {{< term file-descriptor >}} even after `chmod(0600)` runs. Passing `0600` to `open()` makes the file private atomically when the inode is created.

The same atomic principle applies to pathname {{< term unix-domain-socket "Unix domain sockets" >}}: because `bind(2)` accepts no `mode` parameter, daemons either narrow `umask` around `bind()` or place the socket inside a `0700` or `0750` directory so no unprivileged local user can connect before `chmod()` runs.

## Common umask values and when to choose each

Five octal masks cover nearly every interactive shell, build script, and production service.

| `umask` (octal) | `umask -S` (allowed) | File (`0666`) | Directory (`0777`) | When it makes sense |
| --- | --- | --- | --- | --- |
| `0022` | `u=rwx,g=rx,o=rx` | `0644` (`rw-r--r--`) | `0755` (`rwxr-xr-x`) | Traditional Unix default, macOS, `root`, and `systemd` services. Owner writes; group and others can read and traverse. |
| `0002` | `u=rwx,g=rwx,o=rx` | `0664` (`rw-rw-r--`) | `0775` (`rwxrwxr-x`) | Interactive Linux accounts using User Private Groups (Ubuntu, Debian, Fedora, RHEL). Safe for private files and seamless in shared team directories. |
| `0027` | `u=rwx,g=rx,o=` | `0640` (`rw-r-----`) | `0750` (`rwxr-x---`) | Multi-tenant servers, application daemons, and log writers where an ops or monitoring group may read files while unrelated local accounts get no access. |
| `0077` | `u=rwx,g=,o=` | `0600` (`rw-------`) | `0700` (`rwx------`) | Backup jobs, secret managers, temporary staging directories, and hardened single-user sessions where no other account should read new files. |
| `0000` | `u=rwx,g=rwx,o=rwx` | `0666` (`rw-rw-rw-`) | `0777` (`rwxrwxrwx`) | Almost never wanted in production; makes every new file world-writable unless the program explicitly narrows `mode`. |

Why do Ubuntu and Fedora default to `0002` for regular users while macOS and `root` default to `0022`? On traditional Unix and macOS, regular users share one primary group (such as `staff` or `users`), so `umask 0002` would let every other user in that group overwrite your files. Modern Linux distributions instead give each user a User Private Group: `alice` gets a primary group `alice` containing only `alice`. When a non-root user's UID equals their primary GID and their username matches their primary group name, [pam_umask(8)](https://man7.org/linux/man-pages/man8/pam_umask.8.html) with the `usergroups` option mirrors the owner mask bits onto the group bits, turning `0022` into `0002`.

Inside `alice`'s home directory, her `0664` files belong to `alice:alice`, so nobody else can write to them even though group write is set. The payoff arrives in a shared project directory with the {{< term setgid >}} bit set (`chmod g+s /srv/team`, owned by group `team`): any new file `alice` creates there inherits group `team` and, thanks to `0002`, receives mode `0664`, letting `bob` (also in `team`) edit it right away without `alice` running `chmod` or changing her mask. Because `root` creates system-wide files owned by `root:root`, distributions keep `root` at `0022`.

Watch the polarity flip between octal `umask` and symbolic `umask -S`. Running `umask` with no arguments prints the octal bits stripped (`0022` strips `g+w` and `o+w`), while `umask -S` ([POSIX umask(1p)](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/umask.html)) prints the complement—the bits allowed through (`u=rwx,g=rx,o=rx`). Passing symbolic arguments back to `umask` uses that same "allowed" polarity, so `umask u=rwx,g=rx,o=` sets octal `0027`, and `umask u=rwx,go=` sets `0077`, which often reads more clearly in scripts than inverting bits mentally.

## Process scope, inheritance, and where umask lives

`umask` is not an environment variable (`env` never lists it) and not a filesystem property. On Linux, the kernel stores it inside each process's filesystem context (`fs_struct`), alongside the process's current working directory and root directory.

Three inheritance rules govern how a mask moves across processes:

- Downward copy on `fork()`: a child process inherits a copy of its parent's `umask` when created.
- Preserved across `execve()`: replacing the process image with a new executable keeps the process's `umask` intact.
- Isolated from the parent: changing `umask` inside a child process never modifies the parent's mask.

That third rule explains two everyday shell patterns. First, `umask` must be a shell builtin (just like `cd`): if `/bin/umask` were an external executable, running it would fork a child, change the child's mask, and exit, leaving the shell untouched. Second, wrapping a sensitive step in a subshell—`( umask 0077; write_credentials > creds.json )`—locks down every file created inside the parentheses without leaving the caller's shell stuck at `0077` afterward.

![Process tree showing umask inheritance. systemd (PID 1) starts with 0022. On the left, alice login shell gets 0002 from pam_umask; touch inherits 0002 to create 0664 files, while a subshell setting umask 0077 creates 0600 files without changing the parent shell. On the right, nginx.service sets UMask=0027 in its unit file, and its worker inherits 0027 to create 0640 logs.](inheritance.svg)

Because `umask` follows the process tree rather than shell startup files, editing `~/.profile` or `~/.bashrc` affects interactive shells launched through those files, not background daemons or graphical apps started by `systemd --user`. Set `umask` at the layer that spawns the process you care about:

| Scope you want to change | Where to configure `umask` | Notes |
| --- | --- | --- |
| One command or secret block in a script | Subshell `( umask 0077; ... )` | Scopes the tighter mask to the subshell; parent mask stays unchanged. |
| Interactive terminal sessions | `~/.profile`, `~/.bashrc`, or `~/.zshrc` | Runs only for shells that source those files; ignored by daemons and most GUI sessions. |
| All login and `systemd --user` processes (Linux) | [pam_umask(8)](https://man7.org/linux/man-pages/man8/pam_umask.8.html) and `/etc/login.defs` | Reads `UMASK` and `USERGROUPS_ENAB` during PAM session setup before user services start. |
| A Linux system daemon | `UMask=` in the `systemd` unit file | Defaults to `0022` ([systemd.exec(5)](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html)); `0027` or `0077` is common for services handling logs or secrets. |
| A container workload | `umask` in the container entrypoint script | Containers typically inherit `0022` from the runtime unless the entrypoint or process narrows it. |

## Using umask in C and the thread-safety trap

The C program below sets the process mask to `0027`, prints the previous mask returned by `umask(2)`, and creates three objects in one run—a data file (`0666`), a directory (`0777`), and a private key (`0600`)—then prints the actual permission bits recorded on disk:

```c
// umask_demo.c
#include <fcntl.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>

static void show_mode(const char *path) {
    struct stat st;
    if (stat(path, &st) == 0) {
        printf("%-12s -> %04o\n", path, (unsigned)(st.st_mode & 0777));
    }
}

int main(void) {
    mode_t old = umask(0027);
    printf("old umask: %04o, new umask: 0027\n", (unsigned)old);

    int fd = open("data.txt", O_CREAT | O_WRONLY | O_TRUNC, 0666);
    if (fd >= 0) close(fd);

    mkdir("logs", 0777);

    fd = open("secret.key", O_CREAT | O_WRONLY | O_TRUNC, 0600);
    if (fd >= 0) close(fd);

    show_mode("data.txt");
    show_mode("logs");
    show_mode("secret.key");
    return 0;
}
```

Compile and run it in an empty temporary directory with `cc -Wall -Wextra umask_demo.c -o umask_demo && ./umask_demo`. Under a default `0022` shell, the program reports `old umask: 0022, new umask: 0027`, and the three created entries land on disk as `0640` (`data.txt`), `0750` (`logs`), and `0600` (`secret.key`). Each entry reflects both the mode the call requested and the `0027` stencil active in the process.

The `umask(2)` system call has a famous API quirk: it sets the new mask and returns the previous one (and can never fail), yet {{< term posix "POSIX" >}} provides no read-only `getumask()` system call. In single-threaded programs, code traditionally inspects the current mask by calling `umask()` twice: `mode_t old = umask(0); umask(old);`.

That two-call idiom is a security race in multithreaded programs. Under POSIX, all threads in a process share one `umask` (on Linux, `pthread_create()` passes `CLONE_FS` to [clone(2)](https://man7.org/linux/man-pages/man2/clone.2.html) so sibling threads share one `fs_struct`). During the window after thread A calls `umask(0)` and before it restores `umask(old)`, thread B calling `open(..., O_CREAT, 0666)` creates a world-writable `0666` file.

On Linux 4.7 and newer, a process can read its own mask without modifying it—or inspect any other process's mask—by reading the `Umask:` line from `/proc/self/status` or `/proc/<pid>/status` ([proc_pid_status(5)](https://man7.org/linux/man-pages/man5/proc_pid_status.5.html)). Where portable code must still probe with two `umask()` calls, probing with `0077` instead of `0` ensures any concurrent file creation fails closed rather than world-writable.

## Four surprises and edge cases

Four behaviors trip up even experienced operators when permissions do not match what `umask` predicted:

- Default {{< term acl "POSIX ACLs" >}} override `umask` on Linux. If a parent directory carries a default ACL (set with `setfacl -d`, shown by a trailing `+` in `ls -l`), the kernel ignores the process's `umask` for objects created inside that directory and computes permissions from the requested `mode` and the default ACL instead ([acl(5)](https://man7.org/linux/man-pages/man5/acl.5.html), [umask(2)](https://man7.org/linux/man-pages/man2/umask.2.html)). When a directory ignores your `umask`, inspect it with `getfacl`.
- Existing files and `chmod(2)` ignore `umask`—except `chmod +x` without a class letter. Opening an existing file with `O_CREAT | O_TRUNC` keeps its current permissions, and the [chmod(2)](https://man7.org/linux/man-pages/man2/chmod.2.html) system call sets the exact bits requested. However, the [POSIX chmod(1p)](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/chmod.html) command-line utility consults `umask` whenever you omit `u`, `g`, `o`, or `a`: on a `0640` file created under `umask 0027`, running `chmod +x script` sets `0750` (skipping `o+x` because `o:x` is masked), whereas `chmod a+x script` sets `0751`.
- Special mode bits sit outside `umask`. POSIX defines `umask` only for the 9 basic permission bits (Linux stores `mask & 0777`), so `umask` cannot mask `setuid`, `setgid`, or sticky bits. In C, the leading `0` in `0027` is the octal literal prefix; in 4-digit shell or `/proc/<pid>/status` output (`0022`), the first digit stands for those special bits and stays `0`.
- Copy and archive tools can preserve modes past `umask`. Plain `cp` creates a new destination file using the source file's mode masked by the destination process's `umask` (copying a `0755` file under `umask 0027` produces `0750`), and non-root `tar -xf` applies `umask` as well. By contrast, `cp -p` and `tar -xpf` (as well as `root` running GNU `tar -xf` by default) call `chmod()` afterward to restore the original mode, bypassing `umask`.

References: [umask(2)](https://man7.org/linux/man-pages/man2/umask.2.html), [open(2)](https://man7.org/linux/man-pages/man2/open.2.html), [mkdir(2)](https://man7.org/linux/man-pages/man2/mkdir.2.html), [mkfifo(3)](https://man7.org/linux/man-pages/man3/mkfifo.3.html), [mkstemp(3)](https://man7.org/linux/man-pages/man3/mkstemp.3.html), [chmod(2)](https://man7.org/linux/man-pages/man2/chmod.2.html), [clone(2)](https://man7.org/linux/man-pages/man2/clone.2.html), [acl(5)](https://man7.org/linux/man-pages/man5/acl.5.html), [proc_pid_status(5)](https://man7.org/linux/man-pages/man5/proc_pid_status.5.html), [unix(7)](https://man7.org/linux/man-pages/man7/unix.7.html), [pam_umask(8)](https://man7.org/linux/man-pages/man8/pam_umask.8.html), [systemd.exec(5)](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html), [POSIX open](https://pubs.opengroup.org/onlinepubs/9799919799/functions/open.html), [POSIX umask(1p)](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/umask.html), [POSIX chmod(1p)](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/chmod.html)

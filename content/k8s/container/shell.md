+++
title = 'Shell'
date = '2026-12-01T03:14:34Z'
+++

A shell is a program that reads commands as text and turns them into system calls that start other programs and connect them. The kernel offers mechanisms: create a process, run a program in it, open a file, make a pipe, send a signal. It doesn't understand text such as `cat log | grep ERROR > errors.txt`. Without a shell, each such task would need its own small program that makes those system calls. A shell is a process like any other, outside the kernel; the name pictures it as the outer layer around the kernel.

- A loop: read a line, parse it, start the programs, wait for them, read the next line.
- A language: variables, quoting, `*` patterns, `if` and loops, and the syntax that connects programs, `|`, `>`, `<`, and `&&`.
- A parent process: every command it runs is its child, and the shell collects each child's exit code.

## Running a command

- The shell splits the line into words, expands variables and patterns, and finds the program in `PATH`.
- It creates a child process with `fork()` (`clone()` on Linux). In the child, `execve()` replaces the shell's program with the command's program, keeping the same process ID.
- The parent calls `wait()` until the child ends, then sets `$?` to its exit code, or to 128+n when signal n killed it.
- Builtins such as `cd`, `export`, and `exit` run inside the shell process itself, because they must change the shell's own state. A child running `cd` would change only its own working directory.

## Pipes and redirection

`|`, `>`, and `<` are shell syntax, not features of the programs. A traced `sh -c "cat /etc/passwd | grep root > /tmp/out"` on Alpine (BusyBox `sh`, arm64) made these system calls:

| Process | Call | What it does |
| --- | --- | --- |
| sh | `pipe2` | Makes a pipe: fd 3 reads, fd 4 writes. |
| sh | `clone` | Starts child 15 for `cat`. |
| 15 | `dup3(4, 1)` | Makes the pipe's write end its stdout. |
| 15 | `execve` | Becomes `/bin/cat`. |
| sh | `clone` | Starts child 16 for `grep`. |
| 16 | `dup3(3, 0)` | Makes the pipe's read end its stdin. |
| 16 | `openat` | Opens `/tmp/out` to write, creating or emptying it, for `>`. |
| 16 | `dup3(3, 1)` | Makes that file its stdout. |
| 16 | `execve` | Becomes `/bin/grep`. |
| sh | `wait4` | Waits for both children. |

- After each `dup3`, the child closes the original descriptors, so only fds 0 and 1 remain. Neither `cat` nor `grep` knows about the pipe or the file. Each reads fd 0 and writes fd 1, and the shell arranges what those are before `execve()`.
- The shell closes its own copies of both pipe ends. Otherwise `grep` would never see end-of-file, because a write end would still be open.
- This is how Unix composes programs: small programs that read and write streams, joined by the shell.

## Running a program without a shell

- Any process can call `execve()` directly. A shell is needed only for its language: pipes, redirection, variables, and patterns.
- Go's `os/exec` "intentionally does not invoke the system shell" and does no expansion. `exec.Command("ls", "-l")` runs `ls` directly; `exec.Command("ls", "*.go")` passes the literal string `*.go`.
- `exec.Command("sh", "-c", "ls -l | grep main")` starts a shell on purpose, so it can interpret the pipe.
- The `exec` builtin is the shell's way to do the same: `exec prog` makes the shell call `execve()` in its own process, so `prog` takes over the shell's process ID and no shell is left.

## Shell form and exec form

A Dockerfile's `ENTRYPOINT` and `CMD` have two forms, and only one of them starts a shell:

- Exec form, `ENTRYPOINT ["nginx", "-g", "daemon off;"]`: Docker runs the program directly, with no shell and no variable expansion.
- Shell form, `ENTRYPOINT nginx -g "daemon off;"`: Docker stores `["/bin/sh", "-c", "nginx -g \"daemon off;\""]`, so a shell starts first. The shell form of `ENTRYPOINT` also ignores `CMD` and `docker run` arguments.

The difference matters for signals. The container's first process is PID 1, which the kernel sends a signal only if it has a handler for it (see [exit codes]({{< ref "exit-codes" >}})). A shell running a command waits for it and has no SIGTERM handler, so it neither dies nor passes the signal on.

Whether a shell stays depends on the shell. Some shells, when the command string ends with a single plain command, call `execve()` for it instead of forking. Containers whose PID 1 was `sh -c` or `bash -c` with these strings showed this as PID 1:

| Command string | BusyBox `sh` 1.37 (Alpine) | dash 0.5.12 (Debian) | bash 5.2 |
| --- | --- | --- | --- |
| `sleep 1000` | `sleep` | `sh -c` | `sleep` |
| `echo start; sleep 1000` | `sleep` | `sh -c` | `sleep` |
| `T=1000; sleep $T` | `sleep` | `sh -c` | `sleep` |
| `sleep 1000 > /tmp/x` | `sleep` | `sh -c` | `bash -c` |
| `sleep 1000 \| cat` | `sh -c` | `sh -c` | `bash -c` |
| `echo start; exec sleep 1000` | `sleep` | `sleep` | `sleep` |

- dash, the `/bin/sh` of Debian and Ubuntu images, stayed as PID 1 every time unless the string used `exec`.
- A script file is different from `sh -c`: `/bin/sh /start.sh` stayed as PID 1 in both BusyBox and dash when its last line was a plain command, and was replaced when the line began with `exec`.
- The Dockerfile reference says the shell form's program "will not be the container's PID 1". That held for dash but not for BusyBox, so the same Dockerfile line behaves differently on Alpine and Debian images.

`docker stop` sends SIGTERM and, after 10 seconds, SIGKILL. nginx with `STOPSIGNAL SIGTERM` exits cleanly with 0 when SIGTERM reaches it. The images were built on `nginx:1.27` (Debian) and `nginx:alpine`:

| Image and `ENTRYPOINT` | PID 1 | Stop took | Exit code |
| --- | --- | --- | --- |
| Debian, exec form | nginx | 0.2 s | 0 |
| Debian, shell form | `sh -c` | 10.2 s | 137 |
| Debian, script ending in `nginx` | `sh start.sh` | 10.2 s | 137 |
| Debian, script ending in `exec nginx` | nginx | 0.2 s | 0 |
| Alpine, shell form | nginx | 0.2 s | 0 |
| Alpine, script ending in `nginx` | `sh start.sh` | 10.2 s | 137 |

- When a shell was PID 1, nginx never received SIGTERM. It ran until SIGKILL ended the container 10 seconds later, with no clean shutdown, and the exit code was 137 instead of 0.
- In Kubernetes the same happens with the pod's grace period, 30 seconds by default. A preStop hook that sends SIGTERM to the app works around the shell; the exec form or `exec` removes it.
- A wrapper script that must stay as PID 1, for example to do work after the app exits, has to trap SIGTERM and pass it to the app itself. A small init process such as tini (`docker run --init`) is the other option: it runs as PID 1 and forwards signals to its child.

References: [execve(2)](https://man7.org/linux/man-pages/man2/execve.2.html), [fork(2)](https://man7.org/linux/man-pages/man2/fork.2.html), [pipe(2)](https://man7.org/linux/man-pages/man2/pipe.2.html), [dup(2)](https://man7.org/linux/man-pages/man2/dup.2.html), [POSIX Shell Command Language](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html), [dash(1)](https://man7.org/linux/man-pages/man1/dash.1.html), [Go os/exec](https://pkg.go.dev/os/exec), [Dockerfile reference](https://docs.docker.com/reference/dockerfile/), [pid_namespaces(7)](https://man7.org/linux/man-pages/man7/pid_namespaces.7.html)

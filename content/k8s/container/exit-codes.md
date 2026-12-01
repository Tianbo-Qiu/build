+++
title = 'Exit codes'
date = '2026-11-29T18:05:05Z'
+++

An exit code is the number from 0 to 255 that a process leaves behind when it ends: 0 means success, and any other value means failure. A container is a process, so its exit code is that process's exit code, and Docker and Kubernetes report it so a person or a controller can tell how it ended. The alternative would be reading logs for every stopped container. One small number answers the first question: did the process finish its work, fail on its own, or get killed?

- The process ends by calling `exit(n)`, or the kernel ends it with a signal.
- The parent process collects how it ended with `wait()`.
- Shells, Docker, and Kubernetes turn that into one number. A kill by signal n becomes 128+n.

## The Linux side

- A process ends in one of two ways. It calls `exit(n)` (or returns from `main`), or the kernel ends it because of a signal, such as SIGKILL or SIGSEGV.
- `exit(n)` keeps only the low 8 bits, `n & 0377`. `exit 256` gave 0, `exit 300` gave 44, and `exit -1` gave 255.
- The kernel keeps the ended process as a zombie until its parent calls `wait()` or `waitpid()`. The call returns a wait status that holds either the exit code or the signal, never both.
- The wait status packs them in one integer. For `exit 3` it was `0x300`, the code in the second byte. For a kill by SIGKILL it was `0x9`, the signal in the low bits. The macros `WIFEXITED` and `WEXITSTATUS`, or `WIFSIGNALED` and `WTERMSIG`, read it.
- A process killed by a signal has no exit code. 128+n is a shell convention: bash sets `$?` to 128+n when a command dies from signal n. Docker, containerd, and Kubernetes follow the same convention.
- Each language shows a signal death its own way. In Python, `subprocess` gave `returncode` -9. In Go, `ExitError.ExitCode()` gave -1, and the error read "signal: killed"; `syscall.WaitStatus` held the signal.

The signals behind the common codes, with their numbers on x86 and ARM from signal(7):

| Signal | Sent by | Caught | Exit code |
| --- | --- | --- | --- |
| SIGTERM (15) | `kill PID`, the kubelet, `docker stop` | Yes | 143 |
| SIGKILL (9) | `kill -9 PID`, the OOM killer, a grace period's end | No | 137 |
| SIGINT (2) | Ctrl+C, to the terminal's foreground process group | Yes | 130 |
| SIGSEGV (11) | The kernel, on a bad memory access | Yes | 139 |
| SIGABRT (6) | `abort()`, which ends the process even if it's caught | Yes | 134 |
| SIGPIPE (13) | The kernel, on a write to a pipe with no reader | Yes | 141 |

- `kill` sends any signal by name or number, and SIGTERM by default: `kill -15 PID`, `kill -TERM PID`, and `kill PID` send the same signal.
- A signal that's caught runs the process's handler, which can clean up and exit with any code. One that isn't caught takes its default action: all six above end the process, and SIGSEGV and SIGABRT may also write a core dump.
- SIGKILL, like SIGSTOP, can't be caught, blocked, or ignored. So SIGTERM is a request a process can act on, and SIGKILL is not.
- A few signals have other numbers on some architectures, but SIGKILL is 9 and SIGTERM is 15 everywhere.
- A container's main process is PID 1 in its own PID namespace, and PID 1 gets special treatment. The kernel delivers a signal to it only if it installed a handler for that signal. Processes in an ancestor namespace, such as the container runtime, can still force SIGKILL.
- So a container whose main process doesn't handle SIGTERM ignores the stop signal. `sleep 1000` as PID 1 ignored SIGTERM, and `docker stop` took 10.2 s: it waited its 10-second default, then sent SIGKILL, and the container exited with 137. With `docker run --init`, a small init process (tini) is PID 1 and passes SIGTERM on; `sleep` died at once, and the container exited with 143. A Dockerfile's shell form can put a [shell]({{< ref "shell" >}}) in the same place, between the stop signal and the app.
- Inside the container, even root couldn't stop PID 1: bash as PID 1 survived both SIGTERM and SIGKILL sent from another process in the container.

## Common codes

| Code | Meaning | Common cause |
| --- | --- | --- |
| 0 | Success | The process finished its work. |
| 1 | General failure | An unhandled exception in Python, a failed `cd` in bash, an app's own error. |
| 2 | Misuse | A bash builtin with a bad option or a missing argument; `ls` with a bad flag. |
| 125 | Docker failed | `docker run` itself failed, such as on an unknown flag. |
| 126 | Can't execute | The file exists but isn't executable. |
| 127 | Not found | No such command in `PATH`. |
| 128 | Start error | Kubernetes with containerd: the container's command couldn't start. |
| 130 | 128 + SIGINT (2) | Ctrl+C. |
| 134 | 128 + SIGABRT (6) | A call to `abort()`, such as from a failed C `assert()`. |
| 137 | 128 + SIGKILL (9) | Out of memory, a stop past its grace period, `docker kill`. |
| 139 | 128 + SIGSEGV (11) | Segmentation fault: a bad memory access in native code. |
| 141 | 128 + SIGPIPE (13) | Writing to a pipe whose reader has closed. |
| 143 | 128 + SIGTERM (15) | Stopped by SIGTERM without a handler that exits cleanly. |
| 255 | Out of range | `exit(-1)`, whose low 8 bits are 255. |

- Codes from 64 to 78 are named in BSD's `sysexits.h`, such as 64 for a usage error. Few programs use them.
- An exit code above 128 is ambiguous: a program may call `exit(137)` itself. The `reason` field in Kubernetes and the `OOMKilled` flag in Docker tell the cases apart.

## In Kubernetes

- The {{< term kubelet >}} asks the {{< term container-runtime >}} for each container's status and writes it to the {{< term pod >}}'s status. A stopped container is in the `Terminated` state, with an `exitCode`, a `reason`, and start and finish times.
- The `reason` is `Completed` for exit code 0, `Error` for another code, `OOMKilled` when the kernel's out-of-memory killer ended it, and `StartError` when the command never started.
- After a restart, the previous run moves to `lastState`. With `restartPolicy: Always` or `OnFailure`, the kubelet restarts a failed container after a delay of 10 s, 20 s, 40 s, and so on, capped at 5 minutes, and shows `CrashLoopBackOff` while it waits. A container that runs for 10 minutes resets the delay.
- When a container is stopped, the kubelet sends SIGTERM, or the image's own stop signal, to its main process. After the grace period, `terminationGracePeriodSeconds`, 30 seconds by default, it sends SIGKILL to what remains.
- A Job counts failed pods against `backoffLimit`, 6 by default. A `podFailurePolicy` rule with `onExitCodes` acts on given codes: `FailJob` ends the Job at once, `Ignore` doesn't count the failure, and `Count` counts it as usual.

## Common scenarios

Pods on a kind cluster (Kubernetes 1.37, containerd 2.3, cgroup v2) and containers on Docker 29 ended like this:

| Scenario | Kubernetes | Docker |
| --- | --- | --- |
| `exit 0` | 0, `Completed` | 0 |
| `exit 1` | 1, `Error` | 1 |
| Command not in `PATH` | 128, `StartError` | 127 |
| File not executable | 128, `StartError` | 126 |
| Segmentation fault in Python | 139, `Error` | 139 |
| Main process over a 64 MiB memory limit | 137, `OOMKilled` | 137, `OOMKilled: true` |
| Child process over the limit, main process `sh` | 137, `OOMKilled` | Container kept running, `OOMKilled: true` |
| Liveness probe fails, `sleep` is PID 1 | 137, `Error`, 6 s after start | — |
| Liveness probe fails, `sleep` isn't PID 1 | 143, `Error`, 2 s after start | — |
| `docker stop`, `sleep` is PID 1 | — | 137 after 10.2 s |
| `docker stop` with `--init` | — | 143 after 0.1 s |

- Out of memory: when a container's cgroup reaches its memory limit and the kernel can't free memory, the OOM killer sends SIGKILL, so the code is 137. The [cgroups]({{< ref "cgroups" >}}) note explains the limit. Only the `OOMKilled` reason tells it apart from any other SIGKILL.
- Out of memory in a child process: Docker left `memory.oom.group` at 0, so the kernel killed only the Python child. Its parent, `sh`, saw 137 and kept running, and the cgroup's `memory.events` counted one `oom_kill`. On cgroup v2 the kubelet sets `memory.oom.group` to 1, so the kernel killed every process in the container, and the container ended. The kubelet setting `singleProcessOOMKill: true` turns this off.
- Stopped by Kubernetes: pod deletion, a liveness probe failure, and preemption all stop a container the same way. Node-pressure eviction does too, but a hard eviction threshold gives a grace period of 0 s, so a process can't finish its work. With a 5-second grace period, `sleep` as PID 1 ignored SIGTERM and was killed with SIGKILL, so the code was 137. With `shareProcessNamespace: true`, the pause container is PID 1 instead, so `sleep` died from SIGTERM at once, and the code was 143. A process that handles SIGTERM and calls `exit(0)` ends with 0.
- Command not found: Kubernetes with containerd reports 128 with reason `StartError` and runc's message, such as `exec: "nosuchcmd": executable file not found in $PATH`. Docker reports 127 or 126, the codes a shell would give.
- Crash in native code: a segmentation fault gives 139, and `abort()` gives 134. The kernel sends the signal, so the process writes no error message of its own.
- Exit code 0 with `restartPolicy: Always`: a Deployment's pod has this policy, so a container that finishes its work is restarted anyway, and `CrashLoopBackOff` follows even though every run succeeded.

References: [exit(3)](https://man7.org/linux/man-pages/man3/exit.3.html), [wait(2)](https://man7.org/linux/man-pages/man2/wait.2.html), [signal(7)](https://man7.org/linux/man-pages/man7/signal.7.html), [kill(1)](https://man7.org/linux/man-pages/man1/kill.1.html), [abort(3)](https://man7.org/linux/man-pages/man3/abort.3.html), [pid_namespaces(7)](https://man7.org/linux/man-pages/man7/pid_namespaces.7.html), [Bash exit status](https://www.gnu.org/software/bash/manual/html_node/Exit-Status.html), [docker run exit status](https://docs.docker.com/reference/cli/docker/container/run/#exit-status), [Pod lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/), [Jobs](https://kubernetes.io/docs/concepts/workloads/controllers/job/), [Kubelet configuration](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1beta1/), [Control Group v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)

+++
title = 'The Linux kernel'
linkTitle = 'The Linux kernel'
date = '2026-12-21T02:15:00Z'
weight = 3
+++

If several programs share one CPU, one bank of RAM, and one disk without a referee, any single bug or hostile instruction can overwrite another program's memory, hang the processor forever, or corrupt every file on the drive. The Linux kernel is the single privileged program that solves this problem by sitting between applications and hardware, controlling every physical resource and handing each process the illusion of a private machine. Everything outside the kernel—shells, databases, web servers, containers, and the C library—runs in {{< term userspace >}} without direct hardware access and must ask the kernel to act on its behalf.

Five ideas carry how the kernel works:

- Hardware enforces the boundary: the CPU itself runs applications in unprivileged {{< term user-mode "user mode" >}} and reserves {{< term kernel-mode "kernel mode" >}} for the kernel.
- Three controlled gates cross into kernel mode: deliberate {{< term system-call "system calls" >}}, synchronous CPU exceptions such as {{< term page-fault "page faults" >}}, and asynchronous {{< term interrupt "hardware interrupts" >}}.
- Seven core tasks cover the kernel's job: CPU scheduling, memory management, filesystems, process lifecycle and communication, device drivers, networking, and security isolation.
- Two views describe the same running machine: a process thinks it runs continuously in private memory, while the kernel rapidly interleaves processes across shared cores and physical RAM.
- One shared kernel space powers Linux: it is a {{< term monolithic-kernel >}} whose subsystems call each other directly, extended at runtime by loadable modules and verified eBPF programs.

![Layered diagram of a Linux system. At the top, Userspace in user mode (x86-64 Ring 3 or ARM64 EL0) holds shells, applications, system daemons, containers, and the C library. A highlighted hardware privilege boundary separates userspace from the Linux kernel, crossed only by system calls, exceptions, and hardware interrupts. Inside the Linux kernel in kernel mode (Ring 0 or EL1) sit six core subsystems—process scheduler, memory management, virtual filesystem, process lifecycle and IPC, networking stack, and device drivers—plus security and isolation primitives and loadable modules and eBPF. At the bottom sits physical hardware: CPU cores and MMU, physical RAM, storage devices, and network and peripherals.](architecture.svg)

In everyday speech, "operating system" carries two meanings. Narrowly, it refers to the kernel alone—the core program loaded at boot that manages hardware. Broadly, it refers to the kernel plus the surrounding userspace (the C library, init system, shell, and core utilities) that turns a machine into a usable distribution such as Ubuntu or Debian, as [History of Unix and Linux](/linux/history/) traces. This note focuses on the narrow sense: what the Linux kernel does and how the processor separates it from ordinary processes.

## User mode and kernel mode

Software rules alone cannot isolate programs, because a buggy or malicious process could simply ignore a library check and issue raw hardware instructions. Modern processors enforce the separation in silicon through hardware privilege levels. On x86-64, the processor defines four privilege rings (Ring 0 through Ring 3); Linux uses Ring 0 for kernel mode and Ring 3 for user mode, leaving Rings 1 and 2 unused. On ARM64, Linux runs the kernel at Exception Level 1 (EL1) and user processes at EL0 (while EL2 hosts hypervisors and EL3 handles firmware security).

A small privilege field inside the CPU—the 2-bit Current Privilege Level on x86-64, or `CurrentEL` on ARM64—decides what an instruction may do on every clock cycle. While the CPU is in user mode, hardware blocks privileged instructions—such as halting the processor, disabling interrupts, reprogramming page tables, or writing directly to device I/O registers—and triggers a fault if user code tries them. The memory management unit (MMU) enforces the same boundary on memory: page-table access bits (and, where enabled, Kernel Page-Table Isolation keeping most kernel pages unmapped during user execution) block user-mode code from reading or writing kernel addresses, raising a hardware fault that delivers `SIGSEGV` (terminating the process by default).

Because a process in user mode cannot simply jump to a kernel function address, execution enters kernel mode only through three CPU-controlled mechanisms:

- System calls: a process deliberately executes a special trap instruction (`syscall` on x86-64, `svc #0` on ARM64) after placing a system call number and arguments in CPU registers. The CPU switches to kernel mode and jumps to a fixed entry point registered by the kernel at boot (such as the `LSTAR` register on x86-64 or the exception vector table on ARM64).
- Exceptions and faults: a user-mode instruction triggers a synchronous hardware condition—such as touching an unmapped or swapped-out memory page (a page fault), dividing by zero, or executing an illegal instruction. The CPU switches to kernel mode so the kernel can either fix the condition transparently (loading the missing page) or deliver a signal (such as `SIGSEGV` or `SIGFPE`).
- Hardware interrupts: an external device—a timer tick, a finished disk transfer, an arriving network packet, or a keypress—asserts an electrical or bus signal (IRQ). The CPU pauses whatever user code is running, switches to kernel mode, and runs the kernel's interrupt handler.

Three pairs of terms sit near this boundary and are easy to mix up, because they describe different layers of protection:

| Distinction | What enforces it | What it separates | Common pitfall |
| --- | --- | --- | --- |
| User mode vs. kernel mode | CPU hardware privilege level (Ring 3 vs. 0; EL0 vs. EL1) | Which CPU instructions and memory pages the core may execute right now. | Confusing it with user accounts; mode switches happen thousands of times a second per core. |
| Userspace vs. kernel space | MMU page tables and virtual address layout | Where code and data live in virtual memory (on 64-bit x86-64 with 4-level paging, lower half vs. upper half). | Treating it as two separate physical RAM chips; both live in the same DRAM, separated by page-table bits. |
| Normal user vs. `root` (UID 0) | Kernel permission checks and [capabilities](/k8s/container/privileges/) | Which kernel operations a process is permitted to request. | Assuming `root` skips the CPU mode boundary; `root` is a software privilege, not Ring 0 or EL1. |

> [!NOTE] Why `root` still cannot touch hardware directly
> Because a `root` (UID 0) process executes in user mode, it cannot execute privileged CPU instructions or read kernel memory unless the kernel grants a system call. That separation is what makes container hardening possible: dropping capabilities, adding a seccomp filter, or isolating namespaces can restrict even a `root` process inside a container.

## Tasks performed by the kernel

Once a machine boots, the kernel takes ownership of physical hardware. By default, applications do not touch physical RAM addresses, device registers, or disk sectors directly; instead, the kernel performs seven core jobs behind the system-call interface.

| Task | Problem it solves | How Linux handles it |
| --- | --- | --- |
| Process scheduling | Hundreds of runnable threads compete for a handful of CPU cores. | Preemptive time-slicing driven by hardware timer interrupts; since Linux 6.6, the default EEVDF (Earliest Eligible Virtual Deadline First) scheduler picks which task runs next and triggers a {{< term context-switch >}} to swap CPU registers and page tables. |
| Memory management | Processes must not overwrite each other's memory, and combined demand often exceeds physical RAM. | Gives each process private {{< term virtual-memory >}} mapped to physical page frames (typically 4 KiB on x86-64, plus 2 MiB or 1 GiB huge pages) by per-process page tables, allocates frames lazily on demand via page faults, shares read-only code pages, and uses free RAM as a page cache for files. |
| Filesystems and VFS | Raw storage devices expose numbered blocks, and different filesystems lay out metadata differently. | The Virtual Filesystem (VFS) presents all storage as one hierarchical tree rooted at `/`, translating uniform calls (`openat`, `read`, `write`) into filesystem-specific drivers (ext4, XFS, Btrfs) and kernel-generated virtual filesystems (`/proc`, `/sys`). |
| Process lifecycle and IPC | Programs need to launch new programs, exit cleanly, and coordinate work across isolated address spaces. | Creates processes and threads with `clone` (backing `fork` and `pthreads`), replaces program images with `execve`, reaps exit status with `wait4` or `waitid`, and provides {{< term ipc "inter-process communication" >}} through pipes, signals, {{< term unix-domain-socket "Unix domain sockets" >}}, shared memory, and fast userspace locks (`futex`). |
| Device access and drivers | Hundreds of storage controllers, keyboards, GPUs, and USB chips speak incompatible hardware protocols. | Device drivers hide hardware registers, interrupts, and direct memory access (DMA) behind uniform abstractions: character devices (byte streams like `/dev/tty`), block devices (random-access sectors like `/dev/nvme0n1`), and network interfaces. |
| Networking | Many processes must share one network card without forging or reading each other's traffic. | Implements Ethernet, IP, {{< term tcp "TCP" >}}, UDP, routing, and packet filtering (`netfilter`) in the kernel, exposing endpoints to userspace through BSD sockets (`socket`, `bind`, `connect`, `send`, `recv`). |
| Security and isolation | Multi-user hosts and multi-tenant containers need strict boundaries between workloads. | Checks user and group IDs, file permissions, [Linux capabilities](/k8s/container/privileges/), [namespaces](/k8s/container/namespace/) (isolating what a process sees), [cgroups](/k8s/container/cgroups/) (capping CPU and memory), seccomp system-call filters, and security modules such as {{< term apparmor "AppArmor" >}} and {{< term selinux "SELinux" >}}. |

The system-call interface is the narrow waist tying userspace to all seven subsystems. Linux exposes roughly 400 system calls (listed in [syscalls(2)](https://man7.org/linux/man-pages/man2/syscalls.2.html)) and treats the userspace ABI as a strict backward-compatibility contract: a binary compiled against older Linux system calls continues to work on newer kernels on the same CPU architecture. Most programs do not emit trap instructions by hand; they call wrapper functions in the C library (`glibc`, `musl`, or `Bionic`), which load registers, invoke the trap, and translate negative kernel error codes into `-1` plus `errno`.

For a few read-only queries called millions of times per second—most notably reading the clock with `clock_gettime()`—even a fast mode switch is measurable overhead. Linux avoids the trap by mapping a small shared memory region called the vDSO ([vdso(7)](https://man7.org/linux/man-pages/man7/vdso.7.html), virtual dynamic shared object) into every process's address space: executable user-mode helper code alongside a read-only data page updated by the kernel, so the C library can read clock state without entering kernel mode.

## Tracing one crossing: a blocking read()

The pieces above are easiest to see in motion by following one ordinary operation: Process A calls `read(fd, buf, 4096)` to read 4 KiB from a file on disk that is not yet cached in RAM. What looks like one synchronous function call in C actually crosses the hardware boundary several times and lets another process use the CPU while the disk works.

![Eight-step timeline across the CPU privilege boundary tracing a blocking read() from disk. Step 1: Process A calls read() in user mode via libc. Step 2: syscall or svc traps into kernel mode. Step 3: VFS checks permissions and misses the page cache. Step 4: the block driver starts a DMA disk read, puts Process A to sleep, and schedules Process B. Step 5: Process B runs in user mode on the CPU while the disk DMA is in flight. Step 6: the disk raises a hardware interrupt (IRQ), preempting Process B into kernel mode. Step 7: the kernel copies the read bytes into Process A buffer and executes sysret or eret. Step 8: Process A resumes in user mode with the bytes ready in its buffer.](mode-switch.svg)

1. Process A calls `read()` in user mode. The C library wrapper places the Linux `read` system-call number (`0` on x86-64, `63` on ARM64) and its arguments (`fd`, buffer pointer, byte count) into the registers expected by the kernel ABI and executes `syscall` (or `svc #0`).
2. The CPU traps into kernel mode. Hardware saves Process A's return address and processor state, raises the privilege level to Ring 0 (or EL1), and jumps to the kernel's system-call entry point, where execution moves onto Process A's kernel stack (ARM64 switches the stack pointer in hardware; x86-64 switches it in the first kernel entry instructions).
3. The Virtual Filesystem inspects `fd`. The kernel verifies that `fd` refers to an open file readable by Process A, translates the file offset into filesystem blocks, and checks the in-RAM page cache. Because the requested blocks are not cached yet, the call cannot finish immediately.
4. The block driver starts disk I/O and puts Process A to sleep. The storage driver programs the disk controller to transfer the blocks into kernel RAM via DMA, marks Process A as sleeping (typically uninterruptible sleep while waiting on disk I/O), and calls the scheduler to pick another runnable task—Process B.
5. Process B runs in user mode. The kernel performs a context switch to Process B's registers and page tables and drops back to user mode. While the disk spends tens of microseconds to milliseconds fetching data, the CPU does useful work instead of spinning idle.
6. The disk finishes and raises a hardware interrupt. When DMA completes, the storage controller asserts an IRQ. The CPU preempts Process B, switches back into kernel mode, runs the driver's interrupt handler, and marks Process A runnable again.
7. The kernel copies the bytes and returns to user mode. Once the scheduler picks Process A, the kernel copies the 4 KiB from the page cache into Process A's user-space `buf`, writes the return value (`4096`) into the return register, and executes `sysret` (or `eret`) to drop back to user mode.
8. Process A resumes right after `read()`. From Process A's point of view, `read()` simply returned `4096` and filled `buf`—it has no direct indication that it slept, that Process B ran on the same core, or that a hardware interrupt woke it up.

If the file blocks are already sitting in the kernel's page cache, steps 4 through 6 disappear: the kernel copies the bytes directly from RAM into `buf` and returns without touching the disk or scheduling another process.

## Two views of the same machine

A useful way to keep kernel concepts straight is to hold two perspectives side by side: what one process experiences, and what the kernel actually orchestrates underneath.

![Side-by-side comparison of the process view and the kernel view of the same running machine. On the left, Process A sees a continuous private CPU stream, a private contiguous virtual address space (code, heap, gap, stack), and simple file paths and descriptors like /etc/hostname and fd 3. On the right, the kernel multiplexes physical hardware: CPU cores alternate rapidly between processes A, B, and C with kernel and interrupt stops; physical RAM holds scattered page frames belonging to A, B, C, the kernel, page cache, and free memory mapped through page tables; and I/O passes through VFS, ext4, page cache, the NVMe driver, and DMA.](views.svg)

From the process view, life is simple and linear. Process A executes one instruction after the next as if it owns the CPU, reads and writes pointers inside a private virtual address space laid out neatly from code and heap up to the stack, and opens files by name like `/etc/hostname`. Process A cannot see where its memory sits in physical DRAM, cannot tell which CPU core it is running on unless it asks, and cannot inspect the memory of Process B.

From the kernel view, the machine is a single global, event-driven system. The kernel itself is not an ordinary user process waiting its turn in a queue; rather, most kernel code executes directly on whichever CPU core just took a system call, page fault, or hardware interrupt (known as process context and interrupt context). Background kernel housekeeping that needs its own schedulable execution—such as reclaiming memory (`kswapd`), running deferred work queues and writeback (`kworker`), or handling deferred network work (`ksoftirqd`)—runs in lightweight kernel threads that live solely in kernel mode with no userspace memory.

## Seeing the boundary in a small program

Even a minimal program that reads a file and prints it to the terminal relies on the kernel for every byte of I/O. The C program below bypasses `stdio` buffering and calls the thin {{< term posix "POSIX" >}} system-call wrappers `open`, `read`, `write`, and `close` directly, using a 4,096-byte buffer matching one memory page:

```c
// readfile.c
#include <fcntl.h>
#include <unistd.h>

int main(int argc, char **argv) {
    if (argc != 2) return 1;

    int fd = open(argv[1], O_RDONLY);
    if (fd < 0) return 1;

    char buf[4096];
    ssize_t n;
    while ((n = read(fd, buf, sizeof(buf))) > 0) {
        ssize_t written = 0;
        while (written < n) {
            ssize_t w = write(STDOUT_FILENO, buf + written, (size_t)(n - written));
            if (w < 0) { close(fd); return 1; }
            written += w;
        }
    }

    close(fd);
    return n < 0 ? 1 : 0;
}
```

Compile it with `cc -Wall -Wextra readfile.c -o readfile` and run `./readfile /etc/hosts`. On a Linux host—such as the Ubuntu VM in [Linux VM with Multipass](/linux/multipass/)—`strace` uses the kernel's `ptrace` interface to intercept and log every system call a process makes:

{{< parts >}}
strace | Intercept and log every system call a process makes and its return value.
-e trace=openat,read,write,close | Filter the log to file-I/O calls so process-startup calls do not drown out the main loop.
./readfile /etc/hostname | Run the compiled binary against a small file on disk.
{{< /parts >}}

Tracing `./readfile /etc/hostname` reveals three details that connect the C source to the kernel underneath. First, even though the C code calls `open()`, modern `glibc` invokes the `openat` system call (the newer kernel entry point that also supports relative directory descriptors and is the only open call on ARM64). Second, the trace shows extra `openat`, `read`, and `close` calls before `main()` even runs, because the dynamic linker loads shared libraries (such as `libc.so.6` on glibc systems) from disk in userspace before jumping to `main()`. Third, for `/etc/hostname` itself, `read()` is called twice: the first call returns the hostname bytes and hands them to `write(1, ...)`, and the second `read()` returns `0` to signal end-of-file before `close()` runs (dropping `-e` also reveals the surrounding `execve`, `mmap`, and final `exit_group(0)` calls).

## Monolithic design and runtime extensibility

As [History of Unix and Linux](/linux/history/) recounts in the 1992 Tanenbaum–Torvalds debate, Linux is a monolithic kernel rather than a {{< term microkernel >}}. Its scheduler, virtual memory manager, filesystems, networking stack, and device drivers all share one kernel address space in Ring 0 (or EL1). Calling from the VFS into the page cache or a block driver is a direct C function call rather than an inter-process message across address spaces, which keeps system-call and I/O overhead low. The tradeoff is blast radius: an unchecked pointer bug in a device driver runs with full kernel privileges and can crash the entire machine (a kernel panic), which is why Linux 6.1 introduced optional Rust support for writing memory-safe drivers.

Monolithic does not mean rigid or statically frozen at compile time. Linux stays extensible through two complementary mechanisms:

- Loadable kernel modules (`.ko` files): compiled kernel code—most often device drivers or filesystems—that `root` (or a process holding `CAP_SYS_MODULE`) can load into or unload from a running kernel without rebooting.
- Extended BPF (eBPF): small bytecode programs loaded from userspace that an in-kernel verifier statically checks for memory bounds and termination before attaching them to network hooks, tracepoints, or security events. A program that fails those checks is rejected at load time instead of crashing the kernel.

References: [intro(2)](https://man7.org/linux/man-pages/man2/intro.2.html), [syscalls(2)](https://man7.org/linux/man-pages/man2/syscalls.2.html), [open(2)](https://man7.org/linux/man-pages/man2/open.2.html), [read(2)](https://man7.org/linux/man-pages/man2/read.2.html), [vdso(7)](https://man7.org/linux/man-pages/man7/vdso.7.html), [proc(5)](https://man7.org/linux/man-pages/man5/proc.5.html), [capabilities(7)](https://man7.org/linux/man-pages/man7/capabilities.7.html), [namespaces(7)](https://man7.org/linux/man-pages/man7/namespaces.7.html), [cgroups(7)](https://man7.org/linux/man-pages/man7/cgroups.7.html), [Linux Kernel Documentation](https://docs.kernel.org/), [Intel 64 and IA-32 Architectures Software Developer's Manual](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html), [Arm Architecture Reference Manual for A-profile architecture](https://developer.arm.com/documentation/ddi0487/latest/)

+++
title = 'A local Linux VM on macOS with Multipass'
linkTitle = 'Linux VM with Multipass'
date = '2026-12-15T16:41:00Z'
weight = 2
+++

macOS is a Unix operating system, not Linux: its {{< term kernel >}} is XNU rather than the Linux kernel. Portable {{< term posix "POSIX" >}} interfaces work on macOS, but Linux-specific {{< term system-call "system calls" >}} and kernel interfaces—such as `epoll`, `futex`, `inotify`, `/proc`, `/sys`, [Linux namespaces](/k8s/container/namespace/), and [cgroups](/k8s/container/cgroups/)—require a real Linux kernel. Instead of dual-booting a laptop or paying for a cloud server, Multipass launches a local Ubuntu virtual machine with its own kernel, {{< term ip-address >}}, and SSH server in one command.

This note compares the four common ways to run Linux on macOS, walks through building a permanent Ubuntu lab with Multipass, and connects it over SSH and VS Code Remote SSH.

## Four ways to run Linux on macOS

Every tool that runs Linux on macOS puts a Linux kernel inside a {{< term hypervisor >}}. The architectural split is whether instances share one Linux kernel or each get an independent VM and kernel of their own.

![Four 3-layer stacks in a 2x2 grid comparing Linux tools on macOS. Docker: App containers (minimal image) on 1 shared Linux kernel (hidden VM) on macOS (XNU). OrbStack: Full Linux distros and containers on 1 shared Linux kernel (lightweight VM) on macOS (XNU). Multipass: Ubuntu userspace (systemd, cloud-init) on its own Linux kernel (1 VM per instance) on macOS (XNU). UTM: Any OS or custom ISO on its own kernel, bootloader, and virtual devices on macOS (XNU).](stack.svg)

| Capability | Docker | OrbStack | Multipass | UTM |
| --- | --- | --- | --- | --- |
| Mental model | Isolated process environment | Mac-native Linux terminal | Local Ubuntu cloud server | Customizable virtual computer |
| Full Linux userspace (`systemd`) | Minimal image | Yes | Yes | Yes |
| Independent kernel per instance | No (shared) | No (shared) | Yes | Yes |
| Boot and shutdown experiments | Limited | Limited | Yes | Yes |
| Custom kernel or bootloader | No | Restricted | Possible | Yes |
| Arbitrary OS / virtual hardware | No | Linux distros | Ubuntu-focused | Extensive |
| Setup effort | Low | Low | Low | Medium |

For Linux systems programming—tracing system calls, inspecting `/proc`, and experimenting with `fork`, `exec`, signals, `mmap`, `epoll`, sockets, namespaces, and kernel modules—Multipass sits in the middle ground. Each instance has an independent Linux kernel and boot cycle without managing ISO installers or a desktop environment. When experimenting with custom bootloaders, device drivers, or non-Linux operating systems, UTM exposes the underlying virtual hardware directly.

## Setting up an Ubuntu lab

On macOS, Multipass runs each VM on a local hypervisor backend (QEMU with Hypervisor.framework acceleration by default, or Apple's Virtualization framework via `multipass set local.driver=applevz`) and initializes it on first boot with {{< term cloud-init >}}. Creating a permanent headless Ubuntu 24.04 LTS lab takes four steps across the macOS host and the guest VM.

![Two-stage setup flow. On macOS: 1. Install Multipass (brew install --cask multipass), 2. Launch Ubuntu VM (4 CPUs, 8 GB RAM, 50 GB disk). An arrow labeled multipass shell linux-lab leads to Inside Ubuntu (linux-lab): 3. Install toolchain (gcc, gdb, strace, manpages), 4. Compile and trace (gcc + strace ./hello).](setup.svg)

1. Install Multipass on macOS:

{{< parts >}}
brew install --cask multipass | Install Multipass via Homebrew Cask, including the CLI and background daemon (`multipassd`).
{{< /parts >}}

2. Launch an Ubuntu 24.04 LTS instance sized for a permanent lab (passing `--cloud-init` can also pre-seed SSH keys and packages on first boot):

{{< parts >}}
multipass launch 24.04 | Download and boot the Ubuntu 24.04 LTS cloud image (ARM64 on Apple silicon).
--name linux-lab | Name the VM instance instead of generating a random name.
--cpus 4 | Allocate 4 virtual CPU cores (default is 1).
--memory 8G | Allocate 8 GiB of RAM (default is 1 GiB).
--disk 50G | Allocate a 50 GiB virtual disk (default is 5 GiB).
{{< /parts >}}

3. Open a shell inside the VM and install the C toolchain, debuggers, tracers, and Linux manual pages:

{{< parts >}}
multipass shell | Open an interactive shell inside the running VM as the `ubuntu` user.
linux-lab | The instance name created in step 2.
{{< /parts >}}

Inside Ubuntu, update the package index and install the core systems tools:

```bash
sudo apt update
sudo apt install -y build-essential gdb strace ltrace man-db manpages-dev git curl
```

| Package | Role |
| --- | --- |
| `build-essential` | `gcc`, `g++`, `make`, and standard C headers (`libc6-dev`). |
| `gdb` | Source-level debugger for C and other compiled binaries. |
| `strace` | Traces every Linux system call a process makes, with arguments and return values. |
| `ltrace` | Traces dynamic library calls made by a process. |
| `man-db`, `manpages-dev` | Offline Linux manual pages, including section 2 (system calls like `man 2 open`) and section 7 (overviews like `man 7 signal`). |

4. Compile a minimal C program calling `write(2)` directly and trace it with `strace` to confirm the Linux kernel and toolchain work end to end:

```c
#include <unistd.h>

int main(void) {
    write(STDOUT_FILENO, "Hello Linux\n", 12);
    return 0;
}
```

Compile with warnings and debug symbols enabled, run the binary, and inspect its system calls:

{{< parts >}}
gcc | Invoke the GNU C compiler.
-Wall -Wextra | Enable standard and extra compiler warnings.
-g | Embed DWARF debug symbols for `gdb`.
hello.c -o hello | Compile `hello.c` into the executable `hello`.
{{< /parts >}}

Running `strace ./hello` prints the full sequence of Linux system calls from `execve` through dynamic linker setup (`mmap`, `openat`), the `write(1, "Hello Linux\n", 12)` call, and `exit_group(0)`.

> [!NOTE] ARM64 Linux syscalls in strace
> On Apple silicon Macs, the VM runs ARM64 (`aarch64`) Linux natively. POSIX and C library interfaces behave identically to x86_64, but ARM64 Linux omits legacy system calls such as `open`, `stat`, `fork`, and `poll`. Under `strace`, C wrappers like `open()` and `fork()` therefore appear as their modern replacements (`openat`, `newfstatat`, `clone`, and `ppoll`).

## Daily VM management

Multipass instances keep their virtual disk across stops and restarts, so stopping a VM frees host RAM and CPU without losing files.

| Command (on macOS) | Action |
| --- | --- |
| `multipass list` | Show all VMs, their state, IPv4 addresses, and images. |
| `multipass info linux-lab` | Show CPU, memory, disk usage, mounts, and release details. |
| `multipass shell linux-lab` | Open an interactive shell as `ubuntu`. |
| `multipass stop linux-lab` | Gracefully shut down the VM (preserves disk state). |
| `multipass start linux-lab` | Boot a stopped or suspended VM. |
| `multipass suspend linux-lab` | Pause the VM and save its memory state to disk. |
| `multipass restart linux-lab` | Reboot the VM. |

CPU, memory, and disk allocations can be resized later while the instance is stopped using `multipass set local.linux-lab.cpus=…`, `.memory=…`, and `.disk=…`. Disk size can only increase, and Ubuntu expands the root filesystem automatically on the next boot (unless the disk was already completely full, in which case `parted` and `resize2fs` extend it manually).

## Connecting over SSH and Remote SSH

Each Multipass VM gets a private IPv4 address on macOS's local virtual network (typically `192.168.64.x`) and runs an OpenSSH server on {{< term port >}} 22. A macOS terminal or VS Code (via Remote - SSH) can connect directly to the VM like a remote cloud server, while compilation, debugging, and tracing stay inside Ubuntu.

![macOS host on the left holds Terminal or VS Code UI and ~/.ssh/config (Host linux-lab). An arrow labeled SSH (port 22) connects to Ubuntu VM (linux-lab, 192.168.64.x) on the right, which runs sshd and VS Code Server (authorized_keys) over a native Linux filesystem holding ~/projects, gcc, gdb, and strace.](ssh.svg)

1. Copy an existing macOS SSH public key into the VM's `authorized_keys`:

{{< parts >}}
multipass exec linux-lab -- | Run a command inside `linux-lab`, forwarding standard input from macOS.
tee -a /home/ubuntu/.ssh/authorized_keys | Append the key so `sshd` accepts key-based logins for the `ubuntu` user.
< ~/.ssh/id_ed25519.pub | Redirect your existing macOS SSH public key into standard input.
{{< /parts >}}

2. Read the VM's current IPv4 address from `multipass list`. Because DHCP assigns `192.168.64.x` dynamically, the address can change after a macOS reboot (requiring an update to `HostName`, unless `linux-lab.local` resolves via mDNS).
3. Add a host entry to `~/.ssh/config` on macOS (without affecting existing GitHub or cloud SSH entries):

```sshconfig
Host linux-lab
    HostName 192.168.64.3
    User ubuntu
    IdentityFile ~/.ssh/id_ed25519
```

4. Test the connection with `ssh linux-lab`. In VS Code, run `Remote-SSH: Connect to Host…`, choose `linux-lab`, and open `/home/ubuntu/projects`; VS Code installs its remote server inside the VM automatically on first connection.

> [!WARNING] Keep source files on the VM's native filesystem
> Multipass can mount macOS folders into a VM (`multipass mount`), but storing systems-programming files directly on Ubuntu's ext4 filesystem avoids host-mount quirks around case sensitivity, file permissions, hard links, and `inotify` events.

References: [Multipass documentation](https://documentation.ubuntu.com/multipass/), [Modify an instance (Multipass docs)](https://documentation.ubuntu.com/multipass/latest/how-to-guides/manage-instances/modify-an-instance/), [OrbStack Linux machines](https://docs.orbstack.dev/machines/), [UTM documentation](https://docs.getutm.app/), [Apple Virtualization framework](https://developer.apple.com/documentation/virtualization), [Linux man-pages project](https://www.kernel.org/doc/man-pages/), [Visual Studio Code Remote - SSH](https://code.visualstudio.com/docs/remote/ssh)

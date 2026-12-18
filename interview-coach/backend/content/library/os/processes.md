---
title: "Processes"
area: os
order: 1
skills: [os]
summary: "A running program with its own address space, state and resources."
related:
  - {kind: interview, ref: technical, label: Technical mock interview}
self_check:
  - q: "What is stored in a process control block (PCB)?"
    a: "Process id, state, program counter and saved registers, scheduling information, memory-management information (page tables), open files and accounting data."
  - q: "What is a zombie process?"
    a: "A process that has finished but whose entry remains in the process table because its parent has not yet read its exit status with wait()."
---
## Overview
A *program* is a file on disk; a **process** is that program in execution, together with its memory, registers, open files and kernel bookkeeping. Each process believes it owns the machine because the OS gives it a private virtual address space.

## Explanation
- **Memory layout**: text (code), data/BSS (globals), heap (dynamic allocation, grows up), stack (calls and locals, grows down).
- **States**: new, ready, running, waiting (blocked on I/O or an event), terminated. The scheduler moves processes between ready and running; I/O completion moves waiting to ready.
- **PCB**: the kernel structure that stores everything needed to pause and later resume a process; saving and restoring it is a **context switch**, which is pure overhead.
- **Creation**: on Unix, `fork()` clones the process and `exec()` replaces the clone's program. Copy-on-write makes fork cheap.
- **Inter-process communication (IPC)**: pipes, message queues, shared memory, sockets, signals. Shared memory is fastest but needs synchronisation.

## Example
```c
pid_t pid = fork();
if (pid == 0) { execlp("ls", "ls", "-l", NULL); }   // child runs ls
else          { wait(NULL); }                       // parent waits, reaping the child
```
After `fork`, the call returns 0 in the child and the child's pid in the parent.

## Common interview question
"What happens during a context switch and why is it expensive?" Save registers and PCB of the old process, load those of the new one, switch address space (TLB flush or tagged entries), and lose warm CPU caches.

## Common mistake
Saying fork() copies all memory immediately. Modern kernels share pages copy-on-write and copy only pages that are written.

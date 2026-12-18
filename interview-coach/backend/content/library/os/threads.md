---
title: "Threads"
area: os
order: 2
skills: [os]
summary: "Lightweight units of execution that share a process's memory."
related:
  - {kind: library, ref: os/synchronization, label: Synchronization}
self_check:
  - q: "What do threads of the same process share, and what is private to each?"
    a: "They share code, heap, globals and open files. Each has its own stack, registers and program counter (and thread-local storage)."
  - q: "Why is a thread context switch cheaper than a process switch?"
    a: "Threads share the address space, so there is no page-table switch or full TLB flush; only registers and stack pointer change."
---
## Overview
A thread is the unit the CPU scheduler runs. A process starts with one thread and can create more; they run concurrently (interleaved on one core) or in parallel (on several cores).

## Explanation
- **Why threads**: overlap I/O waits with computation, use multiple cores, and keep a UI responsive.
- **Shared memory** makes communication cheap but creates **race conditions**: two threads updating the same variable can lose updates unless protected by locks or atomics.
- **Models**: kernel-level threads are scheduled by the OS and can block independently; user-level threads are managed by a library and are cheaper, but a blocking call can stall all of them; many runtimes map M user threads onto N kernel threads.
- **Thread pool**: reuse a fixed set of worker threads instead of creating one per task; this bounds resource use.
- **Concurrency vs parallelism**: concurrency is about structuring independent tasks; parallelism is about executing at the same instant on multiple cores. Python's CPython interpreter has a global interpreter lock so CPU-bound threads do not run Python bytecode in parallel (use processes), though I/O-bound threads still help.

## Example
```python
import threading
count = 0
lock = threading.Lock()
def work():
    global count
    for _ in range(100_000):
        with lock:            # without the lock, count += 1 can lose updates
            count += 1
```

## Common interview question
"Process vs thread?" A process has an isolated address space and heavier creation/switch costs; threads share memory so they are cheaper but one faulty thread can corrupt or crash the whole process.

## Common mistake
Assuming `count += 1` is atomic. It is a read, an add and a write; another thread can interleave between them.

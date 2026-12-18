---
title: "Deadlocks"
area: os
order: 4
skills: [os]
summary: "Circular waiting for resources; the four conditions and how to prevent, avoid or detect them."
related:
  - {kind: library, ref: os/synchronization, label: Synchronization}
self_check:
  - q: "List the four necessary conditions for deadlock (Coffman conditions)."
    a: "Mutual exclusion, hold and wait, no preemption, and circular wait. All four must hold simultaneously."
  - q: "What is the simplest practical way to prevent deadlock among locks?"
    a: "Impose a global ordering on locks and always acquire them in that order, which breaks circular wait."
---
## Overview
A deadlock is a set of processes or threads each waiting for a resource held by another in the set, so none can proceed.

## Explanation
All four conditions must hold:
1. **Mutual exclusion**: a resource is held by one at a time.
2. **Hold and wait**: a holder requests more while keeping what it has.
3. **No preemption**: resources cannot be forcibly taken.
4. **Circular wait**: a cycle of waits exists.

Strategies:
- **Prevention**: break one condition (lock ordering for circular wait; acquire everything at once for hold-and-wait; use timeouts/try-lock to allow backing off).
- **Avoidance**: grant a request only if the system stays in a *safe state*, for example the **Banker's algorithm**, which needs maximum demands in advance.
- **Detection and recovery**: build a wait-for graph, find cycles, then abort or roll back a victim.
- **Ignore** (the "ostrich" approach): most general-purpose OSes leave it to the application because the others are costly.
Related but different problems: **livelock** (threads keep reacting without progress) and **starvation** (one thread never gets the resource).

## Example
Thread A locks `m1` then `m2`; thread B locks `m2` then `m1`. If each gets its first lock, both wait forever. Fix: both lock `m1` then `m2`.

## Common interview question
"How would you debug a deadlock in production?" Take thread dumps, look for threads blocked on locks held by each other, then enforce lock ordering or reduce lock scope.

## Common mistake
Confusing deadlock with starvation. In deadlock no process in the cycle can ever progress; in starvation the system progresses but one process is repeatedly passed over.

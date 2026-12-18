---
title: "Synchronization"
area: os
order: 7
skills: [os]
summary: "Race conditions, critical sections, mutexes, semaphores and classic problems."
related:
  - {kind: library, ref: os/deadlocks, label: Deadlocks}
self_check:
  - q: "What is the difference between a mutex and a semaphore?"
    a: "A mutex is a lock owned by the thread that locked it, used for mutual exclusion. A counting semaphore is a counter permitting up to N holders and can be signalled by a different thread, so it also coordinates ordering between threads."
  - q: "What three properties must a critical-section solution provide?"
    a: "Mutual exclusion, progress (a decision to enter is not postponed indefinitely), and bounded waiting (no starvation)."
---
## Overview
When threads share data, the result can depend on the interleaving of operations: a **race condition**. The code that touches shared data is a **critical section**, and synchronisation primitives ensure only one thread executes it at a time (or enforce an order).

## Explanation
- **Atomic operations** (compare-and-swap) are hardware-level indivisible updates; locks are built on them. Spinning wastes CPU but avoids sleeping for very short sections.
- **Mutex**: lock/unlock around the critical section; the owner must unlock it.
- **Semaphore**: `wait` (decrement, block at zero) and `signal` (increment). Binary semaphores resemble mutexes; counting semaphores model pools of resources.
- **Condition variables** let a thread sleep until a predicate becomes true; always re-check the predicate in a loop because wake-ups can be spurious.
- **Monitors** bundle data, lock and condition variables (Java `synchronized`/`wait`/`notify`).
- **Classic problems**: producer-consumer (bounded buffer: semaphores for empty slots, full slots and a mutex), readers-writers, and dining philosophers (deadlock risk when everyone grabs the left fork first).
- **Hazards**: deadlock, priority inversion (a low-priority holder blocks a high-priority waiter), and lock contention.

## Example
```python
import threading, queue
q = queue.Queue(maxsize=10)   # blocking put/get implements a safe bounded buffer
def producer(): [q.put(i) for i in range(100)]
def consumer(): [q.get() for _ in range(100)]
```

## Common interview question
"Implement a thread-safe counter / bounded buffer." Show the unsafe version, identify the race, then protect it and explain what the lock covers.

## Common mistake
Locking too little (the race remains) or too much (serialising the program); also locking different mutexes inconsistently, which invites deadlock.

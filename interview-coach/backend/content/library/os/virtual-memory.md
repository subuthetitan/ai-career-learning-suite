---
title: "Virtual Memory"
area: os
order: 5
skills: [os]
summary: "Giving each process a large private address space backed by RAM and disk."
related:
  - {kind: library, ref: os/paging, label: Paging}
self_check:
  - q: "What is thrashing?"
    a: "The system spends most of its time swapping pages in and out because the combined working sets of running processes exceed physical memory, so useful work collapses."
  - q: "What does the OS do on a page fault?"
    a: "The CPU traps to the kernel, which checks the access is legal, finds a free frame (evicting a page if needed), reads the page from disk, updates the page table, and restarts the instruction."
---
## Overview
Virtual memory separates the addresses a program uses (virtual) from the physical RAM locations. It provides isolation, a large address space, and lets only the actively used parts of a program live in RAM.

## Explanation
- **Address translation**: the MMU maps virtual page numbers to physical frames using page tables; the **TLB** caches recent translations.
- **Demand paging**: pages are loaded only when first touched. A reference to a page not in memory raises a **page fault**.
- **Replacement**: when no frame is free the OS evicts a page. FIFO is simple but can show Belady's anomaly; LRU approximates the best (OPT) policy using recent history, often via a clock (second chance) approximation.
- **Working set**: the pages a process actively uses. If memory is smaller than the sum of working sets, the system **thrashes**.
- **Protection**: permission bits (read/write/execute) per page, enabling shared libraries, copy-on-write and guard pages.
- **Effective access time** = (1 - p) x memory time + p x fault service time; even tiny fault rates hurt because disk is about 10^5 times slower than RAM.

## Example
With a memory access of 100 ns, a fault service time of 8 ms and fault probability 0.001, the effective access time is roughly 0.999 x 100 ns + 0.001 x 8,000,000 ns, about 8,100 ns: an 80x slowdown from a 0.1 percent fault rate.

## Common interview question
"Why do we need virtual memory?" Isolation between processes, programs larger than RAM, simpler linking and loading, and flexible sharing.

## Common mistake
Equating virtual memory with swap space. Swap is one mechanism it uses; the essential idea is the address indirection.

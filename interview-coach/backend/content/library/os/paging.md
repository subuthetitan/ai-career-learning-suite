---
title: "Paging and Segmentation"
area: os
order: 6
skills: [os]
summary: "Fixed-size pages, page tables, the TLB, and multi-level tables."
related:
  - {kind: library, ref: os/virtual-memory, label: Virtual memory}
self_check:
  - q: "A system has 4 KB pages. How is a 32-bit virtual address split?"
    a: "12 bits of offset (4 KB = 2^12) and 20 bits of page number, so 2^20 pages."
  - q: "Why use multi-level page tables?"
    a: "A single flat table for a huge address space wastes memory. Multi-level tables only allocate sub-tables for regions actually in use."
---
## Overview
Paging divides virtual memory into fixed-size **pages** and physical memory into same-size **frames**. Any page can occupy any frame, which removes external fragmentation.

## Explanation
- **Translation**: virtual address = (page number, offset). The page table maps the page number to a frame number; physical address = frame x page size + offset.
- **Page table entry**: frame number plus valid, dirty, referenced and protection bits.
- **TLB**: a small associative cache of translations. Effective access time = hit ratio x (TLB + memory) + miss ratio x (TLB + page-table walk + memory).
- **Multi-level and inverted tables** reduce page-table memory for big address spaces.
- **Internal fragmentation**: the last page of a region is only partly used (on average half a page wasted per region).
- **Segmentation** divides memory by logical units (code, stack, heap) with variable sizes; it matches the programmer's view but suffers external fragmentation. Modern systems mostly use paging, sometimes with segments layered on top.

## Example
Page size 4 KB, virtual address 0x00403A10. Offset is the low 12 bits (0xA10), page number is 0x00403. If the page table maps page 0x403 to frame 0x1F, the physical address is 0x1F000 + 0xA10 = 0x1FA10.

## Common interview question
"What is the cost of a TLB miss and how do you reduce it?" It requires walking the page table in memory; larger pages (huge pages), better locality and larger or multi-level TLBs reduce misses.

## Common mistake
Forgetting that the offset is unchanged by translation, and mixing up page (virtual) and frame (physical).

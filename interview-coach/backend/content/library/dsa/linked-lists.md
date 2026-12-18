---
title: "Linked Lists"
area: dsa
order: 3
skills: [ds-linked-lists]
summary: "Nodes joined by pointers; cheap splicing, no random access, and the pointer techniques interviewers love."
related:
  - {kind: coding, ref: ds-linked-lists, label: Linked list problems}
self_check:
  - q: "How do you detect a cycle in a singly linked list using O(1) extra space?"
    a: "Floyd's tortoise and hare: move one pointer one step and another two steps per iteration. If there is a cycle they eventually meet; if the fast pointer reaches null there is none."
  - q: "Why is accessing the k-th element O(k) in a linked list?"
    a: "There are no contiguous addresses to compute from; you must follow k next pointers from the head."
---
## Overview
A linked list is a chain of nodes, each holding a value and a reference to the next node (and, in a doubly linked list, the previous one). Insert or delete after a node you already hold is O(1); finding a node by position or value is O(n).

## Explanation
- Keep a reference to the **head**; losing it loses the list.
- A **dummy (sentinel) head node** removes special cases when the real head changes (deleting the first node, merging lists).
- **Reversal** rewires `next` pointers using three references (`prev`, `cur`, `next`) in one pass, O(n) time, O(1) space.
- **Fast/slow pointers** find the middle (when fast ends, slow is halfway), detect cycles, and find the k-th node from the end with a k-step lead.
- Compared to arrays: no resizing and cheap middle splicing, but poor cache locality and extra memory per node for the pointer.

## Example
```python
def reverse(head):
    prev = None
    while head:
        nxt = head.next      # save the rest
        head.next = prev     # flip the pointer
        prev, head = head, nxt
    return prev
```

## Common interview question
"Merge two sorted linked lists." Use a dummy node and a tail pointer, repeatedly attach the smaller head; mention it is O(n+m) time and O(1) extra space, and that the recursive version uses O(n+m) stack.

## Common mistake
Overwriting `head.next` before saving the original next node (breaking the list), and dereferencing `None` when the list is empty or has one node. Draw three nodes and trace each pointer assignment.

---
title: "Trees and Binary Search Trees"
area: dsa
order: 4
skills: [ds-trees, algo-recursion-backtracking]
summary: "Hierarchical data, traversals, and why balance matters for search."
related:
  - {kind: coding, ref: ds-trees, label: Tree problems}
self_check:
  - q: "What does an in-order traversal of a binary search tree produce?"
    a: "The keys in sorted ascending order, because it visits left subtree, node, then right subtree and the BST property orders those."
  - q: "Why can a BST degrade to O(n) lookup?"
    a: "Inserting already-sorted keys creates a chain (every node has one child), so height is n. Self-balancing trees such as AVL or red-black keep height O(log n)."
---
## Overview
A tree is a connected acyclic structure with a root and nodes that have children. A **binary tree** has at most two children per node. A **binary search tree (BST)** additionally keeps every key in the left subtree smaller and every key in the right subtree larger than the node's key.

## Explanation
- **Depth-first traversals**: pre-order (node, left, right), in-order (left, node, right), post-order (left, right, node). Recursion is natural; an explicit stack gives an iterative version.
- **Breadth-first (level order)** uses a queue and handles "by level" questions.
- **Height** governs cost: search, insert and delete are O(h). Balanced trees keep h near log2 n.
- **Heaps** are complete binary trees stored in arrays that give O(log n) insert and O(1) peek of the minimum or maximum, used for priority queues.
- **Tries** index strings character by character, giving prefix lookups proportional to word length.

## Example
```python
def height(node):
    if node is None:
        return 0
    return 1 + max(height(node.left), height(node.right))   # O(n) time, O(h) stack
```
Validating a BST requires passing allowed `(low, high)` bounds down the recursion; comparing only a node with its immediate children is not enough.

## Common interview question
"Find the lowest common ancestor of two nodes." In a BST, walk down: if both keys are smaller go left, if both larger go right, otherwise the current node is the answer. In a general binary tree use post-order recursion.

## Common mistake
Checking the BST property only locally (parent vs child) rather than against all ancestors, and forgetting that recursion depth equals tree height, which can overflow the stack on a skewed tree.

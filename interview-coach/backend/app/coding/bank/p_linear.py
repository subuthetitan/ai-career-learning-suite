"""Linked lists and binary search."""
def _ri(r, n, lo, hi): return [r.randint(lo, hi) for _ in range(n)]
def _sorted(r, n, lo=-20, hi=20): return sorted(_ri(r, n, lo, hi))

def _cyc(r, n):
    vals = _ri(r, n, -9, 9)
    return [{"values": vals, "pos": r.randint(-1, n - 1) if n else -1}]

def _drop(r, n):
    a = _ri(r, n, 0, 50)
    return [a, r.randint(1, n)]

def _rotated(r, n):
    a = sorted(r.sample(range(-100, 100), n))
    k = r.randint(0, n - 1)
    a = a[k:] + a[:k]
    return [a, r.choice(a) if r.random() < 0.6 else r.randint(-110, 110)]

def _belt(r, n):
    w = _ri(r, n, 1, 30)
    return [w, r.randint(1, n)]

PROBLEMS = [
 dict(
  id="reverse-chain", title="Reverse the Chain", difficulty=1, tags=["linked-lists", "pointers"], skills=["ds-linked-lists"],
  fn="reverse_chain", params=[("head", "ListNode")], ret="ListNode",
  statement="A train-yard system stores wagons as a singly linked list, each node holding the wagon number (`val`) and a link to the next wagon (`next`). "
            "Reverse the order of the wagons and return the new head. (Tests display lists as arrays; your function receives a real `ListNode` chain.)",
  constraints=["0 <= number of nodes <= 5000", "-1000 <= val <= 1000"],
  examples=[([[1, 2, 3, 4]], [4, 3, 2, 1], ""), ([[]], [], "Empty list stays empty.")],
  hints=["Each node currently points forward. You want each node to point backward instead.",
         "Walk the list with three references: previous, current, and the saved next node.",
         "Loop: `nxt = cur.next; cur.next = prev; prev = cur; cur = nxt`. When `cur` is None, `prev` is the new head."],
  explanation="Iterative pointer reversal is O(n) time and O(1) space. Saving `next` before overwriting the link is essential; a recursive version works but uses O(n) stack.",
  time="O(n)", space="O(1)",
  ref="""
def reverse_chain(head):
    prev = None
    cur = head
    while cur:
        nxt = cur.next
        cur.next = prev
        prev = cur
        cur = nxt
    return prev
""",
  brute="""
def reverse_chain(head):
    vals = []
    n = head
    while n:
        vals.append(n.val)
        n = n.next
    new = None
    for v in vals:
        new = ListNode(v, new)
    return new
""",
  public=[([[1, 2, 3, 4]], [4, 3, 2, 1]), ([[]], []), ([[7]], [7])],
  edge=[("two nodes", [[1, 2]]), ("duplicates", [[5, 5, 5]]), ("negative values", [[-1, 0, -2]])],
  gen=lambda r: [_ri(r, r.randint(0, 12), -9, 9)], big=lambda r: [_ri(r, 5000, -1000, 1000)]),

 dict(
  id="merge-sorted-chains", title="Merge Two Sorted Chains", difficulty=1, tags=["linked-lists", "two-pointers"], skills=["ds-linked-lists", "algo-two-pointers"],
  fn="merge_sorted_chains", params=[("a", "ListNode"), ("b", "ListNode")], ret="ListNode",
  statement="Two shipping depots each keep their parcels in a linked list sorted by weight (ascending). Merge both lists into **one sorted list** and return its head. "
            "Reuse the existing nodes if you can. If weights tie, nodes from list `a` come first.",
  constraints=["0 <= length of each list <= 5000", "Each list is sorted non-decreasing"],
  examples=[([[1, 3, 5], [2, 3, 6]], [1, 2, 3, 3, 5, 6], ""), ([[], [4]], [4], "")],
  hints=["At each step the smallest remaining element is at the front of one of the two lists.",
         "A dummy head node removes the special case for the first output node.",
         "Compare `a.val <= b.val` (ties favour `a`), attach that node to the tail, advance it, and finally attach whichever list still has nodes."],
  explanation="Linear merge in O(n+m) time and O(1) extra space. The dummy node avoids head special-casing; attaching the leftover list in one step avoids a second loop.",
  time="O(n + m)", space="O(1)",
  ref="""
def merge_sorted_chains(a, b):
    dummy = tail = ListNode()
    while a and b:
        if a.val <= b.val:
            tail.next, a = a, a.next
        else:
            tail.next, b = b, b.next
        tail = tail.next
    tail.next = a or b
    return dummy.next
""",
  brute="""
def merge_sorted_chains(a, b):
    vals = []
    for n in (a, b):
        while n:
            vals.append(n.val)
            n = n.next
    out = None
    for v in sorted(vals, reverse=True):
        out = ListNode(v, out)
    return out
""",
  public=[([[1, 3, 5], [2, 3, 6]], [1, 2, 3, 3, 5, 6]), ([[], [4]], [4]), ([[], []], [])],
  edge=[("one empty", [[1, 2], []]), ("all of a first", [[1, 2], [3, 4]]), ("all equal", [[2, 2], [2, 2]]), ("interleaved", [[1, 4, 7], [2, 5, 8]])],
  gen=lambda r: [_sorted(r, r.randint(0, 8)), _sorted(r, r.randint(0, 8))], big=lambda r: [_sorted(r, 5000, -10**4, 10**4), _sorted(r, 5000, -10**4, 10**4)]),

 dict(
  id="drop-nth-from-end", title="Drop the N-th From the End", difficulty=2, tags=["linked-lists", "two-pointers"], skills=["ds-linked-lists", "algo-two-pointers"],
  fn="drop_nth_from_end", params=[("head", "ListNode"), ("n", "int")], ret="ListNode",
  statement="A playlist is stored as a singly linked list. Remove the song that is **`n`-th from the end** (`n = 1` is the last song) and return the head. "
            "Try to do it in a **single pass** over the list.",
  constraints=["1 <= length <= 5000", "1 <= n <= length"],
  examples=[([[10, 20, 30, 40], 2], [10, 20, 40], ""), ([[5], 1], [], "Removing the only node.")],
  hints=["You do not know the length in advance. Could two references moving at a fixed distance apart find the right node?",
         "Move a `lead` pointer n steps ahead, then move both `lead` and `trail` until lead reaches the last node.",
         "Use a dummy node before the head so deleting the head needs no special case: `trail.next = trail.next.next`."],
  explanation="After the lead is n ahead, when lead stands on the last node, trail stands just before the node to delete. One pass, O(n) time, O(1) space. The dummy node makes head removal uniform.",
  time="O(n)", space="O(1)",
  ref="""
def drop_nth_from_end(head, n):
    dummy = ListNode(0, head)
    lead = trail = dummy
    for _ in range(n):
        lead = lead.next
    while lead.next:
        lead = lead.next
        trail = trail.next
    trail.next = trail.next.next
    return dummy.next
""",
  brute="""
def drop_nth_from_end(head, n):
    vals = []
    x = head
    while x:
        vals.append(x.val)
        x = x.next
    del vals[len(vals) - n]
    out = None
    for v in reversed(vals):
        out = ListNode(v, out)
    return out
""",
  public=[([[10, 20, 30, 40], 2], [10, 20, 40]), ([[5], 1], []), ([[1, 2], 2], [2])],
  edge=[("remove head", [[1, 2, 3], 3]), ("remove tail", [[1, 2, 3], 1]), ("two nodes remove last", [[8, 9], 1])],
  gen=lambda r: _drop(r, r.randint(1, 10)), big=lambda r: _drop(r, 5000)),

 dict(
  id="cycle-entry", title="Where the Loop Begins", difficulty=2, tags=["linked-lists", "two-pointers", "cycle-detection"], skills=["ds-linked-lists", "algo-two-pointers"],
  fn="cycle_entry", params=[("head", "ListCycle")], ret="NodeIndex",
  statement="A faulty conveyor-belt controller stores belt segments in a linked list, but the last segment may accidentally link **back** to an earlier segment, forming a loop. "
            "Return the node where the loop begins, or `None`/`null` if the list ends normally.\n\n"
            "*Test format:* each test is `{\"values\": [...], \"pos\": p}`, where `pos` is the 0-based index that the last node links back to (`-1` for no loop). "
            "Your function receives the real head node; the judge converts the node you return into its index (or `-1` for `None`). Aim for O(1) extra memory.",
  constraints=["0 <= number of nodes <= 10000", "-1 <= pos < number of nodes"],
  examples=[([{"values": [3, 2, 0, -4], "pos": 1}], 1, "The tail links back to the node holding 2."), ([{"values": [1, 2], "pos": -1}], -1, "No loop.")],
  hints=["If a loop exists, a fast pointer (2 steps) will eventually lap a slow pointer (1 step). What does meeting prove?",
         "Phase 1: advance slow/fast until they meet (or fast reaches the end - no loop).",
         "Phase 2: restart one pointer at the head; move both one step at a time. Where they meet again is the loop entry."],
  explanation="Floyd's tortoise-and-hare. Let the distance head->entry be a and entry->meeting point b, loop length L. At meeting, fast has travelled twice slow: 2(a+b)=a+b+kL, "
              "so a = kL - b, meaning a pointer from the head and one from the meeting point converge exactly at the entry. O(n) time, O(1) space; a visited-set solution is O(n) space.",
  time="O(n)", space="O(1)",
  ref="""
def cycle_entry(head):
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            p = head
            while p is not slow:
                p = p.next
                slow = slow.next
            return p
    return None
""",
  brute="""
def cycle_entry(head):
    seen = set()
    n = head
    while n:
        if id(n) in seen:
            return n
        seen.add(id(n))
        n = n.next
    return None
""",
  public=[([{"values": [3, 2, 0, -4], "pos": 1}], 1), ([{"values": [1, 2], "pos": -1}], -1), ([{"values": [1], "pos": 0}], 0)],
  edge=[("empty", [{"values": [], "pos": -1}]), ("loop at head", [{"values": [1, 2, 3], "pos": 0}]), ("loop at last node itself", [{"values": [1, 2, 3], "pos": 2}]),
        ("no loop single", [{"values": [4], "pos": -1}])],
  gen=lambda r: _cyc(r, r.randint(0, 12)), big=lambda r: [{"values": list(range(10000)), "pos": 4321}]),

 dict(
  id="rotated-find", title="Find in a Rotated Catalogue", difficulty=2, tags=["binary-search", "arrays"], skills=["algo-binary-search", "ds-arrays"],
  fn="rotated_find", params=[("nums", "int[]"), ("target", "int")], ret="int",
  statement="A library's shelf IDs were sorted ascending and all distinct, then the list was **rotated** at an unknown pivot "
            "(for example `[4,5,6,7,0,1,2]`). Return the index of `target`, or `-1` if it is absent. Your solution should run in **O(log n)**.",
  constraints=["0 <= len(nums) <= 100000", "All values distinct", "-10^9 <= nums[i], target <= 10^9"],
  examples=[([[4, 5, 6, 7, 0, 1, 2], 0], 4, ""), ([[4, 5, 6, 7, 0, 1, 2], 3], -1, "")],
  hints=["After any split at `mid`, at least one half is still sorted. Which one?",
         "Compare `nums[lo]` with `nums[mid]` to decide which half is sorted, then check whether target lies in that sorted half's range.",
         "If left half sorted and `nums[lo] <= target < nums[mid]` go left else right; symmetric for the right half. Stop with -1 when lo > hi."],
  explanation="Binary search still works because each step discards half the array: the sorted half lets you test membership of target in O(1). O(log n) time.",
  time="O(log n)", space="O(1)",
  ref="""
def rotated_find(nums, target):
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[lo] <= nums[mid]:
            if nums[lo] <= target < nums[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        else:
            if nums[mid] < target <= nums[hi]:
                lo = mid + 1
            else:
                hi = mid - 1
    return -1
""",
  brute="""
def rotated_find(nums, target):
    return nums.index(target) if target in nums else -1
""",
  public=[([[4, 5, 6, 7, 0, 1, 2], 0], 4), ([[4, 5, 6, 7, 0, 1, 2], 3], -1), ([[1], 1], 0)],
  edge=[("empty", [[], 5]), ("not rotated", [[1, 2, 3, 4], 3]), ("two elements rotated", [[3, 1], 1]), ("pivot boundary", [[6, 7, 1, 2, 3, 4, 5], 7]), ("missing", [[2, 3, 4, 0, 1], 9])],
  gen=lambda r: _rotated(r, r.randint(1, 12)),
  big=lambda r: [list(range(50000, 100000)) + list(range(0, 50000)), 49999]),

 dict(
  id="min-belt-capacity", title="Minimum Belt Capacity", difficulty=2, tags=["binary-search", "greedy", "binary-search-on-answer"], skills=["algo-binary-search", "algo-greedy"],
  fn="min_belt_capacity", params=[("weights", "int[]"), ("days", "int")], ret="int",
  statement="A factory must ship packages **in the given order** over `days` days on a conveyor belt with a fixed daily **capacity**. "
            "Each day it loads consecutive packages while the total weight stays within capacity. Every package must ship within `days` days.\n\n"
            "Return the **smallest belt capacity** that makes this possible.",
  constraints=["1 <= days <= len(weights) <= 50000", "1 <= weights[i] <= 500"],
  examples=[([[1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5], 15, "Days: [1..5], [6,7], [8], [9], [10]"), ([[3, 2, 2, 4, 1, 4], 3], 6, "")],
  hints=["The answer lies in a numeric range. What are the smallest and the largest capacities that could possibly work?",
         "Capacity feasibility is monotonic: if C works, any larger C works. That is the signature of binary search on the answer.",
         "Search C in [max(weights), sum(weights)]. For a candidate C, greedily simulate the days (start a new day when the next package would overflow) and compare the day count with `days`."],
  explanation="`feasible(C)` runs in O(n) with a greedy simulation. Binary search over [max, sum] needs O(log(sum)) checks, so O(n log sum) total. The lower bound must be max(weights) so every package fits.",
  time="O(n log S)", space="O(1)",
  ref="""
def min_belt_capacity(weights, days):
    def need(c):
        d, cur = 1, 0
        for w in weights:
            if cur + w > c:
                d += 1
                cur = 0
            cur += w
        return d
    lo, hi = max(weights), sum(weights)
    while lo < hi:
        mid = (lo + hi) // 2
        if need(mid) <= days:
            hi = mid
        else:
            lo = mid + 1
    return lo
""",
  brute="""
def min_belt_capacity(weights, days):
    def need(c):
        d, cur = 1, 0
        for w in weights:
            if cur + w > c:
                d += 1
                cur = 0
            cur += w
        return d
    c = max(weights)
    while need(c) > days:
        c += 1
    return c
""",
  public=[([[1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5], 15), ([[3, 2, 2, 4, 1, 4], 3], 6), ([[1, 2, 3, 1, 1], 4], 3)],
  edge=[("one day", [[4, 4, 4], 1]), ("day per package", [[5, 1, 7], 3]), ("single package", [[9], 1]), ("equal weights", [[2, 2, 2, 2], 2])],
  gen=lambda r: _belt(r, r.randint(1, 12)), big=lambda r: [[r.randint(1, 500) for _ in range(50000)], 7]),

 dict(
  id="insert-slot", title="Find the Insert Slot", difficulty=1, tags=["binary-search", "arrays"], skills=["algo-binary-search", "ds-arrays"],
  fn="insert_slot", params=[("sorted_nums", "int[]"), ("target", "int")], ret="int",
  statement="An appointment book keeps start times sorted ascending (duplicates allowed). Return the **first index** at which `target` could be inserted "
            "while keeping the list sorted - i.e. the index of the first element that is `>= target`, or `len` if every element is smaller. Use binary search.",
  constraints=["0 <= len(sorted_nums) <= 100000", "Sorted non-decreasing"],
  examples=[([[1, 3, 3, 5], 3], 1, "First 3 is at index 1."), ([[1, 3, 5], 4], 2, "")],
  hints=["You are looking for a boundary between 'smaller than target' and 'not smaller than target'.",
         "Use a half-open range `[lo, hi)` with `hi = len`. If `nums[mid] < target` the boundary is right of mid.",
         "`while lo < hi: mid=(lo+hi)//2; if nums[mid] < target: lo=mid+1 else: hi=mid`. Return lo."],
  explanation="This is the classic *lower bound*. Keeping `hi = mid` (not `mid - 1`) when `nums[mid] >= target` preserves the candidate, so duplicates return the first one.",
  time="O(log n)", space="O(1)",
  ref="""
def insert_slot(sorted_nums, target):
    lo, hi = 0, len(sorted_nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo
""",
  brute="""
def insert_slot(sorted_nums, target):
    for i, v in enumerate(sorted_nums):
        if v >= target:
            return i
    return len(sorted_nums)
""",
  public=[([[1, 3, 3, 5], 3], 1), ([[1, 3, 5], 4], 2), ([[1, 2], 9], 2)],
  edge=[("empty", [[], 5]), ("smaller than all", [[4, 5], 1]), ("all duplicates", [[2, 2, 2], 2]), ("larger than all", [[1, 2, 3], 4])],
  gen=lambda r: [_sorted(r, r.randint(0, 14), -6, 6), r.randint(-8, 8)], big=lambda r: [_sorted(r, 100000, -10**6, 10**6), 12345]),
]

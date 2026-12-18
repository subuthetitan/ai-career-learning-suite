"""Two pointers, sliding window, stacks, queues."""
import random

def _ri(r, n, lo, hi): return [r.randint(lo, hi) for _ in range(n)]
def _word(r, n, alpha="abc"): return "".join(r.choice(alpha) for _ in range(n))

def _brackets(r, n):
    pairs = {"(": ")", "[": "]", "{": "}"}
    st, out = [], []
    for _ in range(n):
        if st and r.random() < 0.5:
            out.append(pairs[st.pop()])
        else:
            o = r.choice("([{"); st.append(o); out.append(o)
    while st:
        out.append(pairs[st.pop()])
    s = out
    if s and r.random() < 0.5:
        s[r.randrange(len(s))] = r.choice("()[]{}")
    return ["".join(s)]

def _cover_case(r, n=12):
    return [_word(r, r.randint(0, n), "abc"), _word(r, r.randint(0, 4), "abc")]

def _ferry(r, n, limit):
    return [_ri(r, n, 1, limit), limit]

def _rpn(r, ops):
    toks = [str(r.randint(-9, 9))]
    depth = 1
    for _ in range(ops):
        toks.append(str(r.randint(-9, 9)))
        toks.append(r.choice("+-*"))
    return [toks]

def _rpn_div(r):
    # a b / c + ... with non-zero divisors
    toks = [str(r.randint(-50, 50))]
    for _ in range(r.randint(1, 5)):
        d = r.choice([x for x in range(-9, 10) if x != 0])
        toks += [str(d), "/", str(r.randint(-9, 9)), r.choice("+-*")]
    return [toks]

def _hits(r, n):
    t, out = 0, []
    for _ in range(n):
        t += r.randint(0, 4); out.append(t)
    return [out, r.randint(1, 8)]

PROBLEMS = [
 dict(
  id="ferry-pairs", title="Ferry Pairs", difficulty=2, tags=["two-pointers", "greedy", "sorting"], skills=["algo-two-pointers", "algo-greedy"],
  fn="min_ferries", params=[("weights", "int[]"), ("limit", "int")], ret="int",
  statement="A river ferry can carry **at most two passengers** at a time, as long as their combined weight does not exceed `limit`. "
            "Every passenger individually weighs at most `limit`.\n\nReturn the minimum number of ferry trips needed to carry everyone.",
  constraints=["0 <= len(weights) <= 50000", "1 <= weights[i] <= limit <= 10^9"],
  examples=[([[2, 2, 3, 4, 1], 5], 3, "(4,1), (3,2), (2)"), ([[4, 4, 4], 4], 3, "Nobody can share a trip.")],
  hints=["The heaviest passenger is the hardest to pair. Who is the best possible partner for them?",
         "Sort the weights. Try to pair the heaviest remaining person with the lightest remaining person.",
         "Two pointers `lo`, `hi`. Always send `hi`; if `weights[lo] + weights[hi] <= limit` also send `lo` and advance it. Count one trip per iteration."],
  explanation="If the heaviest person cannot share with the lightest, they cannot share with anyone, so they travel alone. Otherwise pairing them is never worse "
              "(exchange argument). Sorting plus two converging pointers gives O(n log n).",
  time="O(n log n)", space="O(1) extra",
  ref="""
def min_ferries(weights, limit):
    w = sorted(weights)
    lo, hi = 0, len(w) - 1
    trips = 0
    while lo <= hi:
        if lo < hi and w[lo] + w[hi] <= limit:
            lo += 1
        hi -= 1
        trips += 1
    return trips
""",
  brute="""
def min_ferries(weights, limit):
    from functools import lru_cache
    w = tuple(sorted(weights))
    @lru_cache(None)
    def go(rest):
        if not rest:
            return 0
        first, others = rest[0], rest[1:]
        best = 1 + go(others)
        for i, x in enumerate(others):
            if first + x <= limit:
                best = min(best, 1 + go(others[:i] + others[i + 1:]))
        return best
    return go(w)
""",
  public=[([[2, 2, 3, 4, 1], 5], 3), ([[4, 4, 4], 4], 3), ([[1, 2], 3], 1)],
  edge=[("nobody", [[], 10]), ("single", [[7], 7]), ("all pair up", [[1, 1, 1, 1], 2]), ("odd count", [[1, 1, 1], 2]), ("heavy and light mix", [[9, 1, 9, 1, 5], 10])],
  gen=lambda r: _ferry(r, r.randint(0, 9), r.randint(2, 12)), big=lambda r: _ferry(r, 50000, 10**9)),

 dict(
  id="zero-sum-triples", title="Zero-Sum Crew Triples", difficulty=2, tags=["two-pointers", "sorting", "arrays"], skills=["algo-two-pointers", "algo-sorting", "ds-arrays"],
  fn="zero_sum_triples", params=[("nums", "int[]")], ret="int[][]", compare="unordered_nested",
  statement="A game balances three-player teams by 'skill offsets' (positive or negative integers). A team is **balanced** when its three offsets sum to exactly `0`.\n\n"
            "Return every **distinct** triple of values `[a, b, c]` (any order inside a triple) from different positions of `nums` that sums to 0. "
            "The same triple of values must not be reported twice. The order of triples in the answer does not matter.",
  constraints=["0 <= len(nums) <= 1000", "-10^6 <= nums[i] <= 10^6"],
  examples=[([[-1, 0, 1, 2, -1, -4]], [[-1, -1, 2], [-1, 0, 1]], ""), ([[0, 0, 0, 0]], [[0, 0, 0]], "Duplicates collapse to a single triple.")],
  hints=["Fixing one number turns the problem into a pair-sum problem on the rest.",
         "Sort first. For each first element, use two pointers (`left`, `right`) on the remaining suffix to find pairs summing to its negation.",
         "Skip duplicate values for the first element and, after recording a triple, advance both pointers past equal values so no triple repeats."],
  explanation="Sorting lets two pointers solve each pair-search in linear time: O(n) per fixed element, O(n^2) overall. Duplicate skipping on all three positions "
              "guarantees distinctness without a set. Early exit once the fixed element is positive.",
  time="O(n^2)", space="O(1) extra",
  ref="""
def zero_sum_triples(nums):
    a = sorted(nums)
    n = len(a)
    out = []
    for i in range(n - 2):
        if a[i] > 0:
            break
        if i and a[i] == a[i - 1]:
            continue
        l, r = i + 1, n - 1
        while l < r:
            s = a[i] + a[l] + a[r]
            if s < 0:
                l += 1
            elif s > 0:
                r -= 1
            else:
                out.append([a[i], a[l], a[r]])
                l += 1
                r -= 1
                while l < r and a[l] == a[l - 1]:
                    l += 1
                while l < r and a[r] == a[r + 1]:
                    r -= 1
    return out
""",
  brute="""
def zero_sum_triples(nums):
    from itertools import combinations
    return [list(t) for t in {tuple(sorted(c)) for c in combinations(nums, 3) if sum(c) == 0}]
""",
  public=[([[-1, 0, 1, 2, -1, -4]], [[-1, -1, 2], [-1, 0, 1]]), ([[0, 0, 0, 0]], [[0, 0, 0]]), ([[1, 2, 3]], [])],
  edge=[("empty", [[]]), ("two items", [[0, 0]]), ("many duplicates", [[-2, -2, 0, 0, 2, 2]]), ("all negatives", [[-1, -2, -3]]), ("one triple among noise", [[5, -3, -2, 9, 11]])],
  gen=lambda r: [_ri(r, r.randint(0, 14), -6, 6)], big=lambda r: [_ri(r, 1000, -10**6, 10**6)]),

 dict(
  id="best-k-window", title="Best K-Hour Window", difficulty=1, tags=["sliding-window", "arrays"], skills=["algo-sliding-window", "ds-arrays"],
  fn="best_window_sum", params=[("readings", "int[]"), ("k", "int")], ret="int",
  statement="A smart meter produces one reading per hour. For a billing report, find the **largest total over any `k` consecutive hours**.",
  constraints=["1 <= k <= len(readings) <= 100000", "-10^4 <= readings[i] <= 10^4"],
  examples=[([[4, 2, 10, 3, 1, 8], 3], 16, "4+2+10"), ([[-5, -2, -9], 2], -7, "Negative values are allowed.")],
  hints=["Adjacent windows of size k share k-1 elements. Can you reuse the previous total?",
         "Slide the window: add the element entering on the right, subtract the one leaving on the left.",
         "Compute the first window sum, then for `i` from k to n-1: `s += a[i] - a[i-k]` and track the maximum."],
  explanation="Recomputing every window costs O(n*k). Updating the running sum in O(1) per step yields O(n). Initialise the maximum with the first window "
              "(not 0) because all sums may be negative.",
  time="O(n)", space="O(1)",
  ref="""
def best_window_sum(readings, k):
    s = sum(readings[:k])
    best = s
    for i in range(k, len(readings)):
        s += readings[i] - readings[i - k]
        best = max(best, s)
    return best
""",
  brute="""
def best_window_sum(readings, k):
    return max(sum(readings[i:i + k]) for i in range(len(readings) - k + 1))
""",
  public=[([[4, 2, 10, 3, 1, 8], 3], 16), ([[-5, -2, -9], 2], -7), ([[7], 1], 7)],
  edge=[("k equals n", [[1, 2, 3], 3]), ("k equals 1", [[3, -1, 4], 1]), ("all negative", [[-3, -1, -4, -1], 2])],
  gen=lambda r: (lambda a: [a, r.randint(1, len(a))])(_ri(r, r.randint(1, 15), -20, 20)),
  big=lambda r: [_ri(r, 100000, -10**4, 10**4), 5000]),

 dict(
  id="longest-few-kinds", title="Longest Few-Kinds Run", difficulty=2, tags=["sliding-window", "strings", "hashing"], skills=["algo-sliding-window", "ds-strings", "ds-hashing"],
  fn="longest_few_kinds", params=[("text", "string"), ("k", "int")], ret="int",
  statement="A DNA-lab tool scans a sequence for the longest **contiguous stretch** that contains **at most `k` different characters**. "
            "Return the length of that stretch (0 if the text is empty or `k` is 0).",
  constraints=["0 <= len(text) <= 100000", "0 <= k <= 26", "lowercase letters"],
  examples=[(["eceba", 2], 3, "'ece'"), (["aaaa", 1], 4, "The whole text has one distinct letter.")],
  hints=["If a window already has too many distinct letters, would extending it to the right ever help?",
         "Keep a window [left, right] and a count of each letter inside it. Expand `right` always; shrink `left` only while the window has more than k distinct letters.",
         "Maintain `counts` dict; when `len(counts) > k` move `left` forward, decrementing and deleting zero counts. Update the answer with `right-left+1` after fixing."],
  explanation="Each index enters and leaves the window at most once, so the algorithm is O(n). Deleting zero-count keys makes `len(counts)` the distinct count.",
  time="O(n)", space="O(k)",
  ref="""
def longest_few_kinds(text, k):
    if k == 0:
        return 0
    counts = {}
    left = 0
    best = 0
    for right, ch in enumerate(text):
        counts[ch] = counts.get(ch, 0) + 1
        while len(counts) > k:
            c = text[left]
            counts[c] -= 1
            if counts[c] == 0:
                del counts[c]
            left += 1
        best = max(best, right - left + 1)
    return best
""",
  brute="""
def longest_few_kinds(text, k):
    best = 0
    for i in range(len(text)):
        for j in range(i, len(text)):
            if len(set(text[i:j + 1])) <= k:
                best = max(best, j - i + 1)
    return best
""",
  public=[(["eceba", 2], 3), (["aaaa", 1], 4), (["abc", 0], 0)],
  edge=[("empty", ["", 3]), ("k larger than alphabet used", ["abcabc", 10]), ("k = 1 alternating", ["ababab", 1]), ("k = 2 long tail", ["aabbccddee", 2])],
  gen=lambda r: [_word(r, r.randint(0, 18), "abcd"), r.randint(0, 4)], big=lambda r: [_word(r, 100000, "abcdefghij"), 4]),

 dict(
  id="smallest-cover-window", title="Smallest Covering Window", difficulty=3, tags=["sliding-window", "strings", "hashing"],
  skills=["algo-sliding-window", "ds-strings", "ds-hashing"],
  fn="smallest_cover_window", params=[("text", "string"), ("need", "string")], ret="string",
  statement="A subtitle editor must find the **shortest contiguous piece of `text`** that contains every character of `need`, "
            "counting multiplicity (if `need` has two `a`'s the piece needs at least two `a`'s). "
            "Return that substring; if several have the same shortest length return the leftmost. Return an empty string if no piece qualifies.",
  constraints=["0 <= len(text) <= 100000", "0 <= len(need) <= 1000", "lowercase/uppercase letters"],
  examples=[(["ADOBECODEBANC", "ABC"], "BANC", ""), (["a", "aa"], "", "Only one 'a' available.")],
  hints=["Think of a window that expands until it satisfies the requirement, then tries to shrink.",
         "Keep `need` counts and a counter of how many distinct required letters are currently satisfied inside the window.",
         "Move `right`, updating counts; while all requirements are met, record the window if it is shorter, then move `left` and undo its count. Only record on strictly shorter to keep the leftmost."],
  explanation="Each pointer only moves forward, so the scan is O(n + m). The `satisfied` counter avoids re-checking all letters each step. "
              "An empty `need` is trivially covered by the empty substring.",
  time="O(n + m)", space="O(m)",
  ref="""
def smallest_cover_window(text, need):
    if not need:
        return ""
    req = {}
    for c in need:
        req[c] = req.get(c, 0) + 1
    have = {}
    satisfied = 0
    left = 0
    best = (len(text) + 1, 0)
    for right, c in enumerate(text):
        if c in req:
            have[c] = have.get(c, 0) + 1
            if have[c] == req[c]:
                satisfied += 1
        while satisfied == len(req):
            if right - left + 1 < best[0]:
                best = (right - left + 1, left)
            d = text[left]
            if d in req:
                if have[d] == req[d]:
                    satisfied -= 1
                have[d] -= 1
            left += 1
    return "" if best[0] > len(text) else text[best[1]:best[1] + best[0]]
""",
  brute="""
def smallest_cover_window(text, need):
    if not need:
        return ""
    from collections import Counter
    nc = Counter(need)
    best = None
    for i in range(len(text)):
        for j in range(i + 1, len(text) + 1):
            c = Counter(text[i:j])
            if all(c[k] >= v for k, v in nc.items()):
                if best is None or j - i < len(best):
                    best = text[i:j]
                break
    return best or ""
""",
  public=[(["ADOBECODEBANC", "ABC"], "BANC"), (["a", "aa"], ""), (["abc", "b"], "b")],
  edge=[("empty need", ["abc", ""]), ("empty text", ["", "a"]), ("whole text needed", ["abc", "cba"]), ("multiplicity matters", ["aabdec", "aab"]), ("tie keeps leftmost", ["abxba", "ab"])],
  gen=lambda r: _cover_case(r), big=lambda r: [_word(r, 100000, "abcdefgh") + "xyz", "xyzabc"]),

 dict(
  id="bracket-check", title="Bracket Check", difficulty=1, tags=["stacks", "strings"], skills=["ds-stacks-queues", "ds-strings"],
  fn="brackets_ok", params=[("code", "string")], ret="bool",
  statement="A code editor needs to know whether a line of brackets is **well-formed**: every opening `(`, `[` or `{` is closed by the matching bracket type, "
            "in the correct nesting order. Return `true` if it is well-formed, otherwise `false`. An empty line is well-formed.",
  constraints=["0 <= len(code) <= 100000", "code contains only ()[]{}"],
  examples=[(["{[()]}"], True, ""), (["([)]"], False, "Closing order is wrong.")],
  hints=["The most recently opened bracket must be the first to close. Which data structure behaves like that?",
         "Push opening brackets on a stack. On a closing bracket, the top of the stack must be its partner.",
         "Fail immediately on an empty stack or a mismatch. At the end the stack must be empty (otherwise some opener never closed)."],
  explanation="LIFO order matches nesting. A map from closer to opener keeps the check compact. Returning `len(stack) == 0` at the end catches unclosed openers like `((`.",
  time="O(n)", space="O(n)",
  ref="""
def brackets_ok(code):
    pair = {")": "(", "]": "[", "}": "{"}
    st = []
    for c in code:
        if c in "([{":
            st.append(c)
        else:
            if not st or st.pop() != pair[c]:
                return False
    return not st
""",
  brute="""
def brackets_ok(code):
    prev = None
    while prev != code:
        prev = code
        code = code.replace("()", "").replace("[]", "").replace("{}", "")
    return code == ""
""",
  public=[(["{[()]}"], True), (["([)]"], False), ([""], True)],
  edge=[("single opener", ["("]), ("single closer", [")"]), ("unclosed", ["(()"]), ("wrong type", ["(]"]), ("deep nesting", ["(" * 5000 + ")" * 5000])],
  gen=lambda r: _brackets(r, r.randint(0, 10)), big=lambda r: ["([{}])" * 15000]),

 dict(
  id="warmer-wait", title="Wait for Warmer Weather", difficulty=2, tags=["stacks", "monotonic-stack", "arrays"], skills=["ds-stacks-queues", "ds-arrays"],
  fn="warmer_wait", params=[("temps", "int[]")], ret="int[]",
  statement="A weather station records the daily high temperature. For each day, output how many days you must wait until a **strictly warmer** day arrives. "
            "If there is no warmer day in the future, output `0` for that day.",
  constraints=["0 <= len(temps) <= 100000", "-50 <= temps[i] <= 60"],
  examples=[([[73, 74, 75, 71, 69, 72, 76, 73]], [1, 1, 4, 2, 1, 1, 0, 0], ""), ([[30, 30, 30]], [0, 0, 0], "Equal is not warmer.")],
  hints=["For each day you are searching for the *next greater element* to the right.",
         "Days still waiting for a warmer day can be kept on a stack of indices. Their temperatures are non-increasing from bottom to top.",
         "For each new day `i`, while the stack top has a lower temperature, pop it and set `ans[top] = i - top`. Then push `i`."],
  explanation="A monotonic decreasing stack of indices holds unresolved days; each index is pushed and popped once, so O(n). The naive scan from each day is O(n^2).",
  time="O(n)", space="O(n)",
  ref="""
def warmer_wait(temps):
    ans = [0] * len(temps)
    st = []
    for i, t in enumerate(temps):
        while st and temps[st[-1]] < t:
            j = st.pop()
            ans[j] = i - j
        st.append(i)
    return ans
""",
  brute="""
def warmer_wait(temps):
    out = []
    for i in range(len(temps)):
        d = 0
        for j in range(i + 1, len(temps)):
            if temps[j] > temps[i]:
                d = j - i
                break
        out.append(d)
    return out
""",
  public=[([[73, 74, 75, 71, 69, 72, 76, 73]], [1, 1, 4, 2, 1, 1, 0, 0]), ([[30, 30, 30]], [0, 0, 0]), ([[1, 2, 3, 4]], [1, 1, 1, 0])],
  edge=[("empty", [[]]), ("single", [[10]]), ("strictly decreasing", [[9, 8, 7, 6]]), ("late spike", [[1, 1, 1, 1, 9]])],
  gen=lambda r: [_ri(r, r.randint(0, 16), -5, 8)], big=lambda r: [_ri(r, 100000, -50, 60)]),

 dict(
  id="postfix-eval", title="Postfix Calculator", difficulty=2, tags=["stacks", "math"], skills=["ds-stacks-queues"],
  fn="postfix_eval", params=[("tokens", "string[]")], ret="int",
  statement="A calculator app stores expressions in **postfix (reverse Polish) notation**, e.g. `[\"2\",\"1\",\"+\",\"3\",\"*\"]` means `(2 + 1) * 3`. "
            "Tokens are integers (possibly negative) or one of `+ - * /`. Division is integer division that **truncates toward zero** (`7 / -2 = -3`). "
            "The expression is always valid, never divides by zero and all intermediate values fit in 64-bit integers. Return the result.",
  constraints=["1 <= len(tokens) <= 20000", "Operands are integers in [-1000, 1000]"],
  examples=[([["2", "1", "+", "3", "*"]], 9, ""), ([["4", "13", "5", "/", "+"]], 6, "13/5 = 2, then 4 + 2")],
  hints=["An operator applies to the two most recent results. Which structure keeps 'most recent'?",
         "Push numbers on a stack; for an operator pop two values (careful with order: the first pop is the right operand).",
         "For `/`, use truncation toward zero: compute with absolute values and reapply the sign (Python's `//` floors, which is wrong for negatives)."],
  explanation="One scan with a stack, O(n). The classic pitfalls are operand order for `-` and `/` and flooring vs truncating division.",
  time="O(n)", space="O(n)",
  ref="""
def postfix_eval(tokens):
    st = []
    for t in tokens:
        if t in ("+", "-", "*", "/"):
            b = st.pop()
            a = st.pop()
            if t == "+":
                st.append(a + b)
            elif t == "-":
                st.append(a - b)
            elif t == "*":
                st.append(a * b)
            else:
                q = abs(a) // abs(b)
                st.append(q if (a < 0) == (b < 0) else -q)
        else:
            st.append(int(t))
    return st[0]
""",
  brute="""
def postfix_eval(tokens):
    import math
    st = []
    for t in tokens:
        if t in ("+", "-", "*", "/"):
            b = st.pop(); a = st.pop()
            st.append({"+": a + b, "-": a - b, "*": a * b}.get(t) if t != "/" else math.trunc(a / b))
        else:
            st.append(int(t))
    return st[-1]
""",
  public=[([["2", "1", "+", "3", "*"]], 9), ([["4", "13", "5", "/", "+"]], 6), ([["7", "-2", "/"]], -3)],
  edge=[("single number", [["-5"]]), ("subtraction order", [["3", "10", "-"]]), ("negative truncation", [["-7", "2", "/"]]), ("chain", [["5", "1", "2", "+", "4", "*", "+", "3", "-"]])],
  gen=lambda r: _rpn(r, r.randint(0, 6)) if r.random() < 0.6 else _rpn_div(r), big=lambda r: _rpn(r, 9000)),

 dict(
  id="hit-window-counter", title="Recent Hits Counter", difficulty=2, tags=["queues", "sliding-window"], skills=["ds-stacks-queues", "algo-sliding-window"],
  fn="recent_hits", params=[("times", "int[]"), ("window", "int")], ret="int[]",
  statement="A web server logs the second at which each request arrives (`times` is sorted non-decreasing). "
            "For every request, report how many requests (including itself) arrived in the last `window` seconds: those with arrival time `t` where "
            "`current - window < t <= current`.\n\nReturn one count per request, in order.",
  constraints=["0 <= len(times) <= 100000", "0 <= times[i] <= 10^9, non-decreasing", "1 <= window <= 10^9"],
  examples=[([[1, 2, 3, 10, 11], 3], [1, 2, 3, 1, 2], ""), ([[5, 5, 5], 1], [1, 2, 3], "Same-second requests all count.")],
  hints=["Old requests only ever leave from the front, and new ones only join at the back. What structure is that?",
         "Keep a queue (deque) of arrival times still inside the window.",
         "For each time `t`: append it, then pop from the front while `front <= t - window`. The answer is the queue length."],
  explanation="Each time is pushed and popped at most once, so it is O(n) amortised. Because the input is sorted, a head index into the list works as a queue too.",
  time="O(n)", space="O(n)",
  ref="""
def recent_hits(times, window):
    from collections import deque
    q = deque()
    out = []
    for t in times:
        q.append(t)
        while q[0] <= t - window:
            q.popleft()
        out.append(len(q))
    return out
""",
  brute="""
def recent_hits(times, window):
    return [sum(1 for j in range(i + 1) if times[j] > times[i] - window) for i in range(len(times))]
""",
  public=[([[1, 2, 3, 10, 11], 3], [1, 2, 3, 1, 2]), ([[5, 5, 5], 1], [1, 2, 3]), ([[], 4], [])],
  edge=[("empty", [[], 3]), ("window larger than span", [[1, 2, 3], 100]), ("window of one second", [[1, 2, 3, 3], 1]), ("boundary excluded", [[0, 3], 3])],
  gen=lambda r: _hits(r, r.randint(0, 15)), big=lambda r: _hits(r, 100000)),

 dict(
  id="window-peaks", title="Window Peaks", difficulty=3, tags=["queues", "deque", "sliding-window"], skills=["ds-stacks-queues", "algo-sliding-window"],
  fn="window_peaks", params=[("values", "int[]"), ("k", "int")], ret="int[]",
  statement="A stock-ticker widget shows the **highest price in each rolling window of `k` consecutive ticks**. "
            "Given the price series, return the maximum of every window of size `k`, from left to right.",
  constraints=["1 <= k <= len(values) <= 30000", "-10^9 <= values[i] <= 10^9"],
  examples=[([[1, 3, -1, -3, 5, 3, 6, 7], 3], [3, 3, 5, 5, 6, 7], ""), ([[9, 8, 7], 1], [9, 8, 7], "k = 1 returns the series.")],
  hints=["Scanning every window costs O(n*k). Which earlier values can *never* be the maximum of a later window?",
         "A value smaller than a newer value that is also inside the window can never win again. Keep a deque of indices with decreasing values.",
         "For each index `i`: pop back while `values[back] <= values[i]`; push `i`; pop front if it is out of the window (`front <= i-k`); once `i >= k-1` the front index holds the window maximum."],
  explanation="A monotonic deque keeps candidate maxima in decreasing order; each index enters and leaves once, so O(n). A heap with lazy deletion is O(n log n).",
  time="O(n)", space="O(k)",
  ref="""
def window_peaks(values, k):
    from collections import deque
    dq = deque()
    out = []
    for i, v in enumerate(values):
        while dq and values[dq[-1]] <= v:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            out.append(values[dq[0]])
    return out
""",
  brute="""
def window_peaks(values, k):
    return [max(values[i:i + k]) for i in range(len(values) - k + 1)]
""",
  public=[([[1, 3, -1, -3, 5, 3, 6, 7], 3], [3, 3, 5, 5, 6, 7]), ([[9, 8, 7], 1], [9, 8, 7]), ([[4, 4, 4], 3], [4])],
  edge=[("k equals n", [[2, 9, 4], 3]), ("decreasing series", [[9, 7, 5, 3, 1], 2]), ("increasing series", [[1, 3, 5, 7], 3]), ("equal values", [[5, 5, 5, 5], 2])],
  gen=lambda r: (lambda a: [a, r.randint(1, len(a))])(_ri(r, r.randint(1, 16), -9, 9)), big=lambda r: [_ri(r, 30000, -10**9, 10**9), 2000]),
]

"""Recursion, backtracking, dynamic programming, greedy."""
def _ri(r, n, lo, hi): return [r.randint(lo, hi) for _ in range(n)]
def _word(r, n, alpha="abc"): return "".join(r.choice(alpha) for _ in range(n))

def _intervals(r, n):
    out = []
    for _ in range(n):
        a = r.randint(0, 20)
        out.append([a, a + r.randint(0, 6)])
    return [out]

def _coins(r):
    cs = sorted(r.sample(range(1, 13), r.randint(1, 4)))
    return [cs, r.randint(0, 30)]

PROBLEMS = [
 dict(
  id="fast-power-mod", title="Fast Power Mod", difficulty=1, tags=["recursion", "math", "divide-and-conquer"], skills=["algo-recursion-backtracking", "complexity"],
  fn="power_mod", params=[("base", "int"), ("exp", "int"), ("mod", "int")], ret="int",
  statement="A cryptography exercise needs `base^exp mod m` for huge exponents (up to 10^18), so multiplying `exp` times is impossible. "
            "Implement it using **recursive squaring** (the `**`/`pow` built-in with three arguments is the thing you are re-implementing).\n\n"
            "Return `(base ** exp) % mod`. Note `x^0 = 1` and every result is taken modulo `mod` (so with `mod = 1` the answer is `0`).",
  constraints=["0 <= base <= 10^9", "0 <= exp <= 10^18", "1 <= mod <= 10^9 + 7"],
  examples=[([3, 4, 5], 1, "81 mod 5 = 1"), ([2, 10, 1000], 24, "1024 mod 1000")],
  hints=["x^n can be built from x^(n/2): how many multiplications do you need if you halve the exponent each time?",
         "If n is even: x^n = (x^(n/2))^2. If n is odd: x^n = x * x^(n-1). The recursion depth is about log2(n).",
         "Base case `exp == 0` returns `1 % mod`. Reduce modulo `mod` after every multiplication to keep numbers small (in JavaScript use BigInt for the products)."],
  explanation="Exponentiation by squaring needs O(log exp) multiplications and recursion depth O(log exp) (~60 for 10^18). Reducing modulo at each step keeps values below mod^2. "
              "In JavaScript products can exceed 2^53, so use BigInt and convert back with Number().",
  time="O(log exp)", space="O(log exp)",
  ref="""
def power_mod(base, exp, mod):
    if exp == 0:
        return 1 % mod
    half = power_mod(base, exp // 2, mod)
    res = half * half % mod
    if exp % 2:
        res = res * base % mod
    return res
""",
  brute="""
def power_mod(base, exp, mod):
    return pow(base, exp, mod)
""",
  public=[([3, 4, 5], 1), ([2, 10, 1000], 24), ([7, 0, 13], 1)],
  edge=[("mod 1", [5, 100, 1]), ("zero base", [0, 5, 7]), ("zero to zero", [0, 0, 7]), ("exponent 10^18", [123456789, 10**18, 10**9 + 7]), ("one", [1, 10**18, 2])],
  gen=lambda r: [r.randint(0, 10**9), r.randint(0, 10**18), r.randint(1, 10**9 + 7)], n_random=15),

 dict(
  id="all-subsets", title="All Gift Bundles", difficulty=2, tags=["backtracking", "recursion", "bitmask"], skills=["algo-recursion-backtracking"],
  fn="all_subsets", params=[("items", "int[]")], ret="int[][]", compare="unordered_nested",
  statement="A shop builds gift bundles from a set of **distinct** product codes. Return **every possible bundle** (all subsets, including the empty bundle and the full set). "
            "The order of bundles and the order of codes inside a bundle do not matter.",
  constraints=["0 <= len(items) <= 12", "Values are distinct integers"],
  examples=[([[1, 2]], [[], [1], [2], [1, 2]], ""), ([[]], [[]], "Only the empty bundle.")],
  hints=["For each item you make exactly one decision. What are the two choices?",
         "Recursively decide include / exclude for item i; when i == n you have one complete subset.",
         "Keep a `path` list. `go(i)`: if i == n append a copy of path; else `go(i+1)` (exclude), then push items[i], `go(i+1)`, pop (backtrack)."],
  explanation="2^n subsets, each costing O(n) to copy: O(n * 2^n) time. The include/exclude recursion is the template for most backtracking problems; "
              "copy the path when recording it, otherwise every entry aliases the same list.",
  time="O(n * 2^n)", space="O(n)",
  ref="""
def all_subsets(items):
    out = []
    path = []
    def go(i):
        if i == len(items):
            out.append(path[:])
            return
        go(i + 1)
        path.append(items[i])
        go(i + 1)
        path.pop()
    go(0)
    return out
""",
  brute="""
def all_subsets(items):
    from itertools import combinations
    return [list(c) for k in range(len(items) + 1) for c in combinations(items, k)]
""",
  public=[([[1, 2]], [[], [1], [2], [1, 2]]), ([[]], [[]]), ([[5]], [[], [5]])],
  edge=[("empty", [[]]), ("three items", [[3, 1, 2]]), ("negative codes", [[-1, 0, 4]]), ("twelve items", [list(range(12))])],
  gen=lambda r: [r.sample(range(-20, 20), r.randint(0, 7))], big=lambda r: [r.sample(range(100), 12)]),

 dict(
  id="paren-forge", title="Balanced Parentheses Forge", difficulty=2, tags=["backtracking", "recursion", "strings"], skills=["algo-recursion-backtracking", "ds-strings"],
  fn="paren_forge", params=[("pairs", "int")], ret="string[]", compare="unordered",
  statement="A syntax-highlighter test suite needs **every well-formed string** made of exactly `pairs` pairs of round brackets `(` and `)`. "
            "Return all of them, in any order, without duplicates. For `pairs = 0` return `[\"\"]`.",
  constraints=["0 <= pairs <= 8"],
  examples=[([2], ["(())", "()()"], ""), ([1], ["()"], "")],
  hints=["Build the string left to right. At each position, which characters are *allowed* if you want to stay on a path to a valid answer?",
         "You may add `(` while fewer than `pairs` have been opened; you may add `)` only while the number of closers is less than the number of openers.",
         "Recurse with counts `open` and `close`; when the length is 2*pairs record the string. Pruning illegal branches means you never generate invalid strings."],
  explanation="Pruned backtracking generates exactly Catalan(n) strings, each in O(n). The invariant `close <= open <= pairs` guarantees validity at every prefix.",
  time="O(4^n / sqrt(n))", space="O(n)",
  ref="""
def paren_forge(pairs):
    out = []
    def go(cur, o, c):
        if len(cur) == 2 * pairs:
            out.append(cur)
            return
        if o < pairs:
            go(cur + "(", o + 1, c)
        if c < o:
            go(cur + ")", o, c + 1)
    go("", 0, 0)
    return out
""",
  brute="""
def paren_forge(pairs):
    from itertools import product
    res = []
    for t in product("()", repeat=2 * pairs):
        d = 0
        ok = True
        for ch in t:
            d += 1 if ch == "(" else -1
            if d < 0:
                ok = False
                break
        if ok and d == 0:
            res.append("".join(t))
    return res
""",
  public=[([2], ["(())", "()()"]), ([1], ["()"]), ([0], [""])],
  edge=[("three pairs", [3]), ("eight pairs", [8])],
  gen=lambda r: [r.randint(0, 7)], n_random=6),

 dict(
  id="queens-count", title="Peaceful Rooks-and-Diagonals", difficulty=3, tags=["backtracking", "recursion", "pruning"], skills=["algo-recursion-backtracking"],
  fn="queens_count", params=[("n", "int")], ret="int",
  statement="Place `n` chess queens on an `n x n` board so that **no two attack each other** (no shared row, column or diagonal). "
            "Return the **number of distinct arrangements**. `n = 0` has exactly one arrangement (the empty board).",
  constraints=["0 <= n <= 9"],
  examples=[([4], 2, ""), ([1], 1, "")],
  hints=["Every row must contain exactly one queen, so you can place queens row by row.",
         "For the current row, try each column unless it is already used or lies on an attacked diagonal.",
         "Track used columns, used `row - col` diagonals and `row + col` anti-diagonals in sets (or bitmasks) so each check is O(1). Backtrack by removing them after the recursive call."],
  explanation="Row-by-row placement with O(1) conflict checks prunes the search dramatically (n=9 explores a few tens of thousands of nodes instead of 9^9). "
              "Counting solutions needs no board copies: just three sets.",
  time="O(n!) worst case, heavily pruned", space="O(n)",
  ref="""
def queens_count(n):
    cols, d1, d2 = set(), set(), set()
    def go(r):
        if r == n:
            return 1
        total = 0
        for c in range(n):
            if c in cols or r - c in d1 or r + c in d2:
                continue
            cols.add(c); d1.add(r - c); d2.add(r + c)
            total += go(r + 1)
            cols.remove(c); d1.remove(r - c); d2.remove(r + c)
        return total
    return go(0)
""",
  brute="""
def queens_count(n):
    from itertools import permutations
    return sum(1 for p in permutations(range(n)) if len({i + p[i] for i in range(n)}) == n and len({i - p[i] for i in range(n)}) == n)
""",
  public=[([4], 2), ([1], 1), ([6], 4)],
  edge=[("empty board", [0]), ("no solution for 2", [2]), ("no solution for 3", [3]), ("n = 8", [8]), ("n = 9", [9])],
  gen=lambda r: [r.randint(0, 7)], n_random=5),

 dict(
  id="stair-hops", title="Stair Hops", difficulty=1, tags=["dp", "counting"], skills=["algo-dp"],
  fn="stair_hops", params=[("steps", "int"), ("hops", "int[]")], ret="int",
  statement="A robot climbs a staircase with `steps` steps. In one move it may jump exactly `h` steps for any `h` in the list `hops` (all distinct, positive). "
            "Different **orders** of hops count as different ways. Return the number of ways to land exactly on the top step. `steps = 0` has one way (do nothing).",
  constraints=["0 <= steps <= 45", "1 <= len(hops) <= 5", "1 <= hops[i] <= 45"],
  examples=[([4, [1, 2]], 5, "1111, 112, 121, 211, 22"), ([3, [2]], 0, "Cannot land exactly on 3.")],
  hints=["Think about the *last* hop. If you land on step s with a hop h, where were you before?",
         "ways[s] = sum of ways[s - h] over all allowed hops with s - h >= 0.",
         "Fill an array `ways[0..steps]` bottom-up with `ways[0] = 1`. No recursion needed; O(steps * len(hops))."],
  explanation="Classic linear DP; naive recursion without memoisation is exponential because the same sub-staircases are recomputed. "
              "With at most 45 steps the counts stay below 2^53 so they are safe in JavaScript numbers.",
  time="O(S * H)", space="O(S)",
  ref="""
def stair_hops(steps, hops):
    ways = [0] * (steps + 1)
    ways[0] = 1
    for s in range(1, steps + 1):
        for h in hops:
            if s >= h:
                ways[s] += ways[s - h]
    return ways[steps]
""",
  brute="""
def stair_hops(steps, hops):
    from functools import lru_cache
    @lru_cache(None)
    def f(s):
        if s == 0:
            return 1
        return sum(f(s - h) for h in hops if s >= h)
    return f(steps)
""",
  public=[([4, [1, 2]], 5), ([3, [2]], 0), ([0, [3]], 1)],
  edge=[("one hop size 1", [10, [1]]), ("three hop sizes", [30, [1, 2, 3]]), ("big hops only", [7, [4, 5]]), ("max steps", [45, [1, 2, 3]])],
  gen=lambda r: [r.randint(0, 25), r.sample(range(1, 7), r.randint(1, 4))]),

 dict(
  id="fewest-coins", title="Fewest Coins", difficulty=2, tags=["dp", "unbounded-knapsack"], skills=["algo-dp", "algo-greedy"],
  fn="fewest_coins", params=[("coins", "int[]"), ("amount", "int")], ret="int",
  statement="A vending machine has unlimited coins of each denomination in `coins`. Return the **fewest coins** that add up to exactly `amount`, or `-1` if it is impossible. "
            "`amount = 0` needs 0 coins. (Greedy 'largest coin first' is **not** always right, e.g. coins `[1,3,4]` for `6`.)",
  constraints=["1 <= len(coins) <= 12", "1 <= coins[i] <= 10^4", "0 <= amount <= 10^4"],
  examples=[([[1, 3, 4], 6], 2, "3 + 3 (greedy would use 4+1+1)"), ([[5], 3], -1, "")],
  hints=["Let `best[a]` be the fewest coins for amount `a`. What is the relation between `best[a]` and smaller amounts?",
         "`best[a] = 1 + min(best[a - c])` over coins `c <= a` where `best[a - c]` is reachable.",
         "Initialise `best[0] = 0` and everything else to infinity; fill amounts in increasing order; return -1 if `best[amount]` is still infinity."],
  explanation="Bottom-up DP over amounts: O(amount * len(coins)) time, O(amount) space. A greedy choice fails for non-canonical coin systems, which is why DP is needed.",
  time="O(A * C)", space="O(A)",
  ref="""
def fewest_coins(coins, amount):
    INF = float("inf")
    best = [0] + [INF] * amount
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a and best[a - c] + 1 < best[a]:
                best[a] = best[a - c] + 1
    return -1 if best[amount] == INF else best[amount]
""",
  brute="""
def fewest_coins(coins, amount):
    from functools import lru_cache
    import sys
    @lru_cache(None)
    def f(a):
        if a == 0:
            return 0
        opts = [f(a - c) for c in coins if c <= a]
        opts = [o for o in opts if o >= 0]
        return 1 + min(opts) if opts else -1
    return f(amount)
""",
  public=[([[1, 3, 4], 6], 2), ([[5], 3], -1), ([[2], 0], 0)],
  edge=[("single coin exact", [[7], 14]), ("impossible parity", [[2, 4], 7]), ("greedy trap", [[1, 5, 12], 15]), ("big amount", [[1, 2, 5], 10000])],
  gen=lambda r: _coins(r), big=lambda r: [[1, 7, 13, 29, 101, 431], 10000]),

 dict(
  id="rising-run", title="Longest Rising Run", difficulty=2, tags=["dp", "binary-search", "subsequence"], skills=["algo-dp", "algo-binary-search"],
  fn="rising_run", params=[("nums", "int[]")], ret="int",
  statement="A fitness tracker records daily step counts. A **rising run** is a subsequence (not necessarily contiguous, order preserved) in which each value is **strictly larger** "
            "than the previous one. Return the length of the longest rising run.",
  constraints=["0 <= len(nums) <= 100000", "-10^9 <= nums[i] <= 10^9"],
  examples=[([[10, 9, 2, 5, 3, 7, 101, 18]], 4, "2, 3, 7, 18 (or 2, 5, 7, 101)"), ([[7, 7, 7]], 1, "Not strictly increasing.")],
  hints=["Let `dp[i]` be the longest rising run ending exactly at index i. How does it relate to earlier indices?",
         "`dp[i] = 1 + max(dp[j])` over `j < i` with `nums[j] < nums[i]` - an O(n^2) solution that is fine for small inputs.",
         "For large inputs keep `tails[k]` = smallest possible tail of a rising run of length k+1. For each x binary-search the first tail >= x and replace it (or append). The answer is `len(tails)`."],
  explanation="The O(n^2) DP is the clear starting point. The patience-sorting variant maintains a sorted `tails` array: replacing the first tail >= x keeps tails minimal, "
              "so future elements have the best chance to extend; the length of tails is the answer. O(n log n). Use `bisect_left` for *strict* increase.",
  time="O(n log n)", space="O(n)",
  ref="""
def rising_run(nums):
    from bisect import bisect_left
    tails = []
    for x in nums:
        i = bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
    return len(tails)
""",
  brute="""
def rising_run(nums):
    n = len(nums)
    dp = [1] * n
    for i in range(n):
        for j in range(i):
            if nums[j] < nums[i]:
                dp[i] = max(dp[i], dp[j] + 1)
    return max(dp, default=0)
""",
  public=[([[10, 9, 2, 5, 3, 7, 101, 18]], 4), ([[7, 7, 7]], 1), ([[]], 0)],
  edge=[("single", [[3]]), ("strictly decreasing", [[5, 4, 3, 2, 1]]), ("strictly increasing", [[1, 2, 3, 4, 5]]), ("duplicates inside", [[1, 3, 3, 4, 4, 5]])],
  gen=lambda r: [_ri(r, r.randint(0, 16), -8, 8)], big=lambda r: [_ri(r, 100000, -10**9, 10**9)]),

 dict(
  id="edit-steps", title="Edit Steps", difficulty=3, tags=["dp", "strings"], skills=["algo-dp", "ds-strings"],
  fn="edit_steps", params=[("a", "string"), ("b", "string")], ret="int",
  statement="A spell-checker measures how different two words are by the **minimum number of single-character edits** needed to turn `a` into `b`. "
            "An edit is: insert one character, delete one character, or replace one character with another. Return that minimum.",
  constraints=["0 <= len(a), len(b) <= 500", "lowercase letters"],
  examples=[(["kitten", "sitting"], 3, "k->s, e->i, insert g"), (["", "abc"], 3, "Three insertions.")],
  hints=["Compare the *last* characters of the two prefixes. If they are equal, what can you say about the cost?",
         "Let `d[i][j]` be the cost to turn `a[:i]` into `b[:j]`. If the characters match `d[i][j] = d[i-1][j-1]`; otherwise 1 + min of the three neighbours (delete, insert, replace).",
         "Base cases: `d[i][0] = i`, `d[0][j] = j`. Fill row by row; you only need the previous row, so O(min(n, m)) memory is possible."],
  explanation="Levenshtein distance via a 2-D table: O(n*m) time. Each cell's three neighbours correspond to the three edits: left = insert, up = delete, diagonal = replace/match.",
  time="O(n * m)", space="O(n * m)",
  ref="""
def edit_steps(a, b):
    n, m = len(a), len(b)
    prev = list(range(m + 1))
    for i in range(1, n + 1):
        cur = [i] + [0] * m
        for j in range(1, m + 1):
            if a[i - 1] == b[j - 1]:
                cur[j] = prev[j - 1]
            else:
                cur[j] = 1 + min(prev[j], cur[j - 1], prev[j - 1])
        prev = cur
    return prev[m]
""",
  brute="""
def edit_steps(a, b):
    from functools import lru_cache
    @lru_cache(None)
    def f(i, j):
        if i == 0:
            return j
        if j == 0:
            return i
        if a[i - 1] == b[j - 1]:
            return f(i - 1, j - 1)
        return 1 + min(f(i - 1, j), f(i, j - 1), f(i - 1, j - 1))
    return f(len(a), len(b))
""",
  public=[(["kitten", "sitting"], 3), (["", "abc"], 3), (["same", "same"], 0)],
  edge=[("both empty", ["", ""]), ("one empty", ["abc", ""]), ("totally different", ["aaaa", "bbbb"]), ("single replace", ["cat", "cut"]), ("prefix", ["abc", "abcdef"])],
  gen=lambda r: [_word(r, r.randint(0, 8), "abc"), _word(r, r.randint(0, 8), "abc")], big=lambda r: [_word(r, 500, "abcd"), _word(r, 500, "abcd")]),

 dict(
  id="split-equal", title="Fair Split", difficulty=2, tags=["dp", "subset-sum", "bitset"], skills=["algo-dp"],
  fn="can_split_equally", params=[("weights", "int[]")], ret="bool",
  statement="Two movers want to split a pile of boxes so that **each carries exactly the same total weight**. Every box goes to exactly one mover. "
            "Return `true` if such a split exists. An empty pile can be split (0 = 0).",
  constraints=["0 <= len(weights) <= 200", "1 <= weights[i] <= 100"],
  examples=[([[1, 5, 11, 5]], True, "11 vs 1+5+5"), ([[1, 2, 3, 5]], False, "Total 11 is odd.")],
  hints=["If the total is odd, the answer is immediately false. Otherwise what single target sum must one mover reach?",
         "This is subset-sum: can some subset of the weights sum to `total / 2`?",
         "Keep a boolean array `reach[0..half]`, `reach[0] = True`. For each weight w iterate sums from `half` down to `w` and set `reach[s] |= reach[s - w]` (downwards so each box is used once)."],
  explanation="0/1 subset-sum DP in O(n * total/2) time and O(total) space. Iterating sums downward is what enforces one use per item. A Python big-int bitset (`mask |= mask << w`) is an equally valid, faster trick.",
  time="O(n * S)", space="O(S)",
  ref="""
def can_split_equally(weights):
    total = sum(weights)
    if total % 2:
        return False
    half = total // 2
    reach = [False] * (half + 1)
    reach[0] = True
    for w in weights:
        for s in range(half, w - 1, -1):
            if reach[s - w]:
                reach[s] = True
    return reach[half]
""",
  brute="""
def can_split_equally(weights):
    total = sum(weights)
    n = len(weights)
    for mask in range(1 << n):
        if 2 * sum(weights[i] for i in range(n) if mask >> i & 1) == total:
            return True
    return False
""",
  public=[([[1, 5, 11, 5]], True), ([[1, 2, 3, 5]], False), ([[]], True)],
  edge=[("single box", [[4]]), ("two equal", [[6, 6]]), ("many ones odd", [[1] * 9]), ("many ones even", [[1] * 10]), ("large values", [[100, 100, 100, 1, 99]])],
  gen=lambda r: [_ri(r, r.randint(0, 12), 1, 9)], big=lambda r: [_ri(r, 200, 1, 100)]),

 dict(
  id="reach-the-end", title="Reach the Last Platform", difficulty=2, tags=["greedy", "arrays"], skills=["algo-greedy", "ds-arrays"],
  fn="can_reach_end", params=[("jumps", "int[]")], ret="bool",
  statement="A game character stands on platform 0 of a row of platforms. `jumps[i]` is the **maximum** number of platforms it can leap forward from platform `i` "
            "(it may leap any shorter distance too, but it must move forward). Return `true` if the character can reach the last platform.",
  constraints=["1 <= len(jumps) <= 100000", "0 <= jumps[i] <= 10^5"],
  examples=[([[2, 3, 1, 1, 4]], True, "0 -> 1 -> 4"), ([[3, 2, 1, 0, 4]], False, "Everything funnels into platform 3 where jumps = 0.")],
  hints=["You do not need to know *how* to get there, only whether the last platform is reachable. What is the farthest platform you can reach so far?",
         "Scan left to right keeping `farthest`. If you are standing on an index beyond `farthest`, you are stuck.",
         "For each i: if `i > farthest` return False; `farthest = max(farthest, i + jumps[i])`; if `farthest >= n-1` return True."],
  explanation="Greedy reachability: the set of reachable indices is always a prefix `[0, farthest]`, so tracking one number suffices. O(n) time, O(1) space; DP over indices is O(n^2).",
  time="O(n)", space="O(1)",
  ref="""
def can_reach_end(jumps):
    far = 0
    n = len(jumps)
    for i, j in enumerate(jumps):
        if i > far:
            return False
        far = max(far, i + j)
        if far >= n - 1:
            return True
    return True
""",
  brute="""
def can_reach_end(jumps):
    n = len(jumps)
    ok = [False] * n
    ok[0] = True
    for i in range(n):
        if ok[i]:
            for k in range(1, jumps[i] + 1):
                if i + k < n:
                    ok[i + k] = True
    return ok[n - 1]
""",
  public=[([[2, 3, 1, 1, 4]], True), ([[3, 2, 1, 0, 4]], False), ([[0]], True)],
  edge=[("single platform", [[5]]), ("start stuck", [[0, 1]]), ("exact reach", [[1, 1, 1, 1]]), ("zero in middle but skippable", [[3, 0, 0, 1]])],
  gen=lambda r: [_ri(r, r.randint(1, 12), 0, 3)], big=lambda r: [[1] * 99999 + [0]]),

 dict(
  id="max-meetings", title="Most Meetings in One Room", difficulty=2, tags=["greedy", "intervals", "sorting"], skills=["algo-greedy", "algo-sorting"],
  fn="max_meetings", params=[("meetings", "int[][]")], ret="int",
  statement="One meeting room, many requests `[start, end]` (`start <= end`). Two meetings can both be held if one **ends no later than the other starts** "
            "(back-to-back is allowed). Return the **maximum number of meetings** that can be scheduled.",
  constraints=["0 <= len(meetings) <= 100000", "0 <= start <= end <= 10^9"],
  examples=[([[[1, 3], [2, 4], [3, 5], [0, 1]]], 3, "[0,1], [1,3], [3,5]"), ([[[1, 5], [2, 3], [4, 6]]], 2, "[2,3] and [4,6]")],
  hints=["Which meeting should you pick first to leave the most room for others?",
         "Choosing by earliest start or by shortest length can both fail. Think about which choice frees the room soonest.",
         "Sort by **end time**. Greedily take a meeting if its start is `>=` the end of the last chosen one."],
  explanation="Earliest-finish-first is optimal by an exchange argument: replacing the first meeting of any optimal schedule by the one that ends earliest never causes a conflict. Sorting dominates: O(n log n).",
  time="O(n log n)", space="O(1) extra",
  ref="""
def max_meetings(meetings):
    count = 0
    last = -1
    for s, e in sorted(meetings, key=lambda m: (m[1], m[0])):
        if s >= last:
            count += 1
            last = e
    return count
""",
  brute="""
def max_meetings(meetings):
    n = len(meetings)
    best = 0
    for mask in range(1 << n):
        chosen = sorted(meetings[i] for i in range(n) if mask >> i & 1)
        if all(chosen[k][1] <= chosen[k + 1][0] for k in range(len(chosen) - 1)):
            best = max(best, len(chosen))
    return best
""",
  public=[([[[1, 3], [2, 4], [3, 5], [0, 1]]], 3), ([[[1, 5], [2, 3], [4, 6]]], 2), ([[]], 0)],
  edge=[("single", [[[4, 9]]]), ("identical", [[[1, 2], [1, 2], [1, 2]]]), ("zero-length meetings", [[[3, 3], [3, 3], [3, 4]]]), ("one long blocks many", [[[0, 100], [1, 2], [3, 4], [5, 6]]])],
  gen=lambda r: _intervals(r, r.randint(0, 10)), big=lambda r: [[sorted([r.randint(0, 10**9), r.randint(0, 10**9)]) for _ in range(100000)]]),
]

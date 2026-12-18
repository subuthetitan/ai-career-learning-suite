"""Arrays, strings, hashing."""
import random

def _ri(r, n, lo, hi): return [r.randint(lo, hi) for _ in range(n)]
def _pair_case(r, n, small, big):
    """n values: n-2 small ones plus exactly two big ones; only the two big ones can reach target 2*big+1."""
    a = [r.randint(-small, small) for _ in range(n - 2)] + [big, big + 1]
    r.shuffle(a)
    return [a, 2 * big + 1]
def _word(r, n, alpha="abc"): return "".join(r.choice(alpha) for _ in range(n))

PROBLEMS = [
 dict(
  id="trail-peak-gain", title="Trail Peak Gain", difficulty=1, tags=["arrays", "one-pass"], skills=["ds-arrays"],
  fn="max_climb", params=[("altitudes", "int[]")], ret="int",
  statement="A hiking app logs the altitude (in metres) at each checkpoint along a trail, in the order a hiker passes them. "
            "The app wants to show the **largest net climb** a hiker could report: pick an earlier checkpoint `i` and a later "
            "checkpoint `j` (`i < j`) and measure `altitudes[j] - altitudes[i]`.\n\nReturn the largest such climb. "
            "If every later checkpoint is lower than or equal to every earlier one, return `0`.",
  constraints=["0 <= len(altitudes) <= 100000", "-10^6 <= altitudes[i] <= 10^6"],
  examples=[([[310, 290, 400, 380, 520, 100]], 230, "Start at 290, finish at 520."), ([[900, 800, 700]], 0, "The trail only descends.")],
  hints=["Two checkpoints matter: where you start and where you finish. Which of the two do you know more about when you scan from left to right?",
         "While scanning, remember the lowest altitude seen so far. At each checkpoint, the best climb ending here is its altitude minus that minimum.",
         "Keep `lowest` and `best`. For each altitude `a`: update `best = max(best, a - lowest)` then `lowest = min(lowest, a)`. Initialise `lowest` with the first value and handle empty input."],
  explanation="Brute force tries every pair (O(n^2)). The best climb that *ends* at checkpoint j is `a[j] - min(a[:j])`, so a single scan that "
              "maintains the running minimum finds the maximum over all j in O(n) time and O(1) extra space. Initialising `best` to 0 "
              "covers the 'never climbs' case and a length-0 or length-1 trail.",
  time="O(n)", space="O(1)",
  ref="""
def max_climb(altitudes):
    best = 0
    lowest = None
    for a in altitudes:
        if lowest is not None:
            best = max(best, a - lowest)
            lowest = min(lowest, a)
        else:
            lowest = a
    return best
""",
  brute="""
def max_climb(altitudes):
    best = 0
    for i in range(len(altitudes)):
        for j in range(i + 1, len(altitudes)):
            best = max(best, altitudes[j] - altitudes[i])
    return best
""",
  public=[([[310, 290, 400, 380, 520, 100]], 230), ([[900, 800, 700]], 0), ([[5, 5, 5]], 0)],
  edge=[("empty trail", [[]]), ("single checkpoint", [[42]]), ("negative altitudes (below sea level)", [[-50, -80, -10, -90]]),
        ("minimum is last", [[3, 9, 1]]), ("climb at the very end", [[10, 9, 8, 100]])],
  gen=lambda r: [_ri(r, r.randint(0, 40), -1000, 1000)], big=lambda r: [_ri(r, 100000, -10**6, 10**6)],
  follow_up="How would you also return the two checkpoint indices?"),

 dict(
  id="merge-bookings", title="Merge Room Bookings", difficulty=2, tags=["arrays", "sorting", "intervals"],
  skills=["ds-arrays", "algo-sorting", "algo-greedy"],
  fn="merge_bookings", params=[("bookings", "int[][]")], ret="int[][]",
  statement="A campus seminar hall receives booking requests as `[start, end]` pairs (in minutes since midnight, `start <= end`). "
            "Requests may overlap or touch (one ends exactly when another starts). Combine every group of overlapping or touching "
            "requests into one block.\n\nReturn the merged blocks sorted by start time. The input list is **not** sorted.",
  constraints=["0 <= len(bookings) <= 20000", "0 <= start <= end <= 1440 * 365"],
  examples=[([[[60, 120], [100, 180], [300, 360], [180, 200]]], [[60, 200], [300, 360]], "[60,120],[100,180] overlap; [180,200] touches the merged block."),
            ([[[500, 510], [10, 20]]], [[10, 20], [500, 510]], "No overlap; only sorting is needed.")],
  hints=["Overlap is easiest to reason about when the requests are ordered by start time. What ordering makes it a left-to-right scan?",
         "Sort by start. Keep a 'current block'. Compare each next request's start to the current block's end.",
         "If `start <= current_end` extend: `current_end = max(current_end, end)`. Otherwise push the current block and begin a new one. Remember to push the last block."],
  explanation="After sorting by start, any request that can merge with the current block must start no later than the block's end, because "
              "everything later starts even later. So one pass suffices; extending uses `max` because a later-starting request can end earlier "
              "than the block (it is fully contained). Cost is dominated by sorting: O(n log n).",
  time="O(n log n)", space="O(n)",
  ref="""
def merge_bookings(bookings):
    out = []
    for s, e in sorted(bookings):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
""",
  brute="""
def merge_bookings(bookings):
    blocks = [list(b) for b in bookings]
    changed = True
    while changed:
        changed = False
        for i in range(len(blocks)):
            for j in range(i + 1, len(blocks)):
                a, b = blocks[i], blocks[j]
                if a[0] <= b[1] and b[0] <= a[1]:
                    blocks[i] = [min(a[0], b[0]), max(a[1], b[1])]
                    del blocks[j]
                    changed = True
                    break
            if changed:
                break
    return sorted(blocks)
""",
  public=[([[[60, 120], [100, 180], [300, 360], [180, 200]]], [[60, 200], [300, 360]]), ([[[500, 510], [10, 20]]], [[10, 20], [500, 510]]),
          ([[[1, 10], [2, 3], [4, 5]]], [[1, 10]])],
  edge=[("empty", [[]]), ("single", [[[5, 5]]]), ("identical intervals", [[[1, 4], [1, 4], [1, 4]]]), ("touching chain", [[[1, 2], [2, 3], [3, 4]]]),
        ("one contains all", [[[0, 100], [10, 20], [30, 40], [50, 60]]])],
  gen=lambda r: [[sorted([r.randint(0, 60), r.randint(0, 60)]) for _ in range(r.randint(0, 12))]],
  big=lambda r: [[sorted([r.randint(0, 10**7), r.randint(0, 10**7)]) for _ in range(20000)]]),

 dict(
  id="product-without-self", title="Everyone Else's Product", difficulty=2, tags=["arrays", "prefix"], skills=["ds-arrays"],
  fn="product_without_self", params=[("nums", "int[]")], ret="int[]",
  statement="A warehouse scanner stores one integer weight factor per crate. For every crate `i`, the scanner must output the **product of all "
            "other crates' factors** (everything except position `i`).\n\nReturn the result array. You may not use division, because some factors can be `0`. "
            "All products fit in a signed 64-bit integer.",
  constraints=["1 <= len(nums) <= 20000", "-10 <= nums[i] <= 10", "No division allowed"],
  examples=[([[2, 3, 4, 5]], [60, 40, 30, 24], ""), ([[1, 0, 3]], [0, 3, 0], "A zero zeros every other answer except its own.")],
  hints=["The answer at i is a product of the elements to its left times the product of the elements to its right.",
         "Build a prefix-product array and a suffix-product array, or compute them in two passes.",
         "Pass 1: `res[i]` = product of everything left of i. Pass 2 (right to left): multiply `res[i]` by a running product of everything right of i."],
  explanation="`left[i] * right[i]` gives the answer without division, so zeros are handled naturally. Doing the right pass in place with a running "
              "variable avoids a second array, giving O(n) time and O(1) extra space beyond the output.",
  time="O(n)", space="O(1) extra",
  ref="""
def product_without_self(nums):
    n = len(nums)
    res = [1] * n
    left = 1
    for i in range(n):
        res[i] = left
        left *= nums[i]
    right = 1
    for i in range(n - 1, -1, -1):
        res[i] *= right
        right *= nums[i]
    return res
""",
  brute="""
def product_without_self(nums):
    out = []
    for i in range(len(nums)):
        p = 1
        for j, v in enumerate(nums):
            if j != i:
                p *= v
        out.append(p)
    return out
""",
  public=[([[2, 3, 4, 5]], [60, 40, 30, 24]), ([[1, 0, 3]], [0, 3, 0]), ([[7]], [1])],
  edge=[("single element", [[9]]), ("two zeros", [[0, 2, 0, 5]]), ("negatives", [[-1, 2, -3]]), ("all ones", [[1, 1, 1, 1]])],
  gen=lambda r: [_ri(r, r.randint(1, 12), -5, 5)], big=lambda r: [[r.choice([1, -1]) for _ in range(20000)]]),

 dict(
  id="first-lone-letter", title="First Lone Letter", difficulty=1, tags=["strings", "hashing"], skills=["ds-strings", "ds-hashing"],
  fn="first_lone_letter", params=[("text", "string")], ret="int",
  statement="A typing-tutor highlights the first character of a sentence that appears **exactly once** in the whole text. "
            "Return the index (0-based) of that character, or `-1` if every character repeats. Comparison is case-sensitive.",
  constraints=["0 <= len(text) <= 100000", "text contains printable ASCII"],
  examples=[(["levelup"], 2, "'l' and 'e' repeat; 'v' (index 2) is the first letter that appears once."), (["aabb"], -1, "Everything repeats.")],
  hints=["You need to know how often each character occurs *before* you can decide which one is unique.",
         "Count occurrences in a dictionary (or fixed-size array) in one pass.",
         "Second pass: return the first index whose character has count 1; otherwise -1."],
  explanation="Two passes: count frequencies (O(n), O(k) space for k distinct characters), then scan left to right for the first count of 1. "
              "A single pass cannot decide uniqueness because a later duplicate may still appear.",
  time="O(n)", space="O(k)",
  ref="""
def first_lone_letter(text):
    counts = {}
    for c in text:
        counts[c] = counts.get(c, 0) + 1
    for i, c in enumerate(text):
        if counts[c] == 1:
            return i
    return -1
""",
  brute="""
def first_lone_letter(text):
    for i, c in enumerate(text):
        if text.count(c) == 1:
            return i
    return -1
""",
  public=[(["levelup"], 2), (["aabb"], -1), (["Aa"], 0)],
  edge=[("empty string", [""]), ("single char", ["z"]), ("unique char last", ["aabbc"]), ("case sensitivity", ["aAbB"]), ("with spaces", ["a b a"])],
  gen=lambda r: [_word(r, r.randint(0, 20), "abcAB ")], big=lambda r: ["ab" * 49999 + "cz"]),

 dict(
  id="run-length-pack", title="Run-Length Pack", difficulty=1, tags=["strings"], skills=["ds-strings"],
  fn="run_length_pack", params=[("text", "string")], ret="string",
  statement="A legacy fax format shrinks text by replacing each run of identical characters with the character followed by the run length. "
            "For example `aaabcc` becomes `a3b1c2`.\n\nReturn the packed string, **unless it is not strictly shorter** than the original, "
            "in which case return the original text unchanged.",
  constraints=["0 <= len(text) <= 100000", "text has lowercase letters only"],
  examples=[(["aaabcc"], "aaabcc", "Packed form a3b1c2 has length 6, not shorter than 6, so the original is returned."), (["aaaaaaaaaab"], "a10b1", "5 < 11, so packed form wins")],
  hints=["Walk through the string and notice when the current character differs from the previous one.",
         "Build the output with a list of pieces and join at the end; do not concatenate strings repeatedly in a loop.",
         "Track the run start. When the run ends, append `char + str(length)`. At the end compare lengths: return packed only when `len(packed) < len(text)`."],
  explanation="One linear scan collects runs. Lengths can exceed one digit (`a10`), so compare the *final* strings rather than predicting lengths. "
              "Using a list and `''.join` keeps it O(n).",
  time="O(n)", space="O(n)",
  ref="""
def run_length_pack(text):
    if not text:
        return text
    parts = []
    run = 1
    for i in range(1, len(text) + 1):
        if i < len(text) and text[i] == text[i - 1]:
            run += 1
        else:
            parts.append(text[i - 1] + str(run))
            run = 1
    packed = "".join(parts)
    return packed if len(packed) < len(text) else text
""",
  brute="""
def run_length_pack(text):
    import itertools
    packed = "".join(k + str(len(list(g))) for k, g in itertools.groupby(text))
    return packed if len(packed) < len(text) else text
""",
  public=[(["aaabcc"], "aaabcc"), (["aaaaaaaaaab"], "a10b1"), (["abc"], "abc")],
  edge=[("empty", [""]), ("single char", ["a"]), ("one long run", ["z" * 500]), ("alternating", ["abababab"]), ("run of exactly 10", ["q" * 10 + "r"])],
  gen=lambda r: ["".join(c * r.randint(1, 12) for c in _word(r, r.randint(0, 6), "abc"))],
  big=lambda r: ["".join(r.choice("ab") * r.randint(1, 30) for _ in range(5000))][:1]),

 dict(
  id="widest-palindrome", title="Widest Mirror Phrase", difficulty=2, tags=["strings", "expand-around-center"], skills=["ds-strings", "algo-two-pointers"],
  fn="widest_palindrome", params=[("text", "string")], ret="string",
  statement="A poet is looking for the longest stretch of a poem that reads the same forwards and backwards (a *contiguous* substring).\n\n"
            "Return that substring. If several have the same maximum length, return the one that appears **first** (leftmost). "
            "For an empty string return an empty string.",
  constraints=["0 <= len(text) <= 1500", "text contains lowercase letters"],
  examples=[(["xabbay"], "abba", "Even-length palindrome centred between the two b's."), (["abc"], "a", "All length-1; the leftmost wins.")],
  hints=["A palindrome is determined by its centre. How many possible centres does a string of length n have?",
         "There are 2n-1 centres (n letters and n-1 gaps). From each, expand outwards while the two ends match.",
         "Keep the best (start, length). Only replace it when a strictly longer palindrome is found so ties keep the leftmost."],
  explanation="Expand-around-centre checks 2n-1 centres, each expansion costing up to O(n), giving O(n^2) time and O(1) space - sufficient for n=1500. "
              "(Manacher's algorithm achieves O(n).) Replacing only on strictly longer matches keeps the leftmost winner because centres are processed left to right "
              "and a leftward-starting equal-length palindrome has an earlier or equal centre.",
  time="O(n^2)", space="O(1)",
  ref="""
def widest_palindrome(text):
    n = len(text)
    best_s, best_len = 0, 0
    for c in range(2 * n - 1):
        l = c // 2
        r = l + (c % 2)
        while l >= 0 and r < n and text[l] == text[r]:
            l -= 1
            r += 1
        length = r - l - 1
        start = l + 1
        if length > best_len or (length == best_len and start < best_s):
            best_s, best_len = start, length
    return text[best_s:best_s + best_len]
""",
  brute="""
def widest_palindrome(text):
    best = ""
    for i in range(len(text)):
        for j in range(i + 1, len(text) + 1):
            s = text[i:j]
            if s == s[::-1] and len(s) > len(best):
                best = s
    return best
""",
  public=[(["xabbay"], "abba"), (["abc"], "a"), (["racecarx"], "racecar")],
  edge=[("empty", [""]), ("single", ["k"]), ("whole string", ["abcba"]), ("tie keeps leftmost", ["abccdeed"]), ("all same letter", ["aaaaaa"])],
  gen=lambda r: [_word(r, r.randint(0, 25), "ab")], big=lambda r: ["a" * 700 + "b" + "a" * 700]),

 dict(
  id="coupon-pair", title="Coupon Pair", difficulty=1, tags=["hashing", "arrays"], skills=["ds-hashing", "ds-arrays"],
  fn="coupon_pair", params=[("values", "int[]"), ("target", "int")], ret="int[]",
  statement="A checkout kiosk must pair exactly two coupons whose face values add up to the customer's `target` discount. "
            "Return the **indices** `[i, j]` with `i < j` of the two coupons. Exactly one valid pair exists in every test, and a coupon cannot be used twice.",
  constraints=["2 <= len(values) <= 100000", "-10^9 <= values[i], target <= 10^9", "Exactly one pair sums to target"],
  examples=[([[8, 3, 11, 7], 14], [1, 2], "3 + 11 = 14"), ([[5, 5], 10], [0, 1], "Equal values at different indices.")],
  hints=["For each value x you are really looking for `target - x`. How can you test 'have I seen that number?' quickly?",
         "A hash map from value to index lets you look up the complement in O(1).",
         "Scan left to right. Before inserting `values[i]`, check whether `target - values[i]` is already in the map; if so return `[map[complement], i]`."],
  explanation="Checking the complement *before* inserting the current value prevents using the same element twice, and handles duplicates like `[5,5]`. "
              "One pass, each lookup O(1) on average.",
  time="O(n)", space="O(n)",
  ref="""
def coupon_pair(values, target):
    seen = {}
    for i, v in enumerate(values):
        if target - v in seen:
            return [seen[target - v], i]
        seen[v] = i
    return []
""",
  brute="""
def coupon_pair(values, target):
    for i in range(len(values)):
        for j in range(i + 1, len(values)):
            if values[i] + values[j] == target:
                return [i, j]
    return []
""",
  public=[([[8, 3, 11, 7], 14], [1, 2]), ([[5, 5], 10], [0, 1]), ([[-3, 4, 90, 3], 0], [0, 3])],
  edge=[("negative and positive", [[-10, 20, 35, -20], 15]), ("pair at the ends", [[1, 2, 3, 4, 9], 10]), ("zeros", [[0, 4, 3, 0], 0])],
  gen=lambda r: _pair_case(r, r.randint(2, 14), 60, 1000), big=lambda r: _pair_case(r, 100000, 10**6, 5 * 10**8)),

 dict(
  id="anagram-clusters", title="Anagram Clusters", difficulty=2, tags=["hashing", "strings"], skills=["ds-hashing", "ds-strings"],
  fn="anagram_clusters", params=[("words", "string[]")], ret="string[][]", compare="unordered_nested",
  statement="A word-game app wants to group words that are made from exactly the same letters (anagrams of one another). "
            "Return a list of groups; each group contains the words (with duplicates preserved) that are anagrams. "
            "**The order of groups and of words inside groups does not matter.**",
  constraints=["0 <= len(words) <= 10000", "1 <= len(word) <= 30", "lowercase letters only"],
  examples=[([["tea", "eat", "tan", "ate", "nat", "bat"]], [["tea", "eat", "ate"], ["tan", "nat"], ["bat"]], "")  ,
            ([["a", "a"]], [["a", "a"]], "Duplicates stay in the same group.")],
  hints=["Two words are anagrams exactly when some 'signature' derived from them is identical. What signature ignores letter order?",
         "Sorted letters of the word (or a 26-count tuple) can serve as a dictionary key.",
         "Map `signature -> list of words`, append each word, then return the dictionary's values."],
  explanation="Sorting each word costs O(L log L); a 26-count tuple key is O(L). Grouping via a hash map yields O(N*L) with count keys. "
              "The order-insensitive judge accepts any ordering of groups and members.",
  time="O(N * L log L)", space="O(N * L)",
  ref="""
def anagram_clusters(words):
    groups = {}
    for w in words:
        groups.setdefault("".join(sorted(w)), []).append(w)
    return list(groups.values())
""",
  brute="""
def anagram_clusters(words):
    used = [False] * len(words)
    out = []
    for i in range(len(words)):
        if used[i]:
            continue
        g = [words[i]]
        used[i] = True
        for j in range(i + 1, len(words)):
            if not used[j] and sorted(words[j]) == sorted(words[i]):
                g.append(words[j])
                used[j] = True
        out.append(g)
    return out
""",
  public=[([["tea", "eat", "tan", "ate", "nat", "bat"]], [["tea", "eat", "ate"], ["tan", "nat"], ["bat"]]), ([["a", "a"]], [["a", "a"]]), ([[]], [])],
  edge=[("empty list", [[]]), ("no anagrams", [["ab", "cd", "ef"]]), ("all one group", [["abc", "bca", "cab", "acb"]]), ("single letters", [["a", "b", "a"]])],
  gen=lambda r: [[_word(r, r.randint(1, 4), "abc") for _ in range(r.randint(0, 10))]],
  big=lambda r: [[_word(r, r.randint(5, 12), "abcdef") for _ in range(10000)]]),

 dict(
  id="balanced-stretches", title="Balanced Stretches", difficulty=2, tags=["hashing", "prefix-sums"], skills=["ds-hashing", "ds-arrays"],
  fn="count_stretches", params=[("nums", "int[]"), ("goal", "int")], ret="int",
  statement="A solar farm records the energy balance (positive = surplus, negative = deficit) of each hour. "
            "Count how many **contiguous stretches** of hours have a total balance of exactly `goal`. "
            "Values can be negative, so a sliding window is *not* sufficient.",
  constraints=["0 <= len(nums) <= 100000", "-1000 <= nums[i] <= 1000", "-10^9 <= goal <= 10^9"],
  examples=[([[1, 2, 3, -3, 3], 3], 5, "[1,2], [3], [1,2,3,-3], [3,-3,3], [3] (last)"), ([[0, 0, 0], 0], 6, "Every non-empty stretch of zeros counts.")],
  hints=["A stretch sum equals the difference of two prefix sums. What must the earlier prefix equal?",
         "If the running total is `s`, you need earlier prefixes equal to `s - goal`. Count how many times each prefix value has occurred.",
         "Keep a dict `freq` starting with `{0: 1}`. For each number update `s`, add `freq.get(s - goal, 0)` to the answer, then increment `freq[s]`."],
  explanation="With prefix sums P, stretch (i, j] has sum P[j]-P[i]. For each j count the i < j with P[i] = P[j]-goal; a hash map of prefix frequencies makes it O(1) each. "
              "Seeding `freq[0]=1` counts stretches that begin at index 0.",
  time="O(n)", space="O(n)",
  ref="""
def count_stretches(nums, goal):
    freq = {0: 1}
    s = 0
    total = 0
    for v in nums:
        s += v
        total += freq.get(s - goal, 0)
        freq[s] = freq.get(s, 0) + 1
    return total
""",
  brute="""
def count_stretches(nums, goal):
    c = 0
    for i in range(len(nums)):
        s = 0
        for j in range(i, len(nums)):
            s += nums[j]
            if s == goal:
                c += 1
    return c
""",
  public=[([[1, 2, 3, -3, 3], 3], 5), ([[0, 0, 0], 0], 6), ([[1, 1, 1], 2], 2)],
  edge=[("empty", [[], 0]), ("single hit", [[5], 5]), ("single miss", [[5], 4]), ("negative goal", [[-1, -1, 1], -2]), ("alternating", [[1, -1, 1, -1], 0])],
  gen=lambda r: [_ri(r, r.randint(0, 15), -4, 4), r.randint(-6, 6)], big=lambda r: [_ri(r, 100000, -3, 3), 5]),
]

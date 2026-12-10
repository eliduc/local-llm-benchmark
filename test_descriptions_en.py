# -*- coding: utf-8 -*-
# English twins of the test titles and one-line summaries, for the English mode of the web page.
#
# DESCRIPTIONS_EN = {test id: {"title": ..., "summary": ...}}
#   * The keys are exactly the test ids of test_descriptions.DESCRIPTIONS, taken from all three suites
#     (coding, text, reason). The ids are unique across the suites, so one flat dict is enough.
#   * "title" is the English twin of the entry's "title"; "summary" is the twin of its "brief" (the
#     one-line summary shown on the test card).
#   * The full task, the answer and the grading text stay Russian in phase 1; in English mode the page
#     shows them under the note "Full description in Russian".
#   * Code names, numbers and units are kept exactly as in the Russian text; only the decimal comma
#     becomes a decimal point (1,8K -> 1.8K). Words in capitals keep the emphasis of the Russian text.
#   * No entry reveals more of an answer than its Russian summary does.
# When a Russian title or brief changes, change its twin here in the same commit.

DESCRIPTIONS_EN = {
    # ---- coding: 30 base tasks, LE and LL, WTF finals A-E ----
    "t01_lis": {
        "title": "Algorithm: longest increasing subsequence",
        "summary": "Function lis(nums)->int: the length of the longest strictly increasing subsequence in O(n log n)."},
    "t02_lru": {
        "title": "Data structure: LRU cache in O(1)",
        "summary": "Class LRUCache(capacity): get(key)->int (-1 if absent), put(key,value); evicts the least recently used; "
                   "get/put in amortized O(1)."},
    "t03_fix_bsearch": {
        "title": "Debugging: fix a binary search",
        "summary": "Fix bsearch(a,target)->int (bugs: fractional mid index, infinite loop, skipped elements). "
                   "Return the index or -1."},
    "t04_roman": {
        "title": "Spec compliance: Roman numerals (round-trip)",
        "summary": "int_to_roman(n) (1..3999) and roman_to_int(s): exact inverses of each other."},
    "t05_parse_logs": {
        "title": "Parsing/regex: parse a web log line",
        "summary": "parse_log_line(line)->dict from a Common Log Format line → ip,user,method,path,status(int),size(int); "
                   "user '-' → None."},
    "t06_sql_nth_salary": {
        "title": "SQL: 2nd-highest distinct salary",
        "summary": "One SQL query (SQLite): the 2nd-highest DISTINCT salary from Employee, column res; NULL if there is none."},
    "t07_rate_limiter": {
        "title": "Concurrency: token-bucket rate limiter",
        "summary": "Thread-safe RateLimiter(rate,capacity): allow(tokens=1)->bool; refill by time.monotonic; guarded by a lock."},
    "t08_refactor": {
        "title": "Refactoring: simplify without changing behavior",
        "summary": "Rewrite categorize(nums)->dict (keys even/odd/neg) cleanly and Pythonically without changing its "
                   "observable behavior; same signature."},
    "t09_fix_failing_test": {
        "title": "Agentic: make a failing test pass",
        "summary": "Fix merge_intervals (merge overlapping intervals, sorted by start); the bug: a nested interval "
                   "shortens the merged one."},
    "t10_html_clock": {
        "title": "Frontend: self-contained digital clock",
        "summary": "One HTML file: a live HH:MM:SS clock, updated once a second, element id='clock', all CSS/JS inline."},
    "t11_regex_match": {
        "title": "Hard DP: regex matching with . and *",
        "summary": "is_match(s,p)->bool: full regex matching, '.'=any character, '*'=zero or more of the preceding one; "
                   "must cover the WHOLE string."},
    "t12_expr_eval": {
        "title": "Parser: evaluate an expression with precedence",
        "summary": "evaluate(expr)->int: + - * / and parentheses, standard precedence, integer division truncating "
                   "toward zero; WITHOUT eval()/exec()."},
    "t13_lfu_cache": {
        "title": "Data structure: LFU cache in O(1)",
        "summary": "LFUCache(capacity): get/put in O(1); evicts the least FREQUENTLY used, ties broken by the least "
                   "recently used."},
    "t14_median_sorted": {
        "title": "Binary search: median of two sorted arrays",
        "summary": "find_median_sorted_arrays(a,b)->float: the median of two sorted arrays; target O(log(m+n))."},
    "t15_sql_streak": {
        "title": "SQL (gaps&islands): longest streak of days",
        "summary": "One SQL query: for each user, the longest run of CONSECUTIVE days; columns user_id, streak; "
                   "ordered by user_id."},
    "t16_min_window": {
        "title": "Strings: minimum window substring",
        "summary": "min_window(s,t)->str: the shortest substring of s that contains all characters of t, counting "
                   "MULTIPLICITY; '' if there is none or t is empty; on a tie, the earliest one."},
    "t17_dijkstra": {
        "title": "Graphs: shortest paths (Dijkstra)",
        "summary": "shortest_path(n,edges,src)->list: minimum distances from src (non-negative weights), -1 for "
                   "unreachable vertices, dist[src]=0."},
    "t18_longest_inc_path": {
        "title": "Grid DP: longest increasing path",
        "summary": "longest_increasing_path(matrix)->int: the longest strictly increasing path (moves up/down/left/right); "
                   "empty matrix → 0."},
    "t19_decode_ways": {
        "title": "DP: number of ways to decode",
        "summary": "decode_ways(s)->int: the number of decodings of a digit string ('1'→A..'26'→Z); leading zeros and "
                   "'0','30','40' are invalid; ''→0."},
    "t20_sql_hierarchy": {
        "title": "SQL (recursive CTE): depth in a hierarchy",
        "summary": "One SQL query (recursive CTE): the depth of each employee (root=1); columns id, level; ordered by id."},
    "t21_pricing": {
        "title": "Bug fix (project): wrong discount in the cart",
        "summary": "Project pricing.py/cart.py: the discount is subtracted as a fraction instead of a percentage of the "
                   "price. Fix line_total with a minimal change."},
    "t22_graph": {
        "title": "Bug fix (project): undirected graph",
        "summary": "Project graph.py/paths.py: add_edge does not add the reverse edge (the graph must be undirected). "
                   "Fix it."},
    "t23_leap": {
        "title": "Bug fix (project): leap year rule",
        "summary": "Project calendar: is_leap checks only /4 and ignores the century rule (/100 and /400). Fix it."},
    "t24_tokenizer": {
        "title": "Bug fix (project): tokenizing multi-digit numbers",
        "summary": "Project tokenizer/evaluator: the tokenizer splits multi-digit numbers into single digits. "
                   "Group consecutive digits into one number."},
    "t25_memoize": {
        "title": "Bug fix (project): cache key over all arguments",
        "summary": "Project cache/compute: memoize keys only on the first argument. Key on the whole args tuple."},
    "t26_sudoku": {
        "title": "Hardest: sudoku solver",
        "summary": "solve_sudoku(board)->grid: solve a 9×9 sudoku (0=empty); return the full grid, consistent with "
                   "the givens."},
    "t27_skyline": {
        "title": "Hardest: the skyline problem",
        "summary": "get_skyline(buildings)->list: the skyline as key points [x,height] from left to right, with no "
                   "redundant points; the last point has height=0."},
    "t28_text_justify": {
        "title": "Hardest: full text justification",
        "summary": "full_justify(words,maxWidth)->list: lines of exactly maxWidth; extra spaces go to the gaps on the "
                   "left; a single word and the last line are left-aligned."},
    "t29_max_flow": {
        "title": "Hardest: maximum flow (Edmonds-Karp)",
        "summary": "max_flow(n,edges,s,t)->int: the value of the maximum flow from s to t; edges [u,v,cap], cap>=0, "
                   "parallel edges are possible."},
    "t30_word_break2": {
        "title": "Hardest: Word Break II (all segmentations)",
        "summary": "word_break(s,words)->list: ALL sentences obtained by splitting s into dictionary words (words may "
                   "be reused)."},
    "t_longctx_early": {
        "title": "Long context: bug at the start (LE)",
        "summary": "In a large module (~54K tokens, 900 functions) ONE bug is planted AT THE START; find and fix it "
                   "without breaking anything else."},
    "t_longctx_late": {
        "title": "Long context: bug at the end (LL)",
        "summary": "Same as LE, but the bug is planted AT THE END of the ~54K-token module: a test of attention to the "
                   "end of a long context."},
    "wtf_a_mincut": {
        "title": "WTF-2026 A · Min-cut of the minimum-weight graph",
        "summary": "Given a weighted tree T (N vertices). In the complete graph G the capacity of edge (i,j) = the "
                   "minimum edge weight on the path i→j in T. Output the sum of the min-cuts f(i,j) over all pairs "
                   "i<j, mod 998244353."},
    "wtf_b_window": {
        "title": "WTF-2026 B · Window records",
        "summary": "Given a sequence A of length N. Count the sequences x (1≤x_i≤A_i) for which there is a permutation "
                   "p of (1..2N−1) such that the i-th window of length N has exactly x_i positions that are prefix "
                   "maxima. Answer mod 998244353."},
    "wtf_c_descents": {
        "title": "WTF-2026 C · Sum by the number of descents",
        "summary": "Given a strictly increasing A of length N. For each d=0..N−1, output the sum of the product "
                   "∏(i+x_i) over all permutations x with exactly d descents, mod 998244353."},
    "wtf_d_adjswap": {
        "title": "WTF-2026 D · Lexicographic maximum by adjacent swaps",
        "summary": "Given permutations P≤Q (lexicographically). Swapping adjacent elements of P (each pair of values "
                   "at most once, and P≤Q after every swap), make P lexicographically as large as possible. "
                   "Output the final P."},
    "wtf_e_evenrows": {
        "title": "WTF-2026 E · Even rows",
        "summary": "Given an N×M board with chips. For a range of rows [L,R], f(L,R) is the minimum number of moves "
                   "(a chip moves to an adjacent cell of the sub-board) so that every row holds an even number of "
                   "chips (0 if impossible). Output the sum of f(L,R) over all [L,R], mod 998244353."},

    # ---- text: 10 tasks ----
    "t01_sentiment": {
        "title": "Review sentiment",
        "summary": "Classify the sentiment of a review in ONE word: positive, negative or neutral (output only the word)."},
    "t02_extract_fields": {
        "title": "Field extraction to JSON",
        "summary": "From a sentence, extract the customer's name, the date (ISO YYYY-MM-DD) and the amount (a plain "
                   "number) → JSON with keys name,date,amount."},
    "t03_intent": {
        "title": "Intent classification",
        "summary": "Assign a support message to one of 5 intents: billing, technical_support, cancellation, shipping, "
                   "account_access (the name only)."},
    "t04_format_rules": {
        "title": "Following a strict format",
        "summary": "Summarize a paragraph in EXACTLY 3 bullets: each starts with '- ', has ≤10 words, its first word is "
                   "a capitalized verb, no proper names/brands/models."},
    "t05_multihop_qa": {
        "title": "Multi-hop QA",
        "summary": "From a paragraph, answer with a city name: the retreat will be held in the city of last year's "
                   "gala (requires chaining two facts)."},
    "t06_summary": {
        "title": "Summary",
        "summary": "Condense an article into a summary of AT MOST 60 words (and ≥12), keeping the main facts."},
    "t07_ner_roundtrip": {
        "title": "NER: anonymization ↔ de-anonymization",
        "summary": "Find the named entities, replace each with a placeholder [TYPE_N], give the mapping, then RESTORE "
                   "the original text. Return JSON {anonymized,mapping,deanonymized}."},
    "t08_triples": {
        "title": "Relation graph (triples)",
        "summary": "Extract the relations in a paragraph as a JSON array of triples {subject,relation,object}; "
                   "relation ONLY from: works_at, located_in, manages, founded."},
    "t09_needle_longctx": {
        "title": "Needle in a haystack: one line in a ~1.8K-token log",
        "summary": "In a log of 90 look-alike distractor entries (≈9K characters, ≈1.8K tokens), find the ONE inserted "
                   "detail: the code name of the autumn release. Answer in one word."},
    "t10_redact_structure": {
        "title": "PII redaction + structure",
        "summary": "Replace all PII (names, emails, phone numbers, IDs) with [REDACTED], rewrite formally, return JSON "
                   "{redacted_text, entities_removed, word_count}; keep the non-PII facts."},

    # ---- reason: 10 tasks ----
    "t01": {
        "title": "Arithmetic in stages",
        "summary": "Tank: starts at 11 L; inflow 20 L/min × 6 min, then outflow 7 L/min × 5 min. How many liters are "
                   "there at the end?"},
    "t02": {
        "title": "System of linear equations",
        "summary": "Solve the system for x: 2x+5y=39; 4x+3y=43."},
    "t03": {
        "title": "Inclusion–exclusion (3 sets)",
        "summary": "How many integers from 1 to 1213 inclusive are divisible by at least one of 3, 5 or 7?"},
    "t04": {
        "title": "Last 3 digits of a power",
        "summary": "Find the last three digits of 27^176 (that is, 27^176 mod 1000, a number 0–999)."},
    "t05": {
        "title": "Conditional probability (Bayes)",
        "summary": "Box1: 3 red/3 blue; Box2: 5 red/4 blue. A box was picked with equal probability and a red ball was "
                   "drawn. What is the probability that it came from Box1? An irreducible fraction a/b."},
    "t06": {
        "title": "Chinese remainder theorem",
        "summary": "The smallest POSITIVE n: n≡4 (mod 11), n≡1 (mod 5), n≡8 (mod 13)."},
    "t07": {
        "title": "Counting with constraints — CEILING task",
        "summary": "How many 4-digit numbers (1000–9999) have four DIFFERENT digits AND are divisible by 13?"},
    "t08": {
        "title": "Logic grid 4×3",
        "summary": "Four people, each with their own profession and drink; from 9 clues, determine Ada's profession. "
                   "(Unique solution.)"},
    "t09": {
        "title": "Knights and knaves (5, nested)",
        "summary": "An island of knights (who tell the truth) and knaves (who lie); 5 inhabitants make statements "
                   "about each other. Is Fi a knight or a knave?"},
    "t10": {
        "title": "Zebra puzzle 4×4",
        "summary": "Four houses in a row, 4 attributes each (color, nationality, pet, drink); from 12 clues, determine "
                   "who keeps the dog."},
}

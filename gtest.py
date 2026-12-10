import json, grader
tests = {t["id"]: t for t in json.load(open("tests4.json", encoding="utf-8"))["tests"]}

# t21: correct fix vs no-op (still buggy)
t = tests["t21_pricing"]
good = "```python\n# file: pricing.py\ndef line_total(price, qty, discount_pct):\n    discounted = price - price * discount_pct / 100\n    return discounted * qty\n```"
noop = "```python\n# file: pricing.py\ndef line_total(price, qty, discount_pct):\n    discounted = price - discount_pct / 100\n    return discounted * qty\n```"
print("t21 good ->", grader.run_project(t, good))
print("t21 noop ->", grader.run_project(t, noop))

# t23: correct fix with NO header (heuristic mapping) vs unrelated block
t23 = tests["t23_leap"]
good_nohdr = "```python\ndef is_leap(year):\n    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)\n```"
print("t23 good(no header) ->", grader.run_project(t23, good_nohdr))

# t22: fix in graph.py
t22 = tests["t22_graph"]
g22 = "```python\n# file: graph.py\nclass Graph:\n    def __init__(self):\n        self.adj = {}\n    def add_edge(self, u, v):\n        self.adj.setdefault(u, []).append(v)\n        self.adj.setdefault(v, []).append(u)\n    def neighbors(self, u):\n        return self.adj.get(u, [])\n```"
print("t22 good ->", grader.run_project(t22, g22))

import json, grader
t = {x["id"]: x for x in json.load(open("tests_longctx.json", encoding="utf-8"))["tests"]}["t_longctx_early"]
def wrap(fn): return "```python\n" + fn + "\n```"
good = wrap("def f40(n):\n    return n*6+31")     # correct (C(40)=6, D(40)=31)
bad = wrap("def f40(n):\n    return n*6+34")       # still buggy
wrong = wrap("def f1(n):\n    return n*3+8")       # fixes the wrong function
for name, resp in [("good", good), ("buggy", bad), ("wrongfn", wrong)]:
    print(name, "->", grader.run_python(grader.extract_code(resp, "python"), t["asserts"], preamble=t["preamble"]))

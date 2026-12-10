"""Generate tests_longctx.json: the two long-context bug-fix tasks (900 functions, one wrong constant).

Run:  python gen_longctx.py            writes tests_longctx.json next to this script
      python gen_longctx.py --check    exit 1 if tests_longctx.json is missing or is not exactly what
                                       this script writes; nothing is written

PROMPTS ARE FROZEN. 220 models were generated against these two prompts and cannot be re-run, so the
`prompt` strings this script produces must stay byte-identical for ever. The guard is the sha256
manifest below: the script refuses to write whenever a prompt it has built differs from its frozen
hash - whether or not a tests_longctx.json is on disk. (Until 2026-12-06 it compared with the
existing file only: an edit to this generator went through unnoticed once that file was missing,
and a truncated file crashed the script.) An existing file whose prompts differ from the frozen
ones is not overwritten either - that is a file somebody edited; delete it and re-run.

What the prompt shows and what the grader checks are two different things since 2026-12-05
(audit #12). The prompt ends with a "failing test" of eight lines `assert fK(7) == value`. The
grader used to run exactly those eight lines, i.e. every function was checked on the single input
the model had been shown. A repair that fits a constant to that one point - `return n * 10 + 3`
equals 73 at n = 7, the true function is `n * 6 + 31` - therefore passed without the model having
located the function body in the 185k-character context, which is the skill the task is named
for; 9 passing cells were of that kind. The hidden `asserts` now check the same eight functions on
HIDDEN_NS as well. The values come from the generating formula f_i(n) = n*C(i) + D(i), never
from the (deliberately buggy) module text.
"""
import hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "tests_longctx.json")

# sha256 of the two prompts as the 220 models received them (the same values as in selftest_coding_tests.py)
FROZEN_PROMPT_SHA256 = {
    "t_longctx_early": "39a2a66e44d2bf62e90d42324ef94cd282818312a169fb1cb88cd818aa82f31f",
    "t_longctx_late": "57bbd0e90c6b7d63278e90111dbc72a453d563c5723b845c4b98194b711a03e4",
}

VISIBLE_N = 7              # the one input the prompt's "failing test" shows - part of the frozen prompt
HIDDEN_NS = (0, 1, 100)    # further inputs, checked by the grader only (never shown to the model)

def C(i): return (i % 9) + 2
def D(i): return (i * 7) % 50 + 1

def picks_for(n_funcs, bug_idx):
    """The eight functions named in the failing test: the buggy one and seven spread over the module."""
    return sorted(set([bug_idx, 1, n_funcs // 7, n_funcs // 3, n_funcs // 2,
                       (2 * n_funcs) // 3, (5 * n_funcs) // 6, n_funcs - 2]))

def build(n_funcs, bug_idx, tag):
    parts = []
    for i in range(n_funcs):
        c, d = C(i), D(i)
        doc = ('"""Stage %d of the legacy numeric pipeline: multiply the input by %d, then add %d. '
               'Keep node ordering stable for reproducibility; downstream stages depend on it."""' % (i, c, d))
        shift = d + 3 if i == bug_idx else d  # the single planted bug: wrong additive constant
        parts.append("def f%d(n):\n    %s\n    return n * %d + %d\n" % (i, doc, c, shift))
    module = "\n".join(parts)
    picks = picks_for(n_funcs, bug_idx)
    # shown to the model (frozen): one input per function
    visible = "\n".join("assert f%d(%d) == %d, 'f%d wrong'" % (i, VISIBLE_N, VISIBLE_N * C(i) + D(i), i) for i in picks)
    # checked by the grader only: the same functions on other inputs
    hidden = "\n".join("assert f%d(%d) == %d, 'f%d wrong at n=%d'" % (i, n, n * C(i) + D(i), i, n)
                       for i in picks for n in HIDDEN_NS)
    prompt = (
        "Below is a Python module `pipeline.py` containing %d functions. A unit test FAILS because "
        "EXACTLY ONE function has a wrong additive constant. Read the module and the failing test, "
        "identify the single buggy function, and return ONLY its corrected definition in one "
        "```python code block (just that one function).\n\n```python\n%s\n```\n\nFailing test:\n"
        "```python\n%s\n```\n" % (n_funcs, module, visible)
    )
    return {"id": "t_longctx_%s" % tag, "title": "Long-context bug-fix (%s, %d funcs)" % (tag, n_funcs),
            "category": "long-context", "lang": "python", "prompt": prompt,
            "verify_type": "python", "preamble": module, "asserts": visible + "\n" + hidden}

def build_all():
    return [build(900, 40, "early"), build(900, 860, "late")]

def prompt_sha(prompt):
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def render(tests):
    return json.dumps({"tests": tests}, ensure_ascii=False)


def main(out=OUT, argv=()):
    """Write `out`; with argv ("--check",) only compare: -> 0 when `out` is exactly what this generator
    writes, 1 when it is missing or differs, and nothing is written.

    Any other argument is refused. Until 2026-12-06 the script ignored its arguments, so
    `python gen_longctx.py --check` - what its sibling gen_tests_all.py offers - REWROTE the file
    and printed two lines that read like a report."""
    unknown = [a for a in argv if a != "--check"]
    if unknown:
        sys.exit("gen_longctx.py: unknown argument %s. The only option is --check (compare, write nothing); "
                 "without arguments the file is rewritten." % " ".join(unknown))
    tests = build_all()
    # Contract: prompts never change. A generator edit that alters one must not reach the file -
    # with or without an existing file to compare with.
    changed = [t["id"] for t in tests if prompt_sha(t["prompt"]) != FROZEN_PROMPT_SHA256.get(t["id"])]
    if changed:
        sys.exit("REFUSING to write %s: the prompt this generator builds for %s differs from its frozen sha256, "
                 "and prompts are frozen (models already generated against them cannot be re-run)."
                 % (out, ", ".join(changed)))
    if "--check" in argv:
        name = os.path.basename(out)
        if not os.path.exists(out):
            print("%s does not exist - run gen_longctx.py" % name)
            return 1
        with open(out, "rb") as f:
            same = f.read() == render(tests).encode("utf-8")
        print("%s is up to date (%d tests)" % (name, len(tests)) if same else
              "%s is NOT what gen_longctx.py writes (edited, truncated or out of date) - run gen_longctx.py" % name)
        return 0 if same else 1
    if os.path.exists(out):
        try:
            with open(out, encoding="utf-8") as f:
                current = {t["id"]: t["prompt"] for t in json.load(f)["tests"]}
        except (ValueError, KeyError, TypeError) as e:     # truncated, empty or not the expected shape
            print("note: the existing %s is unreadable (%s: %s) - regenerating it" % (out, type(e).__name__, str(e)[:100]))
            current = {}
        edited = [t["id"] for t in tests if t["id"] in current and current[t["id"]] != t["prompt"]]
        if edited:
            sys.exit("REFUSING to write %s: the prompt of %s in the existing file would change - the file holds "
                     "a prompt that is not the frozen one. Prompts are frozen (models already generated against "
                     "them cannot be re-run); if the file was edited by mistake, delete it and re-run."
                     % (out, ", ".join(edited)))
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(render(tests))
    shown = len(picks_for(900, 40))
    for t in tests:
        total = t["asserts"].count("\n") + 1
        # No token estimate is printed: this line used to say "~tokens: 46196" (characters / 4), while the
        # engines counted 52,998-53,917 prompt tokens in the rows that record it (test_descriptions.py: ~54K).
        print("wrote %s: prompt %d characters | %d asserts run by the grader (%d shown in the prompt + %d hidden)"
              % (t["id"], len(t["prompt"]), total, shown, total - shown))
    return 0


if __name__ == "__main__":
    sys.exit(main(argv=sys.argv[1:]))

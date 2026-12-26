"""Strict grading of a program: python grade.py <program.py> <task letter>
or of the last code block of each answer in a file of rows: python grade.py <rows.jsonl> [part of the model name] [task letters]

First make the cases: python gen_cases.py. The limit is 60 s for one input file; a run is stopped at 120 s, and one between 60 and
120 s is reported as slow. numpy may be used.

The program is started by the launcher of the benchmark's grader (../grader.py): an own working directory, a scrubbed environment,
limits on memory, processes and output, and at the time limit the whole process tree ends. SECURITY.md says what this does not stop:
the program can still read files and use the network. Read a program that a model wrote before you run it.
"""
import glob
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import grader

LIMIT, STOP = 60, 120
grader.JOB_PROCESS_MEMORY_BYTES = grader.JOB_MEMORY_BYTES = 2 * 1024 ** 3        # the full-size cases need more than the coding tests
grader._SAFE_ENV["PYTHONPATH"] = os.path.dirname(os.path.dirname(os.path.abspath(numpy.__file__)))  # numpy may lie in the user's folder


def run(code, case):
    """one input file -> (case, "ok" or what is wrong, seconds)"""
    want = open(case[:-3] + ".out", encoding="utf-8").read().split(); text = open(case, encoding="utf-8").read(); box = None
    try:
        box, cwd = grader._new_sandbox(); prog = os.path.join(box, "prog.py"); grader._put(prog, code); t = time.time()
        try: r = grader._run_child(prog, cwd, STOP, stdin=text, tmp=os.path.join(box, grader._SANDBOX_TMP))
        except subprocess.TimeoutExpired: return case, "TIME over %d s" % STOP, STOP
        s = time.time() - t; got = r.stdout.split()
    finally:
        if box: grader._remove_sandbox(box)
    if r.returncode: return case, "CRASH " + grader._last_error_line(r)[-90:] + grader._limit_note(r), s
    if want and got != want: return case, "WRONG (%d of %d values differ)" % (sum(a != b for a, b in zip(got, want)) + abs(len(got) - len(want)), len(want)), s
    if not got: return case, "NO OUTPUT", s
    return case, "ok" if s <= LIMIT else "SLOW", s


def grade(code, letter, name):
    cases = sorted(glob.glob(os.path.join(HERE, "cases", letter + "_*.in")))
    if not cases: sys.exit("no cases of task %s: run gen_cases.py %s first" % (letter, letter))
    big = [c for c in cases if os.path.getsize(c) > 1000000 or "full" in c or "rows_" in c]; R = []
    for part, workers in (([c for c in cases if c not in big], 4), (big, 3)):
        with ThreadPoolExecutor(workers) as ex: R += ex.map(lambda c: run(code, c), part)
    bad = [r for r in R if r[1] != "ok"]; wrong = [r for r in bad if not r[1].startswith(("SLOW", "TIME"))]
    v = "SOLVED" if not bad else "WRONG ANSWERS" if wrong else "RIGHT BUT TOO SLOW"
    print("%s | task %s | %s | %d of %d cases ok | longest %.1f s" % (name, letter, v, len(R) - len(bad), len(R), max(r[2] for r in R)), flush=True)
    for c, x, s in bad: print("     ", os.path.basename(c)[:-3], x, "%.1f s" % s, flush=True)
    return v


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    a = sys.argv[1]
    if a.endswith(".jsonl"):
        part = sys.argv[2] if len(sys.argv) > 2 else ""; let = sys.argv[3].upper() if len(sys.argv) > 3 else "ABCDE"
        for l in open(a, encoding="utf-8-sig"):
            if not l.strip(): continue
            r = json.loads(l); t = re.match(r"wtf_([a-e])_", r.get("test_id", ""))
            if not t or part not in r["model"] or t[1].upper() not in let or not r.get("response"): continue
            c = re.findall(r"```(?:python|py)?[^\n]*\n(.*?)```", r["response"], re.S)
            print("#", r["model"], r["test_id"], "tokens", r.get("eval_count"), flush=True)
            if not c: print("      no finished program in the answer"); continue
            grade(c[-1], t[1].upper(), r["model"][:24])
    else:
        if len(sys.argv) < 3 or sys.argv[2].upper() not in list("ABCDE"): sys.exit(__doc__)
        sys.exit(grade(open(a, encoding="utf-8").read(), sys.argv[2].upper(), os.path.basename(a)) != "SOLVED")

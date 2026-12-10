# -*- coding: utf-8 -*-
"""Regression test: the normalisers must refuse coding rows (audit 2026-12-05, #18).

    python -B selftest_normalize_guard.py              the three scripts next to this file
    python -B selftest_normalize_guard.py --src DIR    another version of them

Exit code 0 = all checks passed, 1 = at least one failed. Against the pre-audit copies
(--src _backup_pre_audit_20261205) it MUST fail: that code rewrites the coding file by default.

How it stays away from the real corpus. Nothing is imported and nothing is run in place. For
every case the three scripts and response_norm.py are COPIED into a fresh temporary directory
together with small synthetic results files, and the copies are started there as subprocesses,
with --apply where the case needs it. Both versions of the scripts look for their files either
next to themselves or in the current directory, and both are that temporary directory. As a last
check the size and mtime of the real results_*.jsonl beside this file are compared before and after.

What is checked (old = pre-audit behaviour that each check would catch):
  default runs   all three scripts leave results_new.jsonl byte-identical and write no backup of
                 it, while text and reasoning rows ARE normalised (old: normalize_channel_rows.py
                 and normalize_all.py rewrote the coding file)
  refusal        a coding file named with --file is refused: exit code 2, the word REFUSED, no
                 byte changed; and the refusal is all-or-nothing across the named files
  by content     the guard looks at the rows' tier, not at the file name: a coding file under
                 another name, a legacy coding tier, rows without a tier, one coding row in a
                 text file - all refused
  override       only the full flag --unsafe-rewrite-coding-rows lifts the refusal; an
                 abbreviation does not; with it the rows really are rewritten (which also proves
                 the fixtures are rows a normaliser WOULD change)
  location       normalize_all.py works on the files next to it, not on the current directory

Added after the review of 2026-12-05 ("reviewed" = the first audit-fix version, which had these
defects; the scripts as they were before the audit had no --file option at all):
  named twice    a file given twice with --file (same spelling, relative + absolute, other case)
                 is processed once and its backup holds the RAW original (reviewed: the second
                 rename put the normalised file over the backup - the raw rows existed nowhere)
  backups        a backup that already exists is never overwritten
  missing file   a name given with --file that does not exist stops the run with exit code 2 and
                 nothing written; a default target that is absent is still only a notice
  one line       a row that holds U+2028 / U+2029 / U+0085 or a lone surrogate, raw or rewritten,
                 stays ONE parsable line (reviewed and pre-audit: the row was cut into fragments,
                 and a lone surrogate left an EMPTY live file)
  only the rows  every line except the rewritten rows is byte-identical, terminator included; a
                 response that is not a string is not touched
  repeated key   a row that repeats a JSON key ({"tier":"new","tier":"text"}) is refused, and is
                 not rewritten even under the override
  one model      a per-model run on a coding file holding only that model's rows is refused
  console        a model name the console encoding cannot show does not end the run
  safe write     a file that another program writes after it was read (before or while the backup
                 is made) is not replaced; a write that fails (read-only file, file held open)
                 leaves the original in place and no temporary file or backup behind

The "safe write" cases that need another program to act at an exact moment call scan() and
write_plan() of the box's copy directly; everything else goes through the command line.
"""
import json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = ["normalize_channel_rows.py", "normalize_all.py", "normalize_sweep.py"]
SUPPORT = ["response_norm.py"]
OVERRIDE = "--unsafe-rewrite-coding-rows"
M1, M2 = "hf.co/acme/Alpha-9B-GGUF:Q4_K_M", "beta:27b"


def row(model, tier, test_id, response, **extra):
    d = {"tier": tier, "model": model, "test_id": test_id, "ok_http": True, "tok_s": 50.0,
         "eval_count": 123, "response": response}
    d.update(extra)
    return json.dumps(d, ensure_ascii=False, separators=(",", ":"))


# Every response marked "changes" is one that response_norm.normalize() rewrites.
THINK_CODE = "<think>\ndraft:\n```python\ndef f():\n    return 1\n```\n</think>\n```python\ndef f():\n    return 2\n```"
CLOSE_ONLY_CODE = "first I will write a loop\n</think>\n```python\nprint(2)\n```"
HARMONY_CODE = ("to=self<|message|>the user wants code<|eom|>"
                "<|start|>assistant to=user<|message|>```python\nprint(3)\n```<|eot|>")
PLAIN_CODE = "```python\nprint(4)\n```"

CODING = [row(M1, "new", "t01", THINK_CODE),             # changes
          row(M1, "new_big", "t02", CLOSE_ONLY_CODE),    # changes
          row(M2, "new", "t01", HARMONY_CODE),           # changes
          row(M2, "new", "t03", PLAIN_CODE)]
TEXT = [row(M1, "text", "x01", "<think>counting words</think>\nFinal answer: 42"),       # changes
        row(M2, "text", "x01", "to=self<|message|>hmm<|eom|><|start|>assistant to=user<|message|>blue<|eot|>"),  # changes
        row(M2, "text", "x02", "plain answer"),
        "this line is not json {"]                       # must survive byte for byte
REASON = [row(M1, "reason3", "r01", "<think>7 times 6</think>\nFinal answer: 42"),       # changes
          row(M1, "reason3_big", "r02", "try 13, no, 17\n</think>\nFinal answer: 17"),   # changes
          row(M2, "reason3", "r01", "Final answer: 5")]
TEXT_WANT = {(M1, "x01"): "Final answer: 42", (M2, "x01"): "blue", (M2, "x02"): "plain answer"}
REASON_WANT = {(M1, "r01"): "Final answer: 42", (M1, "r02"): "Final answer: 17", (M2, "r01"): "Final answer: 5"}

FIXTURES = {"results_new.jsonl": CODING, "results_text.jsonl": TEXT, "results_reason3.jsonl": REASON}


def write_lines(path, lines):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


class Box:
    """A private copy of the scripts plus synthetic results files."""

    def __init__(self, src, extra=None):
        self.dir = tempfile.mkdtemp(prefix="selftest_normguard_")
        assert os.path.realpath(self.dir) != os.path.realpath(HERE)
        assert os.path.realpath(self.dir) != os.path.realpath(src)
        for f in SCRIPTS + SUPPORT:
            shutil.copyfile(os.path.join(src, f), os.path.join(self.dir, f))
        for name, lines in dict(FIXTURES, **(extra or {})).items():
            write_lines(os.path.join(self.dir, name), lines)
        self.before = self.snapshot()

    def snapshot(self, sub=""):
        d = os.path.join(self.dir, sub)
        out = {}
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f)
            if os.path.isfile(p) and not f.endswith(".py"):
                with open(p, "rb") as fh:
                    out[f] = fh.read()
        return out

    def run(self, script, *args, cwd=None, env=None):
        full = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        full.update(env or {})
        p = subprocess.run([sys.executable, "-B", os.path.join(self.dir, script)] + list(args),
                           cwd=cwd or self.dir, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=120, env=full, stdin=subprocess.DEVNULL)
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    def py(self, code, *args):
        """Run a snippet with the box's copy of the scripts importable (never the real ones)."""
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        env.pop("PYTHONPATH", None)
        p = subprocess.run([sys.executable, "-B", "-c", code, self.dir] + list(args), cwd=self.dir,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
                           env=env, stdin=subprocess.DEVNULL)
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    def put(self, name, data):
        with open(os.path.join(self.dir, name), "wb") as fh:
            fh.write(data)
        self.before = self.snapshot()

    def get(self, name):
        with open(os.path.join(self.dir, name), "rb") as fh:
            return fh.read()

    def strays(self, name):
        """Backups and temporary files of `name` lying in the box."""
        return sorted(f for f in os.listdir(self.dir) if f.startswith(name + "."))

    def untouched(self, name):
        """The file has its original bytes and no backup of it was written."""
        now = self.snapshot()
        if now.get(name) != self.before.get(name):
            return "%s was REWRITTEN" % name
        baks = [f for f in now if f.startswith(name + ".bak")]
        return ("backup written: %s" % baks) if baks else ""

    def responses(self, name):
        out = {}
        with open(os.path.join(self.dir, name), encoding="utf-8") as fh:
            for ln in fh.read().splitlines():
                try:
                    d = json.loads(ln)
                except ValueError:
                    continue
                out[(d["model"], d["test_id"])] = d["response"]
        return out

    def close(self):
        for base, _dirs, names in os.walk(self.dir):    # a read-only file would keep the box on disk
            for n in names:
                try:
                    os.chmod(os.path.join(base, n), 0o666)
                except OSError:
                    pass
        shutil.rmtree(self.dir, ignore_errors=True)


RESULTS = []


def check(name, problem):
    """problem: '' / None / False when fine, else a description of what went wrong."""
    RESULTS.append((name, problem or ""))
    print(("ok    " if not problem else "FAIL  ") + name + ((": " + str(problem)) if problem else ""))


def tail(out, n=3):
    return " | ".join(out.strip().splitlines()[-n:])


def args_for(script, *rest):
    return ([M1] if script == "normalize_channel_rows.py" else []) + list(rest)


def cases(src):
    # ---- default runs --------------------------------------------------------------------
    for script in SCRIPTS:
        b = Box(src)
        try:
            rc, out = b.run(script, *args_for(script, "--apply"))
            check("default --apply, %s: results_new.jsonl untouched" % script, b.untouched("results_new.jsonl"))
            check("default --apply, %s: exit code 0" % script, "" if rc == 0 else "rc=%s %s" % (rc, tail(out)))
            # positive control: the run did its sanctioned job, so "untouched" above is not a crash
            only_m1 = script == "normalize_channel_rows.py"
            for name, want in (("results_text.jsonl", TEXT_WANT), ("results_reason3.jsonl", REASON_WANT)):
                got = b.responses(name)
                bad = [k for k, v in want.items() if (not only_m1 or k[0] == M1) and got.get(k) != v]
                check("default --apply, %s: %s rows normalised" % (script, name), ("not normalised: %s" % bad) if bad else "")
            if only_m1:
                raw = {(json.loads(l)["model"], json.loads(l)["test_id"]): json.loads(l)["response"] for l in TEXT[:3]}
                got = b.responses("results_text.jsonl")
                check("per-model run leaves the other model's rows alone",
                      "" if got[(M2, "x01")] == raw[(M2, "x01")] else "row of %s was rewritten" % M2)
            with open(os.path.join(b.dir, "results_text.jsonl"), encoding="utf-8") as fh:
                check("default --apply, %s: a non-JSON line survives byte for byte" % script,
                      "" if TEXT[3] in fh.read().splitlines() else "line lost or altered")
            if script == "normalize_sweep.py":
                mid = b.snapshot()
                rc2, out2 = b.run(script, "--apply")
                check("second pass changes nothing (idempotent)",
                      "" if (rc2 == 0 and b.snapshot() == mid) else "rc=%s, files differ after a second pass" % rc2)
        finally:
            b.close()

    for script in SCRIPTS:
        b = Box(src)
        try:
            rc, out = b.run(script, *args_for(script))
            check("dry run, %s: no file written" % script,
                  "" if (rc == 0 and b.snapshot() == b.before) else "rc=%s, files changed: %s" % (rc, tail(out)))
        finally:
            b.close()

    # ---- refusal -------------------------------------------------------------------------
    for script in SCRIPTS:
        b = Box(src)
        try:
            rc, out = b.run(script, *args_for(script, "--file", "results_new.jsonl", "--apply"))
            check("--file results_new.jsonl, %s: untouched" % script, b.untouched("results_new.jsonl"))
            check("--file results_new.jsonl, %s: exit code 2 and REFUSED" % script,
                  "" if (rc == 2 and "REFUSED" in out) else "rc=%s %s" % (rc, tail(out)))
        finally:
            b.close()

    b = Box(src)
    try:
        rc, out = b.run("normalize_sweep.py", "--file", "results_text.jsonl", "--file", "results_new.jsonl", "--apply")
        check("refusal is all-or-nothing: the text file named beside a coding file is not written either",
              "" if (rc == 2 and b.snapshot() == b.before) else "rc=%s, something was written: %s" % (rc, tail(out)))
    finally:
        b.close()

    # ---- the guard reads the tier, not the file name -------------------------------------
    disguised = {
        "results_study_new.jsonl": CODING,                                             # coding, other name
        "old_coding.jsonl": [row(M1, "5090_32GB", "t01", THINK_CODE)],                 # legacy coding tier
        "no_tier.jsonl": [json.dumps({"model": M1, "test_id": "t01", "response": THINK_CODE})],
        "mixed.jsonl": TEXT[:3] + [row(M1, "new", "t01", THINK_CODE)],                 # one coding row
    }
    for name in disguised:
        b = Box(src, extra=disguised)
        try:
            rc, out = b.run("normalize_sweep.py", "--file", name, "--apply")
            check("by content, %s: refused and untouched" % name,
                  b.untouched(name) or ("" if (rc == 2 and "REFUSED" in out) else "rc=%s %s" % (rc, tail(out))))
        finally:
            b.close()

    # ---- the override, and only the override ---------------------------------------------
    for script in SCRIPTS:
        for abbrev in ("--unsafe", "--unsafe-rewrite"):
            b = Box(src)
            try:
                rc, out = b.run(script, *args_for(script, "--file", "results_new.jsonl", "--apply", abbrev))
                check("abbreviated flag %s does not unlock, %s" % (abbrev, script),
                      b.untouched("results_new.jsonl") or ("" if rc != 0 else "exit code 0"))
            finally:
                b.close()

    b = Box(src)
    try:
        rc, out = b.run("normalize_channel_rows.py", M1, "--file", "results_new.jsonl", OVERRIDE)
        check("override without --apply is still a dry run",
              "" if (rc == 0 and b.snapshot() == b.before) else "rc=%s, files changed: %s" % (rc, tail(out)))
        rc, out = b.run("normalize_channel_rows.py", M1, "--file", "results_new.jsonl", OVERRIDE, "--apply")
        got = b.responses("results_new.jsonl")
        want = {(M1, "t01"): "```python\ndef f():\n    return 2\n```", (M1, "t02"): "```python\nprint(2)\n```",
                (M2, "t01"): HARMONY_CODE, (M2, "t03"): PLAIN_CODE}
        bad = [k for k, v in want.items() if got.get(k) != v]
        check("full override flag + --apply rewrites the named model's coding rows (fixtures are sensitive)",
              "" if (rc == 0 and not bad) else "rc=%s wrong rows %s %s" % (rc, bad, tail(out)))
        baks = [f for f in b.snapshot() if f.startswith("results_new.jsonl.bak_")]
        check("override run keeps the original as .bak_<stamp>",
              "" if (len(baks) == 1 and b.snapshot()[baks[0]] == b.before["results_new.jsonl"]) else "backups: %s" % baks)
        check("override run touches only the named file",
              "" if all(b.snapshot()[f] == b.before[f] for f in ("results_text.jsonl", "results_reason3.jsonl")) else "another file changed")
    finally:
        b.close()

    # ---- normalize_all.py works next to itself, not in the current directory --------------
    b = Box(src)
    try:
        other = os.path.join(b.dir, "elsewhere")
        os.mkdir(other)
        for name, lines in FIXTURES.items():
            write_lines(os.path.join(other, name), lines)
        decoys = b.snapshot("elsewhere")
        rc, out = b.run("normalize_all.py", "--apply", cwd=other)
        check("normalize_all.py from another directory: files in that directory untouched",
              "" if b.snapshot("elsewhere") == decoys else "the copies in the CURRENT directory were rewritten")
        got = b.responses("results_text.jsonl")
        check("normalize_all.py from another directory: the files next to the script are processed",
              "" if (rc == 0 and got.get((M1, "x01")) == "Final answer: 42") else "rc=%s %s" % (rc, tail(out)))
        check("normalize_all.py from another directory: results_new.jsonl next to the script untouched",
              b.untouched("results_new.jsonl"))
    finally:
        b.close()


# ---- added after the review of 2026-12-05 ------------------------------------------------------
THINK_TEXT = "<think>seven times six</think>\nFinal answer: 42"
SEPARATORS = "line one" + chr(0x2028) + "line two" + chr(0x2029) + "three" + chr(0x85) + "four"   # line breaks for str.splitlines()
LONE = "smile \ud83d end"                                        # half a surrogate pair: not encodable as UTF-8
CJK_MODEL = "".join(map(chr, (0x6A21, 0x578B, 0x2F, 0x6D4B, 0x8BD5))) + ":1"   # a model name cp1252 cannot show
NAME = "results_text.jsonl"

# A results file is read here the way a strict reader does: physical lines end at \n and nowhere
# else. (Box.responses above uses splitlines(), which is exactly the reader the old code broke for.)
def physical(data):
    return [ln for ln in data.split(b"\n") if ln.strip()]


def parsed(data):
    out = []
    for ln in physical(data):
        try:
            out.append(json.loads(ln.decode("utf-8")))
        except ValueError:
            out.append(None)
    return out


def jline(obj, ascii_only=True):
    return json.dumps(obj, ensure_ascii=ascii_only, separators=(",", ":"))


# Runs inside a Box with the box's COPY of the scripts. Another program writes the file between
# the read and the write (an scp landing, a runner appending a row): either before the backup is
# made, or while it is being copied (argv[2]).
CHANGED_BETWEEN = r'''
import os, sys
sys.path.insert(0, sys.argv[1])
import normalize_channel_rows as n
p = os.path.join(sys.argv[1], "results_text.jsonl")
def other_program_writes():
    with open(p, "ab") as fh:
        fh.write(b'{"tier":"text","model":"late","test_id":"x99","response":"arrived late"}\n')
plan = n.scan(p)
assert plan["changed"], "fixture: nothing to change"
if sys.argv[2] == "before":
    other_program_writes()
else:
    copy = n._make_backup
    def copy_then_the_other_program_writes(path, stamp):
        bak = copy(path, stamp)
        other_program_writes()
        return bak
    n._make_backup = copy_then_the_other_program_writes
try:
    n.write_plan(p, plan, "20260101000000")
    print("WRITTEN")
except OSError as e:
    print("LEFT ALONE:", type(e).__name__)
'''

# A grader has the file open. On Windows it cannot be replaced then, so the write must fail cleanly.
HELD_OPEN = r'''
import os, sys
sys.path.insert(0, sys.argv[1])
import normalize_channel_rows as n
fh = open(os.path.join(sys.argv[1], "results_text.jsonl"), "rb")
try:
    rc = n.run(files=["results_text.jsonl"], apply_=True)
finally:
    fh.close()
print("RC", rc)
'''


def cases_after_review(src):
    # ---- a file named twice: processed once, and the backup is the RAW original -----------
    twice = [
        ("same spelling", "normalize_sweep.py", NAME, lambda b: ["--file", NAME, "--file", NAME]),
        ("relative + absolute", "normalize_sweep.py", NAME,
         lambda b: ["--file", NAME, "--file", os.path.join(b.dir, NAME)]),
        ("with and without ./", "normalize_all.py", NAME, lambda b: ["--file", "./" + NAME, "--file", NAME]),
        ("coding file under the override, per-model script", "normalize_channel_rows.py", "results_new.jsonl",
         lambda b: [M1, "--file", "results_new.jsonl", "--file", "results_new.jsonl", OVERRIDE]),
    ]
    if os.name == "nt":                 # one file whatever the letter case
        twice.append(("other letter case", "normalize_sweep.py", NAME, lambda b: ["--file", NAME.upper(), "--file", NAME]))
    for label, script, name, argsf in twice:
        b = Box(src)
        try:
            raw = b.before[name]
            rc, out = b.run(script, *(argsf(b) + ["--apply"]))
            baks = [f for f in b.strays(name) if ".bak_" in f]
            if rc != 0:
                problem = "rc=%s %s" % (rc, tail(out))
            elif b.get(name) == raw:
                problem = "the file was not normalised"
            elif len(baks) != 1:
                problem = "expected one backup, found %s" % baks
            elif b.get(baks[0]) != raw:
                problem = "the backup is NOT the raw original: the raw rows exist in no file any more"
            else:
                problem = ""
            check("file named twice (%s): processed once, the backup holds the raw original" % label, problem)
        finally:
            b.close()

    # ---- a backup that exists is never overwritten ----------------------------------------
    b = Box(src)
    try:
        raw, now, earlier = b.before[NAME], time.time(), {}
        for dt in range(-2, 91):        # every backup name a run in the next 90 s could choose
            f = NAME + ".bak_" + time.strftime("%Y%m%d%H%M%S", time.localtime(now + dt))
            earlier[f] = ("an earlier backup: %s\n" % f).encode("ascii")
            with open(os.path.join(b.dir, f), "wb") as fh:
                fh.write(earlier[f])
        rc, out = b.run("normalize_sweep.py", "--file", NAME, "--apply")
        lost = sorted(f for f, v in earlier.items() if not os.path.exists(os.path.join(b.dir, f)) or b.get(f) != v)
        new = [f for f in b.strays(NAME) if ".bak_" in f and f not in earlier]
        if rc != 0:
            problem = "rc=%s %s" % (rc, tail(out))
        elif lost:
            problem = "an existing backup was overwritten: %s" % lost[:2]
        elif len(new) != 1 or b.get(new[0]) != raw:
            problem = "the raw original was not kept under a new name (new backups: %s)" % new
        elif b.get(NAME) == raw:
            problem = "the file was not normalised"
        else:
            problem = ""
        check("a backup that already exists is never overwritten; the original gets a free name", problem)
    finally:
        b.close()

    # ---- a named file that does not exist --------------------------------------------------
    for script in ("normalize_sweep.py", "normalize_all.py"):
        b = Box(src)
        try:
            rc, out = b.run(script, "--file", NAME, "--file", "resutls_text.jsonl", "--apply")
            wrote = b.snapshot() != b.before
            check("--file with a name that does not exist, %s: exit code 2, nothing written" % script,
                  "" if (rc == 2 and not wrote) else "rc=%s%s" % (rc, ", the other file was written" if wrote else ""))
        finally:
            b.close()
    b = Box(src)
    try:
        os.remove(os.path.join(b.dir, "results_reason3.jsonl"))
        rc, out = b.run("normalize_sweep.py", "--apply")
        check("a DEFAULT target that is absent is only a notice: the other one is processed",
              "" if (rc == 0 and b.responses(NAME).get((M1, "x01")) == "Final answer: 42") else "rc=%s %s" % (rc, tail(out)))
    finally:
        b.close()

    # ---- a row is one line: line-separator characters and lone surrogates ------------------
    b = Box(src)
    try:
        kept = jline({"tier": "text", "model": M2, "test_id": "x07", "response": SEPARATORS}, ascii_only=False)
        b.put(NAME, (row(M1, "text", "x01", THINK_TEXT) + "\n" + kept + "\n").encode("utf-8"))
        rc, out = b.run("normalize_sweep.py", "--apply")
        after = b.get(NAME)
        if rc != 0:
            problem = "rc=%s %s" % (rc, tail(out))
        elif kept.encode("utf-8") not in physical(after):
            problem = "the row was cut up or altered"
        elif None in parsed(after) or len(parsed(after)) != 2:
            problem = "the file no longer parses line by line"
        else:
            problem = ""
        check("a row that holds U+2028 / U+2029 / U+0085 RAW survives a pass byte for byte", problem)
    finally:
        b.close()

    b = Box(src)
    try:
        first = jline({"tier": "text", "model": M1, "test_id": "x01", "response": "<think>a</think>\n" + SEPARATORS})
        b.put(NAME, (first + "\n" + row(M2, "text", "x02", "plain") + "\n").encode("ascii"))
        rc1, out1 = b.run("normalize_sweep.py", "--apply")
        once = b.get(NAME)
        with open(os.path.join(b.dir, NAME), "ab") as fh:    # a later scp brings one more raw row,
            fh.write((row(M1, "text", "x09", THINK_TEXT) + "\n").encode("utf-8"))   # so the next pass writes again
        rc2, out2 = b.run("normalize_sweep.py", "--apply")
        objs = parsed(b.get(NAME))
        if rc1 != 0 or rc2 != 0:
            problem = "rc=%s, then rc=%s %s" % (rc1, rc2, tail(out2))
        elif any(len(ln.decode("utf-8").splitlines()) != 1 for ln in physical(once)):
            problem = "the rewritten row is several lines for a reader that uses splitlines()"
        elif None in objs or len(objs) != 3:
            problem = "after a second pass %d of %d lines do not parse" % (objs.count(None), len(objs))
        elif objs[0]["response"] != SEPARATORS or objs[2]["response"] != "Final answer: 42":
            problem = "a response came out wrong: %s" % ascii([o["response"] for o in objs])
        else:
            problem = ""
        check("a REWRITTEN row with U+2028 / U+2029 / U+0085 stays one line, pass after pass", problem)
    finally:
        b.close()

    b = Box(src)
    try:
        # the escape \ud83d alone, as a model cut off in the middle of an emoji leaves it
        lone = ('{"tier":"text","model":%s,"test_id":"x01","ok_http":true,'
                '"response":"<think>a</think>\\nsmile \\ud83d end"}' % json.dumps(M1))
        b.put(NAME, (lone + "\n" + row(M2, "text", "x02", "plain") + "\n").encode("ascii"))
        rc, out = b.run("normalize_sweep.py", "--apply")
        after = b.get(NAME)
        objs = parsed(after)
        if not after.strip():
            problem = "the live file is EMPTY (rc=%s)" % rc
        elif rc != 0:
            problem = "rc=%s %s" % (rc, ascii(tail(out)))
        elif None in objs or len(objs) != 2:
            problem = "the file no longer parses line by line"
        elif objs[0]["response"] != LONE:
            problem = "the response came out wrong: %s" % ascii(objs[0]["response"])
        else:
            problem = ""
        check("a row with a lone surrogate is rewritten without losing the file", problem)
    finally:
        b.close()

    # ---- only the rewritten rows differ ----------------------------------------------------
    b = Box(src)
    try:
        lines = [row(M1, "text", "x01", THINK_TEXT) + "\r\n",                 # 0 rewritten; CRLF
                 row(M2, "text", "x02", "plain") + "\n",                      # 1 LF
                 "\r\n",                                                      # 2 blank
                 "   \n",                                                     # 3 blanks only
                 "this line is not json {\n",                                 # 4
                 jline({"tier": "text", "model": M1, "test_id": "x05",        # 5 response is a list
                        "response": ["<think>a</think>b"]}) + "\r\n",
                 row(M2, "text", "x06", "the last row; the file does not end with a newline")]   # 6
        b.put(NAME, "".join(lines).encode("utf-8"))
        rc, out = b.run("normalize_sweep.py", "--apply")
        old, new = b.before[NAME].split(b"\n"), b.get(NAME).split(b"\n")
        differ = [i for i in range(max(len(old), len(new))) if i >= len(old) or i >= len(new) or old[i] != new[i]]
        check("every line except the rewritten row is byte-identical (terminators, blank lines, no final newline)",
              "" if (rc == 0 and differ == [0]) else "rc=%s, lines that differ: %s of %d -> %d lines" % (rc, differ, len(old), len(new)))
        first = (parsed(new[0]) or [None])[0]
        check("the rewritten row keeps its own line terminator",
              "" if (new[0].endswith(b"\r") and first and first.get("response") == "Final answer: 42")
              else "line 0 now ends with %s" % ascii(new[0][-40:]))
        check("a response that is not a string is not rewritten",
              "" if (len(new) > 5 and new[5] == old[5]) else "the row with a list as response was changed")
    finally:
        b.close()

    b = Box(src)
    try:
        b.put(NAME, b"\xef\xbb\xbf" + (row(M1, "text", "x01", THINK_TEXT) + "\r\n").encode("utf-8"))
        rc, out = b.run("normalize_sweep.py", "--apply")
        after = b.get(NAME)
        got = parsed(after[3:])
        check("a byte-order mark at the start of the file is neither lost nor in the way",
              "" if (rc == 0 and after[:3] == b"\xef\xbb\xbf" and got and got[0] and got[0]["response"] == "Final answer: 42")
              else "rc=%s, file starts with %s" % (rc, ascii(after[:12])))
    finally:
        b.close()

    # ---- a row that repeats a JSON key has no single tier ----------------------------------
    dup = '{"tier":"new","tier":"text","model":%s,"test_id":"t01","response":%s}' % (json.dumps(M1), json.dumps(THINK_CODE))
    b = Box(src, extra={"dupkey.jsonl": [dup, row(M2, "text", "x01", "<think>hm</think>\nblue")]})
    try:
        rc, out = b.run("normalize_sweep.py", "--file", "dupkey.jsonl", "--apply")
        check("a row that repeats a JSON key (tier new AND tier text): refused and untouched",
              b.untouched("dupkey.jsonl") or ("" if (rc == 2 and "REFUSED" in out) else "rc=%s %s" % (rc, tail(out))))
        rc, out = b.run("normalize_sweep.py", "--file", "dupkey.jsonl", OVERRIDE, "--apply")
        got = physical(b.get("dupkey.jsonl"))
        ok = rc == 0 and len(got) == 2 and got[0] == dup.encode("utf-8") and json.loads(got[1])["response"] == "blue"
        check("under the override that row is still copied byte for byte (the other row is rewritten)",
              "" if ok else "rc=%s %s" % (rc, tail(out)))
    finally:
        b.close()

    # ---- a coding file that holds only the named model's rows ------------------------------
    b = Box(src, extra={"only_m1.jsonl": [row(M1, "new", "t01", THINK_CODE), row(M1, "new_big", "t02", CLOSE_ONLY_CODE)]})
    try:
        rc, out = b.run("normalize_channel_rows.py", M1, "--file", "only_m1.jsonl", "--apply")
        check("per-model run on a coding file holding only that model's rows: refused and untouched",
              b.untouched("only_m1.jsonl") or ("" if (rc == 2 and "REFUSED" in out) else "rc=%s %s" % (rc, tail(out))))
    finally:
        b.close()

    # ---- a console that cannot show a model name -------------------------------------------
    b = Box(src)
    try:
        b.put(NAME, (row(CJK_MODEL, "text", "x01", THINK_TEXT) + "\n").encode("utf-8"))
        rc, out = b.run("normalize_all.py", "--apply", env={"PYTHONIOENCODING": "cp1252"})
        got = parsed(b.get(NAME))
        check("a model name the console cannot show does not end the run (normalize_all.py, cp1252)",
              "" if (rc == 0 and got and got[0] and got[0]["response"] == "Final answer: 42") else "rc=%s %s" % (rc, ascii(tail(out))))
    finally:
        b.close()

    # ---- the write itself --------------------------------------------------------------------
    for when, label in (("before", "before the backup is made"), ("during", "while the backup is being copied")):
        b = Box(src)
        try:
            raw = b.before[NAME]
            rc, out = b.py(CHANGED_BETWEEN, when)
            late = b'{"tier":"text","model":"late","test_id":"x99","response":"arrived late"}\n'
            if "LEFT ALONE" not in out:
                problem = "rc=%s %s" % (rc, tail(out))
            elif b.get(NAME) != raw + late:
                problem = "the file is not what the other program left"
            elif b.strays(NAME):
                problem = "left behind: %s" % b.strays(NAME)
            else:
                problem = ""
            check("a file that another program writes %s is left alone, with nothing left behind" % label, problem)
        finally:
            b.close()

    b = Box(src)
    try:
        raw, path = b.before[NAME], os.path.join(b.dir, NAME)
        os.chmod(path, 0o444)           # read-only: on Windows it cannot be replaced, elsewhere it can
        rc, out = b.run("normalize_sweep.py", "--file", NAME, "--apply")
        os.chmod(path, 0o644)
        baks = [f for f in b.strays(NAME) if ".bak_" in f]
        if rc == 0:                     # replaced: then the one backup must be the raw original
            problem = "" if (len(baks) == 1 and b.get(baks[0]) == raw and b.get(NAME) != raw) else "backups: %s" % baks
        elif rc != 1 or b.get(NAME) != raw:
            problem = "rc=%s, the live file is %s" % (rc, "the original" if b.get(NAME) == raw else "NOT the original")
        else:                           # refused: nothing may stay behind
            problem = ("left behind: %s" % b.strays(NAME)) if b.strays(NAME) else ""
        check("a read-only file is either rewritten with its backup or left alone with nothing left behind", problem)
    finally:
        b.close()

    if os.name == "nt":                 # elsewhere an open file can be replaced, so nothing fails
        b = Box(src)
        try:
            raw = b.before[NAME]
            rc, out = b.py(HELD_OPEN)
            if "RC 1" not in out:
                problem = "rc=%s %s" % (rc, tail(out))
            elif b.get(NAME) != raw:
                problem = "the live file is not the original any more"
            elif b.strays(NAME):
                problem = "left behind: %s" % b.strays(NAME)
            else:
                problem = ""
            check("a write that fails (file held open) reports it, keeps the original, leaves nothing behind", problem)
        finally:
            b.close()


def corpus_stamp():
    """Size and mtime of the three real files a normaliser could reach, and of their backups
    (a normaliser that wrote would also have left a new .bak_<stamp> beside the file)."""
    out = {}
    for f in sorted(os.listdir(HERE)):
        if any(f == n or f.startswith(n + ".bak") for n in FIXTURES):
            st = os.stat(os.path.join(HERE, f))
            out[f] = (st.st_size, st.st_mtime_ns)
    return out


def main():
    try:                                # a failure message may quote output this console cannot show
        sys.stdout.reconfigure(errors="backslashreplace")
    except Exception:
        pass
    src = HERE
    if "--src" in sys.argv:
        src = os.path.abspath(sys.argv[sys.argv.index("--src") + 1])
    print("normaliser scripts under test: " + src)
    stamp = corpus_stamp()
    cases(src)
    cases_after_review(src)
    check("the real results files beside this selftest were not touched",
          "" if corpus_stamp() == stamp else "a results file in %s changed, or a backup of one appeared, during the run" % HERE)
    failed = [n for n, p in RESULTS if p]
    if failed:
        print("\nSELFTEST FAILED: %d of %d checks" % (len(failed), len(RESULTS)))
        return 1
    print("\nSELFTEST OK (%d checks)" % len(RESULTS))
    return 0


if __name__ == "__main__":
    sys.exit(main())

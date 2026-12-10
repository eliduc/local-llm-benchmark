# -*- coding: utf-8 -*-
"""Rewrite the stored TEXT and REASONING rows of ONE model down to the delivered answer.

Some models answer in a multi-channel or tagged format (harmony `to=user<|message|>`, `<think>`,
and the other dialects listed in response_norm.py). Served through llama.cpp with
--reasoning-format none, the whole envelope lands in the `response` field. This script rewrites
the `response` of the named model's rows to response_norm.normalize(response).

NOT NEEDED FOR SCORES. Since 2026-10-01 grader_text.py and grader_reason.py call the same
normalize() at grade time, so a published score does not depend on whether this was run. What it
changes is the stored row, and it is lossy: the chain of thought is discarded (the original file
is kept as .bak_<stamp>). Every scp of a results file from the GPU box brings the raw rows back.

CODING ROWS ARE REFUSED. Default targets are results_reason3.jsonl and results_text.jsonl only.
Until 2026-12-05 the default list here also held results_new.jsonl, and normalize_all.py imported
that list, although normalising coding rows had been forbidden since 2026-09-08:
  * measured twice by grading before and after: 7 regressions vs 4 gains (2026-09-08, 4014 rows)
    and 13 vs 3 (2026-09-30, 140 models) - working code often sits inside the reasoning span;
  * grader.py decides at grade time, from the RAW row, what the delivered answer is; a rewritten
    row has lost the evidence it needs;
  * the list was in fact used: 40 coding rows of two models (Ternary-Bonsai 28, sarvam 12) equal
    the normalised form of an older snapshot, as a per-model run of this script would leave them
    (audit 2026-12-05, #18). Their verdicts did not change; their raw text is gone from the corpus;
  * one global pass would have rewritten 4151 of the 7210 rows of results_new.jsonl (4605 with
    the dialects added to response_norm.py on 2026-12-05).
The guard does not rely on file names. A file is refused as a whole if ANY of its rows has a tier
other than NORMALIZABLE_TIERS: `new` / `new_big`, the legacy coding tiers, a row with no tier, a
coding file under another name - or a row that repeats a JSON key, because such a row has no
single tier. When a target is refused, NOTHING is written to any file and the exit code is 2.
The only way past it is the flag --unsafe-rewrite-coding-rows, spelled out in full, for a file
named with --file. Use it only with a per-model before/after grade diff in hand.

HOW A FILE IS WRITTEN (the raw original must survive every way this can go wrong):
  * the rewritten file differs from the original ONLY in the rows whose `response` changed; every
    other line - other rows, blank lines, lines that are not JSON - is copied byte for byte, line
    terminator included;
  * the new content is written to a temporary file beside the original and then swapped in, so
    the live file is at every moment either the complete old one or the complete new one;
  * the original is kept as <file>.bak_<stamp>; a backup that already exists is NEVER overwritten
    (the new one gets a suffix _1, _2, ...);
  * a file named twice (same spelling or not) is processed once; a file named with --file that
    does not exist stops the run before anything is written (exit code 2); a file that changed
    between being read and being written is left alone (exit code 1). Several runs started
    together on one file therefore keep the original: as a rule one writes and the others
    report that they did not (two writing the same content at the same instant is possible).

`model` must match the row's `model` field EXACTLY; a partial name changes nothing.

Usage: python normalize_channel_rows.py "<model>" [--apply] [--file NAME ...]
       (dry run unless --apply; --file may be repeated and replaces the default targets)
Exit code: 0 done or dry run, 2 refused - nothing written, 1 a write failed (see the output).
Regression test: selftest_normalize_guard.py
"""
import argparse, codecs, json, os, re, shutil, sys, time
from collections import Counter

# The trio lives in response_norm.py so the graders and these scripts can never diverge.
# final_channel / strip_think are re-exported: older helpers import them from this module.
from response_norm import final_channel, strip_think, normalize

BENCH = os.path.dirname(os.path.abspath(__file__))

# Default targets of ALL THREE normalisers (normalize_all.py and normalize_sweep.py import this
# list; there is deliberately no second copy to drift). Never add a coding file here: it would be
# refused anyway (see scan / run), and the selftest fails if a default run touches coding rows.
FILES = ["results_reason3.jsonl", "results_text.jsonl"]

# Tiers whose rows may be rewritten: exactly the tiers of the two files above. An allow-list, so
# that a tier nobody thought about (a new suite, a new coding tier, a row without a tier) is
# refused until somebody decides about it, instead of being rewritten by default.
NORMALIZABLE_TIERS = frozenset(("text", "reason3", "reason3_big"))

OVERRIDE_FLAG = "--unsafe-rewrite-coding-rows"

REFUSAL_HELP = (
    "REFUSED - nothing was written to any file.\n"
    "The rows above are not text/reasoning rows (tiers allowed: %s). Normalising coding rows is\n"
    "forbidden: it deletes code that sits inside the reasoning span (measured 7 regressions vs 4\n"
    "gains, and 13 vs 3), and grader.py needs the raw row. If you really mean to rewrite them, and\n"
    "have a per-model before/after grade diff, repeat the command with %s.\n"
    "(A row that repeats a JSON key is copied as it is, with or without that flag.)"
    % (", ".join(sorted(NORMALIZABLE_TIERS)), OVERRIDE_FLAG))

NOT_FOUND_HELP = (
    "NOT FOUND - nothing was written to any file.\n"
    "A file named with --file has to exist (a mistyped name must not pass for a finished run).\n"
    "A relative name is looked up next to this script: %s" % BENCH)

# Characters a re-serialised row must not carry RAW. json.dumps(ensure_ascii=False) leaves them
# as they are, and then:
#   U+0085, U+2028, U+2029  are line breaks for str.splitlines(): a reader that splits that way
#                           (this script did until 2026-12-05) sees the row in fragments, none of
#                           which parses, and the next pass that writes makes the damage permanent;
#   a lone surrogate        (a row may hold one as the escape \ud83d) cannot be encoded as UTF-8
#                           at all: the write fails half-way.
# Written as \uXXXX escapes they are the same JSON value and harmless to every reader.
_UNSAFE_RAW = re.compile("[%s%s%s%s-%s]" % tuple(map(chr, (0x85, 0x2028, 0x2029, 0xD800, 0xDFFF))))


class FileChanged(OSError):
    """The file is not the one that was scanned any more (somebody wrote it in between)."""


def _row_bytes(o):
    s = json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    return _UNSAFE_RAW.sub(lambda m: "\\u%04x" % ord(m.group()), s).encode("utf-8")


def _parse_row(body):
    """(row, repeats_a_key) for one physical line; (None, False) if it is not a JSON object."""
    dup = []

    def pairs(items):
        d = dict(items)
        if len(d) != len(items):
            dup.append(1)
        return d

    try:
        o = json.loads(body.decode("utf-8"), object_pairs_hook=pairs)
    except Exception:
        return None, False
    return (o, bool(dup)) if isinstance(o, dict) else (None, False)


def _stat_key(st):
    return (st.st_size, st.st_mtime_ns, st.st_ino, st.st_dev)


def scan(path, model=None):
    """Work out what a pass would do to one results file. Reads only.

    model=None rewrites every row, otherwise only rows whose `model` equals it exactly.
    Returns a dict: data (the bytes the file would consist of), stat (what the file looked like
    when it was read - write_plan refuses if that has changed), rows, changed, models (Counter of
    changed rows per model) and foreign (Counter of the reasons a row is not a text/reasoning
    row, counted over ALL rows of the file, not only the rows that would change: the question is
    "is this a file we may touch", and a coding file stays one whichever model is asked for).

    The file is handled as BYTES and split at \\n only. Reading it as text and calling
    splitlines() - as this code did - also splits at U+2028 and friends INSIDE a row, and writing
    it back as text turns every line terminator into the platform's. Here a line that is not
    rewritten goes back exactly as it came, with its own terminator.
    """
    st = _stat_key(os.stat(path))
    with open(path, "rb") as fh:
        data = fh.read()
    bom = codecs.BOM_UTF8 if data.startswith(codecs.BOM_UTF8) else b""
    out, rows, changed, models, foreign = [], 0, 0, Counter(), Counter()
    for raw in data[len(bom):].split(b"\n"):
        body = raw[:-1] if raw.endswith(b"\r") else raw
        o, dup = _parse_row(body) if body.strip() else (None, False)
        if o is None:
            out.append(raw)             # not a row: kept byte for byte, never rewritten
            continue
        rows += 1
        tier = o.get("tier")
        if dup:
            # {"tier":"new","tier":"text"}: Python keeps the last value, another reader the first.
            # A row without ONE tier is not provably a text row - and re-serialising it would
            # silently drop the repeated key. It is never rewritten, override or not.
            foreign["a repeated JSON key"] += 1
        elif not (isinstance(tier, str) and tier in NORMALIZABLE_TIERS):
            foreign["tier=%r" % (tier,)] += 1
        r = o.get("response")
        # only a string is a response to normalise: anything else would come back as its str()
        if not dup and isinstance(r, str) and (model is None or o.get("model") == model):
            ex = normalize(r)
            if ex and ex != r:          # never blank a row: an empty result keeps the original
                o["response"] = ex
                changed += 1
                models[str(o.get("model", "?"))] += 1
                out.append(_row_bytes(o) + raw[len(body):])
                continue
        out.append(raw)
    return {"data": bom + b"\n".join(out), "stat": st, "rows": rows, "changed": changed,
            "models": models, "foreign": foreign}


def _make_backup(path, stamp):
    """Keep the original under a name that does not exist yet; return that name.

    Never os.replace / copyfile onto the backup name: both overwrite silently, and a backup is
    the one file that must not be overwritten. (That is how naming a file twice destroyed the
    raw original: the second rename put the already-normalised file over the backup of the raw
    one - same stamp, same name.) The name is opened for EXCLUSIVE creation, which fails if it is
    taken, and the original is copied into it. A copy, not a rename or a hard link: the original
    stays in place until the new file is swapped in, and a copy can always be taken away again
    if that swap fails (on Windows a second name of a file that a grader holds open cannot).
    """
    for n in range(1000):
        bak = "%s.bak_%s%s" % (path, stamp, "_%d" % n if n else "")
        try:
            dst = open(bak, "xb")
        except FileExistsError:
            continue
        try:
            with dst, open(path, "rb") as src:
                shutil.copyfileobj(src, dst, 1 << 20)
                dst.flush()
                os.fsync(dst.fileno())
        except BaseException:
            _remove(bak)                # a partial copy is not a backup
            raise
        try:
            # Keep the original's date on its backup. Only the date: copying the attributes too
            # would make the backup of a read-only file read-only, and then it could not be
            # taken away again when the swap is refused.
            st = os.stat(path)
            os.utime(bak, ns=(st.st_atime_ns, st.st_mtime_ns))
        except OSError:
            pass
        return bak
    raise FileExistsError("no free backup name for %s" % path)


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


def write_plan(path, plan, stamp):
    """Put plan["data"] in place of `path`; return the name of the backup of the original.

    Order: (1) the new content goes to a temporary file beside the original, completely;
    (2) the original is copied to its backup name; (3) the temporary file is renamed over the
    original. Whatever fails - disk full, the file held open by a grader, Ctrl-C - the live file
    is still the complete original and the temporary file and the backup are taken away again.
    The old order (rename the original away, then write the new file) left an EMPTY live file
    when the write failed.
    """
    tmp = "%s.tmp_%s_%d" % (path, stamp, os.getpid())
    with open(tmp, "xb") as fh:         # "x": if the name exists it is not ours to overwrite
        try:
            fh.write(plan["data"])
            fh.flush()
            os.fsync(fh.fileno())
        except BaseException:
            fh.close()
            _remove(tmp)
            raise
    bak = None
    try:
        bak = _make_backup(path, stamp)
        # A results file that changed since it was read (an scp landing, a runner appending, a
        # second normaliser) must not be replaced by a rewrite of its OLD content: the new rows
        # would vanish from it. Asked AFTER the backup was made, right before the swap: copying
        # is the slow step, and this way the check also vouches for the backup - a copy taken of
        # a file that changed meanwhile is not a backup of what was read, and is taken away.
        if _stat_key(os.stat(path)) != plan["stat"]:
            raise FileChanged("it changed after it was read - another program is writing it")
        os.replace(tmp, path)
        return bak
    except BaseException:
        _remove(tmp)
        if bak:
            _remove(bak)                # the live file was not replaced: nothing is lost
        raise


def run(files=None, apply_=False, allow_coding=False, model=None, per_model_report=False):
    """One pass over `files` (default FILES). Returns the exit code: 0 = done (or dry run),
    2 = refused, nothing written, 1 = a write failed (the output says which files were written).

    Two phases on purpose: every target is scanned before anything is written, so a refused
    target stops the whole run instead of leaving some files rewritten and others not.
    per_model_report adds the list of the most affected models (normalize_all.py).
    """
    for stream in (sys.stdout, sys.stderr):
        try:                            # a model name the console cannot show must not end the run
            stream.reconfigure(errors="backslashreplace")
        except Exception:
            pass
    named = bool(files)
    plans, refused, not_found, grand, seen = [], False, False, Counter(), {}
    for fn in (files or FILES):
        p = fn if os.path.isabs(fn) else os.path.join(BENCH, fn)
        if not os.path.isfile(p):
            if named:                   # a default target may be absent; a NAMED one is a typo
                not_found = True
                print("%-24s NOT FOUND" % fn)
            else:
                print("%-24s MISSING" % fn)
            continue
        # One plan per FILE, whatever it was called on the command line. Two plans for one file
        # are both made from the raw content, and applying the second after the first has
        # replaced the file is how the raw original was lost (see _make_backup).
        p = os.path.realpath(p)
        key = os.path.normcase(p)
        if key in seen:
            print("%-24s same file as %s - processed once" % (fn, seen[key]))
            continue
        seen[key] = fn
        s = scan(p, model)
        if s["foreign"] and not allow_coding:
            refused = True
            why = ", ".join("%s x%d" % kv for kv in s["foreign"].most_common(6))
            print("%-24s REFUSED: %d of %d rows are not text/reasoning rows (%s); "
                  "%d row(s) would have been rewritten"
                  % (fn, sum(s["foreign"].values()), s["rows"], why, s["changed"]))
            continue
        note = "" if apply_ else "  (dry-run)"
        if s["foreign"]:
            note += "  [%s: %d coding/unknown-tier rows in this file]" % (OVERRIDE_FLAG, sum(s["foreign"].values()))
        print("%-24s rows=%d changed=%d models=%d%s" % (fn, s["rows"], s["changed"], len(s["models"]), note))
        grand.update(s["models"])
        plans.append((fn, p, s))
    if refused or not_found:
        print("\n" + "\n\n".join(t for t, on in ((REFUSAL_HELP, refused), (NOT_FOUND_HELP, not_found)) if on))
        return 2
    if per_model_report:
        print("\ntop affected models:")
        for m, n in grand.most_common(15):
            print("  %4d  %s" % (n, m))
        print("\ntotal rows changed: %d across %d models" % (sum(grand.values()), len(grand)))
    if not apply_:
        print("\nDry run. Re-run with --apply to write (originals kept as .bak_<stamp>).")
        return 0
    stamp = time.strftime("%Y%m%d%H%M%S")
    failed = False
    for fn, p, s in plans:
        if not s["changed"]:
            continue
        if failed:
            print("%-24s not written (stopped after the failure above)" % fn)
            continue
        try:
            bak = write_plan(p, s, stamp)
            print("%-24s written; original kept as %s" % (fn, os.path.basename(bak)))
        except OSError as e:
            failed = True
            print("%-24s NOT WRITTEN, the file is as it was: %s" % (fn, e))
    return 1 if failed else 0


def parse_args(argv, doc, with_model):
    """Command line shared by the three normalisers. allow_abbrev=False matters: with argparse's
    default, `--unsafe` or even `--u` would be accepted as the override, and `--app` as --apply.
    A flag that rewrites the corpus has to be typed in full."""
    ap = argparse.ArgumentParser(prog=os.path.basename(sys.argv[0]), description=doc,
                                 formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    if with_model:
        ap.add_argument("model", help="exact value of the rows' `model` field")
    ap.add_argument("--apply", action="store_true", help="write the files (default: dry run)")
    ap.add_argument("--file", action="append", metavar="NAME", default=None,
                    help="results file to process instead of the defaults (%s); may be repeated; "
                         "a relative name is looked up next to this script; a name that does not "
                         "exist stops the run" % ", ".join(FILES))
    ap.add_argument(OVERRIDE_FLAG, dest="allow_coding", action="store_true",
                    help="allow rewriting rows that are not text/reasoning rows. Forbidden for the "
                         "coding corpus unless you hold a per-model before/after grade diff")
    return ap.parse_args(argv)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 1
    a = parse_args(argv, __doc__, with_model=True)
    return run(a.file, a.apply, a.allow_coding, model=a.model)


if __name__ == "__main__":
    sys.exit(main())

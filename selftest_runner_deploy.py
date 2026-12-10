"""Are the runner scripts in this directory the staged set?

    python -B selftest_runner_deploy.py            compare, exit 0 / 1
    python -B selftest_runner_deploy.py --selftest prove on scratch copies that a difference is caught
    python -B selftest_runner_deploy.py --bench <dir> --sums <SHA256SUMS.txt>
                                                   compare the runner files of another folder with a
                                                   list alone (for a machine that has no staging
                                                   folder: the GPU box, after the set was copied there)

Why this exists (second external review, 2026-12-06, finding 2 / suggestion 2). The methodology
described what the new runners write - devices, done_reason, sampling, bench_v2.ps1 - while the
runner scripts in this directory were still the old ones and bench_v2.ps1 was not here at all:
the new set sat in _staging_runners_v2\\ only. This check makes that state impossible to miss.

What is compared. _staging_runners_v2\\SHA256SUMS.txt lists every file of the staged set with its
SHA-256. For each listed file:
  * the copy in THIS directory (same relative path) must exist and have that hash;
  * the file in _staging_runners_v2\\ must have that hash too - otherwise the list itself is stale
    and proves nothing about either copy.
A *.ps1 / *.json / tools\\*.py file that lies in the staging folder and is not in the list is
reported as well: it would be a part of the set nobody checks. One kind of file is exempt by name:
DEPLOYED_<host>.json, the receipt the coordinator writes after copying the set to a machine (what
was copied, when, which checks passed there). It is a record ABOUT a copy of the set, not a file
OF the set, and it is never copied to a runner machine.

What it says about another machine, and what it does not. This directory is on the grading
workstation. The GPU machine has its own copy of the runners in ~\\bench, which this script cannot
see. What it CAN see is the receipt of the last copy made there, and whether that receipt was
written for the list as it is now: a receipt records the SHA-256 of SHA256SUMS.txt as it was on
the day of the copy (sums_file_sha256). After the comparison the script therefore prints one
RECEIPT line per DEPLOYED_<host>.json:
  * the hash is that of today's list  -> the receipt describes this set;
  * it is not                         -> STALE: the set was changed after that copy, and the
    machine still holds the PREVIOUS set. When the list the receipt was written for has been
    kept next to it (the receipt names it: stale.list_this_receipt_describes, a copy of the old
    SHA256SUMS.txt whose own hash must be the recorded one), the files that differ are named:
    changed, new in the set, no longer in the set.
A stale receipt does not change the exit code: the question this script answers with its exit
code is whether THIS directory holds the staged set. It is said in the last line all the same,
so that nobody reads "RUNNER DEPLOY OK" as a statement about the GPU machine.
_staging_runners_v2\\DEPLOY.md says how the copy there is brought up to date and checked.

Exit code 0: every listed file is identical in both places. Exit code 1: at least one file is
missing or differs; each is named on a line of its own. Nothing is written or changed.
"""
import argparse
import hashlib
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STAGING_NAME = "_staging_runners_v2"
SUMS_NAME = "SHA256SUMS.txt"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_sums(path):
    """-> [(relative path with forward slashes, hash)] in file order. '#' lines are comments."""
    out = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(None, 1)
            if len(parts) != 2 or len(parts[0]) != 64:
                raise ValueError("%s line %d is not '<sha256>  <file>': %r" % (path, n, line))
            out.append((parts[1].lstrip("*").strip().replace("\\", "/"), parts[0].lower()))
    return out


def is_receipt(name):
    """DEPLOYED_<host>.json: a deployment receipt, not a file of the set (see the module text)."""
    low = name.lower()
    return low.startswith("deployed_") and low.endswith(".json")


def staged_files(staging):
    """Files of the staging folder that belong to the set by their kind (see the module text)."""
    found = []
    for name in sorted(os.listdir(staging)):
        if is_receipt(name):
            continue
        if os.path.isfile(os.path.join(staging, name)) and name.lower().endswith((".ps1", ".json")):
            found.append(name)
    tools = os.path.join(staging, "tools")
    if os.path.isdir(tools):
        for name in sorted(os.listdir(tools)):
            if os.path.isfile(os.path.join(tools, name)) and name.lower().endswith(".py"):
                found.append("tools/" + name)
    return found


def receipt_states(staging, sums_path=None):
    """What each deployment receipt DEPLOYED_<host>.json in `staging` describes.

    -> [{"file", "host", "deployed", "state", "why", "changed", "new", "removed"}], by file name.
    state "current": the receipt records the SHA-256 of the list as it is now.
    state "stale":   it records another one - the machine was given an earlier set. changed / new /
                     removed name the files by which today's list differs from the list the receipt
                     was written for; they are None when that list was not kept (or the kept file is
                     not the one the receipt records), and "why" then says so.
    state "unreadable": the receipt is not JSON, or records no sums_file_sha256.
    """
    import json
    out = []
    if sums_path is None:
        sums_path = os.path.join(staging, SUMS_NAME)
    now_hash = sha256(sums_path) if os.path.isfile(sums_path) else None
    for name in sorted(os.listdir(staging)):
        if not is_receipt(name) or not os.path.isfile(os.path.join(staging, name)):
            continue
        r = {"file": name, "host": name[len("DEPLOYED_"):-len(".json")], "deployed": None, "state": "unreadable",
             "why": "", "changed": None, "new": None, "removed": None}
        out.append(r)
        try:
            with open(os.path.join(staging, name), encoding="utf-8-sig") as fh:
                doc = json.load(fh)
        except (OSError, ValueError) as e:
            r["why"] = "it cannot be read as JSON (%s)" % e
            continue
        if not isinstance(doc, dict) or not isinstance(doc.get("sums_file_sha256"), str):
            r["why"] = "it records no sums_file_sha256"
            continue
        r["host"] = str(doc.get("host") or r["host"])
        r["deployed"] = doc.get("deployed")
        then_hash = doc["sums_file_sha256"].lower()
        if now_hash is not None and then_hash == now_hash:
            r["state"] = "current"
            continue
        r["state"] = "stale"
        stale = doc.get("stale") if isinstance(doc.get("stale"), dict) else {}
        kept = stale.get("list_this_receipt_describes")
        kept_path = os.path.join(staging, os.path.basename(str(kept))) if kept else None
        if not kept_path or not os.path.isfile(kept_path):
            r["why"] = "the list it was written for was not kept, so the files that differ cannot be named"
            continue
        if sha256(kept_path) != then_hash:
            r["why"] = ("%s is not the list the receipt records (its SHA-256 is not the recorded one), so the "
                        "files that differ cannot be named" % os.path.basename(kept_path))
            continue
        try:
            then = dict(read_sums(kept_path))
            now = dict(read_sums(sums_path)) if now_hash is not None else {}
        except (ValueError, OSError) as e:
            r["why"] = "a list cannot be read (%s)" % e
            continue
        r["changed"] = sorted(f for f in now if f in then and now[f] != then[f])
        r["new"] = sorted(f for f in now if f not in then)
        r["removed"] = sorted(f for f in then if f not in now)
    return out


def print_receipts(staging, out=sys.stdout, sums_path=None):
    """One RECEIPT line per deployment receipt; -> the list receipt_states() returned."""
    states = receipt_states(staging, sums_path)
    for r in states:
        when = " of %s" % r["deployed"] if r["deployed"] else ""
        if r["state"] == "current":
            print("RECEIPT %s: the receipt%s (%s) was written for the list as it is now - what was copied to %s "
                  "then is this set." % (r["host"], when, r["file"], r["host"]), file=out)
        elif r["state"] == "stale":
            if r["changed"] is None:
                detail = r["why"]
            else:
                parts = []
                if r["changed"]:
                    parts.append("%d changed: %s" % (len(r["changed"]), ", ".join(r["changed"])))
                if r["new"]:
                    parts.append("%d new in the set: %s" % (len(r["new"]), ", ".join(r["new"])))
                if r["removed"]:
                    parts.append("%d no longer in the set: %s" % (len(r["removed"]), ", ".join(r["removed"])))
                detail = "files by which this set differs from it - " + ("; ".join(parts) if parts else "none (the lists hold the same files and hashes)")
            print("RECEIPT %s: STALE - the receipt%s (%s) was written for ANOTHER list: the staged set was changed "
                  "after that copy, and %s still holds the PREVIOUS set until it is copied again. %s"
                  % (r["host"], when, r["file"], r["host"], detail[0].upper() + detail[1:]), file=out)
        else:
            print("RECEIPT %s: %s cannot be used - %s." % (r["host"], r["file"], r["why"]), file=out)
    return states


def check(bench, staging, out=sys.stdout, sums_path=None):
    """-> list of problems (text); prints one line per listed file.

    staging = None (with sums_path): only the copies in `bench` are compared with the list."""
    problems = []
    if sums_path is None:
        sums_path = os.path.join(staging, SUMS_NAME)
    if not os.path.isfile(sums_path):
        problems.append("%s is missing: there is no list to compare with" % sums_path)
        return problems
    try:
        listed = read_sums(sums_path)
    except (ValueError, OSError) as e:
        problems.append(str(e))
        return problems
    if not listed:
        problems.append("%s lists no file" % sums_path)
        return problems
    for rel, want in listed:
        here = os.path.join(bench, *rel.split("/"))
        state = []
        if staging is not None:
            there = os.path.join(staging, *rel.split("/"))
            if not os.path.isfile(there):
                state.append("MISSING in %s" % STAGING_NAME)
            elif sha256(there) != want:
                state.append("the file in %s DIFFERS from %s (the list is stale)" % (STAGING_NAME, SUMS_NAME))
        if not os.path.isfile(here):
            state.append("MISSING in the benchmark directory")
        elif sha256(here) != want:
            state.append("the copy in the benchmark directory DIFFERS from the staged set")
        if state:
            problems.append("%s: %s" % (rel, "; ".join(state)))
            print("  FAIL  %-28s %s" % (rel, "; ".join(state)), file=out)
        else:
            print("  ok    %-28s %s" % (rel, want[:16]), file=out)
    names = {rel.lower() for rel, _ in listed}
    for rel in (staged_files(staging) if staging is not None else []):
        if rel.lower() not in names:
            problems.append("%s: lies in %s but is not listed in %s" % (rel, STAGING_NAME, SUMS_NAME))
            print("  FAIL  %-28s in %s but not listed in %s" % (rel, STAGING_NAME, SUMS_NAME), file=out)
    return problems


def _selftest():
    """Scratch copies only: a temp folder with a staging set and a benchmark directory."""
    fails = []

    def expect(name, cond, detail=""):
        if not cond:
            fails.append(name)
        print("  %s %s%s" % ("ok  " if cond else "FAIL", name, (" :: " + detail) if detail and not cond else ""))

    class Sink(object):
        def write(self, _):
            pass

    root = tempfile.mkdtemp(prefix="runner_deploy_selftest_")
    try:
        bench = os.path.join(root, "bench")
        staging = os.path.join(bench, STAGING_NAME)
        os.makedirs(os.path.join(staging, "tools"))
        os.makedirs(os.path.join(bench, "tools"))
        files = {"bench_v2.ps1": b"# v2\n", "repro_meta.ps1": b"# lib\n", "device_overrides.json": b"{}\n",
                 "tools/make_reason.py": b"# tool\n"}

        def lay(target, content=None):
            for rel, data in (content or files).items():
                with open(os.path.join(target, *rel.split("/")), "wb") as fh:
                    fh.write(data)

        def sums():
            with open(os.path.join(staging, SUMS_NAME), "w", encoding="utf-8") as fh:
                fh.write("# comment line\n")
                for rel in sorted(files):
                    fh.write("%s  %s\n" % (hashlib.sha256(files[rel]).hexdigest(), rel))

        lay(staging); lay(bench); sums()
        expect("identical sets: no problem", check(bench, staging, Sink()) == [])
        # the state the reviewer found: the benchmark directory holds an old runner and no bench_v2.ps1
        with open(os.path.join(bench, "repro_meta.ps1"), "wb") as fh:
            fh.write(b"# the old library\n")
        os.remove(os.path.join(bench, "bench_v2.ps1"))
        p = check(bench, staging, Sink())
        expect("an old runner in the benchmark directory is named as DIFFERS",
               any(x.startswith("repro_meta.ps1:") and "DIFFERS from the staged set" in x for x in p), repr(p))
        expect("a runner that is not in the benchmark directory is named as MISSING",
               any(x.startswith("bench_v2.ps1:") and "MISSING in the benchmark directory" in x for x in p), repr(p))
        expect("exactly those two are named", len(p) == 2, repr(p))
        lay(bench)
        # the staged file was edited after the list was written: the list proves nothing
        with open(os.path.join(staging, "bench_v2.ps1"), "ab") as fh:
            fh.write(b"# edited\n")
        p = check(bench, staging, Sink())
        expect("a staged file that no longer matches the list is reported as a stale list",
               len(p) == 1 and "the list is stale" in p[0] and p[0].startswith("bench_v2.ps1:"), repr(p))
        lay(staging)
        # a file of the set that the list does not know
        with open(os.path.join(staging, "bench_extra.ps1"), "wb") as fh:
            fh.write(b"# nobody lists me\n")
        p = check(bench, staging, Sink())
        expect("a staged script that is not in the list is reported",
               len(p) == 1 and p[0].startswith("bench_extra.ps1:") and "not listed" in p[0], repr(p))
        os.remove(os.path.join(staging, "bench_extra.ps1"))
        # a deployment receipt is a record about a copy, not a file of the set: it is not reported ...
        with open(os.path.join(staging, "DEPLOYED_somehost.json"), "wb") as fh:
            fh.write(b"{}\n")
        p = check(bench, staging, Sink())
        expect("a deployment receipt DEPLOYED_<host>.json in the staging folder is not taken for a file of the set", p == [], repr(p))
        os.remove(os.path.join(staging, "DEPLOYED_somehost.json"))
        # ... but any other unlisted .json still is
        with open(os.path.join(staging, "overrides_extra.json"), "wb") as fh:
            fh.write(b"{}\n")
        p = check(bench, staging, Sink())
        expect("another .json that is not in the list is still reported",
               len(p) == 1 and p[0].startswith("overrides_extra.json:") and "not listed" in p[0], repr(p))
        os.remove(os.path.join(staging, "overrides_extra.json"))
        # A receipt and the list it was written for. Until 2026-12-07 a receipt was only skipped: after the
        # staged set was changed the script still ended with a line that named DEPLOY.md and nothing else,
        # while the receipt next to the list described files that were no longer the staged ones.
        import json

        def receipt(extra=None):
            doc = {"host": "somehost", "deployed": "2026-12-06", "sums_file_sha256": sha256(os.path.join(staging, SUMS_NAME))}
            doc.update(extra or {})
            with open(os.path.join(staging, "DEPLOYED_somehost.json"), "w", encoding="utf-8") as fh:
                json.dump(doc, fh)
            return doc

        receipt()
        st = receipt_states(staging)
        expect("a receipt that records the hash of today's list: state 'current'",
               len(st) == 1 and st[0]["state"] == "current" and st[0]["host"] == "somehost", repr(st))
        # the set is changed after the copy: one file edited, one added - the old list is kept next to the receipt
        old_sums = os.path.join(staging, "SHA256SUMS_deployed_somehost_20261206.txt")
        shutil.copy(os.path.join(staging, SUMS_NAME), old_sums)
        files["bench_v2.ps1"] = b"# v2, changed after the copy\n"
        files["bench_speed.ps1"] = b"# new in the set\n"
        lay(staging); lay(bench); sums()
        st = receipt_states(staging)
        expect("the list was regenerated after the copy: the receipt is 'stale'", len(st) == 1 and st[0]["state"] == "stale", repr(st))
        expect("... and without the kept list the files that differ cannot be named - said so, not guessed",
               st[0]["changed"] is None and "was not kept" in st[0]["why"], repr(st))
        doc = json.load(open(os.path.join(staging, "DEPLOYED_somehost.json"), encoding="utf-8"))
        doc["stale"] = {"marked": "2026-12-07", "list_this_receipt_describes": os.path.basename(old_sums)}
        with open(os.path.join(staging, "DEPLOYED_somehost.json"), "w", encoding="utf-8") as fh:
            json.dump(doc, fh)
        st = receipt_states(staging)
        expect("with the list the receipt was written for kept next to it: the changed file and the new file are named",
               st[0]["state"] == "stale" and st[0]["changed"] == ["bench_v2.ps1"] and st[0]["new"] == ["bench_speed.ps1"]
               and st[0]["removed"] == [], repr(st))
        with open(old_sums, "a", encoding="utf-8") as fh:
            fh.write("# edited afterwards\n")
        st = receipt_states(staging)
        expect("a kept list that is not the one the receipt records (its hash differs) proves nothing: no file is named",
               st[0]["state"] == "stale" and st[0]["changed"] is None and "is not the list the receipt records" in st[0]["why"], repr(st))
        shutil.copy(os.path.join(staging, SUMS_NAME), old_sums)        # restore something readable; it is removed below
        import subprocess
        base = [sys.executable, "-B", os.path.abspath(__file__), "--bench", bench, "--staging", staging]
        doc["stale"] = {"marked": "2026-12-07"}
        with open(os.path.join(staging, "DEPLOYED_somehost.json"), "w", encoding="utf-8") as fh:
            json.dump(doc, fh)
        rs = subprocess.run(base, capture_output=True, text=True)
        expect("command line, a stale receipt: exit code 0 (this directory IS the staged set), a RECEIPT ... STALE line, "
               "and the last line says the other machine does NOT hold this set",
               rs.returncode == 0 and "RECEIPT somehost: STALE" in rs.stdout and "still holds the PREVIOUS set" in rs.stdout
               and "The copy on somehost is NOT this set" in rs.stdout.strip().splitlines()[-1], rs.stdout[-500:])
        with open(os.path.join(staging, "DEPLOYED_somehost.json"), "w", encoding="utf-8") as fh:
            fh.write("{ not json")
        st = receipt_states(staging)
        expect("a receipt that is not JSON: 'unreadable', and never taken for a current one", len(st) == 1 and st[0]["state"] == "unreadable", repr(st))
        os.remove(os.path.join(staging, "DEPLOYED_somehost.json")); os.remove(old_sums)
        del files["bench_speed.ps1"]
        os.remove(os.path.join(staging, "bench_speed.ps1")); os.remove(os.path.join(bench, "bench_speed.ps1"))
        files["bench_v2.ps1"] = b"# v2\n"
        lay(staging); lay(bench); sums()
        expect("no receipt: nothing to say, and the comparison is as before", receipt_states(staging) == [] and check(bench, staging, Sink()) == [])
        # the file in tools\ is compared at its relative path
        os.remove(os.path.join(bench, "tools", "make_reason.py"))
        p = check(bench, staging, Sink())
        expect("a missing tools\\make_reason.py is named with its folder",
               len(p) == 1 and p[0].startswith("tools/make_reason.py:") and "MISSING" in p[0], repr(p))
        lay(bench)
        os.remove(os.path.join(staging, SUMS_NAME))
        p = check(bench, staging, Sink())
        expect("no SHA256SUMS.txt: a problem, not a pass", len(p) == 1 and "is missing" in p[0], repr(p))
        with open(os.path.join(staging, SUMS_NAME), "w", encoding="utf-8") as fh:
            fh.write("# only a comment\n")
        expect("an empty list: a problem, not a pass", len(check(bench, staging, Sink())) == 1)
        sums()
        expect("restored: no problem again", check(bench, staging, Sink()) == [])
        # a folder with no staging folder next to it (the GPU box): the list alone
        lone = os.path.join(root, "lone")
        os.makedirs(os.path.join(lone, "tools"))
        lay(lone)
        lone_sums = os.path.join(lone, SUMS_NAME)
        shutil.copy(os.path.join(staging, SUMS_NAME), lone_sums)
        expect("--sums: a folder compared with the list alone, identical: no problem", check(lone, None, Sink(), lone_sums) == [])
        with open(os.path.join(lone, "repro_meta.ps1"), "ab") as fh:
            fh.write(b"# half-copied")
        p = check(lone, None, Sink(), lone_sums)
        expect("--sums: a changed file is named", len(p) == 1 and p[0].startswith("repro_meta.ps1:") and "DIFFERS" in p[0], repr(p))
        # the command line: exit code 1 with the file named, exit code 0 when identical
        import subprocess
        base = [sys.executable, "-B", os.path.abspath(__file__), "--bench", bench, "--staging", staging]
        r0 = subprocess.run(base, capture_output=True, text=True)
        with open(os.path.join(bench, "device_overrides.json"), "wb") as fh:
            fh.write(b"{\"changed\": true}\n")
        r1 = subprocess.run(base, capture_output=True, text=True)
        expect("command line, identical: exit code 0 and RUNNER DEPLOY OK", r0.returncode == 0 and "RUNNER DEPLOY OK" in r0.stdout, r0.stdout[-300:])
        expect("command line, one file changed: exit code 1, the file named, no OK line",
               r1.returncode == 1 and "device_overrides.json" in r1.stdout and "RUNNER DEPLOY OK" not in r1.stdout
               and "RUNNER DEPLOY FAILED" in r1.stdout, r1.stdout[-300:])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print("runner-deploy selftest %s (%d failed)" % ("OK" if not fails else "FAILED", len(fails)))
    return 1 if fails else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compare the runner scripts of the benchmark directory with the staged set.")
    ap.add_argument("--bench", default=HERE, help="the benchmark directory (default: where this script lies)")
    ap.add_argument("--staging", default=None, help="the staged set (default: <bench>\\%s)" % STAGING_NAME)
    ap.add_argument("--sums", default=None, help="compare the files of --bench with this list alone (no staging folder is looked at)")
    ap.add_argument("--selftest", action="store_true", help="prove on scratch copies that a missing or changed file is caught")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    bench = os.path.abspath(a.bench)
    print("benchmark directory: %s" % bench)
    if a.sums:
        staging = None
        print("list:                %s" % os.path.abspath(a.sums))
        problems = check(bench, None, sums_path=os.path.abspath(a.sums))
    else:
        staging = os.path.abspath(a.staging) if a.staging else os.path.join(bench, STAGING_NAME)
        print("staged set:          %s (%s)" % (staging, SUMS_NAME))
        problems = check(bench, staging)
    # what the receipts of copies made to other machines describe (never a reason for exit code 1)
    states = print_receipts(staging) if staging is not None and os.path.isdir(staging) else []
    stale = [r["host"] for r in states if r["state"] != "current"]
    if problems:
        print("RUNNER DEPLOY FAILED: %d file(s) missing or different - the runner scripts in the benchmark "
              "directory are NOT the staged set:" % len(problems))
        for p in problems:
            print("  " + p)
        return 1
    if staging is None:
        print("RUNNER DEPLOY OK: every file of the list is in %s with the listed hash." % bench)
    else:
        if stale:
            tail = ("(This is about THIS directory only. The copy on %s is NOT this set - see the RECEIPT line "
                    "above and DEPLOY.md, section 0, in %s.)" % (", ".join(stale), STAGING_NAME))
        elif states:
            tail = ("(This is about THIS directory. For the copy on %s see the RECEIPT line above and DEPLOY.md in %s.)"
                    % (", ".join(r["host"] for r in states), STAGING_NAME))
        else:
            tail = "(This says nothing about the copy on the GPU machine: see DEPLOY.md in %s.)" % STAGING_NAME
        print("RUNNER DEPLOY OK: the runner scripts in this benchmark directory are the staged set, file for file. " + tail)
    return 0


if __name__ == "__main__":
    sys.exit(main())

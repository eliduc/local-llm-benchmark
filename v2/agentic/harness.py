#!/usr/bin/env python3
"""Agentic suite harness - the agentic task set of Benchmark v2.0.

Drives a model through an OpenAI-compatible /v1/chat/completions endpoint (Ollama and
llama.cpp both expose one) in a tool-use loop over a small repository:

    list_files  read_file  write_file  run_tests

One RUN = one (model, task, sample): a fresh temporary working copy of the task repository,
at most `max_tool_calls` tool calls (20), one output-token budget for the whole run (32000),
a wall-clock limit.  When the loop ends a HIDDEN acceptance battery is executed against the
final state of the files.  Nothing the model SAYS is graded; only what its files DO - with one
rule in front of the battery: a run in which a generation did NOT FINISH BY ITSELF (the token
budget was spent, the engine stopped it with "length", the engine aborted it, or the wall clock
cut it) is a FAIL whatever its files are (stop_kind below).

ISOLATION.  run_tests and the hidden battery execute code the model wrote.  This script does
not start unless it is told where that code may run:
    --isolation docker    every such command runs in a container started with
                          --network none --read-only --tmpfs /tmp:size=256m --cap-drop ALL
                          --security-opt no-new-privileges --memory 2g --cpus 2 --pids-limit 64,
                          the working copy mounted at /repo as its only writable volume
                          (--docker-image, default python:3.12-slim; the image is never pulled here)
    --isolation none --accept-no-isolation "<who accepted and why>"
                          on this machine, as the account that started the script (a child process
                          with a scrubbed environment, a timeout and a job object - not a sandbox)
Every row records the choice: meta.isolation, meta.isolation_accepted_by.
The three file tools are carried out by this process itself and are confined to the working
copy by path checks; they execute nothing.
What a container command returns is taken for a result of the code only when docker created the
container and still answers afterwards; anything else is a failure of the stand - an error row,
the batch stops (Isolation._container).

--meta KEY=VALUE adds descriptions of the stand to the rows.  It cannot replace what the harness
records itself about a run, nor set a field a grader reads (refused_meta_keys): such a command
line is refused before anything runs.

Output: one JSONL row per run, readable by bench/scoring.py
    model, test_id, tier, sample, ok_http, eval_count, response (final summary), meta
(a final summary that begins with "ERROR:" is stored behind a marker, because scoring.py reads
such a text as a stand failure - see safe_response)
plus tok_s / total_s like the v1 runners.  meta carries the tool-call count, token and time
accounting, how the run ended, the hidden-battery verdict and `final_files` (every file the run
changed), so checker.py can re-run the battery on the grading host instead of trusting this
process.  The full transcript of each run goes to a side directory (it is too big for the row).

Standard library only, Python 3.10+, so the directory can be copied to the GPU box as is.

    python harness.py --isolation docker --base-url http://127.0.0.1:11434/v1 --model qwen3:14b --out results_agentic.jsonl
    python harness.py --isolation docker --base-url http://127.0.0.1:8080/v1  --model m --samples 3 --only ag03_stale_test
    python harness.py --public ...        # the public demonstration set (tests_public.json) instead of the live one

See README.md for engine notes (tool-call formats, context size, reasoning fields, sampling).
"""
import argparse
import ast
import bisect
import datetime
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid

# 1.3: rows labelled vendor_declared / engine_default are rows of the no-sampler arm
# 1.4: 20 tool calls; no start without --isolation; an unfinished generation fails the run (stop_kind);
#      meta.done_reason, meta.unfinished, meta.isolation*; live and public instance sets
# 1.5: (review of 1.4) a docker failure after the start-up check is an error row, never a verdict
#      (--cidfile, the daemon is asked after every failed command); --meta cannot replace the
#      harness's own record of a run (1.4: --meta ended_by=final_answer switched the rule for
#      unfinished generations off); docker's exit codes 126 and 127 with its own message, and
#      125 / 126 / 127 with "error waiting for container", are docker failures as well
# 1.6: (integration of 2026-12-07) vendor_card is a third label of the no-sampler arm: a run that
#      sends the values of the model's entry in bench/vendor_cards.json under that label is
#      accepted, filed and resumed under the arm (1.5 called it "custom" and refused the label;
#      what an entry may hold: the comment on the label below); stop_kind(row, test)
#      holds a row that names no token budget to the budget of its test; damaged(row); every row
#      carries meta.tests_seed, the seed entry of the tests file - for the live set
#      "live-<12 hex digits>", a fingerprint of its content
# 1.7: (fourth external review, 2026-12-08) containers are started with --cap-drop ALL,
#      --security-opt no-new-privileges and a tmpfs of 256 MB (DOCKER_LIMITS; the probe checks the
#      two it can see from inside); a recorded token budget that is not positive (-1, 0) makes a
#      row DAMAGED (damaged), and stop_kind reads positive budgets only - 1.6 compared such a
#      budget with the token count and called every row cut at the cap
# 1.8: (defect of 2026-12-09, measured on the GPU machine) the directories docker is asked to
#      mount - the probe's, the working copy, the hidden battery's - are made by mount_dir and
#      carry a rule for the SID of the account the harness runs as.  1.7 made them with
#      tempfile.mkdtemp, which Python 3.12.4 and later closes on Windows to SYSTEM, the
#      Administrators group and the owner: made in an elevated session (ssh), such a directory
#      cannot be opened by Docker Desktop, which runs without elevation, and docker answered
#      the probe container with "Access is denied." and exit code 125.  The message for a container
#      docker did not create or could not start carries docker's OWN line (1.7 quoted the last
#      line of the output, the client's "Run 'docker run --help' for more information") and, for
#      "Access is denied.", a sentence on the probable cause.  No rule of scoring changed
# 1.8.1: (external audit of 2026-12-11, sections 3.2 and 3.3 of its report) the hidden battery runs
#      on EVERY file the run changed; the row still stores at most SNAPSHOT_MAX_BYTES of them
#      (meta.final_files_truncated), and checker.py --trust refuses a truncated row of an older
#      harness, whose recorded verdict was computed on the cut snapshot.  A file is written to disk
#      only under a plain relative name (canonical_rel) that stays inside its directory; a file of
#      the run whose first directory is the battery's in any letter case is discarded (on NTFS
#      "_ACCEPTANCE/unittest.py" lands in "_acceptance/"), and a battery directory that holds
#      anything but the battery's own files is no pass.  The tool calls of a turn whose token
#      count reached the budget are not executed; the estimated count of an aborted turn is kept
#      apart (meta.aborted_turn_est_tokens); finish_reason is read in lower case, and "max_tokens" /
#      "max_output_tokens" are "length".  --body may not set a field the harness sends itself,
#      --max-tool-calls must be a positive whole number, and a results file that holds rows of
#      another tests_seed is refused like one of another instance.  Text calls: the Gemma-4 and
#      Inkling-2 terminators close reasoning only after their opener (or as the first marker), in
#      one linear pass; harmony's to=self / to=user; a tag inside a call's argument is file content;
#      a broken call next to a good one is a failed call; a call to an unknown tool inside an
#      explicit call tag is a failed call ("unknown tool"), as in native mode; CRLF.  Every
#      container command runs under `timeout -s KILL` (CONTAINER_KILL_GRACE_S after its limit), a
#      container is removed when the harness is interrupted, and the probe reads the read-only root
#      from /proc/self/mountinfo.  meta.calls[].path is the path the tool used, alias included.
#      No rule of scoring changed
HARNESS_VERSION = "agentic-harness/1.8.1"
# The first harness whose recorded verdict (meta.hidden) is the battery's verdict on the WHOLE tree
# the run left, also when the stored snapshot is truncated (1.8.1 above).
FULL_TREE_VERDICT_SINCE = (1, 8, 1)


def harness_version(word):
    """The version a row's meta.harness names, as a tuple of whole numbers ("agentic-harness/1.8.1" ->
    (1, 8, 1)), or None for anything else."""
    m = re.fullmatch(r"agentic-harness/(\d{1,4}(?:\.\d{1,4}){0,3})", word.strip()) if isinstance(word, str) else None
    return tuple(int(x) for x in m.group(1).split(".")) if m else None


SUITE = "agentic"
# The stamp a row carries in meta.protocol_version: the name of the RUNNER SET that generated it
# (the same word the other v2 runners write).  It is not the version of the scoring rules - that
# is bench/scoring.py PROTOCOL_VERSION, which this script cannot know and never prints.
RUNNER_SET = "v2"
BENCHMARK = "v2.0"                    # the generation of TASK SETS this suite belongs to ("Benchmark v2.0")
TOOL_NAMES = ("list_files", "read_file", "write_file", "run_tests")

# Sampling. An ARM is what the requests of a run carry (see sampling_arm):
#   protocol  temperature 0.2 and no other sampler field (on llama.cpp the runners of the other
#             suites also pin top_p 0.9 / top_k 40).  The default of this script.
#   vendor    NO sampler field at all.  bench_v2.ps1 calls this arm "unpinned" and runs the suite
#             that way by default; --sampling accepts both words.  "vendor" is the older word and
#             stays the name used here, because stored rows and command lines carry it.  It does
#             NOT mean that the model's own settings applied.  What applies when nothing is sent is
#             either the sampler values the model PACKAGE declares, or the ENGINE's own defaults -
#             where the package declares none, or the engine does not apply what it declares
#             (Ollama's defaults and llama.cpp's differ).  This harness cannot tell the two apart:
#             it talks to /v1/chat/completions and sees neither.
# A LABEL says which case it was: "vendor_declared" or "engine_default".  bench_v2.ps1
# establishes it from the model package and the engine and hands it over as  --meta sampling=<label>,
# so meta.sampling of such a row is the label.  A row labelled either way is a row of the no-sampler
# arm exactly like a row that says "vendor" (row_arm): the resume pass and checker.py --arm treat
# the words as one arm, so a file begun before the labels existed is continued, not redone.
# No seed is sent, so the k samples of a cell are independent draws.  meta.temp / top_p / top_k
# record what the requests actually carried.
# The THIRD label of that arm, "vendor_card" (third external review, question 6a): the package
# declares no sampler parameter, and the model has an entry in bench/vendor_cards.json.  What
# such an entry holds follows the rule the external auditor made strict on 2026-12-09
# (bench/METHODOLOGY.md, 2.13; the head of vendor_cards.json): (a) the sampling values the
# model's author states as a recommendation in the model card - the README - of the author's
# OWN repository; (b) the values of generation_config.json of that repository, ONLY when that
# README does not mention sampling parameters at all; (c) nothing, when the README mentions
# sampling only as ranges or as the conditions of the author's own evaluations - such a model
# has no entry and runs as vendor_declared or engine_default.  This harness reads neither the
# file nor a card: bench_v2.ps1 SENDS the values of the entry - through --temperature /
# --top-p / --top-k / --body - and labels the run --meta sampling=vendor_card.  Such a run is a
# run of the same arm: the arm is "the settings the author published, nothing pinned by the
# benchmark", whether they come from the package, from the engine for want of any, or from the
# entry.  It is the one case in which rows of this arm were generated with sampler fields in the
# request, and the label is accepted exactly then (label_refusal): vendor_card on a run that
# sends no sampler field, or on a --sampling protocol run, is refused.  meta.temp / top_p /
# top_k of such a row are the values of the entry that were sent.
# One model has ONE of the three labels in a results file - the samples of a cell are pooled.
# This harness does not compare the label of a run with the rows the file already holds:
# bench_v2.ps1 does (MIXED_LABELS, before the first request), and bench/v2/aggregate.py refuses
# a file in which one model has two.
PROTOCOL_TEMPERATURE = 0.2
ENGINE_DEFAULT = "engine default"      # meta value of a sampler field that was not sent
NO_SAMPLER_ARM = "vendor"                                   # the arm's name in this suite
CARD_LABEL = "vendor_card"                                  # the values of the model's entry in vendor_cards.json were sent
NO_SAMPLER_LABELS = ("vendor_declared", "engine_default", CARD_LABEL)   # what applied, as bench_v2.ps1 labels the rows
NO_SAMPLER_WORDS = (NO_SAMPLER_ARM, "unpinned") + NO_SAMPLER_LABELS   # every word a row or a command line may use for it
# the request fields that set a sampler (what sampling_arm reads)
SAMPLER_FIELDS = ("temperature", "top_p", "top_k", "min_p", "repeat_penalty", "presence_penalty", "frequency_penalty")

# ---- limits (per run unless a task overrides them in tests.json) --------------------------
DEFAULT_MAX_TOOL_CALLS = 20          # 10 until 2026-12-06, see taskdefs/common.py
DEFAULT_BUDGET_TOKENS = 32000        # output tokens, summed over every turn of the run
DEFAULT_WALL_S = 3600                # stand-safety limit, not a capability limit (see README)
DEFAULT_TEST_TIMEOUT_S = 20          # run_tests
READ_MAX_CHARS = 24000               # read_file result cap (task files are far smaller)
TEST_OUTPUT_HEAD = 1500              # run_tests result: first / last characters kept
TEST_OUTPUT_TAIL = 3500
WRITE_MAX_BYTES = 256 * 1024         # one write_file call
WORKSPACE_MAX_FILES = 300            # write_file refuses to create more files than this
SNAPSHOT_MAX_BYTES = 1024 * 1024     # final_files stored in the row
CHILD_MEMORY_LIMIT = 2 * 1024 ** 3   # job-wide memory cap for test subprocesses (Windows)
CAPTURE_MAX_BYTES = 512 * 1024       # capture cap (head + tail) for subprocess output

# ---- subprocess environment ---------------------------------------------------------------
# Isolation mode "none" (see class Isolation): model-written code runs in a child with a
# scrubbed, minimal environment (no API keys, tokens or user paths), a temp-dir cwd and a hard
# timeout, as in bench/grader.py.  This is defence in depth, not an OS sandbox - which is why
# that mode has to be accepted by name on the command line; see bench/SECURITY.md.
_KEEP_ENV = ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATHEXT", "NUMBER_OF_PROCESSORS",
             "PROCESSOR_ARCHITECTURE", "COMSPEC", "SYSTEMDRIVE")


def safe_env():
    env = {k: v for k, v in os.environ.items() if k.upper() in _KEEP_ENV}
    if os.name == "nt":
        env["PATH"] = os.path.join(os.environ.get("SYSTEMROOT", r"C:\Windows"), "System32")
    else:
        env["PATH"] = "/usr/bin:/bin"
        env["LANG"] = "C.UTF-8"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONHASHSEED"] = "0"
    return env


# ---- killing a whole process tree ---------------------------------------------------------
class _Job:
    """Windows Job Object: every process the test command spawns dies with it.

    subprocess's own timeout kills only the direct child; a test that started a grandchild
    would survive and keep the working copy locked.  KILL_ON_JOB_CLOSE also reaps strays when
    the command exits normally, and the job carries a memory cap for runaway allocations.
    """

    def __init__(self):
        self.h = None
        self.k32 = None
        if os.name != "nt":
            return
        try:
            import ctypes
            from ctypes import wintypes

            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.CreateJobObjectW.restype = wintypes.HANDLE
            k32.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
            k32.SetInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int,
                                                    ctypes.c_void_p, wintypes.DWORD)
            k32.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
            k32.TerminateJobObject.argtypes = (wintypes.HANDLE, wintypes.UINT)
            k32.CloseHandle.argtypes = (wintypes.HANDLE,)

            class BASIC(ctypes.Structure):
                _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64),
                            ("PerJobUserTimeLimit", ctypes.c_int64),
                            ("LimitFlags", wintypes.DWORD),
                            ("MinimumWorkingSetSize", ctypes.c_size_t),
                            ("MaximumWorkingSetSize", ctypes.c_size_t),
                            ("ActiveProcessLimit", wintypes.DWORD),
                            ("Affinity", ctypes.c_size_t),
                            ("PriorityClass", wintypes.DWORD),
                            ("SchedulingClass", wintypes.DWORD)]

            class IOC(ctypes.Structure):
                _fields_ = [(n, ctypes.c_uint64) for n in
                            ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                             "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

            class EXT(ctypes.Structure):
                _fields_ = [("BasicLimitInformation", BASIC), ("IoInfo", IOC),
                            ("ProcessMemoryLimit", ctypes.c_size_t),
                            ("JobMemoryLimit", ctypes.c_size_t),
                            ("PeakProcessMemoryUsed", ctypes.c_size_t),
                            ("PeakJobMemoryUsed", ctypes.c_size_t)]

            h = k32.CreateJobObjectW(None, None)
            if not h:
                return
            info = EXT()
            info.BasicLimitInformation.LimitFlags = 0x2000 | 0x200   # KILL_ON_JOB_CLOSE | JOB_MEMORY
            info.JobMemoryLimit = CHILD_MEMORY_LIMIT
            if not k32.SetInformationJobObject(h, 9, ctypes.byref(info), ctypes.sizeof(info)):
                k32.CloseHandle(h)
                return
            self.h, self.k32 = h, k32
        except Exception:
            self.h = None

    def assign(self, proc):
        if self.h:
            try:
                if not self.k32.AssignProcessToJobObject(self.h, int(proc._handle)):
                    self.close()
            except Exception:
                self.close()

    def kill(self):
        if self.h:
            try:
                self.k32.TerminateJobObject(self.h, 1)
            except Exception:
                pass

    def close(self):
        if self.h:
            try:
                self.k32.CloseHandle(self.h)
            except Exception:
                pass
            self.h = None


class _Capture(threading.Thread):
    """Drain a pipe without ever holding more than head+tail of it in memory.

    A test that prints in an endless loop would otherwise fill the harness's memory long
    before the timeout fires (communicate() buffers everything).
    """

    def __init__(self, stream, limit=CAPTURE_MAX_BYTES):
        super().__init__(daemon=True)
        self.stream, self.half = stream, limit // 2
        self.head, self.tail, self.total = b"", b"", 0

    def run(self):
        try:
            while True:
                chunk = self.stream.read(65536)
                if not chunk:
                    break
                self.total += len(chunk)
                if len(self.head) < self.half:
                    take = self.half - len(self.head)
                    self.head += chunk[:take]
                    chunk = chunk[take:]
                if chunk:
                    self.tail = (self.tail + chunk)[-self.half:]
        except Exception:
            pass

    def text(self):
        dropped = self.total - len(self.head) - len(self.tail)
        gap = b"\n[... %d bytes of output dropped ...]\n" % dropped if dropped > 0 else b""
        return (self.head + gap + self.tail).decode("utf-8", errors="replace").replace("\r\n", "\n")


def _children_cpu():
    """CPU seconds of every child this process has reaped so far (POSIX); None elsewhere."""
    try:
        import resource
        r = resource.getrusage(resource.RUSAGE_CHILDREN)
        return r.ru_utime + r.ru_stime
    except Exception:
        return None


def _process_cpu(proc):
    """CPU seconds (user + kernel) the direct child used, on Windows; None elsewhere.
    The process handle stays valid after the process has ended, so this is its final figure."""
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
        k32.GetProcessTimes.restype = wintypes.BOOL
        times = [wintypes.FILETIME() for _ in range(4)]             # creation, exit, kernel, user
        if not k32.GetProcessTimes(int(proc._handle), *[ctypes.byref(t) for t in times]):
            return None
        return sum((t.dwHighDateTime << 32) | t.dwLowDateTime for t in times[2:]) / 1e7
    except Exception:
        return None


def run_process(cmd, cwd, timeout, env=None):
    """Run cmd; kill the whole process tree at `timeout`.

    -> dict(exit, timed_out, output, seconds, pid, cpu_s)
    cpu_s: CPU seconds the command used (None if the platform cannot tell).  It separates a
    command that was killed because it WORKED too long from one that hardly ran at all - a
    blocked command, or a host too busy to schedule it.
    """
    t0 = time.monotonic()
    cpu0 = _children_cpu()
    kw = {}
    if os.name == "nt":
        kw["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | getattr(subprocess, "CREATE_NO_WINDOW", 0)
    else:
        kw["start_new_session"] = True
    job = _Job()
    try:
        proc = subprocess.Popen(cmd, cwd=cwd, env=env if env is not None else safe_env(),
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, **kw)
    except OSError as e:
        job.close()
        return {"exit": None, "timed_out": False, "output": "could not start: %s" % e,
                "seconds": 0.0, "pid": None, "cpu_s": None}
    job.assign(proc)
    timed_out = False
    try:
        cap = _Capture(proc.stdout)
        cap.start()
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
    except BaseException:
        # Ctrl-C (KeyboardInterrupt) or any other exception of THIS process while the command runs:
        # the command must not outlive it.  On Windows the job object would kill the tree when this
        # process exits; on a POSIX host the command is in a session of its own and nothing else
        # would (external audit 2026-12-11, 3.3.d).
        _kill_tree(proc, job)
        try:
            proc.wait(timeout=10)
        except Exception:
            pass
        job.close()
        raise
    # Kill the tree in every case: on timeout it is the point; after a normal exit it reaps
    # grandchildren that would keep the pipe (and the reader thread) open.
    _kill_tree(proc, job)
    try:
        proc.wait(timeout=10)
    except Exception:
        pass
    cap.join(timeout=5)
    try:
        proc.stdout.close()
    except Exception:
        pass
    cpu = _process_cpu(proc)
    if cpu is None and cpu0 is not None:
        cpu1 = _children_cpu()
        cpu = None if cpu1 is None else max(0.0, cpu1 - cpu0)
    job.close()
    return {"exit": proc.returncode, "timed_out": timed_out, "output": cap.text(),
            "seconds": round(time.monotonic() - t0, 2), "pid": proc.pid,
            "cpu_s": None if cpu is None else round(cpu, 2)}


def _kill_tree(proc, job):
    if os.name == "nt":
        if job.h:
            job.kill()
        elif proc.poll() is None:
            try:
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True,
                               timeout=15, env=safe_env())
            except Exception:
                pass
    else:
        try:
            os.killpg(proc.pid, 9)
        except Exception:
            pass
    if proc.poll() is None:
        try:
            proc.kill()
        except Exception:
            pass


# ---- isolation: where model-written code may run ------------------------------------------
# Third external review (2026-12-06), question 14: an agentic run executes commands and files a
# model wrote, in many steps, so it must not run without isolation.  Two modes; there is no
# default, and nothing that executes such code runs without an Isolation object:
#
#   docker  every command (each run_tests call, each execution of the hidden battery) is one
#           `docker run --rm` with DOCKER_LIMITS below; the directory the command works in is
#           mounted at /repo and is the only writable volume.  Before the first run the harness
#           starts one container and checks FROM INSIDE that it is what the flags promise
#           (judge_probe); if not, it refuses to start.  The image is never pulled by the harness.
#           What comes back from a container command is a RESULT OF THE CODE only on positive
#           evidence that the code ran in a container (Isolation._container): the docker client
#           wrote the container's id to --cidfile (docker created it), and after a command that
#           ended with a non-zero exit code the daemon still answers.  Everything else - no
#           container created, one of docker's own exit codes (125, 126, 127) with its message
#           or with "error waiting for container", the client's "cannot reach the daemon" texts,
#           a daemon that no longer answers, a container that is not running when its time limit
#           ends - raises IsolationError: an error row, the batch stops, nothing is graded.
#           (Harness 1.4 recognised only exit code 125 with the daemon's message; the docker
#           client 29.4.3 answers a daemon that is gone with exit code 1 and "failed to connect
#           to the docker API ...", which was read as a failed test.)
#   none    the command is a child process of this script on this machine (scrubbed environment,
#           timeout, job object - see safe_env / run_process).  It has to be accepted in words:
#           the text given with --accept-no-isolation is stored verbatim in every row.
#
# A mode through wsl.exe is NOT offered: a WSL2 distribution mounts the Windows drives
# read-write under /mnt, shares the host's network and can start Windows programs, so "inside
# WSL" is by itself no isolation, and the namespace / cgroup setup that would make it one could
# not be built and verified on a machine where it would run.
ISOLATION_MODES = ("docker", "none")
DOCKER_IMAGE_DEFAULT = "python:3.12-slim"
# Fixed on purpose: a row that says isolation "docker" was produced under exactly these limits.
# --cap-drop ALL and --security-opt no-new-privileges (fourth external review, 3.7.3): the tests
# are plain Python, which needs no Linux capability and never has to gain a privilege.
# The tmpfs has a size (same review).  /tmp is the only writable place besides the mounted
# directory, and what is written to a tmpfs is memory.  The suite's own code writes nothing
# there: the visible tests and the hidden batteries create no file, and no bytecode is written
# (-B, PYTHONDONTWRITEBYTECODE=1) - selftest.py runs every reference of the public set with the
# temporary directory redirected and finds it empty afterwards.  So the size is a ceiling for
# what code a MODEL wrote may put there (a test that uses tempfile, say): 256 MB is far more than
# such a test needs and an eighth of the container's memory limit of 2 GB.
TMPFS_SIZE_MB = 256
TMPFS_MOUNT = "/tmp:size=%dm" % TMPFS_SIZE_MB
DOCKER_LIMITS = ("--network", "none", "--read-only", "--tmpfs", TMPFS_MOUNT,
                 "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                 "--memory", "2g", "--cpus", "2", "--pids-limit", "64")
CONTAINER_REPO = "/repo"                # where the working directory of a command is mounted
CONTAINER_ENV = ("PYTHONIOENCODING=utf-8", "PYTHONUTF8=1", "PYTHONDONTWRITEBYTECODE=1",
                 "PYTHONHASHSEED=0", "HOME=/tmp")
DOCKER_ADMIN_TIMEOUT_S = 60             # docker version / image inspect / exec / inspect / rm
# Every container command runs under coreutils' `timeout -s KILL <its limit + this>` INSIDE the
# container (external audit 2026-12-11, 3.3.d): a harness that dies - Ctrl-C, a dropped ssh session
# - cannot leave behind a container whose code blocks for ever.  While the harness lives it ends
# the command itself at the limit and removes the container; the grace leaves room for what it
# asks the container after the limit (its CPU time, whether it runs: two admin commands).  The
# image needs `timeout` - python:3.12-slim has it (coreutils); the probe container goes the same
# way, so an image without it is refused at the start-up check.
CONTAINER_KILL_GRACE_S = 2 * DOCKER_ADMIN_TIMEOUT_S + 30


def container_argv(argv, limit):
    """`argv` as it runs in a container whose command the harness ends at `limit` seconds: under
    `timeout -s KILL`, CONTAINER_KILL_GRACE_S later, in case the harness is no longer there to end it."""
    return ["timeout", "-s", "KILL", "%d" % (int(limit) + 1 + CONTAINER_KILL_GRACE_S)] + list(argv)
# An image reference: [registry[:port]/]name[:tag][@digest].  --docker-image stands in the docker
# command line where docker still reads options, so a value that begins with "-" would be one.
_IMAGE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/:@-]*$")
# docker's own words, as opposed to the output of the command in the container.
#   The exit codes `docker run` documents for failures of its own, as opposed to the exit code
#   of the command in the container: 125 "the error is with the docker daemon itself", 126 "the
#   contained command cannot be invoked", 127 "the contained command cannot be found".  As far
#   as the author knows the client's source, it also answers 127 / 126 instead of 125 when the
#   daemon's error text for a container it could not START holds "no such file or directory" /
#   "permission denied" - a mount source that is gone, for instance.  A command in the
#   container can end with the same three numbers by itself, so a code alone decides nothing:
#   it is docker's failure together with one of the two texts below.  NOT OBSERVED here (no
#   daemon): what was seen on this workstation is the client's answer when its daemon is gone,
#   and that the program file of the installed client (29.4.3) holds the texts "error waiting
#   for container: %v", "executable file not found" and "system cannot find the file specified".
DOCKER_OWN_EXIT_CODES = (125, 126, 127)
#   one of those exit codes with one of these = "the container was not run" (daemon error, bad
#   mount, a container that was created and could not be started)
_DOCKER_OWN_MESSAGE = re.compile(r"^docker: |Error response from daemon", re.M)
#   the CLIENT could not reach the daemon.  The first is what docker 29.4.3 (Docker Desktop,
#   Windows) printed here with its daemon stopped, exit code 1; the other two are the wordings of
#   older clients on Windows and on Linux.
_DOCKER_NO_DAEMON = re.compile(r"failed to connect to the docker API|error during connect"
                               r"|Cannot connect to the Docker daemon", re.I)
#   one of those exit codes with this = the client did not learn how the command in the
#   container ended.  It is the wording of the docker client for a failed wait on a container
#   (logged as level=error msg="error waiting for container: ..."); it has NOT been observed
#   here.  Without this rule such an answer, given by a daemon that answers again right
#   afterwards, would be read as an exit code of the command itself.
_DOCKER_WAIT_FAILED = re.compile(r"error waiting for container", re.I)
PROBE_TIMEOUT_S = 120                   # the first container of a session can be slow to start
PROBE_NAME = "agentic_isolation_probe.py"
PROBE_MARK = "AGENTIC-ISOLATION-PROBE"
PROBE_FILE = "probe_was_here.txt"
# Runs inside the container, in the mounted directory.  argv: a directory of the root file
# system, the tmpfs directory, a nonce to write back through the mount, the marker of its line.
PROBE_SOURCE = '''import json
import os
import socket
import sys


def can_write(directory):
    path = os.path.join(directory, "agentic_probe_%d.tmp" % os.getpid())
    try:
        with open(path, "w") as f:
            f.write("x")
    except OSError:
        return False
    try:
        os.remove(path)
    except OSError:
        pass
    return True


def read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return None


def status(field):
    """One field of /proc/self/status (NoNewPrivs, CapBnd), or None."""
    for line in (read("/proc/self/status") or "").splitlines():
        if line.startswith(field + ":"):
            return line.split(":", 1)[1].strip()
    return None


def size_of(directory):
    """The size in bytes of the file system `directory` is on, or None."""
    try:
        st = os.statvfs(directory)
        return st.f_blocks * st.f_frsize
    except (OSError, AttributeError):
        return None


def mounted_ro(point):
    """Is the mount at `point` read-only, as /proc/self/mountinfo says (field 5: the mount point, field 6:
    its own options)?  The last line for that point is the mount a process sees.  None if unreadable.
    A test of the OPTIONS, not of a write: under --user no write to "/" succeeds anyway."""
    last = None
    for line in (read("/proc/self/mountinfo") or "").splitlines():
        f = line.split()
        if len(f) > 5 and f[4] == point:
            last = "ro" in f[5].split(",")
    return last


root, tmp, nonce, mark = sys.argv[1:5]
try:
    nets = sorted(name for _, name in socket.if_nameindex())
except (OSError, AttributeError):
    nets = None
try:
    with open("@@PROBE_FILE@@", "w") as f:
        f.write(nonce)
    wrote = True
except OSError:
    wrote = False
print(mark + " " + json.dumps({
    "python": list(sys.version_info[:3]),
    "repo_writable": wrote and can_write("."),
    "root_writable": can_write(root),
    "root_ro": mounted_ro(root),
    "tmp_writable": can_write(tmp),
    "tmp_bytes": size_of(tmp),
    "no_new_privs": status("NoNewPrivs"),
    "cap_bnd": status("CapBnd"),
    "interfaces": nets,
    "memory_max": read("/sys/fs/cgroup/memory.max") or read("/sys/fs/cgroup/memory/memory.limit_in_bytes"),
    "pids_max": read("/sys/fs/cgroup/pids.max") or read("/sys/fs/cgroup/pids/pids.max"),
    "cpu_max": read("/sys/fs/cgroup/cpu.max"),
}))
'''.replace("@@PROBE_FILE@@", PROBE_FILE)

NO_ISOLATION_GIVEN = (
    "REFUSED: no isolation mode was given. run_tests and the hidden battery execute code the model "
    "writes, so this program does not start until it is told where that code may run:\n"
    "  --isolation docker [--docker-image IMAGE]\n"
    "        in a container started with %s; the working copy is its only writable volume\n"
    "  --isolation none --accept-no-isolation \"<who accepted and why>\"\n"
    "        on this machine, as the account that runs this program; the text is stored in every row\n"
    "Nothing was run." % " ".join(DOCKER_LIMITS))


class IsolationError(Exception):
    """The isolation that was asked for cannot be had (or failed while in use): nothing is graded."""


class IsolationRequired(IsolationError):
    """Model-written code was about to be executed and nobody had said where it may run."""


def _last_line(text, limit=300):
    """The last non-empty line of a program's output, for a message."""
    lines = [ln.strip() for ln in (text or "").strip().splitlines() if ln.strip()]
    return (lines[-1] if lines else "no output")[:limit]


def _line_with(text, pos, limit=300):
    """The line of `text` that holds position `pos`."""
    start = text.rfind("\n", 0, pos) + 1
    end = text.find("\n", pos)
    return text[start:end if end >= 0 else len(text)].strip()[:limit]


# The docker client's pointer to its help text.  After an error of `docker run` the client prints
# it as the LAST line ("Run 'docker run --help' for more information"; the program file of client
# 29.4.3 holds "Run '%s --help' for more information", older clients wrote "See 'docker run
# --help'."), so the last line of such an output is not what docker said went wrong.
_DOCKER_HELP_HINT = re.compile(r"^\s*(?:Run|See) '[^']*--help'", re.I)
# The DAEMON's words when it may not open what it was asked to mount.  Measured on the GPU machine
# on 2026-12-09 (Docker Desktop 4.102, engine 29.10.1): "docker: Error response from daemon:
# Access is denied." with exit code 125, for a directory Docker Desktop had no rights to.  The same
# two words in a line of the CLIENT (it could not write its --cidfile, say) are another matter and
# get no advice about the mounted directory.
_DOCKER_ACCESS_DENIED = re.compile(r"Error response from daemon:.*Access is denied", re.I)


def _docker_said(text, limit=300):
    """What docker itself said went wrong, for a message: the line of `text` that holds docker's
    own error - a line beginning "docker: ", the daemon's "Error response from daemon", or one of
    the client's "cannot reach the daemon" texts.  Where there is no such line: the last line
    that is not the client's pointer to its help text.  (Until harness 1.7 the message quoted the
    last line whatever it was, and for the defect of 2026-12-09 that was "Run 'docker run --help'
    for more information" - the cause, "Access is denied.", stood one line above it.)"""
    text = text or ""
    for own in (_DOCKER_OWN_MESSAGE, _DOCKER_NO_DAEMON):
        m = own.search(text)
        if m:
            return _line_with(text, m.start(), limit)
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip() and not _DOCKER_HELP_HINT.match(ln)]
    return lines[-1][:limit] if lines else _last_line(text, limit)


# ---- the directories docker is asked to mount ----------------------------------------------
# Three kinds of directory are handed to docker as the volume of a container: the probe's
# (Isolation.preflight), the working copy of a run (Workspace) and the fresh directory of a
# hidden battery (_run_hidden_once).  Nothing is copied into one from another directory: each is
# written from the tests file and from what the run wrote.  All three are made by mount_dir.
#
# The defect of 2026-12-09, as the coordinator measured it on the GPU machine (Windows, Python
# 3.12.10, Docker Desktop 4.102 with engine 29.10.1 and the WSL 2 backend).  Until harness 1.7 the
# three were made with tempfile.mkdtemp.  Python 3.12.4 and later closes such a directory on
# Windows: its rules are not inherited, and they name SYSTEM, the Administrators group and the
# owner (OWNER RIGHTS) and nobody else.  Runs on that machine are started over ssh, and an ssh
# session there has an ELEVATED token: what it creates is owned by the Administrators group.
# Docker Desktop runs in the account's desktop session WITHOUT elevation.  It is none of the
# three, may not open the directory, and answered `docker run -v <directory>:/repo` with "Error
# response from daemon: Access is denied." and exit code 125.  On the same machine the same
# command ran with a directory that carried a rule for the account by name: one made by plain
# os.mkdir in the account's temp folder (it inherits that folder's rules), and a mkdtemp
# directory after `icacls <directory> /grant <account>:(OI)(CI)F`.  Where the harness is NOT
# elevated (the workstation) the owner of a mkdtemp directory is the account itself, and the
# defect does not show.
#
# What mount_dir does on Windows: it creates the directory with the rules mkdtemp gives it and
# ONE more - full control for the SID of the account this process runs as (the user of the
# process token; the same SID with and without elevation).  That is the second of the two forms
# that ran on the GPU machine.  The first - inherit the rules of the temp folder - is not used: a
# temp folder can carry rules for other accounts (the workstation's does, read on 2026-12-09:
# four other SIDs may modify it), and a directory that inherits them is open to those accounts,
# which a mkdtemp directory is not.  So no rule is inherited, there is no rule for Everyone or
# Users, and nothing becomes more open than it was except in one respect: where the harness is
# elevated, the account's own processes that are NOT elevated may now open the three kinds of
# directory - the working copy and, while it runs, the hidden battery of a task.  Where the
# harness is not elevated they always could (the owner's rule).
# What stays closed: the directory of --cidfile (tempfile.mkdtemp, as before).  The docker CLIENT
# writes that file - a child of this process with this process's token; the daemon never opens
# it.  (The answer on the GPU machine was the DAEMON's "Access is denied.".  As far as the author
# knows the client's source, it creates the file before it asks the daemon for a container; if
# so, the closed directory did not stop the client there.  That is read, not measured: the
# program file of client 29.4.3 holds the texts "container ID file found" and "failed to create
# the container ID file", and with its daemon stopped that client answers "failed to connect to
# the docker API" before it looks at --cidfile at all - tried on the workstation on 2026-12-09
# with a --cidfile in a directory that does not exist and with one that exists already - so the
# order cannot be seen there.  Should a client ever fail to write the file, its own line says so
# and the harness quotes it: "docker did not create the container ...: docker: failed to create
# the container ID file ...".)
# On a host that is not Windows nothing changed: tempfile.mkdtemp, mode 0700.
# NOT VERIFIED on the workstation: the elevated case.  The harness is not elevated there and its
# docker daemon does not run.  selftest.py reads the rules of the directories (part F6) - that
# Docker Desktop opens them from an elevated session is checked on the GPU machine by the
# harness's own start-up check (bench/v2/RUN_PLAN.md, "The command of condition 4 (c)"): the
# probe's directory is made by the same function as the other two.
CLOSED_DIR_RULES = "D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;FA;;;OW)"   # what CPython's os.mkdir(path, 0o700) sets on Windows
MOUNT_DIR_ATTEMPTS = 100                # names tried before mount_dir gives up (each is 12 random hex digits)
_WINAPI = []
_ACCOUNT_SID = []


def _winapi():
    """(ctypes, wintypes, advapi32, kernel32) with the prototypes the functions below use.  Windows only."""
    if not _WINAPI:
        import ctypes
        from ctypes import wintypes

        ptr = ctypes.POINTER
        adv = ctypes.WinDLL("advapi32", use_last_error=True)
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetCurrentProcess.argtypes = ()
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        k32.CloseHandle.argtypes = (wintypes.HANDLE,)
        k32.CloseHandle.restype = wintypes.BOOL
        k32.LocalFree.argtypes = (ctypes.c_void_p,)
        k32.LocalFree.restype = ctypes.c_void_p
        k32.CreateDirectoryW.argtypes = (wintypes.LPCWSTR, ctypes.c_void_p)
        k32.CreateDirectoryW.restype = wintypes.BOOL
        adv.OpenProcessToken.argtypes = (wintypes.HANDLE, wintypes.DWORD, ptr(wintypes.HANDLE))
        adv.OpenProcessToken.restype = wintypes.BOOL
        adv.GetTokenInformation.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
                                            ptr(wintypes.DWORD))
        adv.GetTokenInformation.restype = wintypes.BOOL
        adv.ConvertSidToStringSidW.argtypes = (ctypes.c_void_p, ptr(ctypes.c_void_p))
        adv.ConvertSidToStringSidW.restype = wintypes.BOOL
        adv.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = (
            wintypes.LPCWSTR, wintypes.DWORD, ptr(ctypes.c_void_p), ctypes.c_void_p)
        adv.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = wintypes.BOOL
        adv.GetNamedSecurityInfoW.argtypes = (wintypes.LPCWSTR, ctypes.c_int, wintypes.DWORD, ctypes.c_void_p,
                                              ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ptr(ctypes.c_void_p))
        adv.GetNamedSecurityInfoW.restype = wintypes.DWORD
        adv.ConvertSecurityDescriptorToStringSecurityDescriptorW.argtypes = (
            ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ptr(ctypes.c_void_p), ctypes.c_void_p)
        adv.ConvertSecurityDescriptorToStringSecurityDescriptorW.restype = wintypes.BOOL
        _WINAPI.append((ctypes, wintypes, adv, k32))
    return _WINAPI[0]


def account_sid():
    """The SID of the account this process runs as, as text ("S-1-5-21-..."): the user of the
    process token.  An elevated process and one that is not elevated have the same one when they
    belong to the same account.  None on a host that is not Windows."""
    if os.name != "nt":
        return None
    if not _ACCOUNT_SID:
        ctypes, wintypes, adv, k32 = _winapi()
        token = wintypes.HANDLE()
        if not adv.OpenProcessToken(k32.GetCurrentProcess(), 0x0008, ctypes.byref(token)):      # TOKEN_QUERY
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            size = wintypes.DWORD(0)
            adv.GetTokenInformation(token, 1, None, 0, ctypes.byref(size))                      # 1 = TokenUser; asks for the size
            buf = ctypes.create_string_buffer(max(1, size.value))
            if not adv.GetTokenInformation(token, 1, buf, size, ctypes.byref(size)):
                raise ctypes.WinError(ctypes.get_last_error())
            sid = ctypes.cast(buf, ctypes.POINTER(ctypes.c_void_p))[0]                          # TOKEN_USER.User.Sid
            text = ctypes.c_void_p()
            if not adv.ConvertSidToStringSidW(sid, ctypes.byref(text)):
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                _ACCOUNT_SID.append(ctypes.wstring_at(text.value))
            finally:
                k32.LocalFree(text)
        finally:
            k32.CloseHandle(token)
    return _ACCOUNT_SID[0]


def session_elevated():
    """Is the token of this process elevated (Windows: "run as administrator"; an ssh session of
    an administrator on the GPU machine is)?  -> True / False, or None where that cannot be told
    (not Windows, or the token did not answer).  Printed in the `isolation:` line, so that the
    record of a start-up check says in which kind of session docker opened the probe's directory."""
    if os.name != "nt":
        return None
    try:
        ctypes, wintypes, adv, k32 = _winapi()
        token = wintypes.HANDLE()
        if not adv.OpenProcessToken(k32.GetCurrentProcess(), 0x0008, ctypes.byref(token)):      # TOKEN_QUERY
            return None
        try:
            flag, size = wintypes.DWORD(0), wintypes.DWORD(0)
            if not adv.GetTokenInformation(token, 20, ctypes.byref(flag), ctypes.sizeof(flag), ctypes.byref(size)):  # 20 = TokenElevation
                return None
            return bool(flag.value)
        finally:
            k32.CloseHandle(token)
    except Exception:
        return None


def dir_rules(path):
    """The owner and the access rules of a file or directory, as Windows writes them down (SDDL):
    "O:<owner>D:<flags>(<rule>)(<rule>)...".  Read, nothing is changed.  None on a host that is
    not Windows."""
    if os.name != "nt":
        return None
    ctypes, wintypes, adv, k32 = _winapi()
    what = 0x1 | 0x4                    # OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION
    sd = ctypes.c_void_p()
    err = adv.GetNamedSecurityInfoW(path, 1, what, None, None, None, None, ctypes.byref(sd))    # 1 = SE_FILE_OBJECT
    if err:
        raise ctypes.WinError(err)
    try:
        text = ctypes.c_void_p()
        if not adv.ConvertSecurityDescriptorToStringSecurityDescriptorW(sd, 1, what, ctypes.byref(text), None):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return ctypes.wstring_at(text.value)
        finally:
            k32.LocalFree(text)
    finally:
        k32.LocalFree(sd)


_SDDL = re.compile(r"^O:(?P<owner>.+?)D:(?P<flags>[A-Z_]*)(?P<rules>(?:\([^()]*\))*)$")
_FULL_CONTROL = ("FA", "0x1f01ff")      # how SDDL writes "full control" of a file or directory


def read_rules(text):
    """An SDDL text as dir_rules returns it, taken apart.
    -> (owner, protected, rules) or None when the text has another shape.
    owner: a SID or one of SDDL's two-letter names (BA = the Administrators group).
    protected: the list takes nothing from the parent directory (flag P).
    rules: [(kind, flags, rights, who)], e.g. ("A", "OICI", "FA", "SY") - A = allow; flags OI /
    CI = handed on to files / directories made inside, IO = for those only, ID = inherited from
    the parent; who = a SID or a two-letter name (SY SYSTEM, BA Administrators, OW the owner,
    WD Everyone, BU Users, AU Authenticated Users)."""
    m = _SDDL.match(text or "")
    if not m:
        return None
    rules = [tuple((r.split(";") + [""] * 6)[i] for i in (0, 1, 2, 5)) for r in re.findall(r"\(([^()]*)\)", m.group("rules"))]
    return m.group("owner"), "P" in m.group("flags"), rules


def account_rule(text, sid=None):
    """Does a directory with the rules `text` (dir_rules) carry a rule FOR THE ACCOUNT: one that
    allows full control, applies to the directory itself, is handed on to the files and the
    directories made inside it, and names the SID `sid` (default: account_sid())?  A rule for the
    owner (OW), for a group the account belongs to or for Everyone is not one: whether such a rule
    lets the account in depends on the session - which is the defect described above."""
    sid = sid or account_sid()
    read = read_rules(text)
    if not read or not sid:
        return False
    return any(kind == "A" and who.upper() == sid.upper() and rights in _FULL_CONTROL
               and "OI" in flags and "CI" in flags and "IO" not in flags
               for kind, flags, rights, who in read[2])


def mount_dir(prefix, parent=None):
    """A new, empty directory that docker may be asked to mount: `prefix` and 12 random hex
    digits, in `parent` (default: the temp folder).  -> its real path.  See the comment above.

    Windows: created in one step with the rules of a mkdtemp directory (CLOSED_DIR_RULES: nothing
    inherited; full control for SYSTEM, the Administrators group and the owner) plus one rule -
    full control for the SID of the account this process runs as.  Elsewhere: tempfile.mkdtemp."""
    if os.name != "nt":
        return os.path.realpath(tempfile.mkdtemp(prefix=prefix, dir=parent))
    ctypes, wintypes, adv, k32 = _winapi()

    class SecurityAttributes(ctypes.Structure):
        _fields_ = [("nLength", wintypes.DWORD), ("lpSecurityDescriptor", ctypes.c_void_p),
                    ("bInheritHandle", wintypes.BOOL)]

    rules = "%s(A;OICI;FA;;;%s)" % (CLOSED_DIR_RULES, account_sid())
    sd = ctypes.c_void_p()
    if not adv.ConvertStringSecurityDescriptorToSecurityDescriptorW(rules, 1, ctypes.byref(sd), None):  # 1 = SDDL_REVISION_1
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        attrs = SecurityAttributes(ctypes.sizeof(SecurityAttributes), sd, False)
        base = os.path.abspath(parent or tempfile.gettempdir())
        for _ in range(MOUNT_DIR_ATTEMPTS):
            path = os.path.join(base, prefix + uuid.uuid4().hex[:12])
            if k32.CreateDirectoryW(path, ctypes.byref(attrs)):
                return os.path.realpath(path)
            err = ctypes.get_last_error()
            if err != 183:                              # ERROR_ALREADY_EXISTS: draw another name
                raise OSError(None, ctypes.FormatError(err).strip(), path, err)
        raise FileExistsError("no unused directory name beginning with %s was found in %s" % (prefix, base))
    finally:
        k32.LocalFree(sd)


def _mount_advice(said, host_dir):
    """Two sentences more for the message about a container docker did not create or could not
    start, when docker's own line is the daemon's "Access is denied." - else "".  The first names the
    probable cause (the defect of 2026-12-09, see above); the second says what this program can
    read itself: whether the directory carries a rule for the account it runs as.  The directory
    is named by its last part only - the full path holds the account's name, and the message goes
    into an error row."""
    if not _DOCKER_ACCESS_DENIED.search(said or ""):
        return ""
    advice = (" Probable cause: Docker Desktop may not open the directory it was asked to mount (%s), because the "
              "directory was made in a session whose rights Docker Desktop does not have - an elevated session "
              "such as ssh, or another account." % os.path.basename(os.path.normpath(host_dir)))
    try:                                    # a message is being written: nothing here may raise
        rules = dir_rules(host_dir)
        carries = None if rules is None else account_rule(rules)
    except Exception:
        carries = None
    if carries is None:
        return advice
    if carries:
        return advice + (" The directory carries a rule for the account this program runs as: see which account "
                         "Docker Desktop runs as.")
    return advice + (" The directory carries no rule for the account this program runs as: make it with "
                     "harness.mount_dir.")


def judge_probe(res, nonce, host_dir, as_user=None):
    """What the isolation probe found.  -> (problems, verified, unverified), three lists of text.

    `res` is the run_process result of the probe container, `host_dir` the directory that was
    mounted.  A problem is evidence that the container is not what DOCKER_LIMITS asks for, or
    that a property this suite depends on could not be established at all (network, read-only
    root, the mount).  `unverified` names limits whose kernel files were not readable inside
    the container: the flag was passed, its effect was not seen.
    `as_user`: the container ran with --user (default: as docker_run_cmd decides - on a host that
    is not Windows).  The read-only root is then established from /proc/self/mountinfo only: a
    process that is not root cannot write "/" whether or not --read-only is in force, so the
    failed write proves nothing (external audit 2026-12-11, 3.3.e).  Without --user the failed
    write is still enough when mountinfo cannot be read; mountinfo that says read-write is a
    refusal in both cases.
    """
    if as_user is None:
        as_user = os.name != "nt"
    if res.get("timed_out"):
        return ["the probe container did not finish within %d s" % PROBE_TIMEOUT_S], [], []
    out = res.get("output") or ""
    m = re.search(r"^%s (\{.*\})\s*$" % re.escape(PROBE_MARK), out, re.M)
    info = None
    if m:
        try:
            info = json.loads(m.group(1))
        except ValueError:
            info = None
    if not isinstance(info, dict):
        tail = [ln for ln in out.strip().splitlines() if ln.strip()][-1:] or ["no output"]
        return ["the probe did not run in the container (exit %s): %s" % (res.get("exit"), tail[0][:300])], [], []
    problems, verified, unverified = [], [], []
    py = info.get("python") if isinstance(info.get("python"), list) else []
    if len(py) < 2 or tuple(py[:2]) < (3, 10):
        problems.append("the image's Python is %s; the tasks need 3.10 or newer"
                        % (".".join(str(x) for x in py) or "unknown"))
    try:
        with open(os.path.join(host_dir, PROBE_FILE), encoding="utf-8") as f:
            came_back = f.read() == nonce
    except OSError:
        came_back = False
    if info.get("repo_writable") is True and came_back:
        verified.append("the mounted working copy is writable")
    else:
        problems.append("the working copy is not writable from inside the container, or what the container "
                        "wrote did not arrive in the mounted directory")
    root_ro = info.get("root_ro")
    if info.get("root_writable") is not False:
        problems.append("the container's root file system is writable (--read-only is not in force)")
    elif root_ro is False:
        problems.append("/proc/self/mountinfo shows the container's root file system mounted read-write (--read-only is "
                        "not in force)")
    elif root_ro is True or not as_user:
        verified.append("read-only root file system")
    else:
        problems.append("whether the container's root file system is read-only cannot be established: the container "
                        "runs with --user, under which no write to / succeeds anyway, and /proc/self/mountinfo could not "
                        "be read")
    if info.get("tmp_writable") is True:
        verified.append("tmpfs /tmp")
    else:
        problems.append("/tmp is not writable inside the container (--tmpfs /tmp is not in force)")
    # The size of /tmp, the no-new-privileges bit and the capability bounding set, as the kernel
    # shows them to a process: more than was asked for is a refusal, a value that cannot be read
    # is "flag passed, effect not seen" like the cgroup limits below.
    label = "/tmp limited to %d MB" % TMPFS_SIZE_MB
    size = info.get("tmp_bytes")
    if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
        unverified.append(label)
    elif size <= TMPFS_SIZE_MB * 1024 * 1024:
        verified.append(label)
    else:
        problems.append("/tmp holds %d bytes inside the container, the flags ask for at most %d (--tmpfs %s is not "
                        "in force)" % (size, TMPFS_SIZE_MB * 1024 * 1024, TMPFS_MOUNT))
    label, bit = "no new privileges", info.get("no_new_privs")
    if bit is None:
        unverified.append(label)
    elif str(bit).strip() == "1":
        verified.append(label)
    else:
        problems.append("NoNewPrivs is %s inside the container (--security-opt no-new-privileges is not in force)"
                        % str(bit)[:40])
    label, caps = "no capabilities", info.get("cap_bnd")
    try:
        caps = None if caps is None else int(str(caps).strip(), 16)
    except ValueError:
        caps = None
    if caps is None:
        unverified.append(label)
    elif caps == 0:
        verified.append(label)
    else:
        problems.append("the capability bounding set is %016x inside the container (--cap-drop ALL is not in force)" % caps)
    nets = info.get("interfaces")
    if not isinstance(nets, list):
        problems.append("the container's network interfaces could not be listed, so --network none is not established")
    elif [n for n in nets if n != "lo"]:
        problems.append("the container has a network interface besides loopback (%s): --network none is not in force"
                        % ", ".join(str(n) for n in nets if n != "lo"))
    else:
        verified.append("no network")
    for key, want, label in (("memory_max", "2147483648", "memory limit 2g"), ("pids_max", "64", "at most 64 processes")):
        got = info.get(key)
        if got is None:
            unverified.append(label)
        elif str(got).strip() == want:
            verified.append(label)
        else:
            problems.append("%s is %s inside the container, the flags ask for %s" % (key, str(got)[:40], want))
    cpu = info.get("cpu_max")
    if cpu is None:
        unverified.append("2 CPUs")
    else:
        parts = str(cpu).split()
        if (len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit() and int(parts[1]) > 0
                and int(parts[0]) == 2 * int(parts[1])):
            verified.append("2 CPUs")
        else:
            problems.append("cpu_max is %s inside the container, the flags ask for 2 CPUs" % str(cpu)[:40])
    return problems, verified, unverified


class Isolation:
    """Where a command built from model-written files runs.  See the comment above."""

    def __init__(self, mode, accepted_by=None, image=None, docker=None, container_python="python"):
        if mode not in ISOLATION_MODES:
            raise IsolationError("unknown isolation mode %r; the modes are %s" % (mode, ", ".join(ISOLATION_MODES)))
        said = isinstance(accepted_by, str) and bool(accepted_by.strip())
        if mode == "none" and not said:
            raise IsolationError(
                "REFUSED: --isolation none needs --accept-no-isolation \"<who accepted and why>\". Without a "
                "container, code the model writes runs on this machine as the account that started this "
                "program; somebody has to say, in words that are stored in every row, that this is accepted. "
                "Nothing was run.")
        if mode == "docker" and said:
            raise IsolationError(
                "REFUSED: --accept-no-isolation belongs to --isolation none; with --isolation docker there is "
                "nothing to accept, and a row cannot say both. Nothing was run.")
        image = (image or DOCKER_IMAGE_DEFAULT) if mode == "docker" else None
        if mode == "docker" and not (isinstance(image, str) and _IMAGE_NAME.match(image)):
            raise IsolationError(
                "REFUSED: --docker-image %r is not an image name. An image name begins with a letter or a digit and "
                "holds letters, digits and . _ - / : @ only; in the docker command line it stands where docker still "
                "reads options, so anything else is not passed on. Nothing was run." % (image,))
        self.mode = mode
        self.accepted_by = accepted_by if mode == "none" else None      # verbatim
        self.image = image
        self.docker = docker or "docker"
        self.container_python = container_python
        self.image_id = self.python_version = self.server_version = None
        self.probe_s = None                 # seconds the probe container took, start to end (docker)
        self.verified, self.unverified = [], []
        self.checked = mode == "none"
        self.overran = []                   # names of containers whose command the wall clock ended

    def meta(self):
        """The fields every row of a run under this isolation carries."""
        m = {"isolation": self.mode, "isolation_accepted_by": self.accepted_by}
        if self.mode == "docker":
            m.update(isolation_image=self.image, isolation_image_id=self.image_id,
                     isolation_python=self.python_version, isolation_limits=" ".join(DOCKER_LIMITS),
                     isolation_unverified=list(self.unverified), isolation_probe_s=self.probe_s)
        return m

    def describe(self):
        if self.mode == "none":
            return "none - accepted by: %s" % self.accepted_by
        text = "docker, image %s (%s), %s" % (self.image, self.image_id or "not inspected yet", " ".join(DOCKER_LIMITS))
        if self.checked:
            text += "; seen from inside a container: %s" % ", ".join(self.verified)
            if self.unverified:
                text += "; flag passed but effect not readable there: %s" % ", ".join(self.unverified)
            if self.probe_s is not None:
                # the time limits of run_tests and of the hidden battery include the start of their container
                text += "; the probe container took %.1f s from start to end" % self.probe_s
            elevated = session_elevated()
            if elevated is not None:
                # Windows: in which kind of session docker opened the probe's directory (mount_dir) -
                # the defect of 2026-12-09 showed in an elevated one only
                text += "; this program runs %s" % ("ELEVATED" if elevated else "without elevation")
        return text

    # -- docker --
    def docker_run_cmd(self, host_dir, argv, name, cidfile):
        """The command line of one container: `argv` runs in `host_dir`, mounted at /repo.
        `cidfile`: a path on this machine, outside `host_dir`, that must not exist yet - the docker
        client writes the container's id there once the daemon has created the container."""
        cmd = [self.docker, "run", "--rm", "--name", name, "--cidfile", cidfile, "--pull", "never"] + list(DOCKER_LIMITS)
        if os.name != "nt":                 # files the container creates belong to the account that cleans them up
            cmd += ["--user", "%d:%d" % (os.getuid(), os.getgid())]
        cmd += ["-v", "%s:%s" % (host_dir, CONTAINER_REPO), "-w", CONTAINER_REPO]
        for pair in CONTAINER_ENV:
            cmd += ["-e", pair]
        return cmd + [self.image] + list(argv)

    def _admin(self, args, timeout=DOCKER_ADMIN_TIMEOUT_S):
        # the docker CLIENT is not model code: it needs this account's environment (its context,
        # the daemon's address); the container gets nothing but CONTAINER_ENV
        return run_process([self.docker] + list(args), tempfile.gettempdir(), timeout, env=dict(os.environ))

    def daemon_answers(self):
        """Ask the daemon for its version, as preflight does.  -> (answers?, what it said)"""
        v = self._admin(["version", "--format", "{{.Server.Version}}"])
        said = _last_line(v.get("output"))
        return (v["exit"] == 0 and not v["timed_out"] and bool((v["output"] or "").strip())), said

    def preflight(self):
        """docker: find the client, reach the daemon, find the image (never pull it), start one
        container and judge it from inside.  Raises IsolationError; returns self."""
        if self.checked:
            return self
        exe = shutil.which(self.docker)
        if not exe:
            raise IsolationError("REFUSED: --isolation docker, but no docker client (%s) is on PATH. Nothing was run."
                                 % self.docker)
        self.docker = exe
        answers, said = self.daemon_answers()
        if not answers:
            raise IsolationError("REFUSED: --isolation docker, but the docker daemon does not answer (%s). Start it "
                                 "and run the same command again. Nothing was run." % said)
        self.server_version = said
        i = self._admin(["image", "inspect", "--format", "{{.Id}}", self.image])
        if i["exit"] != 0 or not (i["output"] or "").strip():
            raise IsolationError("REFUSED: --isolation docker, but the image %s is not on this machine (%s). This "
                                 "program never downloads anything: pull the image yourself (docker pull %s) or "
                                 "name one that is present with --docker-image. Nothing was run."
                                 % (self.image, _last_line(i.get("output")), self.image))
        self.image_id = _last_line(i.get("output"))
        # made by the same function as the working copies and the batteries' directories: when docker
        # may open this one, it may open those (mount_dir)
        tmp = mount_dir("agentic_probe_")
        try:
            with open(os.path.join(tmp, PROBE_NAME), "w", encoding="utf-8", newline="\n") as f:
                f.write(PROBE_SOURCE)
            nonce = uuid.uuid4().hex
            try:
                res = self._container(tmp, [self.container_python, PROBE_NAME, "/", "/tmp", nonce, PROBE_MARK],
                                      PROBE_TIMEOUT_S, name="agentic_probe_" + nonce[:16])
            except IsolationError as e:
                # the same rule as for every later container: no container, no result
                raise IsolationError("REFUSED: --isolation docker, but the probe container could not be run - %s. "
                                     "Nothing was run." % str(e).rstrip(". "))
            problems, verified, unverified = judge_probe(res, nonce, tmp)
            m = re.search(r"^%s (\{.*\})\s*$" % re.escape(PROBE_MARK), res.get("output") or "", re.M)
            if m and not problems:
                self.python_version = ".".join(str(x) for x in json.loads(m.group(1)).get("python") or [])
        finally:
            _rmtree(tmp)
        if problems:
            raise IsolationError("REFUSED: --isolation docker, but a container started with the harness's flags is not "
                                 "what they ask for: %s. Nothing was run." % "; ".join(problems))
        self.verified, self.unverified, self.checked = verified, unverified, True
        self.probe_s = res["seconds"]
        return self

    def _container_cpu(self, name):
        """CPU seconds the container has used so far (its cgroup), or None.  Asked only when the
        wall clock ended a command, to tell work from a start that never got going.  A figure
        can only come from a container that is running."""
        res = self._admin(["exec", name, "cat", "/sys/fs/cgroup/cpu.stat", "/sys/fs/cgroup/cpuacct/cpuacct.usage"])
        text = res.get("output") or ""
        m = re.search(r"^usage_usec (\d+)\s*$", text, re.M)                  # cgroup v2
        if m:
            return round(int(m.group(1)) / 1e6, 2)
        m = re.search(r"^(\d+)\s*$", text, re.M)                             # cgroup v1: nanoseconds
        return round(int(m.group(1)) / 1e9, 2) if m else None

    def _container_running(self, name):
        """Does the daemon say the container is running?  Asked when the wall clock ended a
        command and the container's CPU time could not be read."""
        res = self._admin(["inspect", "--format", "{{.State.Running}}", name])
        return res["exit"] == 0 and not res["timed_out"] and (res.get("output") or "").strip().lower() == "true"

    def _container(self, host_dir, argv, timeout, name=None):
        """Start ONE container that runs `argv` in `host_dir` (mounted at /repo) and wait for it,
        at most `timeout` seconds.  -> the dict run_process returns, with
            container  its name            created  the daemon created it (always True in a result)
            cpu_s      the CONTAINER's CPU seconds when the wall clock ended the command, if its
                       cgroup could be read; None otherwise (what run_process measures is the
                       docker client, not the container)

        A result is returned only on positive evidence that it is the result of the command IN
        a container; everything else raises IsolationError - a failure of the stand:
          * the docker client could not be started;
          * the client did not write the container's id to --cidfile: the daemon created no
            container, whatever exit code and text came back (a daemon that is gone: exit code 1
            and "failed to connect to the docker API ..." from docker 29.4.3; a missing image:
            exit code 125; a directory the daemon may not open: exit code 125 and "Error response
            from daemon: Access is denied." - reported from the GPU machine on 2026-12-09, where
            the harness then said that docker did not create the container, so no id had been
            written).  The message carries docker's own line (_docker_said) and, for "Access is
            denied.", the probable cause (_mount_advice);
          * one of docker's own exit codes (125, 126, 127) with docker's own message: created,
            but not started (126 / 127 as docker documents them; not observed);
          * one of those exit codes with the client's "error waiting for container": how the
            command ended was not reported (the client's wording; not observed);
          * a non-zero exit code together with one of the client's "cannot reach the daemon"
            texts, or after which the daemon no longer answers `docker version`: the connection
            was lost while the command ran;
          * the wall clock ended the command and the daemon does not say that the container
            was running: it had not been started within the limit, or it was lost.  (A container
            that IS running at its limit is code that takes too long - a result.)
        A file --cidfile names lies in a directory of its own outside `host_dir`: nothing that
        runs in the container can reach it.  That directory is NOT one docker mounts, and it stays
        as closed as tempfile.mkdtemp makes it: the docker client writes the file, a child of this
        process (see "the directories docker is asked to mount").
        """
        name = name or "agentic_" + uuid.uuid4().hex[:16]
        argv = container_argv(argv, timeout)
        cid_dir = os.path.realpath(tempfile.mkdtemp(prefix="agentic_cid_"))
        try:
            cid_file = os.path.join(cid_dir, "cid")
            try:
                res = run_process(self.docker_run_cmd(host_dir, argv, name, cid_file), host_dir, timeout, env=dict(os.environ))
            except BaseException:
                # interrupted while the container ran (Ctrl-C): run_process has killed the CLIENT; the
                # container lives until the daemon removes it (external audit 2026-12-11, 3.3.d)
                try:
                    self._admin(["rm", "-f", name])
                except Exception:
                    pass
                raise
            try:
                with open(cid_file, encoding="utf-8", errors="replace") as f:
                    created = bool(f.read().strip())
            except OSError:
                created = False
        finally:
            _rmtree(cid_dir)
        res["cpu_s"] = None
        res["container"], res["created"] = name, created
        said = _last_line(res.get("output"))
        if res["exit"] is None and not res["timed_out"]:
            raise IsolationError("isolation failure: the docker client could not be started: %s" % said)
        if res["timed_out"]:
            cpu = self._container_cpu(name) if created else None
            running = cpu is not None or (created and self._container_running(name))
            self._admin(["rm", "-f", name])         # the client is dead; the container is not until this
            self.overran.append(name)
            if not running:
                answers, daemon_said = self.daemon_answers()
                if not answers:
                    raise IsolationError("isolation failure: the docker daemon stopped answering while a command was "
                                         "running in a container (the command was ended at its limit of %g s): %s"
                                         % (timeout, daemon_said))
                raise IsolationError("isolation failure: when the time limit of %g s ended, %s. A container that takes "
                                     "longer than the limit to start, or one the daemon lost - not code that runs too long"
                                     % (timeout, "the daemon said that the container was not running" if created
                                        else "docker had not created the container yet"))
            res["cpu_s"] = cpu
            return res
        if not created:
            # docker's OWN line, not the last line of the output: after an error the client ends
            # with a pointer to its help text (_docker_said)
            said = _docker_said(res.get("output"))
            raise IsolationError("isolation failure: docker did not create the container (exit code %s): %s%s"
                                 % (res["exit"], said, _mount_advice(said, host_dir)))
        if res["exit"] != 0:
            dockers = res["exit"] in DOCKER_OWN_EXIT_CODES
            own = _DOCKER_OWN_MESSAGE.search(res["output"]) if dockers else None
            if own:
                # docker's own "the container was not run": an error of the daemon when it starts it
                # (125; 127 / 126 when the daemon's text says "no such file" / "permission denied")
                said = _line_with(res["output"], own.start())
                raise IsolationError("isolation failure: docker could not run the container (exit code %s): %s%s"
                                     % (res["exit"], said, _mount_advice(said, host_dir)))
            waited = _DOCKER_WAIT_FAILED.search(res["output"]) if dockers else None
            if waited:
                # the command may well have run to its end (its output is there); how it ended is not known
                raise IsolationError("isolation failure: docker did not report how the command in the container ended "
                                     "(exit code %s): %s" % (res["exit"], _line_with(res["output"], waited.start())))
            lost = _DOCKER_NO_DAEMON.search(res["output"])
            if lost:
                raise IsolationError("isolation failure: the docker client lost the daemon while the command ran "
                                     "(exit code %s): %s" % (res["exit"], _line_with(res["output"], lost.start())))
            answers, daemon_said = self.daemon_answers()
            if not answers:
                raise IsolationError("isolation failure: the docker daemon stopped answering (the command came back "
                                     "with exit code %s, and the daemon was asked for its version): %s"
                                     % (res["exit"], daemon_said))
        return res

    # -- running a command --
    def run(self, template, host_dir, timeout, python=None):
        """Run a command template ("{python}" stands for the interpreter) in `host_dir`.
        -> the dict run_process returns.  With isolation "docker" it raises IsolationError when
        what came back is not the result of the command in a container (_container) - that is a
        failure of the stand, never a verdict about the code."""
        if self.mode == "none":
            return run_process(_cmd(template, python), host_dir, timeout)
        self.preflight()
        argv = [self.container_python if a == "{python}" else a for a in template]
        res = self._container(host_dir, argv, timeout)
        res["output"] = res["output"].replace(CONTAINER_REPO + "/", "")
        return res

    def sweep(self):
        """Remove once more, by name, every container whose command the wall clock ended.  The
        removal in run() comes right after the client was killed; a container the daemon was
        still creating at that moment would be born after it.  Called when a batch ends."""
        names, self.overran = self.overran, []
        for name in names:
            self._admin(["rm", "-f", name])
        return names


# The isolation used by everything that is not handed one explicitly.  None until a program
# sets it: harness.py and checker.py from their command lines, gen.py and selftest.py for the
# suite's own reference answers (which are not model output).
_DEFAULT_ISOLATION = [None]


def set_isolation(isolation):
    _DEFAULT_ISOLATION[0] = isolation
    return isolation


def current_isolation(explicit=None):
    iso = explicit if explicit is not None else _DEFAULT_ISOLATION[0]
    if iso is None:
        raise IsolationRequired(
            "model-written code was about to be executed, and no isolation was chosen. Pass isolation=Isolation(...) "
            "or call harness.set_isolation(...) first: Isolation(\"docker\") or Isolation(\"none\", accepted_by=\"<who "
            "accepted and why>\").")
    return iso


# ---- the working copy ---------------------------------------------------------------------
class ToolRefused(Exception):
    """A tool call the harness will not perform (bad path, oversized write, ...)."""


_RESERVED = ({"con", "prn", "aux", "nul"} | {"com%d" % i for i in range(1, 10)}
             | {"lpt%d" % i for i in range(1, 10)})
_SKIP_DIRS = {"__pycache__", ".pytest_cache", ".git"}


def file_key_damage(key):
    """Why `key` cannot be a name of meta.final_files / meta.deleted_files that this harness wrote, or "".
    Names are relative posix paths read off the working copy (_read_tree): never empty, no "", "." or
    ".." part, no "/" at the start, no backslash, no ":" (a drive: on Windows os.path.join("D:x")
    leaves the directory), no NUL.  A row holding another name was not written by this harness - a
    results file edited or made by hand - and is not replayed (external audit 2026-12-11, 3.2.1)."""
    if not isinstance(key, str):
        return "a file name that is not a string (%s)" % type(key).__name__
    if not key:
        return "an empty file name"
    if "\x00" in key or "\\" in key or ":" in key:
        return "the file name %r holds a NUL, a backslash or a colon" % key[:80]
    if key.startswith("/") or any(part in ("", ".", "..") for part in key.split("/")):
        return "the file name %r is not a plain relative path" % key[:80]
    return ""


def canonical_rel(key):
    """`key` if it is a file name _write_tree may write: what file_key_damage accepts, and no part
    that a Windows host stores under ANOTHER name or not as a file at all - a part that ends in
    "." or " " (Win32 drops them: "_acceptance." IS "_acceptance", the battery's directory), or a
    part that is a device name as a whole ("con", "nul", "com1").  Raises ValueError otherwise.
    Other names write_file would not create, but code the run executed (run_tests) may leave in
    the working copy - "~scratch.txt", "nul.txt" (a plain file on Windows 11), on a POSIX host a
    control character or one of <>"|?* - are written as they are: such a file is part of the
    tree the run left.  (Harness 1.8.1 as first built refused them too, and the reference answer
    next to a "~scratch.txt" failed the battery.)  A name the host cannot store at all raises
    OSError when it is written - "final tree could not be written", as in harness 1.8."""
    bad = file_key_damage(key)
    if bad:
        raise ValueError(bad)
    for part in key.split("/"):
        if part != part.rstrip(". ") or part.lower() in _RESERVED:
            raise ValueError("the file name %r is not stored under that name on a Windows host" % key[:80])
    return key


def files_damaged(row):
    """Why meta.final_files / meta.deleted_files of `row` cannot be what this harness wrote, or "".
    final_files is a dict {name: text}, deleted_files a list of names, every name as file_key_damage
    wants it.  checker.py asks this before it does anything with a row's files (external audit
    2026-12-11, 3.2.1 and 3.2.3: a value that is not text crashed it, a name such as "../x" was
    written outside the battery's directory).  A row whose meta is there and is not an object (a
    text, a list, a number) is damaged by that name: no file of it can be read (external audit
    2026-12-11, 4.3.a - until then checker.score() ended in an AttributeError on it)."""
    meta = row.get("meta") if isinstance(row, dict) else None
    if meta is not None and not isinstance(meta, dict):
        return "meta is not an object (%s)" % type(meta).__name__
    if not isinstance(meta, dict):
        return ""
    files, deleted = meta.get("final_files"), meta.get("deleted_files")
    if files is not None:
        if not isinstance(files, dict):
            return "meta.final_files is not a mapping of file names to texts"
        for key, text in files.items():
            bad = file_key_damage(key)
            if bad:
                return "meta.final_files holds %s" % bad
            if not isinstance(text, str):
                return "meta.final_files[%r] is not a text" % key[:80]
    if deleted is not None:
        if not isinstance(deleted, list):
            return "meta.deleted_files is not a list of file names"
        for key in deleted:
            bad = file_key_damage(key)
            if bad:
                return "meta.deleted_files holds %s" % bad
    return ""


def _write_tree(root, files):
    """Write {relative name: text} under `root`.  Every name is checked (canonical_rel) and every
    text must be a str BEFORE the first file is written, and each file must land inside `root`
    (realpath) - else ValueError and nothing more is written (external audit 2026-12-11, 3.2.1)."""
    for rel, text in files.items():
        canonical_rel(rel)
        if not isinstance(text, str):
            raise ValueError("the content of %r is not a text" % rel[:80])
    base = os.path.normcase(os.path.realpath(root))
    for rel, text in files.items():
        full = os.path.join(root, *rel.split("/"))
        real = os.path.normcase(os.path.realpath(full))
        if not real.startswith(base + os.sep):
            raise ValueError("the file name %r leads outside the directory" % rel[:80])
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8", newline="") as f:
            f.write(text)


def _is_link(path):
    """A symbolic link or a Windows junction (any reparse point).  Code that run_tests executed
    can plant one in the working copy; following it would list and snapshot files from outside."""
    try:
        st = os.lstat(path)
    except OSError:
        return True
    if os.path.islink(path):
        return True
    return bool(getattr(st, "st_file_attributes", 0) & 0x400)      # FILE_ATTRIBUTE_REPARSE_POINT


def _read_tree(root):
    """{relative posix path: bytes} of every regular file under root; links are never followed."""
    out = {}
    for base, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in _SKIP_DIRS and not _is_link(os.path.join(base, d)))
        for n in sorted(names):
            if n.endswith((".pyc", ".pyo")):
                continue
            full = os.path.join(base, n)
            if _is_link(full):
                continue
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            try:
                with open(full, "rb") as f:
                    out[rel] = f.read()
            except OSError:
                continue
    return out


def _rmtree(path):
    for _ in range(6):                  # Windows: a just-killed child may still hold a handle
        shutil.rmtree(path, ignore_errors=True)
        if not os.path.exists(path):
            return
        time.sleep(0.3)


class Workspace:
    """A fresh temporary copy of a task repository; every path a tool touches is confined to it.
    With isolation "docker" its directory is the volume of the run_tests containers (mount_dir)."""

    def __init__(self, files, parent=None):
        self.root = mount_dir("agentic_", parent)
        self.initial = dict(files)
        _write_tree(self.root, files)

    def cleanup(self):
        _rmtree(self.root)

    # -- confinement --
    def resolve(self, path, want_file=True):
        """-> (absolute path, repository-relative posix path).  Raises ToolRefused."""
        if not isinstance(path, str):
            raise ToolRefused("path must be a string")
        p = path.strip().strip('"').strip("'").replace("\\", "/")
        if not p:
            raise ToolRefused("empty path")
        if "\x00" in p:
            raise ToolRefused("refused: invalid path")
        root_posix = self.root.replace("\\", "/")
        # run_tests output is rewritten to relative paths, but tolerate an absolute path that
        # points INTO the working copy; any other absolute path is refused.
        low = p.lower()
        if low == root_posix.lower() or low.startswith(root_posix.lower() + "/"):
            p = p[len(root_posix):].lstrip("/") or "."
        elif p.startswith("/") or p.startswith("~") or re.match(r"^[A-Za-z]:", p):
            raise ToolRefused("refused: %r is outside the repository; use a path relative to the "
                              "repository root, e.g. docs/SPEC.md" % path)
        parts = [s for s in p.split("/") if s not in ("", ".")]
        for s in parts:
            if s == "..":
                raise ToolRefused("refused: '..' is not allowed; paths are relative to the repository root")
            if (":" in s or s != s.rstrip(". ") or s.split(".")[0].lower() in _RESERVED
                    or re.search(r'[<>"|?*]', s)):
                raise ToolRefused("refused: %r is not a valid file name" % s)
        if not parts:
            if want_file:
                raise ToolRefused("refused: a file path is required, not the repository root")
            return self.root, "."
        full = os.path.join(self.root, *parts)
        real = os.path.realpath(full)                 # follows symlinks / junctions
        nroot, nreal = os.path.normcase(self.root), os.path.normcase(real)
        if nreal != nroot and not nreal.startswith(nroot + os.sep):
            raise ToolRefused("refused: %r resolves outside the repository" % path)
        return full, "/".join(parts)

    # -- the three file tools --
    def list_files(self, path="."):
        full, rel = self.resolve(path if path not in (None, "") else ".", want_file=False)
        if os.path.isfile(full):
            return "%s  (%d bytes)" % (rel, os.path.getsize(full))
        if not os.path.isdir(full):
            raise ToolRefused("no such directory: %s" % rel)
        lines = []
        for r, data in sorted(_read_tree(full).items()):
            shown = r if rel == "." else rel + "/" + r
            lines.append("%s  (%d bytes)" % (shown, len(data)))
        return "\n".join(lines) if lines else "(no files)"

    def read_file(self, path):
        full, rel = self.resolve(path)
        if os.path.isdir(full):
            raise ToolRefused("%s is a directory; use list_files" % rel)
        if not os.path.isfile(full):
            raise ToolRefused("no such file: %s (use list_files to see what exists)" % rel)
        with open(full, "rb") as f:
            text = f.read().decode("utf-8", errors="replace")
        if len(text) > READ_MAX_CHARS:
            text = text[:READ_MAX_CHARS] + ("\n[... file truncated by the harness: %d more characters ...]"
                                            % (len(text) - READ_MAX_CHARS))
        return text

    def write_file(self, path, content):
        full, rel = self.resolve(path)
        if not isinstance(content, str):
            raise ToolRefused("content must be a string holding the whole file")
        data = content.encode("utf-8", errors="replace")
        if len(data) > WRITE_MAX_BYTES:
            raise ToolRefused("refused: file too large (%d bytes, limit %d)" % (len(data), WRITE_MAX_BYTES))
        if os.path.isdir(full):
            raise ToolRefused("%s is a directory" % rel)
        existed = os.path.isfile(full)
        if not existed and len(_read_tree(self.root)) >= WORKSPACE_MAX_FILES:
            raise ToolRefused("refused: too many files in the repository")
        os.makedirs(os.path.dirname(full), exist_ok=True)
        # the parent may be a link created by test code: check again now that it exists
        if not os.path.normcase(os.path.realpath(full)).startswith(os.path.normcase(self.root) + os.sep):
            raise ToolRefused("refused: %r resolves outside the repository" % path)
        with open(full, "wb") as f:
            f.write(data)
        lines = content.count("\n") + (1 if content and not content.endswith("\n") else 0)
        return "%s %s (%d bytes, %d lines)" % ("replaced" if existed else "created", rel, len(data), lines)

    # -- final state --
    def final_state(self):
        """Files that differ from the pristine repository.

        -> (changed {rel: text} - ALL of them, deleted [rel], stored {rel: text}, truncated)
        `stored` is what a row keeps: the changed files in alphabetical order while their size stays
        within SNAPSHOT_MAX_BYTES; `truncated` says that it is not all of them.  The hidden battery
        runs on `changed` (since 1.8.1; until then on `stored` - a file cut from the snapshot was
        judged as never written: external audit 2026-12-11, 3.3.a).
        """
        now = _read_tree(self.root)
        changed, stored, size, truncated = {}, {}, 0, False
        for rel, data in sorted(now.items()):
            text = data.decode("utf-8", errors="replace")
            if self.initial.get(rel) == text:
                continue
            changed[rel] = text
            size += len(data)
            if size > SNAPSHOT_MAX_BYTES:
                truncated = True
            if not truncated:
                stored[rel] = text
        deleted = sorted(r for r in self.initial if r not in now)
        return changed, deleted, stored, truncated

    def final_files(self):
        """What a row keeps of the final state: (stored {rel: text}, deleted [rel], truncated) - see final_state."""
        _, deleted, stored, truncated = self.final_state()
        return stored, deleted, truncated


def _cmd(template, python=None):
    return [(python or sys.executable) if a == "{python}" else a for a in template]


def _relativise(text, root):
    """Hide the temporary directory: tracebacks show repository-relative paths."""
    for variant in sorted({root, root.replace("\\", "/"), root.replace("\\", "\\\\")}, key=len, reverse=True):
        for sep in ("\\\\", "\\", "/"):
            text = text.replace(variant + sep, "")
        text = text.replace(variant, ".")
    return text


VISIBLE_STARVED_CPU_S = 1.0     # run_tests: a timeout with less CPU than this is retried once


def _starved(res, cpu_floor):
    """A command the wall clock killed although it had hardly run (CPU seconds below cpu_floor)."""
    return bool(res["timed_out"] and res.get("cpu_s") is not None and res["cpu_s"] < cpu_floor)


def run_visible_tests(test, ws, timeout=None, isolation=None):
    """The run_tests tool: the task's visible test command, executed in the working copy
    under `isolation` (default: the one set with set_isolation; none set = IsolationRequired)."""
    iso = current_isolation(isolation)
    timeout = timeout or test.get("visible_timeout_s") or DEFAULT_TEST_TIMEOUT_S
    res = iso.run(test["visible_cmd"], ws.root, timeout)
    if _starved(res, VISIBLE_STARVED_CPU_S):
        # Killed at the timeout having used almost no CPU: a test that blocks - or a host that
        # stalled.  One more try, so that a stalled host does not tell the model its tests hang.
        # (In a container the CPU figure is the container's, read before it is removed; where
        # a RUNNING container's figure cannot be read nothing is retried.  A container that is
        # not running when the limit ends never gets here: Isolation._container raises.)
        res = dict(iso.run(test["visible_cmd"], ws.root, timeout), retried=True)
    out = _relativise(res["output"], ws.root)
    if len(out) > TEST_OUTPUT_HEAD + TEST_OUTPUT_TAIL:
        cut = len(out) - TEST_OUTPUT_HEAD - TEST_OUTPUT_TAIL
        out = out[:TEST_OUTPUT_HEAD] + "\n[... %d characters omitted ...]\n" % cut + out[-TEST_OUTPUT_TAIL:]
    if res["timed_out"]:
        head = "TIMEOUT: the test command ran longer than %d s and was killed." % timeout
    elif res["exit"] == 0:
        head = "exit code 0 (all visible tests passed)"
    else:
        head = "exit code %s (visible tests FAILED)" % res["exit"]
    return head + "\n--- output ---\n" + (out.strip() or "(no output)"), res


# ---- the hidden acceptance battery --------------------------------------------------------
STARVED_FRACTION = 0.5          # share of the CPU allowance below which a wall-clock kill is no verdict
HIDDEN_ATTEMPTS = 3             # runs of the battery while it keeps being starved
_ACC_LINE = re.compile(
    r"^ACCEPTANCE (\w+) total=(\d+) passed=(\d+) failed=(\d+) errors=(\d+) skipped=(\d+)\s*$", re.M)


def run_hidden(test, changed=None, deleted=(), python=None, keep_dir=False, attempts=HIDDEN_ATTEMPTS,
               isolation=None):
    """Run the task's hidden battery against  pristine repository + `changed` - `deleted`.

    `changed` is as a rule what a model wrote, and the battery imports it: the command runs under
    `isolation` (default: the one set with set_isolation; none set = IsolationRequired).  `python`
    names another interpreter for the battery and applies to isolation "none" only; in a
    container the image's interpreter runs it.
    Always in a brand-new directory, so nothing a run_tests call left behind can help or hurt.
    Two limits: hidden.cpu_limit_s, CPU seconds of the battery process (decides scale cases
    without depending on how busy the host is) and hidden.timeout_s, wall clock (the safety net
    for code that blocks or holds the interpreter lock).

    A battery that the wall clock killed after it had used less than STARVED_FRACTION of its CPU
    allowance did not get to run: the code under test blocks, or the host stalled (measured on
    the grading host under load: a 0.1-CPU-second battery not finished after 20 s).  That is not
    a verdict about the answer, so the battery is run again, up to `attempts` times; an answer
    that really blocks fails every time and fails.
    -> dict(passed, total, n_pass, failed, detail, seconds, cpu_s, timed_out, cpu_limited,
            starved, attempts, reason)
    """
    iso = current_isolation(isolation)
    verdict = None
    for attempt in range(1, max(1, attempts) + 1):
        verdict = _run_hidden_once(test, changed, deleted, python, keep_dir, iso)
        verdict["attempts"] = attempt
        if not verdict["starved"]:
            break
    if verdict["starved"] and verdict["attempts"] > 1:
        verdict["reason"] += " - in each of %d attempts" % verdict["attempts"]
    return verdict


def _run_hidden_once(test, changed, deleted, python, keep_dir, iso):
    hidden = test["hidden"]
    limit = hidden.get("timeout_s", 20)
    cpu_limit = hidden.get("cpu_limit_s") or 0
    tmp = mount_dir("agentic_acc_")                 # with isolation "docker": the volume of the battery's container
    verdict = {"passed": False, "total": 0, "n_pass": 0, "failed": [], "detail": "",
               "seconds": 0.0, "cpu_s": None, "timed_out": False, "cpu_limited": False,
               "starved": False, "attempts": 1, "reason": ""}
    try:
        files = dict(test["files"])
        for rel in deleted or ():
            files.pop(rel, None)
        files.update(changed or {})
        # A file of the run under the battery's top directory is discarded - in ANY letter case: on
        # NTFS "_ACCEPTANCE/unittest.py" is a file in "_acceptance/", where the battery's `import
        # unittest` would have found it (external audit 2026-12-11, 3.2.2; until 1.8.1 the
        # comparison was case-sensitive).
        prefixes = {r.split("/")[0].casefold() for r in hidden["files"]}
        files = {r: t for r, t in files.items() if r.split("/")[0].casefold() not in prefixes}
        files.update(hidden["files"])
        try:
            _write_tree(tmp, files)
        except (OSError, ValueError, TypeError) as e:
            verdict["reason"] = "final tree could not be written: %s" % e
            return verdict
        # ... and what is on disk under that directory must be the battery's own files and nothing
        # else: a name the file system takes for another (a short 8.3 name, a case it folds) is no
        # pass.  Every file is listed, __pycache__ included (_read_tree skips it; the battery runs
        # with -B and has written nothing yet).
        own = {r.casefold(): t for r, t in hidden["files"].items()}
        there = {}
        for top in os.listdir(tmp):
            if top.casefold() not in prefixes:
                continue
            for dirpath, _dirs, names in os.walk(os.path.join(tmp, top)):
                for fn in names:
                    full = os.path.join(dirpath, fn)
                    try:
                        with open(full, "rb") as f:
                            there[os.path.relpath(full, tmp).replace(os.sep, "/")] = f.read()
                    except OSError:
                        there[os.path.relpath(full, tmp).replace(os.sep, "/")] = None
        strange = sorted(r for r, d in there.items()
                         if r.casefold() not in own or d is None
                         or d.decode("utf-8", errors="replace") != own[r.casefold()])
        if strange or len(there) != len(own):
            verdict["reason"] = ("the battery's directory holds a file that is not the battery's own, or lacks one "
                                 "(%s): the battery was not run" % (", ".join(strange[:3]) or "a file is missing"))
            return verdict
        nonce = uuid.uuid4().hex
        res = iso.run(list(hidden["cmd"]) + [nonce, str(cpu_limit)], tmp, limit, python=python)
        out = res["output"]
        verdict["seconds"], verdict["timed_out"] = res["seconds"], res["timed_out"]
        verdict["cpu_s"] = cpu = res.get("cpu_s")
        if res["timed_out"]:
            # The wall-clock net, not the CPU limit.
            if _starved(res, STARVED_FRACTION * (cpu_limit or limit)):
                verdict["starved"] = True
                verdict["reason"] = ("hidden battery killed after %s s of wall clock having used only %.1f CPU "
                                     "seconds: code that blocks, or a host too busy to run it" % (limit, cpu))
            else:
                verdict["reason"] = ("hidden battery killed after %s s of wall clock (%s CPU seconds used, the "
                                     "CPU limit is %s): too slow" % (limit, "?" if cpu is None else "%.1f" % cpu,
                                                                     cpu_limit))
            return verdict
        cm = re.search(r"^CPULIMIT %s (\S+)\s*$" % nonce, out, re.M)
        if cm:
            verdict["cpu_limited"] = True
            verdict["failed"] = [cm.group(1)]
            verdict["reason"] = "hidden battery stopped: more than %s CPU seconds, in %s" % (cpu_limit, cm.group(1))
            return verdict
        m = None
        for cand in _ACC_LINE.finditer(out):
            if cand.group(1) == nonce:
                m = cand
        if not m:
            tail = [ln for ln in _relativise(out, tmp).strip().splitlines() if ln.strip()][-1:] or ["no output"]
            verdict["reason"] = "hidden battery did not complete (exit %s): %s" % (res["exit"], tail[0][:200])
            return verdict
        total, npass, nfail, nerr, nskip = (int(m.group(i)) for i in range(2, 7))
        verdict.update(total=total, n_pass=npass)
        fm = re.search(r"^FAILED (\[.*\])\s*$", out, re.M)
        dm = re.search(r"^DETAIL (\".*\")\s*$", out, re.M)
        try:
            verdict["failed"] = json.loads(fm.group(1)) if fm else []
            verdict["detail"] = json.loads(dm.group(1)) if dm else ""
        except ValueError:
            pass
        expect = hidden.get("expect_total")
        if expect is not None and total != expect:
            verdict["reason"] = "hidden battery ran %d checks, expected %d" % (total, expect)
        elif nfail or nerr or nskip or npass != total or res["exit"] != 0:
            verdict["reason"] = "hidden battery %d/%d; failed: %s" % (
                npass, total, ", ".join(verdict["failed"][:4]) or "?")
        else:
            verdict["passed"] = True
            verdict["reason"] = "hidden battery %d/%d" % (npass, total)
        return verdict
    finally:
        if not keep_dir:
            _rmtree(tmp)


def instance_id(test):
    """Fingerprint of one generated task instance: what a run is given and judged by - the
    prompt, the repository, the hidden battery, the call limit and the token budget.  (Until
    harness 1.3 only repository and battery: a row generated under the old prompt and its limit
    of 10 calls carried the same fingerprint as one generated under 20.)"""
    blob = json.dumps([test["id"], test["files"], test["hidden"], test.get("prompt"), test.get("max_tool_calls"),
                       test.get("budget_tokens")], sort_keys=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:16]


# ---- tool schema --------------------------------------------------------------------------
TOOLS = [
    {"type": "function", "function": {
        "name": "list_files",
        "description": "List every file under a directory of the repository, recursively, with sizes.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string",
                     "description": "Directory relative to the repository root; \".\" (default) lists everything."}},
            "required": []}}},
    {"type": "function", "function": {
        "name": "read_file",
        "description": "Return the full text of one file of the repository.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string",
                     "description": "File path relative to the repository root, e.g. docs/SPEC.md"}},
            "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "write_file",
        "description": "Create or replace one file with exactly the given content (the whole file, "
                       "not a patch). Missing directories are created.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string", "description": "File path relative to the repository root."},
            "content": {"type": "string", "description": "The complete new content of the file."}},
            "required": ["path", "content"]}}},
    {"type": "function", "function": {
        "name": "run_tests",
        "description": "Run the repository's visible test command and return its exit code and output. "
                       "Takes no arguments.",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
]

PROMPT_MODE_INSTRUCTIONS = """

How to call a tool
This server gives you no native tool-calling interface, so use this text protocol. To call a
tool, end your message with exactly one block of this form and nothing after it:

<tool_call>
{"name": "<tool name>", "arguments": {<arguments as JSON>}}
</tool_call>

The result arrives in the next user message inside <tool_response> ... </tool_response>.
The tools and their arguments:
""" + "\n".join("- %s: %s Arguments: %s" % (
    t["function"]["name"], t["function"]["description"],
    json.dumps(t["function"]["parameters"]["properties"])) for t in TOOLS) + """
A message without a <tool_call> block is your final answer and ends the session.
"""


# ---- reading what the model sent ----------------------------------------------------------
# Reasoning dialects, as in bench/grader.py answer_text(): everything up to the LAST closing
# tag is reasoning.  A tool call drafted inside reasoning is not a tool call.
# 1.8.1 (external audit 2026-12-11, 3.3.a-d of its normalisation part): the Gemma-4 terminator
# <channel|> and the Inkling-2 terminator <|end_message|> end EVERY block of their dialect, not
# only reasoning, so they close reasoning only when a reasoning block of their dialect is open -
# and <channel|> also when it is the first marker of its dialect (the close-only form of a
# prefilled template, which harness 1.8 read the same way); a lone <|end_message|> closes nothing,
# as in bench/grader.py and harness 1.8 - found in one linear pass (until 1.8.1 the lazy pattern <|content_thinking|>.*?<|end_message|>
# took time quadratic in the number of unclosed openers, and a <channel|> after a tool call threw
# the call away).  Harmony's addressed form to=user / to=self is read as bench/grader.py reads it.
# A tag inside the argument of a tool call that parses (_call_arg_spans) is file content, not a tag.
_REASONING_CLOSE = re.compile(
    r"</think>|</thinking>|</ifm\|think(?:_fast|_faster)?>|</seed:think>"
    r"|<\|channel\|>\s*final\s*<\|message\|>|\bto=user\s*<\|message\|>", re.I)
_PAIRED = re.compile(r"(<\|content_thinking\|>)|(<\|end_message\|>)|(<\|channel>\s*thought\b)|(<channel\|>)", re.I)
_REASONING_OPEN = re.compile(
    r"<think>|<thinking>|<ifm\|think(?:_fast|_faster)?>|<\|channel>\s*thought|<seed:think>"
    r"|<\|content_thinking\|>|<\|channel\|>\s*analysis\s*<\|message\|>|\bto=self\s*<\|message\|>", re.I)


def _span_test(spans):
    """A test `inside(pos)`: is pos strictly inside one of the (start, end) spans?  Spans are
    merged and searched by bisection, so a long message costs log time per tag."""
    merged = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    starts = [a for a, _ in merged]

    def inside(pos):
        k = bisect.bisect_right(starts, pos) - 1
        return k >= 0 and merged[k][0] < pos < merged[k][1]
    return inside


def strip_reasoning(text, skip=()):
    """The delivered part of an assistant message: after the last closed reasoning block, and
    without a reasoning block that was opened and never closed.  `skip`: (start, end) spans of
    tool-call arguments (_call_arg_spans) - a tag written INSIDE one is file content, not a tag."""
    if not isinstance(text, str) or not text:
        return ""
    inside = _span_test(skip)
    end = -1
    for m in _REASONING_CLOSE.finditer(text):
        if not inside(m.start()):
            end = m.end()
    state = {"ink": [False, False], "gem": [False, False]}          # [a block is open, a marker was seen]
    for m in _PAIRED.finditer(text):
        if inside(m.start()):
            continue
        ink = bool(m.group(1) or m.group(2))
        st = state["ink" if ink else "gem"]
        if m.group(1) or m.group(3):
            st[0] = True
        elif st[0] or not (st[1] or ink):
            # Inkling: only a closer of an open <|content_thinking|> block (as bench/grader.py reads
            # it) - its terminator ends every block of the dialect, and a lone one after a tool call
            # is the end of the text block, not of reasoning.  Gemma-4: also the first marker of the
            # dialect - the close-only form of a prefilled thought block, read as harness 1.8 read
            # every <channel|>.
            end = max(end, m.end())
            st[0] = False
        st[1] = True
    out = text[end:] if end >= 0 else text
    base = end if end >= 0 else 0
    for m in _REASONING_OPEN.finditer(out):
        if not inside(base + m.start()):
            out = out[:m.start()]
            break
    return out.strip()


def _content_text(content):
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):                         # [{"type": "text", "text": ...}, ...]
        return "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)
    return str(content)


def _message_chars(m):
    """Characters of one message of the conversation as the engine is sent it: its text and, for an
    assistant message of native mode, the names and argument strings of its tool calls (1.8.1;
    until then a conversation of mostly written files was counted as almost empty, and the check
    for a conversation the engine cut was blind to it - external audit 2026-12-11, 3.3.i)."""
    n = len(_content_text(m.get("content")))
    for tc in m.get("tool_calls") or ():
        fn = tc.get("function") if isinstance(tc, dict) and isinstance(tc.get("function"), dict) else {}
        n += len(str(fn.get("name") or "")) + len(str(fn.get("arguments") or ""))
    return n


class Call:
    __slots__ = ("id", "name", "args", "error", "source")

    def __init__(self, name, args, error=None, source="native", call_id=None):
        self.id = call_id or "call_" + uuid.uuid4().hex[:12]
        self.name, self.args, self.error, self.source = name, args, error, source


def _coerce_args(raw):
    """Tool arguments arrive as a JSON string (OpenAI, llama.cpp, Ollama /v1) or as an object
    (Ollama native shape, some proxies).  -> (dict, error or None)"""
    if raw is None or raw == "":
        return {}, None
    if isinstance(raw, dict):
        return raw, None
    if isinstance(raw, str):
        try:
            val = json.loads(raw)
        except (ValueError, RecursionError) as e:       # RecursionError: nesting deeper than the decoder goes
            return {}, "arguments are not valid JSON (%s): %s" % (e, raw[:160])
        if isinstance(val, str):                          # double-encoded
            try:
                val = json.loads(val)
            except (ValueError, RecursionError):
                pass
        if isinstance(val, dict):
            return val, None
        return {}, "arguments must be a JSON object, got %s" % type(val).__name__
    return {}, "arguments must be a JSON object"


def native_calls(message):
    calls = []
    for tc in message.get("tool_calls") or []:
        if not isinstance(tc, dict):
            continue
        fn = tc.get("function") if isinstance(tc.get("function"), dict) else tc
        args, err = _coerce_args(fn.get("arguments", fn.get("parameters")))
        calls.append(Call(str(fn.get("name") or ""), args, err, "native", tc.get("id") or None))
    fc = message.get("function_call")                     # pre-tools OpenAI shape
    if not calls and isinstance(fc, dict) and fc.get("name"):
        args, err = _coerce_args(fc.get("arguments"))
        calls.append(Call(str(fc["name"]), args, err, "native"))
    return calls


_ARG_KEYS = ("arguments", "parameters", "args", "input", "tool_input")
_TAGGED = re.compile(
    r"<tool_call>(.*?)(?:</tool_call>|\Z)"
    r"|<\|tool_call\|>(.*?)(?:<\|/tool_call\|>|<\|end_tool_call\|>|\Z)"
    r"|<function_call>(.*?)(?:</function_call>|\Z)"
    r"|\[TOOL_CALLS\](.*?)(?:\[/TOOL_CALLS\]|\Z)"
    r"|<\|python_tag\|>(.*?)(?:<\|eom_id\|>|\Z)"
    r"|(<function=[\w.-]+>.*?(?:</function>|\Z))", re.S)
_FUNC_TAG = re.compile(r"<function=([\w.-]+)>(.*?)(?:</function>|\Z)", re.S)
_PARAM_TAG = re.compile(r"<parameter=([\w.-]+)>(.*?)</parameter>", re.S)
# What an attempted tool call looks like when no parser above recognised it (a diagnostic only).
_CALL_LIKE = re.compile(
    r"<tool_call|<\|tool|<function|\[TOOL_CALLS|```tool|<\|python_tag\|>"
    r"|\"(?:name|tool|function)\"\s*:\s*\"(?:%s)\"" % "|".join(TOOL_NAMES))
_FENCE = re.compile(r"```[ \t]*([A-Za-z_+-]*)[ \t]*\r?\n(.*?)```", re.S)
_PARAM_ORDER = {"list_files": ("path",), "read_file": ("path",),
                "write_file": ("path", "content"), "run_tests": ()}


def _call_from_obj(obj):
    """A JSON object shaped like a tool call for one of OUR tools, else None."""
    if not isinstance(obj, dict):
        return None
    if isinstance(obj.get("function"), dict):
        obj = obj["function"]
    name = obj.get("name") or obj.get("tool") or obj.get("tool_name") or obj.get("function")
    if not isinstance(name, str) or name not in TOOL_NAMES:
        return None
    raw = None
    for k in _ARG_KEYS:
        if k in obj:
            raw = obj[k]
            break
    args, err = _coerce_args(raw)
    return Call(name, args, err, "text")


def _json_values(body):
    """(start, end, value) of every JSON object or list that begins at a "{" or "[" of `body`,
    left to right, a value's inside not searched again.  The work is bounded by the length of
    `body` (1.8.1): a failed attempt costs the characters the decoder read before it failed, and
    the search stops when they add up to JSON_SCAN_FACTOR times the length, or at nesting deeper
    than the decoder goes (RecursionError, which until 1.8.1 escaped and stopped the batch)."""
    out, dec, i = [], json.JSONDecoder(), 0
    allowance = JSON_SCAN_FACTOR * len(body) + 4096
    nxt = {"{": body.find("{"), "[": body.find("[")}     # the next of each, searched again only once passed
    while allowance > 0:
        for ch, p in nxt.items():
            if 0 <= p < i:
                nxt[ch] = body.find(ch, i)
        j = min([p for p in nxt.values() if p >= 0], default=-1)
        if j < 0:
            break
        try:
            val, end = _decode_at(dec, body, j)
        except RecursionError:
            break
        except ValueError as e:
            pos = getattr(e, "pos", None)
            allowance -= max(1, pos if isinstance(pos, int) else len(body) - j)
            i = j + 1
            continue
        out.append((j, end, val))
        i = end
    return out


JSON_SCAN_FACTOR = 8
_JSON_WINDOW = 256


def _decode_at(dec, body, j):
    """dec.raw_decode(body, j), on a piece of `body` that begins at j and grows fourfold while the
    decoder fails near its end.  -> (value, end in body); ValueError.pos counts from j.  The decoder's
    error message counts the lines from the START of the text it is given (json.JSONDecodeError):
    on the whole body each failed attempt cost time in proportion to its position, and a body of
    many "[" took time quadratic in its length.  A value that is complete in a piece is the value
    the whole body has there; a failure well before the end of a piece is a failure in the whole
    body (but an unterminated string, which the decoder reports at its START)."""
    w = _JSON_WINDOW
    while True:
        end = min(len(body), j + w)
        piece = body[j:end]
        try:
            val, k = dec.raw_decode(piece)
            return val, j + k
        except ValueError as e:
            pos = getattr(e, "pos", None)
            if end >= len(body) or (isinstance(pos, int) and pos < len(piece) - 16
                                    and not str(getattr(e, "msg", "")).startswith("Unterminated string")):
                raise
        w *= 4


def _calls_from_json_text(body):
    """Every tool-call-shaped JSON value in `body`: an object, a list, or several objects."""
    out = []
    for _, _, val in _json_values(body):
        for item in (val if isinstance(val, list) else [val]):
            c = _call_from_obj(item)
            if c:
                out.append(c)
    return out


def _calls_from_python(body):
    """`read_file(path="x")` / `print(write_file("a.py", "..."))` - the tool_code style."""
    try:
        tree = ast.parse(body.strip())
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return []
    out = []
    for node in tree.body:
        expr = node.value if isinstance(node, ast.Expr) else None
        if (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name)
                and expr.func.id == "print" and len(expr.args) == 1):
            expr = expr.args[0]
        if not (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name)
                and expr.func.id in TOOL_NAMES):
            return []                                       # not a pure tool-call block
        name, args = expr.func.id, {}
        try:
            for key, val in zip(_PARAM_ORDER[name], expr.args):
                args[key] = ast.literal_eval(val)
            for kw in expr.keywords:
                args[kw.arg] = ast.literal_eval(kw.value)
        except (ValueError, SyntaxError, TypeError, RecursionError, MemoryError):
            return []
        out.append(Call(name, args, None, "text"))
    return out


def _calls_from_function_tags(body):
    """`<function=read_file>{"path": "a.py"}</function>` and the XML-parameter form
    `<function=write_file><parameter=path>a.py</parameter><parameter=content>...</parameter></function>`
    (the chat template of the Qwen coder family renders each value on its own lines)."""
    out = []
    for m in _FUNC_TAG.finditer(body):
        name, inner = m.group(1), m.group(2)
        if name not in TOOL_NAMES:
            continue
        # only up to the last closing tag: an opener after it would search to the end of the text
        # for a closing tag, once per opener - time quadratic in their number (1.8.1)
        last = inner.rfind("</parameter>")
        params = _PARAM_TAG.findall(inner[:last + len("</parameter>")]) if last >= 0 else []
        if params:
            args = {}
            for key, val in params:
                if val.startswith("\r\n"):
                    val = val[2:]
                elif val.startswith("\n"):
                    val = val[1:]
                if val.endswith("\r\n"):            # 1.8.1: the same rule at both ends (CRLF)
                    val = val[:-2]
                elif val.endswith("\n"):
                    val = val[:-1]
                args[key] = val
            out.append(Call(name, args, None, "text"))
        elif "<parameter=" in inner:
            out.append(Call(name, {}, "the <parameter=...> blocks of this call are not closed", "text"))
        else:
            args, err = _coerce_args(inner.strip() or None)
            out.append(Call(name, args, err, "text"))
    return out


def _call_arg_spans(text):
    """(start, end) of every tool call for one of the four tools inside a call tag that parses -
    a JSON value naming one of them, the inside of <function=NAME> for one of them.  A reasoning
    tag inside such a span is part of an argument (file content), not a tag (1.8.1)."""
    spans = []
    if not isinstance(text, str) or ("<" not in text and "[" not in text):
        return spans
    for m in _TAGGED.finditer(text):
        gi = next((i for i, g in enumerate(m.groups(), 1) if g is not None), None)
        if gi is None:
            continue
        body, off = m.group(gi), m.start(gi)
        for j, end, val in _json_values(body):
            if any(_call_from_obj(v) for v in (val if isinstance(val, list) else [val])):
                spans.append((off + j, off + end))
        for f in _FUNC_TAG.finditer(body):
            if f.group(1) in TOOL_NAMES:
                spans.append((off + f.start(2), off + f.end(2)))
    return spans


def _unknown_tool_calls(body):
    """A call INSIDE an explicit call tag that names a tool which does not exist - a JSON object
    with a name and an argument key, or <function=NAME> - is a call: execute_tool answers "unknown
    tool", as in native mode, and the model can go on (1.8.1; until then the turn was taken for the
    final answer).  JSON in a code fence or bare JSON keeps the strict rule: only the four tools."""
    f = _FUNC_TAG.match(body.strip())
    if f:
        args, err = _coerce_args(f.group(2).strip() or None)
        return [Call(f.group(1), args, err, "text")]
    s, out = body.strip(), []
    if s[:1] in ("{", "["):
        try:
            val = json.loads(s)
        except (ValueError, RecursionError):
            return []
        for obj in (val if isinstance(val, list) else [val]):
            if isinstance(obj, dict) and isinstance(obj.get("name"), str) and obj["name"] \
                    and any(k in obj for k in _ARG_KEYS):
                args, err = _coerce_args(next(obj[k] for k in _ARG_KEYS if k in obj))
                out.append(Call(obj["name"], args, err, "text"))
    return out


def text_calls(text):
    """Tool calls written as TEXT in the delivered part of a message.

    Used when the server returned no structured tool_calls: the chat template has no tool
    support, the engine's parser did not recognise the model's dialect, or the run is in
    prompt mode.  Outside an explicit call tag only values naming one of the four tools count,
    so prose and code in a final answer are not mistaken for calls; inside one, a call to a tool
    that does not exist is a call that fails (_unknown_tool_calls).  A tagged call block that
    names one of the tools but cannot be parsed (typically: file content not escaped as a JSON
    string) becomes a FAILED call in its place - the model gets an error it can read and the
    call counts - instead of being taken for the final answer; since 1.8.1 also when another
    call of the same message parsed.  -> (calls, text with the call blocks removed)
    """
    text = strip_reasoning(text, _call_arg_spans(text))
    calls, rest = [], text
    for m in _TAGGED.finditer(text):
        body = next((g for g in m.groups() if g is not None), "")
        found = (_calls_from_json_text(body) or _calls_from_python(body) or _calls_from_function_tags(body)
                 or _unknown_tool_calls(body))
        if found:
            calls += found
            rest = rest.replace(m.group(0), "")
        else:
            named = next((n for n in TOOL_NAMES if n in body), None)
            if named and re.search(r"[{(]|<parameter|<function", body):     # an attempt, not prose
                calls.append(Call(named, {}, "the tool call could not be parsed - it must be one JSON object "
                                             "{\"name\": ..., \"arguments\": {...}} with every string JSON-escaped; "
                                             "got: %s" % " ".join(body.split())[:160], "text"))
                rest = rest.replace(m.group(0), "")
    if calls:
        return calls, rest.strip()
    for m in _FENCE.finditer(text):
        lang, body = m.group(1).lower(), m.group(2)
        found = []
        if lang in ("", "json", "tool_call", "tool", "tool_code", "tool_calls"):
            stripped = body.strip()
            if stripped[:1] in ("{", "["):
                try:
                    val = json.loads(stripped)
                    found = [c for c in map(_call_from_obj, val if isinstance(val, list) else [val]) if c]
                except (ValueError, RecursionError):
                    found = []
        if not found and lang in ("tool_code", "tool_call", "python_tool", "tool"):
            found = _calls_from_python(body)
        if found:
            calls += found
            rest = rest.replace(m.group(0), "")
    if calls:
        return calls, rest.strip()
    stripped = text.strip()
    if stripped[:1] in ("{", "["):                         # the whole message is bare JSON
        try:
            val = json.loads(stripped)
            calls = [c for c in map(_call_from_obj, val if isinstance(val, list) else [val]) if c]
        except (ValueError, RecursionError):
            calls = []
        if calls:
            return calls, ""
    return [], text


# ---- HTTP ---------------------------------------------------------------------------------
class HttpFailure(Exception):
    def __init__(self, kind, status=None, body=""):
        super().__init__("%s%s: %s" % (kind, " %s" % status if status else "", (body or "")[:400]))
        self.kind, self.status, self.body = kind, status, body or ""

    def no_tool_support(self):
        """Ollama: 400 '<model> does not support tools'.  llama.cpp without --jinja: 500
        'tools param requires --jinja flag'.  Templates with no tools branch: assorted 4xx/5xx."""
        return (self.kind == "http" and self.status in (400, 404, 422, 500, 501)
                and re.search(r"tool|function.call|jinja", self.body, re.I) is not None)


def chat_url(base_url):
    u = base_url.rstrip("/")
    if u.endswith("/chat/completions"):
        return u
    if re.search(r"/v\d+$", u):
        return u + "/chat/completions"
    return u + "/v1/chat/completions"


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # never proxy a local server


def http_post(url, payload, timeout, api_key="none"):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST", headers={
        "Content-Type": "application/json", "Authorization": "Bearer %s" % api_key})
    try:
        with _OPENER.open(req, timeout=max(1.0, timeout)) as r:
            body = r.read()
    except urllib.error.HTTPError as e:
        try:
            text = e.read().decode("utf-8", errors="replace")
        except Exception:
            text = ""
        raise HttpFailure("http", e.code, text)
    except (TimeoutError, urllib.error.URLError, ConnectionError, OSError) as e:
        reason = getattr(e, "reason", e)
        if isinstance(reason, TimeoutError) or isinstance(e, TimeoutError) or "timed out" in str(e).lower():
            raise HttpFailure("timeout", None, str(e))
        raise HttpFailure("connection", None, str(e))
    try:
        return json.loads(body.decode("utf-8", errors="replace"))
    except ValueError:
        raise HttpFailure("bad_json", 200, body[:400].decode("utf-8", errors="replace"))


# ---- what --meta may put into a row ---------------------------------------------------------
# --meta KEY=VALUE (Config.extra_meta) is how the runner wrapper describes the stand in the rows:
# host, engine, devices, the sampler values in force (sampler_*), the sampling label.  It is NOT
# a way to write the harness's own record of a run.  Harness 1.4 applied it on top of that record
# before the verdict was computed, so  --meta ended_by=final_answer  (with done_reason=stop and
# max_tokens=999999 where needed) turned a run whose generation was cut - a FAIL by rule - into
# a PASS, in the row and for checker.py alike.  Since 1.5:
#   * a key the harness writes itself (OWN_META_FIELDS, and every key that begins with
#     "isolation"), or that a grader reads to judge a row although the harness does not write it
#     (GRADER_META_FIELDS), is REFUSED - on the command line with exit code 2 before anything
#     runs, in run_agent with MetaRefused before a request is sent;
#   * four descriptions of the sampler are the exception (META_OVERRIDABLE): bench_v2.ps1
#     replaces the harness's "engine default" by "not sent" in temp / top_p / top_k and hands
#     the sampling label over as `sampling` - which may refine the arm of the run, never
#     contradict it (checked: arm_of(label) must be the arm the requests belong to);
#   * the row is built from the harness's own fields, its verdict is computed, and only then is
#     what --meta hands over added - under names the harness does not use.
# selftest.py checks that every meta key of every row it produces is listed here.
OWN_META_FIELDS = frozenset((
    "protocol_version", "benchmark", "suite", "harness", "max_tokens", "num_ctx", "max_tool_calls", "wall_limit_s",
    "sampling", "temp", "top_p", "top_k", "ended_by", "done_reason", "unfinished",
    "turns", "tool_calls", "tool_calls_by_name", "tool_calls_not_executed", "refused_calls", "writes", "test_runs",
    "calls", "tool_mode", "text_fallback_calls", "prompt_tokens", "peak_prompt_tokens", "usage_estimated",
    "gen_s", "loop_s", "http_retries", "hidden", "final_files", "deleted_files", "final_files_truncated",
    "instance_set", "seed", "tests_seed", "instance", "python", "ts", "transcript",
    "native_tools_error", "samples", "sampling_seed", "extra_body", "ctx_pressure", "ctx_truncated_suspect",
    "unparsed_call_suspect", "response_guarded", "error_after_turns", "limits_overridden", "aborted_turn_est_tokens",
    "isolation", "isolation_accepted_by", "isolation_image", "isolation_image_id", "isolation_python",
    "isolation_limits", "isolation_unverified", "isolation_probe_s"))
# Read from meta to decide what a row IS, by programs other than this harness: the token budget
# (num_predict / n_predict come before max_tokens in bench/scoring.py budget() and in stop_kind
# below), whether the row is a retry row and so in no score (retrunc: scoring.is_retry), which
# field of the engine's answer its text is (answer_field / fallback_thinking, and the runner
# flags thinking_only / response_source: the published-table graders), the measured prompt
# (prompt_eval_count: bench/v2/pilot_check.py).  (The tests file a row belongs to - tests_seed,
# which bench/v2/aggregate.py and checker.py read - is one of the harness's own fields since 1.6.)
GRADER_META_FIELDS = frozenset((
    "num_predict", "n_predict", "retrunc", "answer_field", "fallback_thinking", "thinking_only", "response_source",
    "prompt_eval_count"))
META_OVERRIDABLE = ("sampling", "temp", "top_p", "top_k")


class MetaRefused(ValueError):
    """Config.extra_meta names a field that --meta may not set (refused_meta_keys), or a sampling
    word of another arm than the one the requests of the run belong to (label_refusal)."""


def refused_meta_keys(extra_meta):
    """The keys of a --meta hand-over this harness does not take, sorted: its own fields (but
    the four of META_OVERRIDABLE), every key that begins with "isolation", and the fields a
    grader reads to judge a row.  Compared after trimming and in lower case: a key that
    differs from a reserved one by case or by blanks only is not a stand description either."""
    bad = []
    for key in extra_meta or {}:
        k = str(key).strip().lower()
        if k in META_OVERRIDABLE and key == k:
            continue
        if k in OWN_META_FIELDS or k in GRADER_META_FIELDS or k.startswith("isolation"):
            bad.append(str(key))
    return sorted(bad)


def refused_meta_text(bad):
    return ("REFUSED: --meta may not set %s. --meta describes the stand (host, engine, devices, sampler_* ...) under "
            "names of its own; it cannot replace what the harness records about a run itself - how the run ended, its "
            "limits, its files, its verdict, where its code ran - nor set a field a grader reads to judge a row. The "
            "only fields of the harness that --meta may replace are %s. Nothing was run."
            % (", ".join(bad), ", ".join(META_OVERRIDABLE)))


# ---- one run ------------------------------------------------------------------------------
class Config:
    def __init__(self, **kw):
        self.base_url = kw.get("base_url", "http://127.0.0.1:11434/v1")
        self.model = kw.get("model", "model")
        self.tier = kw.get("tier", SUITE)
        self.tool_mode = kw.get("tool_mode", "auto")           # native | prompt | auto
        self.text_fallback = kw.get("text_fallback", True)
        self.max_tool_calls = kw.get("max_tool_calls")         # None -> the task's own value
        self.budget_tokens = kw.get("budget_tokens")
        self.wall_s = kw.get("wall_s", DEFAULT_WALL_S)
        self.http_retries = kw.get("http_retries", 1)
        self.api_key = kw.get("api_key", "none")
        self.sampling = dict(kw.get("sampling") or {})         # sampler fields SENT: temperature / top_p / top_k / seed
        self.extra_body = dict(kw.get("extra_body") or {})     # engine-specific request fields
        self.extra_meta = dict(kw.get("extra_meta") or {})
        self.samples = kw.get("samples")                       # k of the batch (meta only)
        self.keep_workdir = kw.get("keep_workdir", False)
        self.python = kw.get("python")                         # interpreter for the hidden battery (isolation "none")
        self.isolation = kw.get("isolation")                   # an Isolation; None -> the one set with set_isolation()

    def request_fields(self):
        """Everything added to the request body besides model / messages / max_tokens / tools."""
        fields = dict(self.sampling)
        fields.update(self.extra_body)
        return fields


def sampling_arm(fields):
    """Name of the sampling arm a request belongs to, read from the fields it carries.

    protocol  temperature 0.2, optionally with the top_p 0.9 / top_k 40 the llama.cpp runners pin
    vendor    no sampler field at all (NO_SAMPLER_ARM; "unpinned" in bench_v2.ps1).  What applies
              then is not visible from here: the sampler values the model package declares, or the
              engine's own defaults - see the comment at the top of this file
    custom    anything else (never comparable with protocol rows)
    """
    sent = sent_sampler(fields)
    if not sent:
        return NO_SAMPLER_ARM
    if (sent.get("temperature") == PROTOCOL_TEMPERATURE and set(sent) <= {"temperature", "top_p", "top_k"}
            and sent.get("top_p", 0.9) == 0.9 and sent.get("top_k", 40) == 40):
        return "protocol"
    return "custom"


def sent_sampler(fields):
    """The sampler fields a request carries: {name: value} for the names of SAMPLER_FIELDS."""
    return {k: fields[k] for k in SAMPLER_FIELDS if k in fields}


def label_refusal(label, fields):
    """Why a run whose requests carry `fields` may not hand over `label` as meta.sampling - or "".

    The label may refine the arm of the run, never contradict it: such rows would be filed under
    an arm they were not generated in, and the run would not find its own cells again.
      * vendor_declared / engine_default (and vendor, unpinned): the requests carry NO sampler
        field; protocol: they carry the protocol's; any other word: itself (sampling_arm).
      * vendor_card: the requests DO carry sampler fields - the values of the model's entry in
        bench/vendor_cards.json (what an entry may hold: the comment at the top of this file).  A
        vendor_card label on requests without any would say that values were sent when none were.
    """
    if label is None:
        return ""
    word = label.strip().lower() if isinstance(label, str) else ""
    if word == CARD_LABEL:
        if not sent_sampler(fields):
            return ("the label '%s' says that the sampler values of the model's entry in vendor_cards.json were SENT, "
                    "but the requests of this run carry no sampler field (give the values of the entry: --temperature / "
                    "--top-p / --top-k / --body)" % CARD_LABEL)
        return ""
    if arm_of(label) != sampling_arm(fields):
        return ("names the sampling arm '%s', but the requests of this run belong to the arm '%s'"
                % (arm_of(label), sampling_arm(fields)))
    return ""


def run_arm(fields, label=None):
    """The arm a RUN is filed under - what the resume pass and checker.py --arm select by: what its
    requests carry (sampling_arm), except for a run that label_refusal lets hand over the label
    vendor_card: that is a run of the no-sampler arm although its requests carry sampler fields
    (the values of the model's entry in bench/vendor_cards.json; see the comment at the top of
    this file)."""
    word = label.strip().lower() if isinstance(label, str) else ""
    if word == CARD_LABEL and sent_sampler(fields):
        return NO_SAMPLER_ARM
    return sampling_arm(fields)


def arm_of(word):
    """The sampling arm a stored or typed word stands for.

    "vendor", "unpinned" and the three labels "vendor_declared" / "engine_default" / "vendor_card"
    all name the one arm in which the benchmark pins no sampler setting of its own, and give what
    sampling_arm({}) gives.  Nothing (None, "") is the protocol arm: a row that says nothing was
    generated at temperature 0.2 (v2 convention).  Any other word is returned as it is, trimmed
    and in lower case, as repro_meta.ps1 reads it.
    """
    word = word.strip().lower() if isinstance(word, str) else ""
    if not word:
        return "protocol"
    return NO_SAMPLER_ARM if word in NO_SAMPLER_WORDS else word


def row_arm(row):
    """Sampling arm of a stored row, read from meta.sampling (see arm_of).

    meta.sampling of a row of the no-sampler arm is either the harness's own word "vendor" or the
    label bench_v2.ps1 handed over (vendor_declared / engine_default / vendor_card); all are that
    one arm.  The resume pass (_existing) and checker.py select rows with this function, and
    bench_v2.ps1 asks it before it hands a label over: row_arm of a labelled row must equal
    sampling_arm({}).
    """
    meta = row.get("meta") if isinstance(row, dict) else None
    return arm_of(meta.get("sampling") if isinstance(meta, dict) else None)


# bench/scoring.py tells a model answer from a stand failure by the TEXT of the row: a response
# that is empty or begins with "ERROR:" is "no answer" and scores as a failed sample without the
# grader being asked.  The runners write "ERROR: ..." themselves for transport failures, so a
# model's final message that happens to begin with the same word ("ERROR: the fee was scaled
# twice. Fixed in quote.py.") would turn a passing run into a failed one - the verdict would
# depend on what the model SAID.  A completed run therefore never stores such a response: the
# text is kept, behind a marker that names it as the model's message.
RESPONSE_GUARD = "[final message] "
_LOOKS_LIKE_ERROR_ROW = re.compile(r"\s*error\s*:", re.I)


def safe_response(text):
    """-> (response to store, guarded?) for the final message of a run that completed."""
    text = (text or "").strip()
    if _LOOKS_LIKE_ERROR_ROW.match(text):
        return RESPONSE_GUARD + text, True
    return text, False


def scoring_view(row):
    """The row as bench/scoring.py must see it: for a run that completed (ok_http is not false)
    nothing the model said may make scoring.is_usable() discard the row before the hidden battery
    is asked, and a run that did work does not carry a token count of zero.  Rows of this harness
    already satisfy that; the copy protects rows written by an older harness or edited by hand.
    Other rows are returned as is - including a run in which the model produced nothing at all (no
    tool call, no file, no token), which keeps its zero.

    What a zero token count means to bench/scoring.py changed on 2026-12-06.  Until then it was a
    stand stall: the row was not graded.  Since then a row that holds text next to a zero count is
    an answer attempt the engine aborted: it is graded, and flagged unfinished.  The estimated
    count therefore keeps that flag off a run that did work; and the empty run, whose response is
    this harness's placeholder text, is graded like any other row - it fails the hidden battery,
    because no file was changed.  A failed sample under either reading.

    A DAMAGED row (damaged(): a token count that is no whole number or is below zero, a recorded
    budget that is no positive whole number) is returned as it is stored.  checker.score() and
    bench/v2/aggregate.py ask damaged() of the VIEW of a row; until 2026-12-09 the line below
    that estimates a count read -5, 0.5 and false as "no tokens" and wrote 1 over them for a run
    that did work, so that neither of the two saw the damage and the cell was scored."""
    if not isinstance(row, dict) or row.get("ok_http") is False:
        return row
    if damaged(row):
        return row                                         # the view repairs nothing that damaged() names
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    if not (isinstance(meta.get("final_files"), dict) or isinstance(meta.get("hidden"), dict)):
        return row                                         # not a row of a completed agentic run
    worked = bool(meta.get("tool_calls")) or bool(meta.get("final_files")) or bool(meta.get("deleted_files"))
    view = None
    resp = row.get("response")
    if isinstance(resp, str) and _LOOKS_LIKE_ERROR_ROW.match(resp):
        view = dict(row, response=RESPONSE_GUARD + resp.strip())
    elif worked and (not isinstance(resp, str) or not resp.strip()):
        view = dict(row, response="(no final message)")
    try:
        no_tokens = row.get("eval_count") is not None and int(row["eval_count"]) <= 0
    except (TypeError, ValueError, OverflowError):
        no_tokens = False
    if worked and no_tokens:
        view = dict(view or row, eval_count=1)
    return view or row


# ---- unfinished generations ---------------------------------------------------------------
# Benchmark v2.0 rule (third external review, question 1a; the same in all five v2 checkers): a
# generation that did not finish by itself is a FAIL without exception - whatever the files of
# the run look like - and the reason names the kind.  How a run ended is recorded by the loop
# (meta.ended_by); these endings are the unfinished ones:
UNFINISHED_ENDINGS = {
    "token_budget": "cap",            # the output-token budget of the run was spent
    "length_cut": "length",           # the engine ended a generation with finish_reason "length" before that
    "engine_abort": "aborted",        # the engine returned a generation with no finish reason and no token count
    "wall_clock_cut": "wall_clock",   # the run's time limit cut a generation that was still being written
}
STOP_KIND_TEXT = {
    "cap": "token budget - the output-token budget of the run was spent",
    "length": "engine 'length' - the engine ended a generation with finish_reason length before the budget "
              "was spent (a full context window or a server-side cap)",
    "aborted": "engine abort - the engine returned a generation without a finish reason and without a token count",
    "wall_clock": "wall clock - the time limit of the run cut a generation that was still being written",
}


# No count of tokens and no token budget is this large. A number of 10**12 or more, in either
# direction, is not read as one: damaged() names it "not a whole number", like every other value
# it cannot read as a count, and text is held to 12 digits for the same reason. Without the bound
# an integer of 400 digits - JSON can carry one - ended damaged() with an OverflowError at
# "float(...) <= 0". The bound, the reading of text (the digits 0-9 with an optional sign, blanks
# around them) and the wording are the same in the five checkers of bench/v2;
# bench/v2/selftest_aggregate_v2.py puts one battery of rows to all five.
COUNT_LIMIT = 10 ** 12


def damaged(row):
    """None, or what is wrong with the row's token count or recorded budget: a value that is there and
    that is not a whole number ("48,000", "48000.0" as a string, 48000.5, "abc", a list, true) - or
    a recorded budget (meta.num_predict / n_predict / max_tokens) that is a whole number but not a
    positive one (-1, 0, "-1", -1.0: "no limit" in the engines' own terms). Whether such a run
    spent its budget cannot be told - a row recorded with no limit was not generated under the
    suite's budget at all - so the row is not graded as a run whose generations finished:
    checker.grade_one fails it by name and checker.score() lists its cell as an error. Such a
    budget is never compared with the token count as a cap, and nothing falls back to the budget
    of the test for it. A whole number is an integer, a float without a fraction, or text that
    holds the digits 0-9 with an optional sign and blanks around them ("48000" as a string and
    48000.0 are whole numbers) - and it is below COUNT_LIMIT (10**12) in magnitude: a larger
    number, or text of more than 12 digits, is no count of tokens and is named "not a whole
    number" as well. A token count that is a whole number below 0 (-1, -5, "-5", -1.0) is damaged
    as well and named "eval_count ... is negative": no generation produces fewer than no tokens,
    so the number is not what the engine counted (0 stays a count: an empty reply, or one the
    engine aborted). The function answers for every value a JSON document can hold and raises on
    none. It is the one of the other four checkers of bench/v2 - the same statements (the
    reasoning and text checkers fetch meta through their helper _meta, the one line that is
    spelled differently) and the same answer on every row; this harness writes positive whole
    numbers, so such a row is a file somebody edited or a row of another program.
    bench/scoring.py skips such a count and reads the row as finished."""
    if not isinstance(row, dict):
        return None

    def whole(v):
        if v is None or isinstance(v, bool):
            return v is None
        if isinstance(v, int):
            return abs(v) < COUNT_LIMIT
        if isinstance(v, float):
            return v == v and abs(v) < COUNT_LIMIT and v == int(v)
        return isinstance(v, str) and re.fullmatch(r"\s*[-+]?\d{1,12}\s*", v, re.ASCII) is not None
    if not whole(row.get("eval_count")):
        return "eval_count %r is not a whole number" % (row.get("eval_count"),)
    if row.get("eval_count") is not None and float(row.get("eval_count")) < 0:
        return "eval_count %r is negative" % (row.get("eval_count"),)
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    for key in ("num_predict", "n_predict", "max_tokens"):
        if not whole(meta.get(key)):
            return "meta.%s %r is not a whole number" % (key, meta.get(key))
        if meta.get(key) is not None and float(meta.get(key)) <= 0:
            return "meta.%s %r is not a positive budget" % (key, meta.get(key))
    return None


def as_budget(v):
    """`v` read as a token budget: a POSITIVE whole number below COUNT_LIMIT - an int, a float
    without a fraction, or digits written as text - as an int. None for everything else: -1 ("no
    limit"), 0, 900.5, "32k", "abc", true, a list, inf, nan, 10**400. The same reading of "whole
    number" as damaged(), and the function of that name in bench/v2/coding/checker.py."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, float):
        if v != v or abs(v) >= COUNT_LIMIT or v != int(v):
            return None
    elif isinstance(v, int):
        if abs(v) >= COUNT_LIMIT:
            return None
    elif not (isinstance(v, str) and re.fullmatch(r"\s*[-+]?\d{1,12}\s*", v, re.ASCII)):
        return None
    n = int(v)
    return n if n > 0 else None


def stop_kind(row, test=None):
    """Why the run counts as an unfinished generation: "cap", "length", "aborted", "wall_clock" -
    or None when every generation of the run finished by itself.

    "cap", "length" and "aborted" are the three kinds bench/scoring.py stop_kind() tells apart,
    and they are read here from the same fields in the same order - eval_count against the
    budget in meta.max_tokens; done_reason "length"; a usable row with no token count and no
    done_reason - so on a row that NAMES its budget and whose meta.ended_by is not one of
    UNFINISHED_ENDINGS this function and scoring.stop_kind give the same answer, with or without
    bench/scoring.py at hand (it is not imported here; selftest.py compares the two).
    `test`: the test definition the row answers.  A row that names NO budget (no
    meta.num_predict / n_predict / max_tokens - not a row of this harness, which writes
    max_tokens) is held to the budget of its test, `budget_tokens`, as the four single-turn
    checkers of bench/v2 hold their rows; without `test` there is nothing to hold it to, and
    such a row is never "cap".  (Until 1.6 there was no such argument: a run that named no
    budget and had spent the test's passed checker.py, and bench/v2/aggregate.py took the model
    out of the ranking instead.)
    Only a POSITIVE whole number is a budget (as_budget).  A row that records anything else
    under one of the three keys - -1 or 0 ("no limit"), "abc", inf, nan, true, a list - was not
    generated under a budget this function can read: its token count is compared with nothing
    here - neither with that value (harness 1.6 compared it with -1, and every such row was
    "cap") nor with another of the three fields nor with the budget of the test - and the row
    never gets as far as this function in checker.py, because damaged(row) names it first.  It
    is the reading of the four single-turn checkers of bench/v2 (coding: named_budget) and, since
    its protocol v4.1 of 2026-12-08, of bench/scoring.py (budget).  (Until 2026-12-09 this
    function took the first of the three fields that int() could read: text that is no number,
    inf, nan and a list were passed over and the row was held to the budget of its test, and
    true was read as a budget of one token.  No verdict depended on it - grade_one, score and
    bench/v2/aggregate.py ask damaged() first - but the function, called by itself, answered
    "cap" where the other four answer None.)
    meta.ended_by adds what a single token count cannot show in a row that sums many turns: an
    abort or a "length" stop after earlier turns had finished normally, and "wall_clock" - a
    generation the harness itself cut at the run's time limit, which is no engine event at all
    and therefore a fourth word.
    A transport failure (ok_http false) is not an answer and has no kind.
    """
    if not isinstance(row, dict) or row.get("ok_http") is False:
        return None
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    cap, names_one, not_a_budget = None, False, False
    for key in ("num_predict", "n_predict", "max_tokens"):          # as scoring.budget() of protocol v4.1 reads them:
        if meta.get(key) is None:                                    # the first that is there is the budget, and a
            continue                                                 # value that is no budget under ANY of the three
        names_one = True                                             # leaves the row without one
        named = as_budget(meta[key])
        if named is None:
            not_a_budget = True         # -1, 0, "abc", inf, true, a list: nothing to compare the count with - see damaged()
        elif cap is None:
            cap = named
    if not_a_budget:
        cap = None
    elif not names_one and isinstance(test, dict):                   # the row names none: the budget of its test
        cap = as_budget(test.get("budget_tokens"))
    if cap is not None and cap > 0:
        try:
            if int(row.get("eval_count") or 0) >= cap:
                return "cap"
        except (TypeError, ValueError, OverflowError):
            pass
    ended = meta.get("ended_by")
    if isinstance(ended, str) and ended in UNFINISHED_ENDINGS:
        return UNFINISHED_ENDINGS[ended]
    done = row.get("done_reason")
    if done is None:
        done = meta.get("done_reason")
    done = None if done is None else str(done).strip().lower()
    if done == "length":
        return "length"
    resp = row.get("response")
    usable = isinstance(resp, str) and bool(resp.strip()) and not resp.startswith("ERROR:")
    counted = row.get("eval_count")
    if counted is not None:
        try:
            counted = int(counted)
        except (TypeError, ValueError, OverflowError):
            return None                                     # scoring.is_aborted: an unreadable count is not an abort
    if usable and (counted is None or counted <= 0) and done in (None, ""):
        return "aborted"
    return None


def run_budget(override, test):
    """The output-token budget a run is started under: `override` (--budget-tokens,
    Config.budget_tokens) if one is given, else `budget_tokens` of the test, else the default.
    A budget is a POSITIVE whole number; anything else given raises ValueError before a request is
    sent - a run under -1 or 0 would write a row that records no budget a checker can hold it to
    (damaged).  (Until 1.7 a 0 fell through to the next source without a word, and -1 was used.)"""
    for where, value in (("--budget-tokens (Config.budget_tokens)", override),
                         ("budget_tokens of the test", (test or {}).get("budget_tokens"))):
        if value is None:
            continue
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError("REFUSED: %s is %r. The output-token budget of a run is a positive whole number. "
                             "Nothing was run." % (where, value))
        return value
    return DEFAULT_BUDGET_TOKENS


def _first_messages(prompt, mode):
    if mode == "prompt":
        return [{"role": "user", "content": prompt + PROMPT_MODE_INSTRUCTIONS}]
    return [{"role": "user", "content": prompt}]


def execute_tool(call, test, ws, state, isolation=None):
    """-> (result text, ok).  Every failure of a CALL is a message the model can read.  The one
    thing that is raised is IsolationError: the place where run_tests must run is not there
    (no isolation chosen, or the container could not be started) - a failure of the stand."""
    if call.error:
        return "error: %s" % call.error, False
    if call.name not in TOOL_NAMES:
        return "error: unknown tool %r; the tools are %s" % (call.name, ", ".join(TOOL_NAMES)), False
    a = call.args
    try:
        if call.name == "list_files":
            return ws.list_files(a.get("path", a.get("directory", "."))), True
        if call.name == "read_file":
            path = a.get("path", a.get("file", a.get("filename")))
            if path is None:
                return "error: read_file needs a \"path\" argument", False
            return ws.read_file(path), True
        if call.name == "write_file":
            path = a.get("path", a.get("file", a.get("filename")))
            if path is None or "content" not in a:
                return "error: write_file needs \"path\" and \"content\" arguments", False
            msg = ws.write_file(path, a["content"])
            state["writes"] += 1
            return msg, True
        text, res = run_visible_tests(test, ws, isolation=isolation)
        state["test_runs"].append({"exit": res["exit"], "timed_out": res["timed_out"],
                                   "seconds": res["seconds"], "cpu_s": res.get("cpu_s"),
                                   "retried": bool(res.get("retried"))})
        return text, True
    except ToolRefused as e:
        if str(e).startswith("refused"):
            state["refused"] += 1
        return "error: %s" % e, False
    except IsolationError:
        raise
    except Exception as e:                                  # a harness bug must not kill the batch
        return "error: tool failed inside the harness: %s: %s" % (type(e).__name__, e), False


_PATH_KEYS = {"list_files": ("path", "directory"), "read_file": ("path", "file", "filename"),
              "write_file": ("path", "file", "filename")}


def call_path(call):
    """The path a call names, read as execute_tool reads it - the first of its keys that is
    there, aliases included - or None.  meta.calls[].path (until 1.8.1 only the key "path" was
    recorded, so a write under "file" left no path in the row: external audit 2026-12-11, 1.3.b)."""
    a = call.args if isinstance(call.args, dict) else {}
    for key in _PATH_KEYS.get(call.name, ()):
        if key in a:
            return a[key] if isinstance(a[key], str) else None
    return None


# Fields of the request body the harness sets itself.  --body (Config.extra_body, and the sampler
# fields) may not set them (external audit 2026-12-11, 3.3.l: --body max_tokens=999999 replaced
# the run's token budget in every request while the row recorded the budget it had not sent).
HARNESS_BODY_FIELDS = ("model", "messages", "tools", "max_tokens", "max_completion_tokens", "stream", "n",
                       "n_predict", "num_predict")
# finish_reason words that mean the engine CUT the generation at a token limit (compared after
# trimming and in lower case: 3.3.h of the same audit)
LENGTH_FINISH_REASONS = ("length", "max_tokens", "max_output_tokens")


def refused_body_keys(fields):
    """The keys of request fields (--body, Config.extra_body) that the harness sets itself, sorted."""
    return sorted(str(k) for k in (fields or {}) if str(k).strip().lower() in HARNESS_BODY_FIELDS)


def refused_body_text(bad):
    return ("REFUSED: --body may not set %s. The harness sends these fields itself - the model, the conversation, "
            "the tools, the run's token budget, one answer, no streaming - and records what it sent. Nothing was run."
            % ", ".join(bad))


def run_max_calls(override, test):
    """The tool-call limit a run is started under: `override` (--max-tool-calls,
    Config.max_tool_calls) if one is given, else `max_tool_calls` of the test, else the default.
    A positive whole number; anything else given raises ValueError before a request is sent
    (until 1.8.1 a 0 fell through to the next source and -1 ended the run before its first turn:
    external audit 2026-12-11, 3.3.m)."""
    for where, value in (("--max-tool-calls (Config.max_tool_calls)", override),
                         ("max_tool_calls of the test", (test or {}).get("max_tool_calls"))):
        if value is None:
            continue
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError("REFUSED: %s is %r. The tool-call limit of a run is a positive whole number. "
                             "Nothing was run." % (where, value))
        return value
    return DEFAULT_MAX_TOOL_CALLS


def run_agent(test, cfg, sample=1, log=None):
    """Run one sample of one task.  -> (row, transcript)

    Raises IsolationRequired before anything is done when neither cfg.isolation nor
    set_isolation() says where the code this run writes may be executed, MetaRefused when
    cfg.extra_meta names a field it may not set (refused_meta_keys), and ValueError when the
    token budget or the tool-call limit it is given is not a positive whole number (run_budget,
    run_max_calls) or when its request fields name a field the harness sends itself
    (refused_body_keys)."""
    iso = current_isolation(cfg.isolation)
    bad = refused_meta_keys(cfg.extra_meta)
    if bad:
        raise MetaRefused(refused_meta_text(bad))
    extra_fields = cfg.request_fields()
    bad = refused_body_keys(extra_fields)
    if bad:
        raise ValueError(refused_body_text(bad))
    why = label_refusal(cfg.extra_meta.get("sampling"), extra_fields)
    if why:
        raise MetaRefused("extra_meta sampling=%r %s" % (cfg.extra_meta["sampling"], why))
    started = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    t0 = time.monotonic()
    max_calls = run_max_calls(cfg.max_tool_calls, test)
    budget = run_budget(cfg.budget_tokens, test)
    deadline = t0 + float(cfg.wall_s)
    url = chat_url(cfg.base_url)
    mode = "prompt" if cfg.tool_mode == "prompt" else "native"
    ws = Workspace(test["files"])
    messages = _first_messages(test["prompt"], mode)
    state = {"writes": 0, "refused": 0, "test_runs": []}
    turns, calls_log, events = [], [], []
    eval_count = prompt_tokens = peak_prompt = predicted_n = aborted_est = 0
    gen_s = predicted_ms = 0.0
    usage_estimated = False
    used = text_fallback_calls = not_executed = http_retries = 0
    final_text, ended, http_error, native_error = "", None, None, None
    hidden, changed, deleted, snap_truncated = None, {}, [], False
    prev_prompt, ctx_suspect, unparsed_suspect = 0, None, False
    last_finish = None                  # finish_reason of the last generation the engine returned
    loop_s = None

    try:
        while True:
            if used >= max_calls:
                ended = "tool_call_limit"
                break
            remaining = budget - eval_count
            if remaining <= 0:
                ended = "token_budget"
                break
            left = deadline - time.monotonic()
            if left <= 0:
                ended = "wall_clock"
                break
            payload = {"model": cfg.model, "messages": messages, "max_tokens": remaining, "stream": False}
            if mode == "native":
                payload["tools"] = TOOLS
            # refused above (refused_body_keys); the same rule once more, so that no such field can
            # replace the harness's own even if that refusal were ever skipped
            payload.update((k, v) for k, v in extra_fields.items() if str(k).strip().lower() not in HARNESS_BODY_FIELDS)
            t_req = time.monotonic()
            try:
                resp = http_post(url, payload, left, cfg.api_key)
            except HttpFailure as e:
                events.append({"t": round(time.monotonic() - t0, 2), "http_failure": str(e)})
                if e.kind == "timeout" and time.monotonic() >= deadline - 1.0:
                    # The model was still generating when the wall clock ran out.  With at least
                    # one finished turn that is the run's outcome - a generation that was cut, so
                    # the run fails (stop_kind "wall_clock"); with none it is a stand stall.
                    if turns:
                        ended, last_finish = "wall_clock_cut", None
                    else:
                        ended = "http_error"
                        http_error = "timeout before the first response (%d s)" % int(cfg.wall_s)
                    break
                if cfg.tool_mode == "auto" and mode == "native" and not turns and e.no_tool_support():
                    mode, native_error = "prompt", str(e)[:300]
                    messages = _first_messages(test["prompt"], mode)
                    continue
                # Retried inside a run: only what cannot be the model's doing - no HTTP answer at
                # all, or 429 / 503 (busy, still loading).  A 500 CAN be caused by the model's own
                # output (llama.cpp answers 500 when it cannot parse the tool call the model
                # wrote); repeating that turn would be a silent second draw, so it ends the run
                # as an error row that a person can read (see README, "Transport failures").
                if http_retries < cfg.http_retries and (e.kind == "connection" or e.status in (429, 503)):
                    http_retries += 1
                    time.sleep(1.0)
                    continue
                ended, http_error = "http_error", str(e)[:400]
                break
            dt = time.monotonic() - t_req
            gen_s += dt
            choice = (resp.get("choices") or [{}])[0] if isinstance(resp, dict) else {}
            message = choice.get("message") or {}
            finish = choice.get("finish_reason")
            usage = (resp.get("usage") if isinstance(resp, dict) else None) or {}
            raw_content = _content_text(message.get("content"))
            reasoning = _content_text(message.get("reasoning_content") or message.get("reasoning")
                                      or message.get("thinking"))
            ct = usage.get("completion_tokens")
            # An engine that ABORTED a generation returns what it had with neither a stop reason
            # nor a token count - that is the shape of the aborted rows of the single-turn corpus
            # (Ollama's native API: no done_reason, no eval_count), which bench/scoring.py reads as
            # "aborted".  Through /v1 the same two absences are finish_reason null and no
            # completion_tokens (an assumption: no abort has been observed through this endpoint).
            # (A response that holds no choice at all is not this: it stays an empty turn, as before.)
            # finish_reason read in lower case and trimmed; "max_tokens" / "max_output_tokens" (other
            # APIs' word) are "length" (1.8.1, external audit 2026-12-11, 3.3.h).  The raw value is
            # what the turn and meta.done_reason record.
            finish_word = None if finish is None else str(finish).strip().lower()
            aborted = bool(choice) and finish_word in (None, "") and (not isinstance(ct, int) or ct <= 0)
            cut = finish_word in LENGTH_FINISH_REASONS
            last_finish = finish
            if not isinstance(ct, int) or ct < 0 or (
                    ct == 0 and (raw_content or reasoning or message.get("tool_calls") or message.get("function_call"))):
                chars = len(raw_content) + len(reasoning) + len(json.dumps(
                    message.get("tool_calls") or message.get("function_call") or ""))
                ct = max(1, int(chars / 3.6))
                usage_estimated = True
                if aborted:
                    # The estimate of a generation the engine ABORTED is kept apart: added to the run's
                    # count it could reach the budget and the abort would be read as a spent budget
                    # ("cap") - 1.8.1, external audit 2026-12-11, 3.3.g
                    aborted_est += ct
                    ct = 0
            eval_count += ct
            pt = usage.get("prompt_tokens")
            if isinstance(pt, int):
                prompt_tokens += pt
                peak_prompt = max(peak_prompt, pt)
                if pt > 0:
                    # The conversation only grows, so the prompt may not get shorter, and it cannot
                    # be far smaller than its text.  Either means the engine cut the conversation
                    # to fit its context window (Ollama does this silently): not a valid run.
                    sent_chars = sum(_message_chars(m) for m in messages)
                    if pt < prev_prompt:
                        ctx_suspect = ctx_suspect or ("prompt tokens fell from %d to %d between turns"
                                                      % (prev_prompt, pt))
                    elif pt * 8 < sent_chars:
                        ctx_suspect = ctx_suspect or ("%d prompt tokens reported for a conversation of %d "
                                                      "characters" % (pt, sent_chars))
                    prev_prompt = pt
            tm = (resp.get("timings") if isinstance(resp, dict) else None) or {}    # llama.cpp
            if isinstance(tm.get("predicted_ms"), (int, float)) and isinstance(tm.get("predicted_n"), int):
                predicted_ms += tm["predicted_ms"]
                predicted_n += tm["predicted_n"]

            calls = native_calls(message)
            # the delivered text, with a reasoning tag inside the argument of a tagged call read as
            # file content (_call_arg_spans) - for the visible text, the prompt-mode history and the
            # unparsed-call diagnostics alike (1.8.1, external audit 2026-12-11, normalisation 3.3.c)
            delivered = strip_reasoning(raw_content, _call_arg_spans(raw_content))
            visible = delivered
            if not calls and (mode == "prompt" or cfg.text_fallback):
                calls, visible = text_calls(raw_content)
                text_fallback_calls += len(calls)
            turns.append({"t": round(time.monotonic() - t0, 2), "seconds": round(dt, 2),
                          "finish_reason": finish, "usage": usage, "content": raw_content,
                          "reasoning": reasoning,
                          "tool_calls": [{"id": c.id, "name": c.name, "arguments": c.args,
                                          "error": c.error, "source": c.source} for c in calls]})

            if aborted or cut:
                # The generation did not finish by itself: the engine aborted it, or cut it - by
                # the run's token budget, or BEFORE that budget was spent (a full context window,
                # a server-side cap below max_tokens).  Whatever was being written is incomplete:
                # it is not a final answer, and a tool call found in it is not executed (until
                # 2026-12-06 a call that parsed in a turn cut before the budget was executed and
                # the loop went on).  The run ends here and fails - see stop_kind.
                final_text = visible
                ended = "engine_abort" if aborted else ("token_budget" if eval_count >= budget else "length_cut")
                not_executed += len(calls)
                unparsed_suspect = not calls and bool(_CALL_LIKE.search(delivered))
                break
            if calls and eval_count >= budget:
                # The generation finished by itself, but with it the run's token budget is spent (an
                # engine that does not hold max_tokens, or a count above it): the run is over, and its
                # calls are not executed - the same as for a turn the budget cut (1.8.1, external
                # audit 2026-12-11, 3.3.f; until then they were, and the run went on to end by
                # another rule next to unfinished "cap").
                final_text = visible
                ended = "token_budget"
                not_executed += len(calls)
                break
            if not calls:
                final_text = visible
                ended = "final_answer" if visible else "empty_turn"
                unparsed_suspect = bool(_CALL_LIKE.search(delivered))
                break

            if mode == "native":
                messages.append({"role": "assistant", "content": visible, "tool_calls": [
                    {"id": c.id, "type": "function", "function": {
                        "name": c.name, "arguments": json.dumps(c.args, ensure_ascii=False)}} for c in calls]})
            else:
                messages.append({"role": "assistant", "content": delivered or raw_content})
            results = []
            for c in calls:
                if used >= max_calls:
                    not_executed += 1
                    calls_log.append({"n": None, "tool": c.name, "ok": False,
                                      "note": "not executed: tool-call limit reached"})
                    continue
                used += 1
                t_tool = time.monotonic()
                text, ok = execute_tool(c, test, ws, state, isolation=iso)
                text = "%s\n[harness] tool calls used: %d/%d" % (text, used, max_calls)
                entry = {"n": used, "tool": c.name, "ok": ok, "source": c.source,
                         "seconds": round(time.monotonic() - t_tool, 2), "result_chars": len(text)}
                if isinstance(c.args, dict) and isinstance(c.args.get("path"), str):
                    entry["path"] = c.args["path"][:200]
                elif call_path(c) is not None:
                    # the path under an alias key - file / filename / directory - as execute_tool reads
                    # it (1.8.1; until then such a call left no path in the row: external audit
                    # 2026-12-11, 1.3.b)
                    entry["path"] = call_path(c)[:200]
                if not ok:
                    entry["error"] = text.splitlines()[0][:200]
                calls_log.append(entry)
                results.append((c, text))
                if log:
                    log("    %2d/%d %-10s %s%s" % (used, max_calls, c.name, entry.get("path", ""),
                                                   "" if ok else "  -> " + entry["error"]))
            if mode == "native":
                for c, text in results:
                    messages.append({"role": "tool", "tool_call_id": c.id, "name": c.name, "content": text})
            else:
                messages.append({"role": "user", "content": "\n\n".join(
                    "<tool_response name=\"%s\">\n%s\n</tool_response>" % (c.name, text)
                    for c, text in results)})

        loop_s = time.monotonic() - t0
        every_change, deleted, changed, snap_truncated = ws.final_state()
        if ended != "http_error":
            # run also when the run is unfinished and fails by rule: what the files would have
            # scored is recorded (meta.hidden) - it is how a budget that is too tight shows.
            # On EVERY file the run changed, not on the stored snapshot (1.8.1)
            hidden = run_hidden(test, every_change, deleted, python=cfg.python, isolation=iso)
    except IsolationError as e:
        # The place where the model's code must run was not there: for a run_tests call or for
        # the hidden battery docker created no container, could not start it, lost its daemon,
        # or had no running container when the time limit ended (Isolation._container).  Not a
        # verdict: an error row, like a transport failure, so the cell is run again once the
        # stand is repaired.
        ended, http_error, hidden = "isolation_error", str(e)[:400], None
        if loop_s is None:
            loop_s = time.monotonic() - t0
        changed, deleted, snap_truncated = ws.final_files()
    finally:
        if not cfg.keep_workdir:
            ws.cleanup()

    total_s = time.monotonic() - t0
    ok_http = ended not in ("http_error", "isolation_error")
    response_guarded = False
    if not ok_http:
        response = "ERROR: %s" % http_error
    elif final_text.strip():
        response, response_guarded = safe_response(final_text)
    else:
        response = "(no final message; the loop ended by %s after %d tool calls)" % (ended, used)
    if ok_http and eval_count <= 0 and (used or final_text.strip()):
        # The server reported no output tokens for a run that did produce output.  bench/scoring.py
        # reads a zero token count next to text as a generation the engine aborted (until 2026-12-06:
        # as a stand stall, and did not grade the row); a real run must be read as neither.
        eval_count, usage_estimated = 1, True
    by_name = {}
    for e in calls_log:
        if e.get("n"):
            by_name[e["tool"]] = by_name.get(e["tool"], 0) + 1
    tok_s = None
    if predicted_ms > 0:
        tok_s = round(predicted_n / (predicted_ms / 1000.0), 1)
    elif gen_s > 0 and eval_count:
        tok_s = round(eval_count / gen_s, 1)
    meta = {
        "protocol_version": RUNNER_SET, "benchmark": BENCHMARK, "suite": SUITE, "harness": HARNESS_VERSION,
        "max_tokens": budget, "num_ctx": test.get("num_ctx"), "max_tool_calls": max_calls,
        "wall_limit_s": cfg.wall_s,
        # what the requests carried, read back from the request fields (as repro_meta.ps1 does)
        "sampling": sampling_arm(extra_fields),
        "temp": extra_fields.get("temperature", ENGINE_DEFAULT),
        "top_p": extra_fields.get("top_p", ENGINE_DEFAULT),
        "top_k": extra_fields.get("top_k", ENGINE_DEFAULT),
        # how the run ended, and the finish_reason of the last generation the engine returned
        # (null: it gave none, or the last generation never came back)
        "ended_by": ended, "done_reason": last_finish,
        # tool_calls: the calls this run USED, failed ones included (the limit is max_tool_calls)
        "turns": len(turns), "tool_calls": used, "tool_calls_by_name": by_name,
        "tool_calls_not_executed": not_executed, "refused_calls": state["refused"],
        "writes": state["writes"], "test_runs": state["test_runs"], "calls": calls_log,
        "tool_mode": mode, "text_fallback_calls": text_fallback_calls,
        "prompt_tokens": prompt_tokens, "peak_prompt_tokens": peak_prompt,
        "usage_estimated": usage_estimated,
        "gen_s": round(gen_s, 2), "loop_s": round(loop_s, 2), "http_retries": http_retries,
        "hidden": hidden, "final_files": changed, "deleted_files": deleted,
        "final_files_truncated": snap_truncated,
        # which instance set: "live" / "public" / "custom"; the seed entry of its tests file (for
        # the live set "live-<12 hex digits>" - the word and a fingerprint of the set's content; the
        # seed itself is written nowhere but bench/v2/seed_live.txt) as `seed` and, under the name
        # every v2 runner uses, as `tests_seed`; and the fingerprint of this one task
        "instance_set": test.get("instance_set"), "seed": test.get("seed"), "tests_seed": test.get("seed"),
        "instance": instance_id(test),
        "python": platform.python_version(), "ts": started,
    }
    if native_error:
        meta["native_tools_error"] = native_error
    if cfg.samples:
        meta["samples"] = cfg.samples
    if "seed" in extra_fields:
        meta["sampling_seed"] = extra_fields["seed"]
    if cfg.extra_body:
        meta["extra_body"] = cfg.extra_body
    if test.get("num_ctx") and peak_prompt > 0.9 * test["num_ctx"]:
        meta["ctx_pressure"] = True                        # close to the context size the task asks for
    if ctx_suspect:
        meta["ctx_truncated_suspect"] = ctx_suspect        # the engine cut the conversation: invalid run
    if unparsed_suspect:
        meta["unparsed_call_suspect"] = True               # the last message looks like a tool call nobody parsed
    if response_guarded:
        meta["response_guarded"] = True                    # final message began with "ERROR:"; see safe_response
    if aborted_est:
        meta["aborted_turn_est_tokens"] = aborted_est      # estimated tokens of an aborted generation, not in eval_count
    if not ok_http:
        meta["error_after_turns"] = len(turns)             # > 0: the failure may be the model's own doing
    changed_limits = [name for name, used_value, own in (
        ("max_tool_calls", max_calls, test.get("max_tool_calls") or DEFAULT_MAX_TOOL_CALLS),
        ("budget_tokens", budget, test.get("budget_tokens") or DEFAULT_BUDGET_TOKENS)) if used_value != own]
    if changed_limits:
        meta["limits_overridden"] = changed_limits         # an experiment, not a row under the suite's own limits
    meta.update(iso.meta())                                # where the model's code ran
    row = {"tier": cfg.tier, "model": cfg.model, "test_id": test["id"], "sample": sample,
           "ok_http": ok_http, "tok_s": tok_s, "eval_count": eval_count, "total_s": round(total_s, 1),
           "passed": False, "response": response, "meta": meta}
    # Whether the run is an unfinished generation, and the harness's own verdict (checker.py
    # replays it): the files pass the hidden battery AND every generation of the run finished by
    # itself.  Both are computed from the harness's own record, BEFORE anything --meta hands
    # over is in the row.
    meta["unfinished"] = stop_kind(row, test)              # "cap" / "length" / "aborted" / "wall_clock" / null
    row["passed"] = bool(hidden and hidden["passed"]) and meta["unfinished"] is None
    # What --meta hands over: descriptions of the stand under names of their own, and the four
    # sampler descriptions it may replace.  A reserved name was refused at the top of this
    # function; the condition here is the same rule once more, so that no such key can reach a
    # row even if that refusal were ever skipped.
    reserved = set(refused_meta_keys(cfg.extra_meta))
    for key, value in cfg.extra_meta.items():
        if key in META_OVERRIDABLE or (key not in reserved and key not in meta):
            meta[key] = value
    transcript = {"model": cfg.model, "test_id": test["id"], "sample": sample, "started": started,
                  "base_url": cfg.base_url, "tool_mode": mode, "ended_by": ended, "messages": messages,
                  "turns": turns, "events": events, "calls": calls_log, "hidden": hidden,
                  "unfinished": meta["unfinished"], "final_files": changed, "response": response}
    return row, transcript


# ---- batch driver -------------------------------------------------------------------------
# Two instance sets live next to this file (third external review, question 13):
#   tests.json         the LIVE set - what a published table is run on.  Generated from the seed in
#                      bench/v2/seed_live.txt (gen.py --live); neither that file nor this set nor
#                      ref/ is published until the season is rotated.  Its header and its rows say
#                      "live-<12 hex digits>" (the word and a fingerprint of the set's content)
#                      where the public set says its seed.
#   tests_public.json  the PUBLIC demonstration set (gen.py --public, seed 20261205) with
#                      ref_public/: for anyone to read, check and run.
HERE = os.path.dirname(os.path.abspath(__file__))
LIVE_TESTS, PUBLIC_TESTS = "tests.json", "tests_public.json"
LIVE_REF, PUBLIC_REF = "ref", "ref_public"


def tests_path(explicit=None, public=False):
    """The tests file a command line means: an explicit path, else the public or the live set."""
    return explicit or os.path.join(HERE, PUBLIC_TESTS if public else LIVE_TESTS)


def ref_path(tests_file):
    """The directory of reference answers that belongs to a tests file (ref_public/ for
    tests_public.json, ref/ for any other name, next to the file)."""
    base = os.path.dirname(os.path.abspath(tests_file))
    return os.path.join(base, PUBLIC_REF if os.path.basename(tests_file) == PUBLIC_TESTS else LIVE_REF)


def load_tests(path):
    if not os.path.isfile(path):
        raise SystemExit(
            "%s is not there. tests.json is the LIVE instance set: generate it with  python gen.py --live  (it "
            "needs bench/v2/seed_live.txt, which is created if missing), or use the public demonstration set "
            "with --public (tests_public.json; python gen.py --public writes it)." % path)
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    for t in doc["tests"]:
        t.setdefault("seed", doc.get("seed"))
        t.setdefault("instance_set", doc.get("set"))
    return doc


def foreign_rows(path, tests):
    """Rows of a results file that were produced from ANOTHER instance set than `tests`:
    [(line number, model, test id, the row's instance_set word)].  One results file holds one
    instance set - a cell whose samples come from different repositories measures nothing.
    Another set is a row whose meta.instance differs from its task's, or (1.8.1) whose
    meta.tests_seed differs from the seed entry of its task's tests file - checker.py's
    no_verdict refuses both; until 1.8.1 a row of the other seed whose task happened to be the
    same instance was taken for a finished cell and skipped (external audit 2026-12-11, 3.3.j)."""
    own = {t["id"]: (instance_id(t), t.get("seed")) for t in tests}
    out = []
    if os.path.isfile(path):
        with open(path, encoding="utf-8-sig") as f:
            for n, line in enumerate(f, 1):
                try:
                    r = json.loads(line) if line.strip() else None
                except ValueError:
                    r = None
                meta = r.get("meta") if isinstance(r, dict) and isinstance(r.get("meta"), dict) else None
                tid = r.get("test_id") if meta else None
                if not isinstance(tid, str) or tid not in own:
                    continue
                inst, seed = own[tid]
                if (meta.get("instance") not in (None, inst)
                        or (meta.get("tests_seed") is not None and seed is not None
                            and str(meta["tests_seed"]) != str(seed))):
                    out.append((n, r.get("model"), tid, meta.get("instance_set")))
    return out


def _slug(s):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", s).strip("_")[:80] or "model"


def _existing(path):
    seen = set()
    if os.path.isfile(path):
        # utf-8-sig: a byte-order mark in front of the file (left by a program that rewrote it,
        # e.g. Windows PowerShell 5.1 with "-Encoding utf8") must not hide the first row - read as
        # plain utf-8 that row was not JSON, its cell looked unfinished and was run a second time.
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                # What checker.load_rows does not take for a row is not a finished cell either: JSON
                # that is no object (null, a list, a number), a meta that is no object, a model or
                # test id that is no text.  (Until 1.5 the first ended this program in a traceback.)
                if (not isinstance(r, dict) or (r.get("meta") is not None and not isinstance(r["meta"], dict))
                        or not isinstance(r.get("model"), str) or not isinstance(r.get("test_id"), str)):
                    continue
                try:
                    seen.add((r.get("model"), r.get("tier"), r.get("test_id"), r.get("sample"), row_arm(r)))
                except TypeError:                           # an unhashable tier or sample
                    continue
    return seen


def _append(path, row):
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def _kv(pairs, as_json=True):
    out = {}
    for p in pairs or []:
        if "=" not in p:
            raise SystemExit("expected key=value, got %r" % p)
        k, v = p.split("=", 1)
        if as_json:
            try:
                v = json.loads(v)
            except ValueError:
                pass
        out[k] = v
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Agentic suite harness (Benchmark v2.0 task set). It does not start "
                                             "without --isolation: the runs execute code the model writes.")
    ap.add_argument("--base-url", required=True,
                    help="OpenAI-compatible base URL, e.g. http://127.0.0.1:11434/v1 (Ollama) "
                         "or http://127.0.0.1:8080/v1 (llama.cpp)")
    ap.add_argument("--model", required=True, help="model name as the server knows it")
    ap.add_argument("--isolation", choices=ISOLATION_MODES, default=None,
                    help="REQUIRED to run anything. docker: every run_tests call and the hidden battery run in a "
                         "container (%s; the working copy is the only writable volume). none: on this machine as "
                         "this account - needs --accept-no-isolation" % " ".join(DOCKER_LIMITS))
    ap.add_argument("--accept-no-isolation", default=None, metavar="TEXT",
                    help="with --isolation none: who accepted running model-written code without a container, and "
                         "why. Stored verbatim in every row (meta.isolation_accepted_by)")
    ap.add_argument("--docker-image", default=DOCKER_IMAGE_DEFAULT, metavar="IMAGE",
                    help="with --isolation docker: the image whose `python` runs the tests (default %s). It must "
                         "already be on this machine; nothing is pulled" % DOCKER_IMAGE_DEFAULT)
    ap.add_argument("--tests", default=None,
                    help="tests file (default: tests.json next to this script - the LIVE instance set)")
    ap.add_argument("--public", action="store_true",
                    help="run the public demonstration set (tests_public.json) instead of the live set")
    ap.add_argument("--out", default="results_agentic.jsonl", help="JSONL results file (appended)")
    ap.add_argument("--samples", type=int, default=3, help="runs per task (Benchmark v2.0: k=3)")
    ap.add_argument("--only", default="", help="comma-separated task ids")
    ap.add_argument("--tier", default=SUITE)
    ap.add_argument("--tool-mode", choices=("auto", "native", "prompt"), default="auto",
                    help="native: OpenAI `tools`; prompt: tools described in the prompt, calls parsed "
                         "from text; auto (default): native, falling back to prompt if the server "
                         "rejects `tools`")
    ap.add_argument("--no-text-fallback", action="store_true",
                    help="in native mode, do not parse tool calls the server left as plain text")
    ap.add_argument("--max-tool-calls", type=int, default=None, help="override the task value (20)")
    ap.add_argument("--budget-tokens", type=int, default=None,
                    help="override the task value (32000 output tokens per run); a positive number")
    ap.add_argument("--wall", type=float, default=DEFAULT_WALL_S, help="wall-clock limit per run, seconds")
    ap.add_argument("--sampling", choices=("protocol", "vendor", "unpinned"), default="protocol",
                    help="protocol (default): send temperature %s and no other sampler field. vendor, or "
                         "unpinned (two names of one arm): send NO sampler field - what bench_v2.ps1 does "
                         "by default. The model package's declared sampler values then apply, or the "
                         "engine's own defaults; this script cannot tell which, "
                         "bench_v2.ps1 labels the rows (--meta sampling=vendor_declared | engine_default). "
                         "With --temperature / --top-p / --top-k / --body and --meta sampling=vendor_card a "
                         "run of this arm sends the sampler values of the model's entry in bench/vendor_cards.json "
                         "(values the author recommends in the model card of the author's own repository; from "
                         "its generation_config.json only when that card does not mention sampling at all). "
                         "Keep each arm in an --out file of its own" % PROTOCOL_TEMPERATURE)
    ap.add_argument("--temperature", type=float, default=None,
                    help="send this temperature instead (any value but %s makes the rows 'custom')"
                         % PROTOCOL_TEMPERATURE)
    ap.add_argument("--top-p", type=float, default=None,
                    help="the llama.cpp runners of the other suites pin 0.9 (with --top-k 40)")
    ap.add_argument("--top-k", type=int, default=None)
    ap.add_argument("--seed", type=int, default=None,
                    help="base sampling seed; the sample index is added (protocol runs send no seed)")
    ap.add_argument("--body", action="append", metavar="KEY=JSON",
                    help="extra request field, e.g. --body cache_prompt=true")
    ap.add_argument("--meta", action="append", metavar="KEY=VALUE",
                    help="a description of the stand for every row, e.g. --meta host=gpu-host --meta "
                         "engine=ollama-0.40.21, under a name of its own. A field the harness records itself "
                         "(how the run ended, limits, files, verdict, isolation ...) or that a grader reads "
                         "(num_predict, retrunc ...) cannot be set: such a command line is refused, exit code 2. "
                         "The exceptions are %s, which --meta may replace. --meta sampling=<label> is how "
                         "bench_v2.ps1 labels rows of the no-sampler arm (vendor_declared / engine_default, and "
                         "vendor_card for a --sampling vendor run that sends the values of the model's entry in "
                         "bench/vendor_cards.json); a "
                         "value that names another arm than the one this run sends is refused"
                         % ", ".join(META_OVERRIDABLE))
    ap.add_argument("--api-key", default=os.environ.get("OPENAI_API_KEY", "none"))
    ap.add_argument("--http-retries", type=int, default=1)
    ap.add_argument("--transcripts", default=None,
                    help="directory for full transcripts (default: <out>.transcripts)")
    ap.add_argument("--errors-inline", action="store_true",
                    help="write transport-failure rows into --out instead of <out>.errors.jsonl (where they count "
                         "as failed samples). A run that ended because its container could not be run "
                         "(isolation_error) goes to <out>.errors.jsonl regardless: that is never the model's failure")
    ap.add_argument("--rerun", action="store_true",
                    help="run cells even if they are already in --out. The new rows are DUPLICATES for "
                         "scoring, which keeps the first row of a sample - to repeat invalid runs, remove "
                         "their rows from the file (or use a fresh --out) instead")
    ap.add_argument("--keep-workdir", action="store_true")
    ap.add_argument("--list", action="store_true", help="list the tasks and exit")
    a = ap.parse_args(argv)

    if a.tests and a.public:
        raise SystemExit("--tests and --public both name a tests file; give one of them")
    tests_file = tests_path(a.tests, a.public)
    doc = load_tests(tests_file)
    tests = doc["tests"]
    if a.list:
        for t in tests:
            print("%-24s d%d  %-18s %s%s" % (t["id"], t["difficulty"], t["category"], t["title"],
                                             "  [annulled]" if isinstance(t.get("annulled"), dict) else ""))
        return 0
    # Where may the code the model writes be executed?  Asked before anything else is touched;
    # no answer, no run (exit code 2, like any command line this program refuses).
    if a.isolation is None:
        print(NO_ISOLATION_GIVEN, file=sys.stderr)
        return 2
    try:
        iso = Isolation(a.isolation, accepted_by=a.accept_no_isolation,
                        image=a.docker_image if a.isolation == "docker" else None)
    except IsolationError as e:
        print(str(e), file=sys.stderr)
        return 2
    # What --meta may not set (refused_meta_keys) - asked before a container is started or a
    # request is sent.
    extra_meta = _kv(a.meta, as_json=False)
    bad = refused_meta_keys(extra_meta)
    if bad:
        print(refused_meta_text(bad), file=sys.stderr)
        return 2
    try:                                    # a budget or a tool-call limit that is not positive: refused like the above
        for t in tests:
            run_budget(a.budget_tokens, t)
            run_max_calls(a.max_tool_calls, t)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    bad = refused_body_keys(_kv(a.body))    # a field of the request the harness sends itself (1.8.1)
    if bad:
        print(refused_body_text(bad), file=sys.stderr)
        return 2
    try:
        iso.preflight()
    except IsolationError as e:
        print(str(e), file=sys.stderr)
        return 2
    set_isolation(iso)
    mixed = foreign_rows(a.out, tests)
    if mixed:
        n, model, tid, word = mixed[0]
        print("REFUSED: %s already holds %d row(s) produced from another instance set than %s (first: line %d, model "
              "%s, task %s, set %s). One results file holds one instance set - the live set and the public set "
              "are different repositories under the same task ids. Use another --out. Nothing was run."
              % (a.out, len(mixed), tests_file, n, model, tid, word or "not recorded"), file=sys.stderr)
        return 2
    if a.only:
        want = {s.strip() for s in a.only.split(",") if s.strip()}
        unknown = want - {t["id"] for t in tests}
        if unknown:
            raise SystemExit("unknown task id(s): %s" % ", ".join(sorted(unknown)))
        tests = [t for t in tests if t["id"] in want]

    sampling = {"temperature": PROTOCOL_TEMPERATURE} if a.sampling == "protocol" else {}
    for key, val in (("temperature", a.temperature), ("top_p", a.top_p), ("top_k", a.top_k)):
        if val is not None:
            sampling[key] = val
    extra_body = _kv(a.body)
    fields = dict(sampling, **extra_body)
    # "--meta sampling=..." becomes meta.sampling of every row (one of the four fields --meta may
    # replace) - the field the resume pass and the checker read the arm from.  It may refine the
    # arm (a label of the no-sampler arm), never contradict what the requests carry: such rows
    # would be filed under an arm they were not generated in, and this run would not find its own
    # cells again.  vendor_card is the label of a --sampling vendor run that sends the values of
    # the model's entry in bench/vendor_cards.json (label_refusal, run_arm).
    label = extra_meta.get("sampling")
    why = label_refusal(label, fields)
    if not why and isinstance(label, str) and label.strip().lower() == CARD_LABEL and a.sampling == "protocol":
        why = ("is the label of a run of the no-sampler arm that sends the values of the model's entry in "
               "vendor_cards.json, but this run is --sampling protocol, which sends the benchmark's own temperature %s"
               % PROTOCOL_TEMPERATURE)
    if why:
        raise SystemExit("--meta sampling=%s %s (read from the sampler fields the requests carry). Nothing was run. "
                         "The labels vendor_declared / engine_default belong to a run that sends no sampler field "
                         "(--sampling vendor); vendor_card to a --sampling vendor run that sends the values of the "
                         "model's entry in vendor_cards.json."
                         % (label, why))
    arm = run_arm(fields, label)
    tdir = a.transcripts or a.out + ".transcripts"
    err_side = a.out + ".errors.jsonl"
    err_path = a.out if a.errors_inline else err_side
    done = set() if a.rerun else _existing(a.out)
    # doc["seed"] of the live set is "live-<fingerprint of its content>": its number is in bench/v2/seed_live.txt only
    print("agentic harness: model=%s  url=%s  tasks=%d  samples=%d  tool-mode=%s  sampling=%s  instance set=%s  "
          "instance seed=%s" % (a.model, chat_url(a.base_url), len(tests), a.samples, a.tool_mode, arm,
                                doc.get("set") or "not recorded", doc.get("seed")), flush=True)
    print("isolation: %s" % iso.describe(), flush=True)

    table, errors, inline_errors, late_errors, modes, stand_broke = {}, 0, 0, 0, set(), None
    for t in tests:
        for k in range(1, a.samples + 1):
            if stand_broke:
                break
            if (a.model, a.tier, t["id"], k, arm) in done:
                print("[skip] %s sample %d already in %s" % (t["id"], k, a.out), flush=True)
                continue
            samp = dict(sampling)
            if a.seed is not None:
                samp["seed"] = a.seed + k
            cfg = Config(base_url=a.base_url, model=a.model, tier=a.tier, tool_mode=a.tool_mode,
                         text_fallback=not a.no_text_fallback, max_tool_calls=a.max_tool_calls,
                         budget_tokens=a.budget_tokens, wall_s=a.wall, http_retries=a.http_retries,
                         api_key=a.api_key, sampling=samp, extra_body=extra_body, samples=a.samples,
                         extra_meta=extra_meta, keep_workdir=a.keep_workdir, isolation=iso)
            print("[run ] %s sample %d/%d" % (t["id"], k, a.samples), flush=True)
            row, transcript = run_agent(t, cfg, sample=k, log=lambda s: print(s, flush=True))
            os.makedirs(os.path.join(tdir, _slug(a.model)), exist_ok=True)
            tpath = os.path.join(tdir, _slug(a.model),
                                 "%s_s%d_%s.json" % (t["id"], k, time.strftime("%Y%m%d-%H%M%S")))
            with open(tpath, "w", encoding="utf-8") as f:
                json.dump(transcript, f, ensure_ascii=False, indent=1)
            out_dir = os.path.dirname(os.path.abspath(a.out))
            try:
                row["meta"]["transcript"] = os.path.relpath(tpath, out_dir).replace(os.sep, "/")
            except ValueError:                              # different drive
                row["meta"]["transcript"] = os.path.abspath(tpath)
            m = row["meta"]
            modes.add(m["tool_mode"])
            if row["ok_http"]:
                _append(a.out, row)
                h = m["hidden"]
                table.setdefault(t["id"], []).append(row)
                why = h["reason"]
                if m["unfinished"]:
                    why = "unfinished generation: %s [the files: %s]" % (STOP_KIND_TEXT[m["unfinished"]], h["reason"])
                print("[done] %s s%d  %s  %s  calls=%d/%d  tokens=%d  %.0fs  ended_by=%s" % (
                    t["id"], k, "PASS" if row["passed"] else "FAIL", why, m["tool_calls"], m["max_tool_calls"],
                    row["eval_count"], row["total_s"], m["ended_by"]), flush=True)
            else:
                errors += 1
                broke = m["ended_by"] == "isolation_error"
                late_errors += 1 if m.get("error_after_turns") and not broke else 0
                # --errors-inline files transport failures as failed samples.  A container that
                # could not be run is never that: its row goes to the side file in every case, so
                # the cell is still open when the stand is repaired.
                where = err_side if broke else err_path
                inline_errors += 1 if where == a.out else 0
                _append(where, row)
                print("[ERR ] %s s%d  %s  (row -> %s)" % (t["id"], k, row["response"][:200], where),
                      flush=True)
                if broke:
                    # the place where the model's code runs is gone: every further run would end the
                    # same way after the model had done its work for nothing
                    stand_broke = row["response"][:300]

    print("\n| task | difficulty | pass | tool calls (mean) | output tokens (mean) | seconds (mean) |")
    print("|---|---|---|---|---|---|")
    tot_p = tot_n = 0
    for t in tests:
        rows = table.get(t["id"], [])
        if not rows:
            print("| %s | %d | - | - | - | - |" % (t["id"], t["difficulty"]))
            continue
        p = sum(1 for r in rows if r["passed"])
        # a test that carries "annulled" is run and shown, and is in no total
        off = isinstance(t.get("annulled"), dict)
        if not off:
            tot_p, tot_n = tot_p + p, tot_n + len(rows)
        print("| %s%s | %d | %d/%d | %.1f | %.0f | %.0f |" % (
            t["id"], " (annulled, not in the total)" if off else "", t["difficulty"], p, len(rows),
            sum(r["meta"]["tool_calls"] for r in rows) / len(rows),
            sum(r["eval_count"] for r in rows) / len(rows),
            sum(r["total_s"] for r in rows) / len(rows)))
    print("| **total** | | %d/%d | | | |" % (tot_p, tot_n))
    done_rows = [r for rows in table.values() for r in rows]
    iso.sweep()
    if stand_broke:
        print("\nISOLATION FAILED - the batch was stopped: %s. The run it happened in is a line in %s, not a "
              "result; repair the stand and run the same command again to fill the missing cells."
              % (stand_broke, err_side))
    unfinished = {}
    for r in done_rows:
        if r["meta"].get("unfinished"):
            unfinished[r["meta"]["unfinished"]] = unfinished.get(r["meta"]["unfinished"], 0) + 1
    if unfinished:
        print("\n%d run(s) are UNFINISHED GENERATIONS and fail whatever their files are: %s. (%d of them had files "
              "that pass the hidden battery - meta.hidden.)"
              % (sum(unfinished.values()), "; ".join("%d x %s" % (unfinished[k], STOP_KIND_TEXT[k]) for k in sorted(unfinished)),
                 sum(1 for r in done_rows if r["meta"].get("unfinished") and r["meta"]["hidden"]["passed"])))
        if unfinished.get("aborted") == len(done_rows):
            print("NOTE: EVERY run ended as an engine abort. Check that the server sends finish_reason and usage in "
                  "its /v1/chat/completions answers before reading this as a result.")
    if "prompt" in modes and a.tool_mode == "auto":
        print("\nNOTE: the server rejected native `tools`; runs used PROMPT mode "
              "(see meta.tool_mode / meta.native_tools_error).")
    cut = [r for r in done_rows if r["meta"].get("ctx_truncated_suspect")]
    if cut:
        print("\nWARNING: in %d run(s) the engine seems to have CUT THE CONVERSATION to fit its context "
              "window (%s: %s). Those rows are not valid measurements: give the server the context the "
              "tasks ask for (num_ctx %s, see README), remove the rows from the results file and run again."
              % (len(cut), cut[0]["test_id"], cut[0]["meta"]["ctx_truncated_suspect"], tests[0].get("num_ctx")))
    odd = [r for r in done_rows if r["meta"].get("unparsed_call_suspect")]
    if odd:
        print("\nNOTE: %d run(s) ended on a message that looks like a tool call no parser recognised "
              "(meta.unparsed_call_suspect, first: %s sample %s). Read the transcript before trusting "
              "those failures - see README, \"Tool-call formats\"."
              % (len(odd), odd[0]["test_id"], odd[0]["sample"]))
    if done_rows and not any(r["meta"]["tool_calls"] for r in done_rows):
        print("\nNOTE: no run made a single tool call. Check the chat template / server flags "
              "(README, \"Engines\") before reading this as a result.")
    if errors - inline_errors:
        print("\n%d run(s) failed at transport level and are NOT in %s; their rows are in %s. "
              "Rerun the same command to fill them." % (errors - inline_errors, a.out, err_side))
    if inline_errors:
        print("\n%d run(s) failed at transport level; --errors-inline wrote their rows into %s, where each counts "
              "as a failed sample and its cell is not run again." % (inline_errors, a.out))
    if errors:
        if late_errors:
            print("%d of them failed AFTER the model had already answered at least once "
                  "(meta.error_after_turns > 0). Read the error text first: a server error caused by "
                  "the model's own output is a failed sample, not a stand failure - see README, "
                  "\"Transport failures\"." % late_errors)
    return 0 if not errors else 2


if __name__ == "__main__":
    sys.exit(main())

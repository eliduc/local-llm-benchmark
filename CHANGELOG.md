# Changelog

One entry per version of this repository, the newest first.

## 2026-12-10 - first version of this repository

What the repository holds:

- the scoring protocol of the published tables (`METHODOLOGY.md`, protocol v4.1), the three
  graders, the programs that make the tables, the page and the report, and their selftests;
- the task files of the published tables (coding, text, reasoning) and their generators;
- Benchmark v2.0 (`v2/`): five suites, each with a seeded generator, a checker, a selftest,
  a README and one public task set with its reference answers; the aggregator and the gate
  between the pilot and the pool;
- the runner scripts that generate answers on the GPU machine, with the list of their hashes
  (`_staging_runners_v2/`), and the GPU lock (`LOCKING.md`);
- the one command that publishes (`publish.ps1`) and the privacy gate that every published
  file must pass (`publish_gate.py`);
- what keeps live and private material out: `repo_guard.py`, `.gitignore`, three git hooks;
- `run_public_checks.py`, one command that runs the checks which pass in a clone;
- the licence: MIT (`LICENSE`).

Not here: the answers of the models, the live task sets and their seed, the third-party task
set. `README.md` has the list and the reasons.

Benchmark v2.0 on 2026-12-09: a pilot on three models and five suites was run; the main run on
the model pool started the same day with text, reasoning and long-context code; coding and
agentic follow. No Benchmark v2.0 score is published yet. The scoring rule decided on
2026-12-09 is not in yet (an error is only a concrete answer that is wrong in substance; a
token or time limit is not an error): the checkers still fail an unfinished generation.

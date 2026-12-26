# Strict checks for the five contest tasks

Our own exact solvers, a generator of test cases and a grader for problems A to E of AtCoder World
Tour Finals 2026. Added on 2026-12-26.

**Why.** The first checks of these tasks were small. They let a wrong program for task E pass, and
the statements given to the models did not name the sizes of the data for A, D and E. The cases made
here go up to the full size of the contest.

**Not part of any score.** The tables of the site and their WTF column (`METHODOLOGY.md` 2.2) are
unchanged; they still use the earlier checks.

## The problems

The problems belong to AtCoder. Neither their statements, nor our restatements, nor the examples of
the contest are in this repository. Read them on the contest's pages:
[A](https://atcoder.jp/contests/awtf2026algo/tasks/awtf2026algo_a?lang=en),
[B](https://atcoder.jp/contests/awtf2026algo/tasks/awtf2026algo_b?lang=en),
[C](https://atcoder.jp/contests/awtf2026algo/tasks/awtf2026algo_c?lang=en),
[D](https://atcoder.jp/contests/awtf2026algo/tasks/awtf2026algo_d?lang=en),
[E](https://atcoder.jp/contests/awtf2026algo/tasks/awtf2026algo_e?lang=en).
This project is not affiliated with AtCoder.

A model is told the sizes, and for A, D and E also that a program has **60 seconds** for one input
file of the largest size, under CPython 3 with numpy and without numba. The contest's own limits are
2 to 10 seconds; they are meant for compiled languages. For E the model is also told the rule whose
absence annulled the task in the published tables (`METHODOLOGY.md` 2.2).

| task | largest size | our solver | at the largest size |
|---|---|---|---|
| A | 250,000 vertices in one file | `solve_a.py` | seconds |
| B | N = 50 | `solve_b.py`, N up to 8 only | none |
| C | N = 80 | `solve_c.py`, needs numpy | about 25 s |
| D | 1,000,000 elements in one file | `solve_d.py` | seconds |
| E | 500,000 rows in one file, width up to 10 | `solve_e.py`, needs numpy | seconds for an even width or without full rows; otherwise none |

The solvers for C, D and E follow the idea of the explanations the contest published; the code is
ours.

## Use

    python compare_with_search.py        the solvers against exhaustive search, about a minute
    python gen_cases.py                  writes cases/, about 290 MB
    python grade.py my_program.py D      SOLVED, WRONG ANSWERS or RIGHT BUT TOO SLOW

The publication of the site (`publish.ps1`) does not use this folder and does not run its scripts.

`grade.py` stops a run at 120 seconds; between 60 and 120 it counts as too slow. Grade on an idle
computer: beside two other heavy jobs our own solver of task C took 76 seconds instead of 15.

`grade.py` starts a program with the launcher of `grader.py`: limits on memory (2 GiB), processes,
output and time, and on Windows no write access to your files. The program can still read files and use
the network (`SECURITY.md`, section 5): read a program written by a model before you run it.

## What the checks do not cover

- **B above N = 8:** only the family A = (1, .., 1, k), whose answer is k. A wrong program can pass.
  Add the larger examples from the problem page by hand; `gen_cases.py` says how.
- **E with an odd width and full rows:** right answers are known up to 3,000 rows. At the full size
  such a case measures the time only.
- The solvers agree with exhaustive search on tens of thousands of small inputs. That is strong
  evidence, not a proof.

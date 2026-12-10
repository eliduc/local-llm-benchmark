# RETIRED 2026-12-06 - this script does not run any more. It exits with a message.
#
# Why: it computed or presented scores the pre-audit way. It read master_matrix.csv and listed every empty cell as a run to schedule. The CSV now carries the 5
# optional WTF columns, so every model without WTF would be planned for them; and the CSV is written
# even when the grader crashed on a row, which this script could not notice.
# Nothing calls it: the build pipeline is master_table.py -> build_combined.py, and its output,
# fillplan.json (last written 2026-06-19), has not been rebuilt since.
# Scores are produced in ONE place now (scoring.score_cell through master_table.py; see METHODOLOGY.md).
# The code below the exit is kept only as a record of what the script did; it is unreachable.
import sys
sys.exit("gen_fillplan.py is RETIRED (2026-12-06): it scored the pre-audit way and would print numbers that "
         "disagree with the published table. Use:  python -B master_table.py  then  python -B build_combined.py "
         "[--out-dir DIR]  - a suite run only in part is marked on the page (dagger after the score, no position); master_table.py prints '-' for a cell that was not run. See METHODOLOGY.md.")

# ---------------------------------------------------------------- retired code (unreachable)
import csv, json
rows = list(csv.reader(open("master_matrix.csv", encoding="utf-8")))
header = rows[0]
test_ids = header[1:-2]
LLAMACPP = "qwen3.6:27b-Q6_K(llama.cpp)"
plan = {}
for row in rows[1:]:
    model = row[0]
    if model == LLAMACPP:
        continue
    missing = [test_ids[i] for i, v in enumerate(row[1:1 + len(test_ids)]) if v == ""]
    if missing:
        plan[model] = missing
json.dump(plan, open("fillplan.json", "w", encoding="utf-8"), ensure_ascii=False)
total = sum(len(v) for v in plan.values())
for m, ts in plan.items():
    print(f"{m:30} missing {len(ts)}")
print("TOTAL ollama fills:", total, "(+2 llama.cpp for the Q6_K long-context)")

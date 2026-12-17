"""Merge the per-input JSON outputs of run_models.py into the two tables of data/.

Reads <output dir>/filtering/<model>/<bug_id>.json and <output dir>/symptom_open_coding/<model>/C-<bug_id>.json,
as written by run_models.py, and writes data/model_screening.csv and data/model_symptom_coding.csv.

Usage, from the root of the package:
  python scripts/merge_model_outputs.py <output dir>
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = ("claude-opus-5-5", "gpt-6-astra")
MEMORY_BUG = "内存缺陷"  # category of a memory bug in the outputs (the prompts are in Chinese)


def ids(name):
    with (ROOT / "data" / name).open(encoding="utf-8-sig", newline="") as f:
        return [r["bug_id"] for r in csv.DictReader(f)]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))["labels"]


def main():
    outputs = Path(sys.argv[1])
    rows = []
    for i in ids("candidates.csv"):
        row = {"bug_id": i}
        for m in MODELS:
            category = load(outputs / "filtering" / m / f"{i}.json")["category"]
            row[f"{m}_memory_bug"] = "Yes" if category == MEMORY_BUG else "No"
            row[f"{m}_category"] = category
        rows.append(row)
    with (ROOT / "data" / "model_screening.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    codes = [{"bug_id": i, "model": m, "code": c["code"]}
             for i in ids("pilot_sample.csv") for m in MODELS
             for c in load(outputs / "symptom_open_coding" / m / f"C-{i}.json")["codes"]]
    with (ROOT / "data" / "model_symptom_coding.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["bug_id", "model", "code"])
        w.writeheader()
        w.writerows(codes)


if __name__ == "__main__":
    main()

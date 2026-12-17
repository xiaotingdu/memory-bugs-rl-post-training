"""Agreement of the two annotators before discussion (Table 3 of the paper).

Reads data/relabel/filtering_judgments.csv, data/relabel/labels_before_discussion.csv, and
data/relabel/handoff_coding_before_discussion.csv, and writes results/agreement.json.
For the five dimensions, only the 61 memory bugs of the formal round are counted, because the labels of the two
calibration rounds shaped the codebook. For the symptoms, kappa is computed over all decisions of whether a bug
exhibits each of the nine symptom categories (61 x 9), and also for each category separately; "same" counts the
bugs with the same set of symptoms.
"""
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SYMPTOMS = ["Out of memory", "High memory usage", "Memory spike", "Workload-dependent growth",
            "Memory retained after use", "Memory leak", "Ineffective mitigation", "Limited functionality",
            "Interrupted run"]
CODES = ["handoff_point", "switch_direction", "placement", "symptom_stage", "reporting_system", "holding_system"]


def rows(name):
    with (ROOT / "data" / "relabel" / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def kappa(a, b):
    """Cohen's kappa of two label sequences."""
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in set(ca) | set(cb)) / (n * n)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def entry(a, b):
    return {"bugs": len(a), "same": sum(x == y for x, y in zip(a, b)), "kappa": round(kappa(a, b), 2)}


def main():
    out = {}
    j = rows("filtering_judgments.csv")
    out["filtering"] = entry([r["annotator_a"] for r in j], [r["annotator_b"] for r in j])
    out["filtering"]["decided_by"] = dict(Counter(r["decided_by"] for r in j))

    lab = [r for r in rows("labels_before_discussion.csv") if r["round"] == "Formal"]
    out["labeling"] = {d: entry([r[d + "_a"] for r in lab], [r[d + "_b"] for r in lab])
                       for d in ("root_cause", "stage", "fault_pattern", "fix_pattern")}
    sa = [set(r["symptoms_a"].split("; ")) for r in lab]
    sb = [set(r["symptoms_b"].split("; ")) for r in lab]
    per = {s: round(kappa([s in x for x in sa], [s in y for y in sb]), 2) for s in SYMPTOMS}
    pa = [s in x for x in sa for s in SYMPTOMS]
    pb = [s in y for y in sb for s in SYMPTOMS]
    out["labeling"]["symptoms"] = {"bugs": len(lab), "same": sum(x == y for x, y in zip(sa, sb)),
                                   "kappa_pooled": round(kappa(pa, pb), 2), "decisions": len(pa),
                                   "kappa_min": min(per.values()), "kappa_max": max(per.values()), "per_symptom": per}

    h = rows("handoff_coding_before_discussion.csv")
    out["handoff_coding"] = {c: entry([r[c + "_a"] for r in h], [r[c + "_b"] for r in h]) for c in CODES}

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "agreement.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

"""Compute the numbers reported in the paper from the data of this package.

Reads data/collection.csv, data/candidates.csv, the screening judgments of the two models in
data/model_screening.csv, data/relabel/filtering_judgments.csv, data/labels.csv, and data/handoff_coding.csv,
and writes results/paper_numbers.json. The agreement of the two annotators (Table 3) is computed by agreement.py.
"""
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = ("claude-opus-5-5", "gpt-6-astra")
FW = ("veRL", "NeMo-RL", "TRL")
GROUPS = ("Out of memory", "Memory usage", "PyTorch memory API", "Leak", "Growing memory", "Fragmentation", "KV cache")
FAULTS = ["Untimely release", "Unnecessary allocation", "Oversized allocation", "Disabled memory saving", "Other", "Unknown"]
FIXES = ["Explicit release", "Allocation avoidance", "Size adjustment", "Memory-saving option", "Other"]
CORR = dict(zip(FAULTS[:4], FIXES[:4]))  # the fix pattern that corresponds to each fault pattern
GROWTH = {"Memory leak", "Memory retained after use", "Workload-dependent growth"}
OVER = ("Unnecessary allocation", "Oversized allocation")


def rows(name):
    with (ROOT / "data" / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def pct(k, n):
    return {"k": k, "n": n, "pct": round(100 * k / n, 1)}


def count(rs, key):
    return dict(Counter(r[key] for r in rs).most_common())


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in set(ca) | set(cb)) / (n * n)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def main():
    out = {}

    # Collection and keyword screening (Table 1, Section 3.2, Table 2).
    coll = rows("collection.csv")
    keys = ("pull_requests", "merged", "keyword_selected", "candidates")
    out["collection"] = {r["framework"]: {k: int(r[k]) for k in keys} for r in coll}
    out["collection"]["total"] = {k: sum(int(r[k]) for r in coll) for k in keys}
    merged = {r["framework"]: int(r["merged"]) for r in coll}
    cand = rows("candidates.csv")
    L = rows("labels.csv")
    ids = {r["bug_id"] for r in L}
    out["keyword_groups"] = {g: {"candidates": sum(g in r["keyword_groups"].split("; ") for r in cand),
                                 "memory_bugs": sum(g in r["keyword_groups"].split("; ") and r["bug_id"] in ids for r in cand)}
                             for g in GROUPS}

    # Screening by the two models (Section 3.2, second step).
    scr = {r["bug_id"]: r for r in rows("model_screening.csv")}
    k = [[scr[r["bug_id"]][f"{m}_memory_bug"] == "Yes" for r in cand] for m in MODELS]
    out["model_filtering"] = {"candidates": len(cand), "agree": sum(a == b for a, b in zip(*k)),
                              "both_keep": sum(a and b for a, b in zip(*k)), "kappa": round(kappa(*k), 2),
                              "kept": sum(r["kept_by_filtering"] == "1" for r in cand)}

    # Judgment of the two annotators (Section 3.2, third step).
    j = rows("relabel/filtering_judgments.csv")
    out["annotator_filtering"] = {"judged": len(j), "memory_bugs": sum(r["final"] == "Yes" for r in j),
                                  "decided_by": count(j, "decided_by"),
                                  "excluded_by_criterion": count([r for r in j if r["final"] == "No"], "failed_criterion"),
                                  "memory_bugs_by_framework": count(L, "framework")}

    for r in L:
        r["sym"] = [s.strip() for s in r["symptoms"].split(";") if s.strip()]
    H = {r["bug_id"]: r for r in rows("handoff_coding.csv")}
    n = len(L)
    hand = [r for r in L if r["stage"] == "Handoff"]
    other = [r for r in L if r["stage"] != "Handoff"]
    assert n == 91 and {r["bug_id"] for r in hand} == set(H)

    # RQ1: root causes (Figure 4).
    rc = Counter(r["root_cause"] for r in L)
    out["rq1"] = {"root_cause": {c: pct(v, n) for c, v in rc.most_common()},
                  "top_three": pct(rc["API misuse"] + rc["Incorrect algorithm implementation"] + rc["Misconfiguration"], n),
                  "by_framework": {f: count([r for r in L if r["framework"] == f], "root_cause") for f in FW},
                  "by_stage": {s: count([r for r in L if r["stage"] == s], "root_cause") for s in count(L, "stage")},
                  "misconfiguration_in_tests": pct(sum(r["root_cause"] == "Misconfiguration" for r in L if r["stage"] == "Tests"),
                                                   sum(r["stage"] == "Tests" for r in L))}

    # RQ2: symptoms (Figure 5).
    oom = [r for r in L if "Out of memory" in r["sym"]]
    ret = [r for r in L if "Memory retained after use" in r["sym"]]
    out["rq2"] = {"symptom": {s: pct(v, n) for s, v in Counter(s for r in L for s in r["sym"]).most_common()},
                  "out_of_memory_only": sum(r["sym"] == ["Out of memory"] for r in oom),
                  "out_of_memory_co_symptoms": dict(Counter(s for r in oom for s in r["sym"] if s != "Out of memory").most_common()),
                  "out_of_memory_root_causes": count(oom, "root_cause"),
                  "out_of_memory_fault_patterns": count(oom, "fault_pattern"),
                  "retained_after_use_at_handoff": pct(sum(r["stage"] == "Handoff" for r in ret), len(ret))}

    # RQ3: stages (Figure 6).
    out["rq3"] = {"stage": {s: pct(v, n) for s, v in Counter(r["stage"] for r in L).most_common()},
                  "by_framework": {f: count([r for r in L if r["framework"] == f], "stage") for f in FW},
                  "handoff_per_1000_merged": {f: round(1000 * sum(r["framework"] == f for r in hand) / merged[f], 1) for f in FW},
                  "switch_direction": count(H.values(), "switch_direction"),
                  "placement": count(H.values(), "placement")}

    # RQ4: transition operations (Table 4).
    rq4 = {}
    for p in count(H.values(), "handoff_point"):
        rs = [r for r in hand if H[r["bug_id"]]["handoff_point"] == p]
        hs = [H[r["bug_id"]] for r in rs]
        rq4[p] = {"n": len(rs), "fault_pattern": count(rs, "fault_pattern"), "fix_pattern": count(rs, "fix_pattern"),
                  "root_cause": count(rs, "root_cause"),
                  **{c: count(hs, c) for c in ("switch_direction", "symptom_stage", "placement", "reporting_system",
                                               "holding_system")}}
    det = [h for h in H.values() if {h["reporting_system"], h["holding_system"]} <= {"Trainer", "Inference engine"}]
    out["rq4"] = {"by_handoff_point": rq4, "symptom_stage": count(H.values(), "symptom_stage"),
                  "holding_system": count(H.values(), "holding_system"),
                  "both_systems_determined": len(det),
                  "systems_differ": sorted(f'{h["framework"]} {h["pull_request"]}' for h in det
                                           if h["reporting_system"] != h["holding_system"]),
                  "holding_when_engine_reports": count([h for h in H.values() if h["reporting_system"] == "Inference engine"],
                                                       "holding_system")}

    # RQ5: bug and repair patterns (Tables 5 and 6).
    fc = Counter(r["fault_pattern"] for r in L)
    four = [r for r in L if r["fault_pattern"] in CORR]
    over = [r for r in L if r["fault_pattern"] in OVER]
    out["rq5"] = {
        "fault_pattern": {f: pct(fc[f], n) for f in FAULTS},
        "fault_pattern_by_group": {g: {f: sum(r["fault_pattern"] == f for r in rs) for f in FAULTS} | {"n": len(rs)}
                                   for g, rs in [*((f, [r for r in L if r["framework"] == f]) for f in FW),
                                                 ("Total", L), ("Handoff", hand)]},
        "fault_x_fix": {f: {x: sum(r["fault_pattern"] == f and r["fix_pattern"] == x for r in L) for x in FIXES} for f in FAULTS},
        "fix_pattern": count(L, "fix_pattern"),
        "fix_corresponds_to_fault": pct(sum(CORR[r["fault_pattern"]] == r["fix_pattern"] for r in four), len(four)),
        "oversized_in_tests": pct(sum(r["stage"] == "Tests" for r in L if r["fault_pattern"] == "Oversized allocation"),
                                  fc["Oversized allocation"]),
        "allocate_more_than_needed": {"n": pct(len(over), n),
                                      "with_leak_retained_or_growth": sum(bool(GROWTH & set(r["sym"])) for r in over),
                                      "out_of_memory_without_these": sum("Out of memory" in r["sym"] and not GROWTH & set(r["sym"])
                                                                         for r in over)}}

    # Out-of-memory bugs by stage and bug pattern (Table 7), and root causes by bug pattern (Table 8).
    STAGES = ["Initialization", "Generation", "Training", "Handoff", "Checkpointing", "Tests", "Other", "Unknown"]
    PATTERNS = FAULTS[:4] + ["Other or unknown"]
    def pattern(r):
        return r["fault_pattern"] if r["fault_pattern"] in FAULTS[:4] else "Other or unknown"
    out["table7_stage_by_pattern"] = {
        s: {p: {"all": sum(r["stage"] == s and pattern(r) == p for r in L),
                "out_of_memory": sum(r["stage"] == s and pattern(r) == p for r in oom)} for p in PATTERNS}
        for s in STAGES}
    out["table8_root_cause_by_pattern"] = {
        c: {p: sum(r["root_cause"] == c and pattern(r) == p for r in L) for p in PATTERNS}
        for c, _ in rc.most_common()}

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "paper_numbers.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

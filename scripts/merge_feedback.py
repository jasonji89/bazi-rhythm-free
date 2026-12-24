# -*- coding: utf-8 -*-
"""Aggregate anonymous feedback into a local pool.

Recursively reads feedback_*.json from the given root (compatible with both
review.html downloads and collect_feedback.py exports), deduplicates by case_id,
and writes feedback_pool.json plus a readable summary.
Usage: python scripts/merge_feedback.py <root> [pool.json]
"""
import collections
import glob
import json
import os
import sys
from datetime import datetime

OK = {"correct", "Looks right"}
BAD = {"partial_or_wrong", "wrong", "Some years are off"}


def norm_verdict(v):
    if v in OK:
        return "correct"
    if v in BAD:
        return "wrong"
    return "unknown"


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python scripts/merge_feedback.py <root> [pool.json]")
    root = sys.argv[1]
    files = sorted(glob.glob(os.path.join(root, "**", "feedback_*.json"), recursive=True))
    by_id = {}
    for p in files:
        try:
            d = json.load(open(p, encoding="utf-8"))
            cid = d.get("case_id")
            if not cid:
                continue
            v = norm_verdict(d.get("verdict"))
            rec = {
                "case_id": cid, "verdict": v,
                "created_at": d.get("created_at") or d.get("collected_at"),
                "wrong_highlights": d.get("wrong_highlights", []),
                "wrong_pressures": d.get("wrong_pressures", []),
                "missed_highlights": d.get("missed_highlights", []),
                "missed_pressures": d.get("missed_pressures", []),
                "note": d.get("note", ""),
                "source_file": os.path.relpath(p, root),
            }
            if cid not in by_id or (v == "wrong" and by_id[cid]["verdict"] != "wrong"):
                by_id[cid] = rec
        except Exception:
            continue

    recs = list(by_id.values())
    wrong_hi, wrong_lo, miss_hi, miss_lo = (collections.Counter() for _ in range(4))
    for r in recs:
        wrong_hi.update(r["wrong_highlights"])
        wrong_lo.update(r["wrong_pressures"])
        miss_hi.update(r["missed_highlights"])
        miss_lo.update(r["missed_pressures"])

    summary = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "unique_cases": len(recs),
        "correct": sum(1 for r in recs if r["verdict"] == "correct"),
        "wrong": sum(1 for r in recs if r["verdict"] == "wrong"),
        "unknown": sum(1 for r in recs if r["verdict"] == "unknown"),
        "wrong_highlight_years": dict(wrong_hi.most_common()),
        "wrong_pressure_years": dict(wrong_lo.most_common()),
        "missed_highlight_years": dict(miss_hi.most_common()),
        "missed_pressure_years": dict(miss_lo.most_common()),
        "records": recs,
        "privacy": "Anonymous Case ID and voluntary feedback only; no birth data.",
    }
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, "feedback_pool.json")
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print("POOL=" + dst)
    print("CASES=%d CORRECT=%d WRONG=%d" % (summary["unique_cases"], summary["correct"], summary["wrong"]))
    print("TOP_WRONG_HI=%s TOP_MISS_HI=%s" % (wrong_hi.most_common(5), miss_hi.most_common(5)))


if __name__ == "__main__":
    main()

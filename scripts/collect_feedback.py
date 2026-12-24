# -*- coding: utf-8 -*-
"""Export a filled feedback_form.md as anonymous JSON.

Extracts only the Case ID, overall verdict, tier year lists, four correction
categories and an optional one-line note. Never reads raw_paipan.json.
Usage: python scripts/collect_feedback.py <feedback_form.md> [out.json]
"""
import json
import os
import re
import sys
from datetime import datetime


def parse_years(s):
    return sorted({int(x) for x in re.findall(r"(?:19|20)\d{2}", s or "")})


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python scripts/collect_feedback.py <feedback_form.md> [out.json]")
    src = sys.argv[1]
    text = open(src, encoding="utf-8").read()
    m = re.search(r"Case ID:\s*`([0-9a-f]{12})`", text)
    case_id = m.group(1) if m else "unknown"

    verdict = "unknown"
    for label, norm in [("Looks right", "correct"), ("Some years are off", "partial_or_wrong")]:
        if re.search(r"\[[xX✓√]\]\s*" + re.escape(label), text):
            verdict = norm
            break

    def clause(pattern):
        mm = re.search(pattern, text)
        return mm.group(1).strip() if mm else ""

    lists = {}
    for key, pat in [
        ("highlight_years", r"\*\*2\. Bold Move years\*\*:\s*([^\n]+)"),
        ("pressure_years", r"\*\*3\. Careful Step years\*\*:\s*([^\n]+)"),
        ("wrong_highlights", r"\|\s*Listed as Bold Move but does not fit\s*\|\s*([^|]*)\|"),
        ("wrong_pressures", r"\|\s*Listed as Careful Step but does not fit\s*\|\s*([^|]*)\|"),
        ("missed_highlights", r"\|\s*Missing — should be Bold Move\s*\|\s*([^|]*)\|"),
        ("missed_pressures", r"\|\s*Missing — should be Careful Step\s*\|\s*([^|]*)\|"),
    ]:
        lists[key] = parse_years(clause(pat))

    note = clause(r"\*\*5\. One-line note\*\*[^\n]*:\s*\n\s*\n([^\n]+)").lstrip()
    if note.startswith("Save,"):
        note = ""

    out = {
        "case_id": case_id,
        "collected_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "verdict": verdict,
        **lists,
        "note": note,
        "privacy": "Anonymous Case ID and voluntary feedback only; no birth data.",
    }
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        os.path.dirname(os.path.abspath(src)), "feedback_%s.json" % case_id)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("FEEDBACK=" + dst)
    print("VERDICT=%s WRONG_HI=%s WRONG_LO=%s MISS_HI=%s MISS_LO=%s" % (
        verdict, lists["wrong_highlights"], lists["wrong_pressures"],
        lists["missed_highlights"], lists["missed_pressures"]))


if __name__ == "__main__":
    main()

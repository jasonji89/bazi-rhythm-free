# -*- coding: utf-8 -*-
"""BaZi Rhythm Compass (Free Edition) — main report generator.

Offline, zero third-party dependencies. Chart calculation calls the bundled
engine/run_paipan.js (Zhenyi open-source engine, MIT); yearly/monthly balance
scores come from balance_core.py. Display wording is English; the numeric core
is identical to the Chinese Free Edition.

Output under <out>/<case_id>_<YYYYMMDD_HHMMSS>/:
  review.html         interactive self-check page
  report.md           plain-text report
  feedback_form.md    Markdown feedback form
  yearly.csv          yearly three-ledger figures
  footprint.json      anonymous footprint (sealed prediction sha256, no birth data)
  raw_paipan.json     raw engine output
"""
import argparse
import calendar
import csv
import hashlib
import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(ROOT, "engine")
SCRIPTS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS)
import balance_core as bc

SKILL_VERSION = "1.2-free-en"
ENGINE_VERSION = "zhenyi-paipan v2.5.6 (MIT)"

# Approximate Gregorian date ranges for the 12 solar-term months (+/- 1 day); M11/M12 spill into next year
MONTH_RANGE = ["02-04~03-05", "03-06~04-04", "04-05~05-05", "05-06~06-05",
               "06-06~07-06", "07-07~08-07", "08-08~09-07", "09-08~10-07",
               "10-08~11-06", "11-07~12-06", "12-07~next 01-05", "next 01-06~02-03"]

TAG_EN = {"大胆尝试": "Bold Move", "小心求索": "Careful Step", "不急不躁": "Steady Pace"}
MONTH_NAMES = ["M1 Yin", "M2 Mao", "M3 Chen", "M4 Si", "M5 Wu", "M6 Wei",
               "M7 Shen", "M8 You", "M9 Xu", "M10 Hai", "M11 Zi", "M12 Chou"]
GAN_EN = dict(zip(bc.GAN, ["Jia", "Yi", "Bing", "Ding", "Wu", "Ji", "Geng", "Xin", "Ren", "Gui"]))
ZHI_EN = dict(zip(bc.ZHI, ["Zi", "Chou", "Yin", "Mao", "Chen", "Si",
                           "Wu", "Wei", "Shen", "You", "Xu", "Hai"]))


def gz_en(gz):
    return GAN_EN[gz[0]] + " " + ZHI_EN[gz[1]]


def add_ymd(d, years, months, days):
    y, m = d.year + years, d.month + months
    while m > 12:
        m -= 12
        y += 1
    while m < 1:
        m += 12
        y -= 1
    day = min(d.day, calendar.monthrange(y, m)[1])
    return date(y, m, day) + timedelta(days=days)


def call_engine(payload):
    proc = subprocess.run(
        ["node", os.path.join(ENGINE, "run_paipan.js")],
        input=json.dumps(payload, ensure_ascii=False),
        text=True, encoding="utf-8", capture_output=True, cwd=ENGINE, timeout=60,
    )
    if proc.returncode != 0:
        raise RuntimeError("Chart engine failed: " + proc.stderr.strip()[:600])
    return json.loads(proc.stdout)


def pillar_str(p):
    return p["heavenly_stem"] + p["earthly_branch"]


def dayun_range(pillars, start_year):
    return "%d–%d" % (start_year, start_year + 9)


def build_future(base, rows, start_year, count=1):
    """Next `count` years, full 12-month wave table with top/bottom tiers flagged."""
    TAG_EN = {"大胆尝试": "Bold Move", "小心求索": "Careful Step", "不急不躁": "Steady Pace"}
    out = []
    for y in range(start_year, start_year + count):
        ms = bc.monthly_rows_ext(base, rows, y)
        ups = sorted([x for x in ms if x["tag"] == "大胆尝试"], key=lambda x: -x["B"])
        downs = sorted([x for x in ms if x["tag"] == "小心求索"], key=lambda x: x["B"])
        up, dn = ups[0], downs[0]
        if up["dR"] > 0 and up["dP"] <= 0:
            up_txt = "counter-resources rebound without added pressure; advance key moves"
        elif up["dR"] > 0:
            up_txt = "conditional advance: resources and pressure both rise; keep buffer, go in steps"
        else:
            up_txt = "relatively open window; land what is already prepared rather than starting big"
        if dn["dC"] > 0 and dn["dR"] <= 0:
            dn_txt = "dominant force intensifies; protect cash flow, avoid leverage and head-on pushes"
        elif dn["dP"] >= 3:
            dn_txt = "external pressure elevated; postpone major decisions and limit exposure"
        else:
            dn_txt = "slow the tempo; settle and review before launching new initiatives"
        out.append({"year": y, "ganzhi": bc.year_ganzhi(y), "ganzhi_en": gz_en(bc.year_ganzhi(y)),
                    "up": [{"month": x["month"], "month_label": MONTH_NAMES[x["month"] - 1],
                            "ganzhi": x["ganzhi"], "B": x["B"]} for x in ups],
                    "down": [{"month": x["month"], "month_label": MONTH_NAMES[x["month"] - 1],
                              "ganzhi": x["ganzhi"], "B": x["B"]} for x in downs],
                    "months": [{"month": x["month"], "month_label": MONTH_NAMES[x["month"] - 1],
                                "ganzhi": x["ganzhi"], "B": x["B"], "tag": TAG_EN[x["tag"]],
                                "range": MONTH_RANGE[x["month"] - 1]} for x in ms],
                    "advice": "Bold Move: %s. Careful Step: %s." % (up_txt, dn_txt)})
    return out


def build_report(raw, payload, case_id, ts, orthodox_start, base, rows, future,
                 highlights, pressures, seal_sha):
    b, pr, dx, ss = raw["bazi"], raw["blind_judgment"]["presentation"], raw["da_yun"], raw["shi_shen"]
    pillars = {k: pillar_str(v) for k, v in b.items() if isinstance(v, dict)}
    four = " ".join(pillars[k] for k in ["year_pillar", "month_pillar", "day_pillar", "hour_pillar"])
    ten_gods = " / ".join(ss[k] for k in ["year_stem", "year_branch", "month_stem", "month_branch",
                                          "day_stem", "day_branch", "hour_stem", "hour_branch"])
    score = raw["wu_xing_score"]
    qy = raw.get("qiyun") or {}
    pr_ref = qy.get("precision_reference") or {}
    sname = payload.get("birth_region") or (" longitude %.2f E" % payload.get("longitude", 0))
    gender = "Male" if payload.get("gender", "male") in ("male", "Male", "M", "男") else "Female"
    C, R, P = base["C"], base["R"], base["P"]
    L = []
    A = L.append

    A("# BaZi Rhythm Compass — Structural Balance Report (Free Edition)")
    A("")
    A("> How to use: compare the **Bold Move**, **Careful Step** and **Steady Pace** years below")
    A("> against your own remembered history. Open `review.html` in the same folder to record")
    A("> a one-click confirmation or correct individual years.")
    A("")
    A("| Item | Value |")
    A("|---|---|")
    A("| Case ID | `%s` |" % case_id)
    A("| Generated | %s |" % ts)
    A("| Version | %s / %s |" % (SKILL_VERSION, ENGINE_VERSION))
    A("| Sex / birthplace convention | %s / %s |" % (gender, sname))
    A("| Gregorian birth date / clock time | %s %s |" % (raw.get("solar_date"), payload.get("birth_time")))
    A("| True solar time | %s |" % (raw.get("true_solar_time") or raw.get("solar_time") or "—"))
    A("| Sealed prediction sha256 | `%s` |" % seal_sha)
    A("")
    A("**Scope:** adult self-reflection and journaling aid only. Not fortune-telling and not")
    A("financial, medical, legal or relationship advice. No specific events, amounts or outcomes are predicted.")
    A("")

    A("## 1. Three-tier year list: Bold Move / Careful Step / Steady Pace")
    A("")
    A("Method: inside each 10-year luck pillar, years are ranked by the three-ledger balance")
    A("score `B = R / (C + 0.5P)`, where C = dominant force, R = day-master counter-resources,")
    A("P = side-branch pressure. The two highest distinct score tiers are **Bold Move**, the two")
    A("lowest **Careful Step**, the rest **Steady Pace** (ties included).")
    A("**These tiers indicate relative structural resistance as a pacing signal, not good/bad fortune.**")
    A("")
    A("### 1.1 At a glance")
    A("")
    A("- **Bold Move (%d)**: %s" % (len(highlights), ", ".join(str(x["year"]) for x in highlights) or "none (before luck-pillar start)"))
    A("- **Careful Step (%d)**: %s" % (len(pressures), ", ".join(str(x["year"]) for x in pressures) or "none (before luck-pillar start)"))
    A("- **Steady Pace**: all other past years — keep the existing rhythm, neither escalating nor pulling back hastily.")
    if not highlights and not pressures:
        A("- Note: no completed luck-pillar years yet; the 12-month wave chart below is still available.")
    A("")
    A("### 1.2 By luck pillar")
    A("")
    A("| Pillar | Years | Bold Move | Careful Step | Steady Pace |")
    A("|---|---|---|---|---|")
    dy_pillars = [d["pillar"] for d in dx]
    any_row = False
    for i in range((len(rows) + 9) // 10):
        full = rows[i * 10:(i + 1) * 10]
        chunk = [r for r in full if r["year"] < datetime.now().year]
        if not chunk:
            continue
        any_row = True
        p = dy_pillars[i] if i < len(dy_pillars) else "—"
        running = " (in progress)" if len(chunk) < len(full) else ""
        hi = ", ".join(str(x["year"]) for x in chunk if TAG_EN[x["tag"]] == "Bold Move") or "—"
        lo = ", ".join(str(x["year"]) for x in chunk if TAG_EN[x["tag"]] == "Careful Step") or "—"
        mid = ", ".join(str(x["year"]) for x in chunk if TAG_EN[x["tag"]] == "Steady Pace") or "—"
        A("| %s%s | %d–%d | %s | %s | %s |" % (p, running, full[0]["year"], full[-1]["year"], hi, lo, mid))
    if not any_row:
        A("| — | — | no completed years yet (before luck-pillar start) | — | — |")
    A("")

    A("## 2. Next year's 12-month wave chart (solar-term months)")
    A("")
    A("The same formula extended to all 12 solar-term months (`M1 Yin` begins around Feb 4),")
    A("showing the **complete 12-month wave** with approximate Gregorian date ranges")
    A("(+/- 1 day depending on exact solar-term handover). The two highest distinct score tiers")
    A("are **Bold Move**, the two lowest **Careful Step**, the rest **Steady Pace** (ties included).")
    A("**Monthly figures are a same-formula extrapolation, not yet calibrated against monthly")
    A("feedback. Free Edition opens next year's 12 months only; see the Full Edition for")
    A("5/10-year monthly outlooks, structural typing, remedy routes and annual reconciliation.**")
    A("")
    for f in future:
        A("### %s %s — 12-month wave chart" % (f["year"], f["ganzhi_en"]))
        A("")
        A("| Solar month | GanZhi | Approx. Gregorian range | Tier | B |")
        A("|---|---|---|---|---|")
        for m in f["months"]:
            A("| %s | %s | %s | %s | %.4f |" % (
                m["month_label"], m["ganzhi"], m["range"], m["tag"], m["B"]))
        A("")
        A("> Pacing note: %s" % f["advice"])
        A("")

    A("## 3. How to leave feedback")
    A("")
    A("Open **`review.html`** in the same folder (browser, no internet required):")
    A("")
    A("1. Compare the year list in Section 1 with your own recollection;")
    A("2. All matches → click **Looks right**;")
    A("3. Some years off → click **Some years are off**, untick the incorrect years, add missed")
    A("   years, and optionally leave a one-line note;")
    A("4. Click **Download JSON** or **Copy feedback**, and keep the file for reconciliation")
    A("   against `footprint.json` using the Case ID.")
    A("")
    A("Without a browser, fill `feedback_form.md` and run")
    A("`python scripts/collect_feedback.py <form path>` to export anonymous JSON.")
    A("Feedback contains no name, birth date or birthplace.")
    A("")

    A("## 4. Chart foundation (reference)")
    A("")
    A("### 4.1 Four Pillars and Ten Gods")
    A("")
    A("| Pillar | GanZhi | Stem Ten God | Branch Ten God | Hidden Stems | Na-Yin | Void |")
    A("|---|---|---|---|---|---|---|")
    pos = [("Year", "year_pillar", "year_stem", "year_branch", "year"),
           ("Month", "month_pillar", "month_stem", "month_branch", "month"),
           ("Day", "day_pillar", "day_stem", "day_branch", "day"),
           ("Hour", "hour_pillar", "hour_stem", "hour_branch", "hour")]
    for label, pk, sk, bk, hk in pos:
        hide = "、".join("%s(%s·%s)" % (x["stem"], x["label"], x["shi_shen"])
                        for x in raw["hidden_stems"].get(hk, []))
        A("| %s | %s | %s | %s | %s | %s | %s |" % (
            label, pillar_str(b[pk]), ss[sk], ss[bk], hide,
            raw["nayin"].get(hk, "—"), raw["kong_wang"].get(hk, "—")))
    A("")
    A("- %s; Fetal Origin: %s; Life Palace: %s; Twelve Growth Stages: %s" % (
        raw["day_master"]["description"], raw.get("taiyuan", "—"), raw.get("minggong", "—"),
        " ".join("%s %s" % (k, v) for k, v in (raw.get("xing_yun") or {}).items())))
    A("- GanZhi sequence: %s" % four)
    A("- Ten Gods sequence: %s" % ten_gods)
    shensha = raw.get("shen_sha_full") or []
    if shensha:
        names = []
        for s in shensha:
            if s.get("name") and s["name"] not in names:
                names.append(s["name"])
        A("- Shen Sha (%d unique, first %d shown; full list in `raw_paipan.json`): %s" % (
            len(names), min(20, len(names)), "、".join(names[:20])))
    A("")
    A("### 4.2 Luck-pillar start conventions (shown side by side, not merged)")
    A("")
    A("| Convention | Starting age | First luck-pillar year | Note |")
    A("|---|---|---|---|")
    A("| Zhenyi Blind-School nominal age + Na-Yin handover | %s (nominal) | %s | %s; %s days from solar term |" % (
        qy.get("year", "—"), dx[0]["start_year"] if dx else "—",
        qy.get("method", "—"), qy.get("source_days", "—")))
    A("| Orthodox exact-age conversion | %s y %s m %s d | %s | Year list uses this convention |" % (
        pr_ref.get("year", "—"), pr_ref.get("month", "—"), pr_ref.get("day", "—"), orthodox_start))
    A("")
    A("### 4.3 Structure diagnosis")
    A("")
    A("- Engine primary line: **%s** (%s · %s · %s · %s)" % (
        pr.get("title"), pr.get("structure_level_label"), pr.get("completion_label"),
        pr.get("efficiency_label"), pr.get("zheng_fan_label")))
    A("- Engine summary: %s" % (pr.get("summary") or "—"))
    A("- Three-ledger baseline: C dominant force %s = **%.2f**; R counter-resources %s = **%.2f**; "
      "P side pressure %s = **%.2f**; B0 = **%.4f**" % (
          "、".join(sorted(C)), base["C0"], "、".join(sorted(R)), base["R0"],
          "、".join(sorted(P)), base["P0"], base["B0"]))
    A("- Computation mode: **%s** (C source: %s)%s" % (
        base["mode"], base["basis"],
        " — generalized v0.2 baseline from structured engine nodes; not yet calibrated by back-test"
        if base["mode"] == "v0.2-generalized" else " — matches the sealed v0.1-g yearly model"))
    if base["overlap"]:
        A("- **Overlap note**: %s belongs to both C and R (the day-master element is inside the")
        A("  dominant force); both ledgers count it. Read within-chart relative ranking, not summed scores.")
        A("  Elements: %s" % "、".join(base["overlap"]))
    A("- Raw Five-Phase scores: %s" % "；".join("%s %.1f" % (w, score[w]) for w in bc.WX))
    A("")

    A("## 5. Method, provenance and boundaries")
    A("")
    A("- Four Pillars, true solar time, solar terms, luck-pillar start, Ten Gods, Shen Sha,")
    A("  Blind-School structure work and Five-Phase scores come from the open-source Zhenyi")
    A("  engine (**factual layer**); C/R/P split and yearly/monthly balance scores are this")
    A("  model's deterministic calculation (**inference layer**), labeled separately.")
    A("- No 'Useful God / Harmful God' labels; B0 is not a life score.")
    A("- Absolute B values are not comparable across charts; only relative deviation from a")
    A("  chart's own baseline and within-chart ordering are meaningful.")
    A("- Element increment attribution priority: C > R > P; in overlap cases C takes priority.")
    A("- For adult reflection and journaling only. Not a substitute for professional advice.")
    A("")
    return "\n".join(L)


def build_feedback_form(case_id, highlights, pressures):
    return "\n".join([
        "# Anonymous feedback (do not enter birth data)",
        "",
        "Case ID: `%s`" % case_id,
        "",
        "**1. Overall verdict** (check one): [ ] Looks right  [ ] Some years are off",
        "",
        "**2. Bold Move years**: %s" % ", ".join(str(x["year"]) for x in highlights),
        "",
        "**3. Careful Step years**: %s" % ", ".join(str(x["year"]) for x in pressures),
        "",
        "**4. Corrections** (used to recalibrate the model):",
        "",
        "| Type | Gregorian years (space or comma separated; may be blank) |",
        "|---|---|",
        "| Listed as Bold Move but does not fit |  |",
        "| Listed as Careful Step but does not fit |  |",
        "| Missing — should be Bold Move |  |",
        "| Missing — should be Careful Step |  |",
        "",
        "**5. One-line note** (optional; no private details needed):",
        "",
        "Save, then run `python scripts/collect_feedback.py <this file>` to export anonymous JSON.",
        "",
    ])


def build_review_html(case_id, ts, highlights, pressures, neutral, future, seal_sha):
    path = os.path.join(SCRIPTS, "review_template.html")
    tpl = open(path, encoding="utf-8").read()
    data = {"case_id": case_id, "ts": ts, "version": SKILL_VERSION, "seal_sha256": seal_sha,
            "highlights": highlights, "pressures": pressures, "neutral": neutral, "future": future}
    return (tpl.replace("__CASE_ID__", case_id)
               .replace("__TS__", ts)
               .replace("__VERSION__", SKILL_VERSION)
               .replace("__HI_N__", str(len(highlights)))
               .replace("__LO_N__", str(len(pressures)))
               .replace("__MID_N__", str(len(data["neutral"])))
               .replace("__DATA_JSON__", json.dumps(data, ensure_ascii=False)))


def main():
    ap = argparse.ArgumentParser(description="Free Edition: three-tier year list + feedback + next-12-months outlook")
    ap.add_argument("--birthday", required=True, help="Gregorian birth date YYYY-MM-DD")
    ap.add_argument("--time", required=True, help="Clock birth time HH:MM")
    ap.add_argument("--gender", required=True, choices=["male", "female", "M", "F", "Male", "Female"])
    ap.add_argument("--longitude", type=float, required=True, help="East longitude of birthplace (required)")
    ap.add_argument("--region", default="", help="Birthplace name (optional)")
    ap.add_argument("--out", default=os.path.join(ROOT, "output"))
    args = ap.parse_args()

    payload = {
        "gender": args.gender, "birthday": args.birthday, "birth_time": args.time,
        "longitude": args.longitude, "use_true_solar_time": True,
    }
    if args.region:
        payload["birth_region"] = args.region
    res = call_engine(payload)
    if not res.get("ok"):
        raise RuntimeError("Chart calculation failed: " + str(res))
    raw = res["data"]

    canon = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    case_id = hashlib.sha256(canon.encode("utf-8")).hexdigest()[:12]
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    outdir = os.path.join(args.out, "%s_%s" % (case_id, stamp))

    qy = raw.get("qiyun") or {}
    ref = qy.get("precision_reference") or {}
    d0 = date.fromisoformat(raw["solar_date"])
    orthodox_start = add_ymd(d0, int(ref.get("year", 0)), int(ref.get("month", 0)), int(ref.get("day", 0))).year
    pillars = [d["pillar"] for d in raw["da_yun"]]

    try:
        base = bc.baseline(raw)
    except ValueError as e:
        raise RuntimeError("Structure parse failed: " + str(e))
    os.makedirs(outdir, exist_ok=True)
    rows = bc.yearly_rows(base, orthodox_start, pillars, count=120)
    cur_year = datetime.now().year
    past = [r for r in rows if r["year"] < cur_year]

    def pack(r):
        return {"year": r["year"], "ganzhi": r["ganzhi"], "ganzhi_en": gz_en(r["ganzhi"]),
                "dayun": r["dayun"],
                "range": dayun_range(pillars, orthodox_start + 10 * (r["dayun_index"] - 1)),
                "B": r["B"]}

    highlights = [pack(r) for r in past if TAG_EN[r["tag"]] == "Bold Move"]
    pressures = [pack(r) for r in past if TAG_EN[r["tag"]] == "Careful Step"]
    neutral = [pack(r) for r in past if TAG_EN[r["tag"]] == "Steady Pace"]
    future = build_future(base, rows, cur_year + 1, 1)

    seal_payload = {"case_id": case_id, "version": SKILL_VERSION,
                    "model_mode": base["mode"], "c_basis": base["basis"],
                    "structure": base["title"], "baseline": {k: base[k] for k in ["C0", "R0", "P0", "B0"]},
                    "sets": {"C": sorted(base["C"]), "R": sorted(base["R"]), "P": sorted(base["P"]),
                             "overlap": base["overlap"]},
                    "delta_table": base["D"], "weights": {"W_GAN": bc.W_GAN, "W_ZHI": bc.W_ZHI},
                    "dayun_calendar": {"start_year": orthodox_start, "pillars": pillars},
                    "highlights": [x["year"] for x in highlights],
                    "pressures": [x["year"] for x in pressures],
                    "future": future}
    seal_sha = hashlib.sha256(json.dumps(seal_payload, ensure_ascii=False, sort_keys=True, indent=1).encode("utf-8")).hexdigest()

    report = build_report(raw, payload, case_id, ts, orthodox_start, base, rows, future,
                          highlights, pressures, seal_sha)
    with open(os.path.join(outdir, "report.md"), "w", encoding="utf-8") as f:
        f.write(report)
    with open(os.path.join(outdir, "review.html"), "w", encoding="utf-8") as f:
        f.write(build_review_html(case_id, ts, highlights, pressures, neutral, future, seal_sha))
    with open(os.path.join(outdir, "feedback_form.md"), "w", encoding="utf-8") as f:
        f.write(build_feedback_form(case_id, highlights, pressures))
    with open(os.path.join(outdir, "raw_paipan.json"), "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False, indent=1)
    with open(os.path.join(outdir, "yearly.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    pr = raw["blind_judgment"]["presentation"]
    footprint = {
        "case_id": case_id, "created_at": ts, "skill_version": SKILL_VERSION,
        "engine_version": ENGINE_VERSION,
        "report_sha256": hashlib.sha256(report.encode("utf-8")).hexdigest(),
        "prediction_seal_sha256": seal_sha,
        "model_mode": base["mode"], "c_basis": base["basis"],
        "structure_title": pr.get("title"), "structure_level": pr.get("structure_level_label"),
        "zheng_fan_label": pr.get("zheng_fan_label"),
        "baseline": {"C": sorted(base["C"]), "R": sorted(base["R"]), "P": sorted(base["P"]),
                     "overlap": base["overlap"], "B0": base["B0"]},
        "orthodox_start_year": orthodox_start, "dayun_pillars": pillars,
        "highlights": [x["year"] for x in highlights],
        "pressures": [x["year"] for x in pressures],
        "privacy": "This footprint contains no name, birth date, birthplace or raw input.",
    }
    with open(os.path.join(outdir, "footprint.json"), "w", encoding="utf-8") as f:
        json.dump(footprint, f, ensure_ascii=False, indent=1)

    print("OUTDIR=" + outdir)
    print("CASE_ID=" + case_id)
    print("FOUR_PILLARS=" + " ".join(pillar_str(raw["bazi"][k]) for k in
          ["year_pillar", "month_pillar", "day_pillar", "hour_pillar"]))
    print("STRUCTURE=" + str(pr.get("title")) + " / " + str(pr.get("structure_level_label")))
    print("B0=" + str(base["B0"]))
    print("MODEL_MODE=" + base["mode"] + " BASIS=" + base["basis"])
    print("ORTHODOX_START=" + str(orthodox_start))
    print("BOLD_MOVE=" + ", ".join(str(x["year"]) for x in highlights))
    print("CAREFUL_STEP=" + ", ".join(str(x["year"]) for x in pressures))
    print("SEAL_SHA256=" + seal_sha)


if __name__ == "__main__":
    main()

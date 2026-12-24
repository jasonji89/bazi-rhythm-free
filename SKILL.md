---
name: bazi-rhythm-free
description: "Come play with it — see the turning points of your life before this year at a glance and put the model to the test. If it is wrong, tear it apart and tell us which years missed; if it holds up, scroll on to next year's 12-month wave chart. A deterministic Five-Phase structural balance calendar for BaZi / Four Pillars of Destiny (Free Edition): given Gregorian birth date, clock time, sex and birthplace longitude, it lists past years as \"Bold Move\", \"Careful Step\" or \"Steady Pace\", adds a 12-month wave outlook for next year, and generates an interactive self-check page with one-click \"Looks right\" or a year-correction form. Computed entirely offline with the open-source Zhenyi chart engine; birth data never leaves the machine. For adult self-reflection and journaling only, not fortune-telling and not financial, medical, legal or relationship advice."
license: MIT
---

# BaZi Rhythm Compass — Free Edition v1.2

> Come play with it: see the turning points of your life before this year at a glance, and put the model to the test. If it is wrong, tear it apart and tell us which years missed. If it holds up, scroll on to next year's 12-month wave chart.

## What it does

A transparent, offline tool for comparing a Five-Phase structural balance model against your own remembered history. It prints the three action-rhythm tiers directly instead of handing you a ratio to interpret:

1. **Year-by-year tier list (past years)** — within each 10-year luck pillar, the two highest balance-score tiers are labeled **Bold Move**, the two lowest **Careful Step**, and the rest **Steady Pace** (ties included).
2. **Next year's 12-month wave chart** — the same formula extended to all 12 solar-term months with GanZhi, approximate Gregorian date ranges and B scores, flagging the relative high and low tiers with short pacing notes. *Free Edition covers next year's 12 months only; 5/10-year monthly outlooks, structural typing, remedy mapping and annual reconciliation belong to the Full Edition.*
3. **Interactive `review.html`** — a single self-contained local page with zero external requests. Click **Looks right** to record an anonymous confirmation, or **Some years are off** to untick misclassified years, add missed years and leave a one-line note. Exports a copyable/downloadable anonymous feedback JSON.
4. **Chart foundation** — Four Pillars, Ten Gods, hidden stems, Na-Yin, Void, Shen Sha, true solar time, both the Zhenyi Blind-School and orthodox luck-pillar start conventions side by side, 12 luck pillars, and the engine's primary structure line plus the three-ledger baseline.

## Run it

```bash
python scripts/free_report.py \
  --birthday YYYY-MM-DD --time HH:MM --gender male|female \
  --longitude <east longitude of birthplace> --region <birthplace> \
  --out ./output
```

No internet, no third-party Python packages, no daemon (Node 20+ and Python 3 only). `--longitude` is required and must match the birthplace. Chart calculation is performed locally by the bundled open-source Zhenyi engine; no birth data is transmitted.

## Output files

Under `<out>/<case_id>_<YYYYMMDD_HHMMSS>/`:

| File | Contents |
|---|---|
| `review.html` | Interactive self-check and feedback page (primary deliverable; open directly in a browser) |
| `report.md` | Plain-text report: three-tier year lists, 12-month outlook for next year, chart foundation |
| `feedback_form.md` | Same feedback form in Markdown (for non-browser use) |
| `yearly.csv` | Year-by-year three-ledger figures |
| `footprint.json` | Anonymous footprint (case ID, structure label, sha256 of the sealed prediction list — **no birth data**) |
| `raw_paipan.json` | Complete raw chart output from the engine |

## Feedback and local aggregation

```bash
python scripts/collect_feedback.py <feedback_form.md>   # Markdown form -> anonymous JSON
python scripts/merge_feedback.py <output root>          # aggregate feedback_*.json -> feedback_pool.json
```

Exports from `review.html` and `collect_feedback.py` share one schema and are deduplicated by `case_id` in `merge_feedback.py`. Aggregation is local only; nothing is uploaded.

## Model and provenance

- Four Pillars, true solar time, solar terms, luck-pillar start, Ten Gods, Shen Sha, Blind-School structure work and Five-Phase scores: **open-source Zhenyi chart engine, factual layer** (MIT, `ZHENYI-ORG/Mingli-AI`).
- C (dominantforce) / R (day-master counter-resources) / P (side-branch pressure), `B = R / (C + 0.5P)`, yearly and monthly balance scores: **this model's deterministic calculation**, labeled separately from engine output.
- C/R/P use two explicitly labeled modes: **`v0.1-g-formation`** (primary title contains an explicit `<element> chengshi`; identical to the sealed yearly results) and **`v0.2-generalized`** (all other primary lines; C is derived in order from the engine's `book_party_projection.partyId`, `qishi_label`, `actor/bridge` node labels, then Five-Phase scores; R remains day-master plus its generating element; P is the remainder). Both share the same `B = R/(C+0.5P)` formula and generic generation/control increment table, stem weight 1.0, branch weight 1.2, attribution priority C > R > P. Overlaps are flagged explicitly and interpreted by within-chart ranking.
- The year list uses the orthodox age-based luck-pillar start, shown alongside the engine's Blind-School nominal-age start; the two are never merged. **B values are comparable only within one chart**, never across charts as a life score.

## Scope and boundaries

- **Bold Move / Careful Step / Steady Pace** describe relative structural resistance and counter-resource availability as a *pacing* signal, not a verdict of good or bad fortune. The tool does not predict specific events, amounts, marriage, health or timing of incidents.
- No "Useful God / Harmful God" labeling; B is not an overall life score.
- `v0.2-generalized` is a generalization baseline for non-formation charts and **has not yet been calibrated against back-filled blind tests**; do not cite hit rates from the sealed v0.1-g charts as evidence for it.
- Feedback is voluntary, anonymous and minimal: no names, contact details or personal histories are collected.
- Intended for adults, for reflection, journaling and model calibration only. Not a substitute for professional financial, medical, legal or mental-health advice.

## License

Bundled chart engine: `ZHENYI-ORG/Mingli-AI` (MIT License); no 55 GB model weights or proprietary training data included. This Skill's own files are provided under MIT. See `LICENSE`.

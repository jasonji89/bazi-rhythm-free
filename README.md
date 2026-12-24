# BaZi Rhythm Compass · Free Edition

[![skills.sh](https://skills.sh/b/jasonji89/bazi-rhythm-free)](https://skills.sh/jasonji89/bazi-rhythm-free)

> Come play with it: see the turning points of your life **before this year** at a glance and put the model to the test.
> If it is wrong, tear it apart in an Issue. If it holds up, scroll on to next year's 12-month wave chart.

A fully offline, deterministic Five-Phase structural balance calendar for BaZi / Four Pillars of Destiny,
built on the open-source [ZHENYI-ORG/Mingli-AI](https://github.com/ZHENYI-ORG/Mingli-AI) chart engine (MIT).

Instead of handing you an unreadable ratio, it prints past years in three plain tiers so you can check
them against your own memory:

- **Bold Move** — low structural drag, plenty of counter-resource
- **Careful Step** — high structural drag, thin counter-resource
- **Steady Pace** — in between

Plus a **12-month wave chart** for next year (solar-term months with GanZhi, approximate Gregorian dates,
tier and B score), and a fully local interactive self-check page `review.html` with one-click
"Looks right" or a year-correction form.

> The three tiers describe a *relative* ranking of structural balance only — not fortune, wealth,
> or specific events.

## Install

### Option 1 — Agent Skills CLI (recommended)

```bash
npx skills add jasonji89/bazi-rhythm-free
```

Then invoke it from Claude Code, Codex, Cursor, WorkBuddy or any Agent Skills host.

### Option 2 — Manual

```bash
git clone https://github.com/jasonji89/bazi-rhythm-free
cd bazi-rhythm-free
python scripts/free_report.py \
  --birthday 1992-11-02 --time 16:20 --gender female \
  --longitude 113.26 --region "Guangzhou, China" --out ./output
```

Open `./output/<case_id>_<timestamp>/review.html` in a browser.

**Requirements**: Python 3 + Node.js 20+. No pip packages. Zero network access at runtime.

## What you get

| File | Purpose |
|---|---|
| `review.html` | Interactive self-check page: tier lists, 12 month cards, one-click feedback, anonymous JSON export (inline only, no external requests) |
| `report.md` | Text report: tier lists, by-luck-pillar breakdown, next-year 12-month wave chart, chart foundation (Four Pillars, Ten Gods, luck start, structure line) |
| `feedback_form.md` | Markdown feedback form (fill offline, convert with `collect_feedback.py`) |
| `yearly.csv` | Year-by-year three-ledger figures and balance score B |
| `footprint.json` | Anonymous footprint: case_id, version, seal hash (no birth data) |
| `seal.json` / `raw_paipan.json` | Sealed prediction list and raw chart output |

## How the three ledgers work

- `C` = dominant force (the element the structure gathers), `R` = day-master plus its generating resource, `P` = side pressure
- Balance `B = R / (C + 0.5P)`; yearly increments come from a generic generation/control table for the year pillar and luck pillar (stem 1.0, branch 1.2)
- Within each 10-year luck pillar: the two highest score tiers are **Bold Move**, the two lowest **Careful Step** (ties included)
- The computation mode is labeled in the report: `v0.1-g-formation` (primary line contains an explicit `<element> chengshi`) and `v0.2-generalized` (all other lines; C derived from structured engine nodes)
- Monthly figures are the same formula extrapolated to the 12 solar-term months — **not yet calibrated against monthly feedback**

## Feedback (the most valuable part)

1. **Open an Issue**: [New Issue](https://github.com/jasonji89/bazi-rhythm-free/issues/new/choose) → "Result check",
   fill in the years; **please do not include your birth date, time or real name**.
2. **Anonymous JSON**: click "Looks right" or "Some years are off" in `review.html`, download the JSON and attach it to the Issue.

Feedback is used only to calibrate the model; no identity data is collected.

## Privacy

Birth data is used only locally to compute the chart. `footprint.json` and feedback exports contain an
anonymous `case_id`, `prediction_seal_sha256`, tier lists and user-entered notes only. No network calls.

## Scope & disclaimer

For adult self-reflection and journaling only. Not fortune-telling, and not financial, medical, legal or
relationship advice. Monthly figures are a same-formula extrapolation and are not yet calibrated.
**The Free Edition opens next year's 12 months only**; 5/10-year monthly outlooks, structural typing,
remedy routes and annual reconciliation belong to a separately published Full Edition and are not in this package.

## Attribution & license

- Chart engine: [ZHENYI-ORG/Mingli-AI](https://github.com/ZHENYI-ORG/Mingli-AI) (MIT; bundled compiled output with attribution)
- This package: MIT, see [LICENSE](LICENSE)

## Version

Current **v1.2** (2026-12-24). See [CHANGELOG.md](CHANGELOG.md).

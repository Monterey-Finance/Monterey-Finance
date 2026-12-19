# CONTEXT: Monterey Finance

**Last verified against code:** 2026-12-18 (after the ops cleanup on top of `6d1d37dc`)

Read this first in any new conversation about the project. It covers what Monterey Finance is, why it exists, how it got here, and how the codebase is organised. For how the book runs, what is live, what is broken and what comes next, read [FUND.md](FUND.md).

| Question | Where |
| --- | --- |
| Why does this exist, and how is the code organised? | This file |
| What is running, how, and what is broken? | [FUND.md](FUND.md) |
| What are we building, month by month? | [ROADMAP-2027.md](ROADMAP-2027.md) |
| Exact function signatures and spec keys | [docs/fund.md](docs/fund.md) |
| What the tests check, when they run, how to run them | [docs/testing.md](docs/testing.md) |
| How to add a feature, from question to live book | [docs/workflow.md](docs/workflow.md) |
| How to write a research notebook | [Research/pipeline.md](Research/pipeline.md) |
| Frozen kill rules and the papers 07–15 decisions | [Research/book-construction-status.md](Research/book-construction-status.md) |
| Planned product UI (not built) | [PRD](Backend%20%26%20Operations/PRD.md), [DESIGN](Backend%20%26%20Operations/DESIGN.md) |

If a document and the code disagree, the code wins. Fix the document.

---

## 1. What this is

Monterey Finance is a personal project: a rule-based system that picks, sizes and trades a portfolio of Shariah-compliant US stocks. It currently runs on paper money only.

**The owner's goal.** Develop it over a long period, then run it with personal capital to build long-term wealth, with every trade inside Shariah rules.

**Not in scope today:** live capital, outside investors, a legal entity, or a marketed track record.

### Names to use

| Term | Meaning here |
| --- | --- |
| **Monterey Finance** | The firm: the name, the research, the software and the operation |
| **The book** | The portfolio the rules produce. The live one is `fcf-sma-v2-baseline` |
| **Shadow fund / paper fund** | The book running daily on a paper account |

Nothing here is legally a fund or a firm yet. "Fund" in the code means the paper portfolio.

---

## 2. Principles

1. **Halal first.** Shariah screens are hard constraints. No return justifies breaking one.
2. **Long-only and unleveraged.** No shorting, margin, interest-bearing products or derivatives.
3. **Consistent profit, ahead of SPUS.** The target is to beat SPUS, the Halal large-cap ETF, after costs and in most 12-month periods, without a worse maximum fall. Calmar (yearly growth ÷ worst fall) and drawdown remain the risk checks. Owner's decision, 2026-12-15; it replaces the older "steady growth, not beating SPUS" wording in other documents.
4. **Honest tests.** Use only data known on the date. A signal at today's close trades at the next open. Costs, dividends and purification are charged.
5. **One engine.** Live runs, replays and notebooks all step through `monterey.sim`. Never add a second backtester.
6. **Rules are versioned.** A book is a YAML file with a hash. Same hash means same rules.
7. **Change one layer at a time**, score it against v2, and kill it if it fails a frozen rule.

### How success is measured

The owner set two measures on 2026-12-15: how much working infrastructure gets built, and how consistently the book profits, ahead of SPUS if possible. Both scoreboards and their numeric targets are in [ROADMAP-2027.md](ROADMAP-2027.md#how-success-is-measured).

The gap is large: v2 trailed SPUS, and no tested variant has beaten SPUS on total return. Until one does, the case for running this with real money instead of holding SPUS is not made.

---

## 3. The big idea

Every book is seven decisions. Each is one section of a YAML spec and one layer of code, so one can be swapped without touching the rest.

| # | Layer | Question it answers | Code in `monterey/layers/` |
| --- | --- | --- | --- |
| 1 | Universe | Who is in the S&P 500 on this date? | `universe.py` |
| 2 | Screen | Which of those are Halal? | `screen.py` |
| 3 | Signal ("brain") | Which of those do we want? | `signals/` |
| 4 | Construction | How big is each position? | `construction.py` |
| 5 | Overlay | How much of the money is invested at all? | `overlay.py` |
| 6 | Execution | Which orders get us there, and how do they fill? | `execution.py` |
| 7 | Accounting | Dividends in; costs and purification out | `accounting.py` |

The layers are the recipe. The simulator is the kitchen that cooks it each trading day and writes a **ledger**. Ops, the desk and the notebooks work from that ledger.

```text
yfinance + SEC EDGAR
   │
halalquant (separate repo)     prices, filings, Shariah ratios, index membership
   │
monterey/data                  loads facts once, freezes a hashed snapshot
   │
books/*.yaml ─► monterey/layers ─► monterey/sim     one engine, one day at a time
                                      │
                         ledgers/<book>/<spec hash>/
                                      │
                 ┌────────────────────┼────────────────────┐
                ops                  desk           Research notebooks
        daily paper operation   terminal viewer   experiments scored vs v2
```

---

## 4. Codebase map

| Path | What it is | Status |
| --- | --- | --- |
| `books/` | Book specs. v2 is live, v1 is frozen | Active |
| `monterey/spec.py` | Loads, validates and hashes a spec. `DEFAULTS` lists every allowed key | Active |
| `monterey/data/` | `ResearchData`: membership, prices, ratios, filings, snapshots | Active |
| `monterey/layers/` | The seven layers | Active |
| `monterey/sim/engine.py` | The one simulator | Active |
| `monterey/ledger.py` | The table layout every run writes | Active |
| `monterey/diagnostics/` | Performance, attribution, exposure and compliance reports | Active |
| `monterey/research.py`, `sprints.py` | Notebook helpers; sprints 16–20; kill-rule scoring | Active |
| `monterey/legacy/` | Old selectors, used only by research brains and papers 01–15. The live path never loads it | Frozen |
| `ops/fund.py` | The production loop: `daily_run`, `run_live_session`, `replay_book` | Active |
| `ops/data.py`, `account.py`, `audit.py`, `live_rules.py`, `paths.py` | Session dates and data refresh, paper account, audit log, live spec, paths | Active |
| `ops/ruleset.py`, `health.py`, `cli.py` | Rules overlays, risk figures for the desk, `python -m ops` | Active |
| `ops/state/` | Paper account, audit log, NAV mirror | Active |
| `desk/` | Read-only terminal UI: `python -m desk` | Active |
| `Research/papers/` | One folder per study | Active |
| `Research/sleeves/` | Shim so papers 01–15 still open | Frozen |
| `ledgers/` | Official results, plus gitignored `experiments/` | Active |
| `.github/workflows/main.yml` | Weekday automation | Active, see FUND.md |

**Sister repo:** [`halalquant`](https://github.com/regional-specter/halalquant), pinned at v0.4.1. It owns data and Shariah facts. This repo owns strategy, simulation and operations. Locally it sits at `../halalquant`.

**Where new behaviour goes:** production goes through `ops/fund.py` into `monterey/sim`. `ops/` only schedules and records; it makes no trading decisions. New behaviour belongs in `monterey/layers/`, or in the engine when it depends on cash, holdings or NAV.

---

## 5. Development so far

| When (2026) | What happened |
| --- | --- |
| June–July | Started as a market terminal and HTML parser; first PRD |
| August | Became a research lab. Papers 01–03: cash-flow quality, ROIC, financial distress |
| Early–mid Sept | Papers 04–06: dual momentum, high beta, earnings surprise |
| Late Sept | Papers 07–15 fixed the book design. Shadow fund, desk and GitHub automation built |
| 1 October | **Foundation rebuild.** An audit of v1 found look-ahead in the research switch, no sector screen in ops, dividends and costs not applied, and survivorship bias. The `monterey/` package and v2 replaced it |
| Oct–3 Nov | Papers 16–26 run against v2 |
| Nov–Dec | Documentation and Archify architecture reviews. No strategy change |
| 19 Dec | Safety halt wired into the daily job (`ops/safety.py`, `ops halt status/clear`). Tests run on every push (`.github/workflows/tests.yml`) |
| 18 Dec | New live brain: `fcf_quality` and construction run on the layers alone, with no `legacy` code. Replay identical to v2 on every table |
| 18 Dec | Ops cleanup: removed the pre-October session path (23 `ops` modules, their tests, `ops/runs/`) and tracked junk files. Recoverable from commit `6d1d37dc` |

### What the research settled

- **One quality list beats a mix.** Blending the factor strategies mostly held the same large tech names (07, 13).
- **A 10% cap per stock** reduces concentration without flattening the engine (08).
- **Sell failed names at the next open**, and donate impure dividends on the ex-date (10, 11).
- **Papers 07–15 drawdown figures are too good.** The old engine's market switch had a one-day look-ahead. Do not quote the roughly −9% drawdown as achievable; on v2 it is about −25%.
- **Stricter stock picking did not help** (19, 24). Neither did sector limits or floors (20, 25).
- **The promising levers are the market switch and idle cash** (16, 21, 23). Scores are in [FUND.md](FUND.md#6-research-queue).

---

## 6. Shariah rules as coded

| Rule | Implementation |
| --- | --- |
| Banned activities | Alcohol, tobacco, gambling, pork, weapons, defense, adult entertainment, conventional banking and insurance, interest-based finance |
| Debt | Under 30% of 24-month average market cap |
| Cash + interest-bearing securities | Under 30% |
| Receivables + liquid assets | Under 70% |
| Failed 10-Q / 10-K | Sell at the next open |
| Impure dividend income | Deducted on the ex-date (a paper entry, no charity payment) |

**Gaps to close before real money:**

- No scholar or Shariah board has reviewed any of this.
- No limit on the share of a company's revenue that is impermissible. `impure_ratio` is used for purification only, not for screening.
- `impure_ratio` is missing for about 55% of metric rows. A missing ratio means nothing is donated, so recorded purification is probably too low.
- The "financials" label passes. The book holds names such as MA, SPGI, CME and ICE. Paper 27 is meant to justify or remove them.
- No halal vehicle has been chosen for idle cash. It earns 0% in the model.

---

## 7. Working agreements

**For any assistant or contributor**

1. Read this file and FUND.md before proposing changes.
2. Never edit `books/fcf-sma-v2-baseline.yaml` to try something. Use `BookSpec.replace` with a new `id`.
3. Score against v2 (`6ca86844209e`), never v1.
4. Never loosen a Shariah screen to improve results.
5. A new rule needs a key in `DEFAULTS`, the layer that reads it, and a unit test.
6. Report weak results plainly. Say which window and which engine a number came from.
7. This repository is **public**. Keep secrets, personal finances and anything marked internal out of it, including `Research/diagnostics/`.

**Keeping these files current**

| When this happens | Update |
| --- | --- |
| Goal, principle, architecture or Shariah rule changes | CONTEXT.md |
| Live book, pipeline, known issue or research result changes | FUND.md |
| A function or spec key changes | `docs/fund.md` |
| A test is added, removed or renamed | `docs/testing.md` |

Change the "Last verified" date only after checking the code. Replace outdated text instead of appending to it.

---

## 8. Decisions waiting on the owner

1. Confirm or change the numeric targets in ROADMAP-2027.md.
2. Which halal vehicle holds idle cash?
3. Who reviews the Shariah rules, and when?
4. What must be true before real money goes in? A starting proposal is in [FUND.md](FUND.md#8-before-real-money).

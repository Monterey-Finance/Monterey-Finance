# FUND: operations and pipeline

**Last verified against code and CI logs:** 2026-12-17 (commit `5660280b`)

How the paper book runs, its current state, and what is being worked on. For goals, principles and the code map, read [CONTEXT.md](CONTEXT.md). For function signatures, read [docs/fund.md](docs/fund.md).

---

## 1. Status

| | |
| --- | --- |
| Capital | Paper only, $1,000,000 start |
| Live book | `fcf-sma-v2-baseline`, hash `6ca86844209e` |
| Last marked session | **2026-12-16**, NAV **$1,755,450.55**, all in cash since the 7 December open (switch off) |
| Automation | Restarted 2026-12-17. Downloads new data, marks the last completed session, and fails the job when NAV is behind |
| Tests | 68 pass |

> **Restarted on 2026-12-17.** The 28–30 September marks CI made without membership data were replaced. Sessions from 2026-09-28 to 2026-12-15 were caught up on 2026-12-17 and are listed under `replayed` in the ledger's `manifest.json`. The first forward session marked by the job itself is 2026-12-16.

The NAV history from 2020 to 2026-12-15 is a **replay of past data**, not a live track record.

---

## 2. The live book

| Layer | Rule |
| --- | --- |
| Universe | S&P 500 members on that date, including companies that later left, where data exists (issue 9) |
| Screen | Banned activities, plus debt / cash / receivables under 30 / 30 / 70% |
| Brain | `fcf_quality`: top half by free cash flow ÷ sales, at least 20 names |
| Construction | Weighted by company size, max 10% per stock, no sector limit |
| Overlay | All cash when SPY is below its 200-day average |
| Execution | Decide at the close, fill at the next open. Rebalance daily, skip trades under $100 |
| Accounting | Dividends credited, 0.10% cost per fill, impure slice deducted on the ex-date |

The stock list rebuilds when a new month-end fundamentals snapshot arrives. The switch, filing failures and share counts are checked every session.

---

## 3. Performance

2020-01-02 to 2026-09-30, from the committed `diagnostics.json`:

| | v2 book | SPUS | SPY |
| --- | ---: | ---: | ---: |
| Total return | +104.6% | +209.1% | +158.2% |
| Yearly growth (CAGR) | 11.2% | 18.2% | 15.1% |
| Max drawdown | −24.8% | −30.8% | −33.7% |
| Calmar | 0.45 | 0.59 | 0.45 |

**Reading it:** the book falls less than SPUS, but gives up so much return that SPUS also wins on Calmar, the book's own score.

- **The switch is the largest cost.** It cut 18 times and left the book not fully invested on 352 sessions, mostly in cash earning 0%. It sells after falls and returns after part of the rebound.
- **The stock list is not a separate edge.** On fully invested days it returned +183% against +226% for SPUS.
- **It is rarely ahead of SPUS.** It led in 20% of rolling 12-month periods and in 2 of 7 calendar years.
- **It is mostly technology**: about 65% of the last book.

> Other documents quote +106.4% and 11.4%. Those runs used a cache whose prices ended on 2026-09-25. Experiments share that cut-off, so compare experiments with **+106.4% / Calmar 0.46**, not with the table above.

---

## 4. The pipeline

### One session (`monterey/sim/engine.py`)

1. Credit dividends to yesterday's holders and deduct the impure slice.
2. Fill yesterday's orders at today's open: sells first, whole shares, limited by cash.
3. At the close, work out the switch, the stock list, filing failures and target weights.
4. Write orders for tomorrow's open.
5. Cash out any holding with no price for about a week.
6. Mark NAV.

### Weekday automation (`.github/workflows/main.yml`)

```text
22:30 UTC, Mon–Fri (GitHub often starts it hours late)
  1. Install the package
  2. Download the halalquant cache and ledgers from Cloudflare R2
  3. ops.fund.daily_run("today")
       "today" = last weekday whose New York close has settled (16:30 ET)
       refresh_facts           new prices, dividends, filings, weekly membership
       replay_book             catches up missed sessions, labelled "replayed"
       run_live_session        audit event
       check_fresh             fails the job if NAV trails the last SPY bar
  4. Upload the cache and ledgers to R2 (only if step 3 passed)
  5. Commit spec, manifest, NAV, diagnostics and account to main
```

### Where the records live

| Record | Location |
| --- | --- |
| Official NAV | `ledgers/<book>/<hash>/nav.parquet` |
| Exact rules used | `ledgers/<book>/<hash>/spec.yaml` |
| State to resume from | `manifest.json` → `state`, same folder |
| Positions, orders, fills, cashflows, events | Same folder; on R2, not in git |
| Paper account (mirror of the ledger state, plus the kill switch), audit log | `ops/state/account.json`, `audit.jsonl` |

### Commands

```bash
pip install -e ".[dev]"

python -m ops run --as-of today                  # refresh data, run one session
python -m ops replay --start 2020-01-02 --end YYYY-MM-DD   # catch up; does not refresh data
python -m ops health                             # risk figures
python -m ops halt status                        # is the book halted, and why
python -m desk                                   # terminal viewer
python -m monterey run <book> --start … --end …  # simulate a book
pytest monterey/tests ops/tests desk/tests
```

`python -m monterey run` on the live spec writes into the official ledger folder. Use a spec with a new `id` for experiments.

---

## 5. Known issues

Found by reading the code and CI logs on 2026-12-15. Issues 1–3 were fixed on 2026-12-17; the rest are open.

### Blocking

**1–3. Fixed on 2026-12-17** (commit `2404f43b`).
- *No data refresh:* the job now calls `refresh_facts` through `ops.fund.daily_run`. halalquant v0.4.1 also stopped leaving out the last day of every price request: yfinance treats `end` as exclusive.
- *No membership data on R2:* the full cache, with 1,244 membership records, is on R2. A `pit: true` book raises `MissingMembershipError` instead of falling back to today's list.
- *Wrong date:* "today" resolves to the last completed session in New York time.
- *Silent stalls:* `check_fresh` fails the job when the data or the NAV is behind.

Until five weekdays in a row are marked unattended, check that each run moved the NAV date.

### Important

**4. Fixed 2026-12-18: the v1 parity test.** It now reads the archived v1 ledger (`ledgers/fcf-sma-v1/b4ea8f76159c`) and passes. The `ops/state/nav.csv` mirror it used to read was removed.

**5. Fixed 2026-12-19: the safety halt.** `ops/safety.py` checks every session the daily job marks: NAV positive, cash not negative, a price for every held name, and NAV equal to cash plus holdings. A failure sets the halt in `account.json`, writes an audit event and fails the job before anything is uploaded or committed. A halted book will not run until `python -m ops halt clear --actor … --reason …`. All 1,750 sessions of the live ledger pass.

**6. Rule changes are unreliable.**
- After a throttle change is confirmed, confirming any second change fails with "cannot change kind".
- The CLI has flags for only six settings. `drift_band`, `sector_cap` and others are allowed but have no flag.
- The two best research candidates, `overlay.ticker` and `accounting.cash_yield`, are not allowed at all.
- `ops/state/` ignores new files in git, so a confirmed overlay does not reach the automation by itself.
- A new hash makes the automation replay from 2020 as a new book.

**7. No paper deposits, withdrawals or monthly contributions.** The old `ops cash` and `ops contribute` commands never reached the live ledger, so they were removed on 2026-12-18. Adding money would need a cash-flow input to `monterey.sim`.

**8. No broker connection.** The production path fills orders in the simulator only. The old Alpaca paper client was connected only to the removed session path; it was deleted on 2026-12-18 and can be recovered from commit `6d1d37dc` (`ops/alpaca.py`, `ops/venues.py`).

**10. Fixed 2026-12-18: stale positions in `account.json`.** When the book went to all cash, the account mirror kept its last 124 positions. The next run rewrites it correctly.

**9. Nearly half the companies that left the index have no data.** Of 121 that left since 2020, 57 have no prices or ratios in the v2 snapshot, so the book could never buy them. That is 52 of 505 index members in January 2020, falling to 4 in January 2026. Examples: ATVI, TWTR, XLNX, ANSS, HES. Some were bought at a premium and some failed, so the effect on results could go either way. Treat the early years of every backtest as approximate.

### Housekeeping

- Before 2026-12-17, R2 held only the 28–30 September position, order and fill rows, so CI's `diagnostics.json` covered only a few days. The full tables are now on R2. The previous bucket contents were backed up locally on 2026-12-17.
- Sector labels are inconsistent ("technology" and "information technology", "healthcare" and "health care"), which would weaken a sector cap.
- `ops/runs/`, `__pycache__`, `.DS_Store` and egg-info files were removed from git on 2026-12-18. The history still holds them, so a fresh clone is not yet smaller.
- Outdated documents: `Research/README.md` lists papers 21–26 as queued, though they have been run. `Backend & Operations/PRD.md` still describes the removed `ops/runs/` layout and `nav.csv`. The two READMEs were brought up to date on 2026-12-18.

---

## 6. Research queue

How an idea becomes a live rule:

```text
idea → notebook changes ONE layer → ledgers/experiments/ → kill rules + Calmar and drawdown vs v2
     → written verdict → owner decides → rule change → new hash
```

**Kill rules** (implemented in `monterey/sprints.py`). A trial fails if any is true:

1. Its 2022 return is more than 5 points worse than SPUS.
2. Its 2020–2022 drawdown is worse than SPUS.
3. Its 2020–2022 Calmar is below both v2 and SPUS.
4. Its 2023 return is more than 15 points worse than v2.

**Results against v2** (+106.4%, drawdown −24.8%, Calmar 0.46):

| Paper | Best or key variant | Return | Drawdown | Calmar | Verdict |
| --- | --- | ---: | ---: | ---: | --- |
| 16 Switch tuning | Keep 50% invested when off | +150.9% | −24.4% | 0.60 | Passed, not promoted |
| 16 | Always invested | +194.9% | −30.5% | 0.57 | Passed, not promoted |
| 16 | 12% volatility target | +92.7% | −17.8% | 0.57 | Passed, a different product |
| 17 Survivorship | Today's index list | +111.6% | −24.6% | 0.48 | Measurement only, never use |
| 18 Execution | 1% drift band | +107.3% | −24.5% | 0.47 | Optional: ~90% fewer fills |
| 19 FCF layers | Drop lowest 20% by FCF yield | +109.2% | −24.1% | 0.48 | Passed, small gain |
| 20 Sector / name caps | 50% sector cap | +101.8% | −24.8% | 0.44 | Rejected |
| **21 Halal cash** | 4% yield on idle cash | +117.4% | −22.3% | 0.55 | **Candidate**, needs a real vehicle |
| 22 NAV brake | Cut to 50% after a 12% fall | +117.4% | −22.6% | 0.54 | Candidate, needs more testing |
| **23 SPUS switch** | 200-day average on SPUS, not SPY | +132.9% | −23.5% | 0.57 | **Candidate** |
| 24 FCF floor | 10% floor | +94.7% | −24.3% | 0.43 | Rejected |
| 25 Sector floors | Health 10 / industrials 10 / staples 5 | +99.6% | −24.7% | 0.44 | Rejected |
| 26 Forced exits | Retry until sold | +106.3% | −24.8% | 0.46 | No effect: the 13 "late" names were valid rebuys |
| 27 Activity audit | n/a | n/a | n/a | n/a | **Not started** |

**No variant beat SPUS on total return** (+211.7% over the same window). Passing the kill rules means "not worse than v2", not "good enough".

**Caution:** many variants were tested on the same 2020–2026 history, so the best scores are partly luck. Treat them as candidates until they hold up on new data.

---

## 7. Next steps

The month-by-month plan is in [ROADMAP-2027.md](ROADMAP-2027.md). Issues 1–3 are fixed and the book is caught up. December's remaining test: 5 weekdays in a row marked with no manual help. Next, in January: issues 4 and 5.

---

## 8. Before real money

A proposed checklist; nothing here is agreed yet.

- [ ] At least 6–12 months of uninterrupted forward paper results
- [ ] The book beats simply holding SPUS on a measure the owner chose in advance
- [ ] A qualified scholar has reviewed the screens, purification and cash handling
- [ ] Purification covers names with missing data, and donations are actually paid
- [ ] A named halal vehicle for idle cash, and a non-interest brokerage setup
- [ ] Broker orders, reconciliation and the halt tested end to end on a paper broker
- [ ] Tax and legal advice for the owner's country, especially before handling anyone else's money
- [ ] A small starting amount and a written loss limit

---

## 9. Change log

Newest first. Record changes to the live book, pipeline or status.

| Date | Change |
| --- | --- |
| 2026-12-17 | Issues 1–3 fixed. CI's 28–30 Sept marks replaced. Caught up 56 sessions on point-in-time data; NAV $1,755,451 on 2026-12-16 (25 Sept–16 Dec: book −14.9%, SPUS −13.5%). Cache and full ledger uploaded to R2. halalquant v0.4.1 |
| 2026-12-15 | Target changed to beating SPUS consistently. Roadmap added. Missing data for former index members recorded |
| 2026-12-15 | File created from a full code and CI review. Found the paper book stalled since 2026-09-30 |
| 2026-11-03 | Verdicts recorded for papers 16 and 18–25 |
| 2026-10-01 | v2 replaced v1 on the rebuilt engine |

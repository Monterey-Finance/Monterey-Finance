# ROADMAP 2027: Monterey Finance

**Written:** 2026-12-15. Review on the last weekend of every month.

The development plan from now to December 2027. Read [CONTEXT.md](CONTEXT.md) for goals and architecture and [FUND.md](FUND.md) for live status and known issues. Issue numbers below refer to FUND.md section 5.

**The aim:** finish 2027 with a v3 book that was built layer by layer, tested on data it had not seen, and running on a broker's paper account, plus an honest yes or no on using real money in 2028.

---

## Time available

| Period | Pace | Roughly |
| --- | --- | --- |
| Now to end of February | 2 hours a day | 150 hours in total |
| March onwards (university) | 1 hour a day | 30 hours a month |

About a third of the year's hours fall before March, so the heavy engineering goes there. From March, each month has one main job. June is a buffer; swap it with whichever month your exams land in.

---

## How success is measured

Two scoreboards, updated monthly. Both matter: good infrastructure around a losing book is not success, and neither is a good return nobody can trust.

### 1. Infrastructure: working capabilities, not amount of code

A box counts only when it has run without help for two weeks or has a passing test.

- [ ] Marks NAV every trading day unattended
- [ ] Alerts you when a run fails or data is stale
- [ ] Stops itself when something is wrong
- [ ] Has history from 2010 with known coverage
- [ ] Has a written Halal reason for every holding
- [ ] Scores any stock signal on one standard page
- [ ] Explains where the book's risk comes from
- [ ] Sizes positions by a tested method
- [ ] Trades and reconciles with a broker paper account
- [ ] Produces its own monthly report

**Today: 0 of 10.** The base they build on exists: one engine, versioned rules, ledgers and the desk. **Target: 10 of 10 by November.**

### 2. Profit: ahead of SPUS, consistently, after costs

| Measure | v2 today | Target for v3 |
| --- | ---: | ---: |
| Total return against SPUS | +106% vs +212% | Ahead |
| Rolling 12-month periods ahead of SPUS | 20% | 60% or more |
| Rolling 12-month periods with a profit | 80% (SPUS 84%) | 85% or more |
| Worst fall | −24.8% (SPUS −30.8%) | No worse than SPUS |

*Backtest, 2020-01-02 to 2026-09-25. Targets are a proposal; change them now, not after seeing v3.*

**Know this going in:**

- **None of the tested books beat SPUS on total return.** The closest, always invested, made +195%. Tuning the current design is unlikely to be enough, so the year depends on better stock selection (March and April).
- Being ahead of SPUS is a goal, not something a plan can promise. Most professional funds trail their index.
- **One good year proves little.** The gap between this kind of book and SPUS swings widely from year to year. Judge live results over years, and never add risk to catch up.

---

## The plan at a glance

| Month | Layer | Main result |
| --- | --- | --- |
| **Dec** (now) | Operations | The paper fund runs daily again |
| **Jan** | Safety and data | It stops itself when wrong; history goes back to 2010 |
| **Feb** | Halal screen, signal tools | A reason for every stock; a scorecard for every signal |
| | **Gate 1** | *Can we trust the data and the screen?* |
| **Mar** | Stock selection 1 | Existing signals ranked by evidence |
| **Apr** | Stock selection 2 | One chosen stock-ranking model |
| **May** | Risk model | We can explain where risk comes from |
| **Jun** | Buffer | Catch up, then the half-year decision |
| | **Gate 2** | *Do we have an edge over SPUS?* |
| **Jul** | Sizing and optimisation | One chosen method for position sizes |
| **Aug** | Market switch and idle cash | One chosen rule for how much to invest |
| **Sep** | Execution | Orders flow to a broker paper account |
| | **Gate 3** | *Can it run without manual fixing?* |
| **Oct** | Integration | v3 frozen, then one final exam |
| **Nov** | Monitoring and reporting | v3 runs beside v2, with a monthly report |
| **Dec** | Review | Go or no-go for real money, and the 2028 plan |

The order matters. Optimising position sizes is wasted effort if the stock list is weak, and tuning the market switch is wasted if the book beneath it will change.

---

## Rules for the whole year

1. **Keep the exam years sealed.** Book design so far used late 2018 to 2026, so those years cannot prove v3 works. Do not run any strategy on earlier data until October.
   - **2012–2014:** never used. The cleanest test.
   - **2015–2018:** used once, by paper 03 (financial distress). Report it separately, and keep distress signals out of v3.
2. **Write the question and the pass rule before running the test.**
3. **Count every variant tried.** The best of 50 attempts looks good by luck.
4. **Prefer the simple version** unless the complex one clearly wins after costs.
5. **Compare with SPUS every time**, as well as with v2.
6. **v2 stays live and unchanged** until v3 replaces it.
7. **A negative result still counts.** Write it up and move on.

### Regular rhythm

| When | Do |
| --- | --- |
| Weekly, 15 min | Check the NAV date is current, the job passed, and no stock failed a screen |
| Monthly, 2 hours | Update both scoreboards and FUND.md, tick off this file, pick next month's single priority |
| Quarterly, half a day | Answer the gate question in writing. Continue, change or cut |

**Must** items define success. **Stretch** items can be skipped without guilt. If a month slips, move the plan back rather than skipping a layer.

---

# Before university: the heavy lifting

## December (now): get the fund running · about 30 hours

Paper results on new data are the one thing you cannot create later. Each stalled month is lost evidence.

**Must**
- [x] Make the daily job download new market data (issue 1)
- [x] Put S&P 500 membership history in the cloud cache, and refuse to run without it (issue 2)
- [x] Always use the last *completed* trading day (issue 3)
- [x] Make the job fail visibly when NAV is out of date
- [x] Catch up from 1 October 2026, and label those sessions "replayed", not "live"

**Done when:** 5 trading days in a row are marked with no manual help. *(Fixes landed 2026-12-17; counting from the 17 December session.)*

## January: safety and trusted data · about 60 hours

**Must: safety**
- [x] Connect the safety halt to the live path (issue 5) (2026-12-19)
- [x] Repair the v1 parity test (issue 4, 2026-12-18)
- [x] Run the tests automatically on every push (2026-12-19)

**Must: data**
- [ ] **Find prices and filings for companies that left the index** (issue 9). 57 of the 121 that left since 2020 have none. Compare paid sources by price and coverage, then decide
- [ ] Build prices, filings, Shariah ratios and index membership from 2010
- [ ] Publish a coverage table: share of index members with data, for each year
- [ ] Build a **Halal market benchmark**: every stock passing the screen, weighted by size. SPUS only began in December 2019, so older years need this
- [ ] Merge duplicate sector labels, such as "technology" and "information technology"

**Stretch**
- [ ] Automatic checks for price jumps, missing days and duplicate dividends
- [x] Stop tracking `ops/runs/` and `__pycache__` (2026-12-18)

**Done when:** a test failure reaches you as an alert, the coverage table exists, and the Halal benchmark tracks SPUS reasonably closely from 2020.

## February: Halal screen and signal tools · about 55 hours

Ramadan is expected around 8 February to 9 March, so adjust the daily pace if you need to.

**Must: screen**
- [ ] **Contact a qualified scholar in the first week**, with a two-page summary of the rules and questions. Replies can take months
- [ ] Paper 27: write the reason each financial-type company is allowed or removed (MA, SPGI, CME, ICE and similar)
- [ ] Add a limit on impermissible revenue as a screen. 5% is commonly used; confirm it with the scholar
- [ ] Set a rule for missing purification data, such as a cautious default instead of zero

**Must: signal scorecard tool.** One standard page for any signal that answers:
- [ ] Do higher-ranked stocks go on to return more than lower-ranked ones?
- [ ] Does that hold in most years and most sectors?
- [ ] How quickly does it fade, and how much trading does it need?

**Stretch**
- [ ] Test a wider universe, such as the S&P 400 mid-caps

**Done when:** every holding has a written reason, the screen is frozen except for scholar corrections, and the scorecard runs on free cash flow margin.

### Gate 1, end of February
Is the fund running daily? Is coverage good enough to trust older years? If not, finish this before starting on signals.

---

# March to June: finding an edge · about 30 hours a month

## March: stock selection, part 1

University starts, so this month only *uses* the tool built in February.

**Must**
- [ ] Score the existing signals: free cash flow margin, FCF yield, ROIC, 12-month momentum, earnings surprise
- [ ] Write half a page per signal: keep, park or drop

**Stretch**
- [ ] Add one new idea, such as gross profitability, low volatility or share buybacks

**Done when:** one table ranks every signal by evidence rather than by backtest return.

## April: stock selection, part 2

The most important month for beating SPUS.

**Must**
- [ ] Combine the two or three best signals into one score with simple equal weights. Earlier research mixed whole *portfolios*; this mixes *scores*, which is a different test
- [ ] Compare each stock with its own sector, so the result is not just "own more technology"
- [ ] Test on rolling periods: choose on the past, measure on the following year
- [ ] Compare with v2's brain, the Halal benchmark and SPUS, always fully invested so the switch does not hide the result
- [ ] Choose one model

**Done when:** the new `brain` is in the registry with tests, or you have written down that FCF quality stays.

## May: the risk model

**Must**
- [ ] Estimate how holdings move together, using a method that stays stable with many stocks (shrinkage covariance)
- [ ] Report each stock's and sector's **share of total risk**, not just its weight
- [ ] Stress tests: a 2020-style crash, a 2022-style rate rise, and a 30% fall in large technology stocks
- [ ] Write a risk budget: maximum single-stock risk, sector risk and expected volatility

**Stretch**
- [ ] Measure exposure to market, size, value, momentum and quality
- [ ] A Risk tab in the desk

**Done when:** you can finish the sentence "most of this book's risk comes from…" with numbers.

## June: buffer

- [ ] Finish anything that slipped
- [ ] Update both scoreboards
- [ ] Write the Gate 2 answer
- [ ] Rest, or sit exams

### Gate 2, end of June
Does the stock list beat SPUS and the Halal benchmark when fully invested? If not, be honest: with no edge, holding SPUS is the better way to grow your own money. The second half would then focus on lower risk or a different universe, not on optimising a weak list.

---

# July to September: building and trading the portfolio · about 30 hours a month

## July: sizing and portfolio optimisation

**Must**
- [ ] Compare on the same stock list, simplest first:
  1. By company size with a 10% cap (today's method)
  2. Equal weight
  3. Inverse volatility
  4. Highest score for a fixed level of risk, with limits
- [ ] Give every method the same limits: long-only, no leverage, name cap, risk budget, trading cost
- [ ] Check stability: do small input changes cause large weight changes?
- [ ] Revisit the 10% name cap using *risk* share

**Stretch**
- [ ] Minimum variance, with limits
- [ ] Blend the winner with method 1 to reduce trading

**Done when:** one method is chosen. If nothing clearly beats method 1 after costs, keep method 1.

## August: market switch and idle cash

**Must**
- [ ] Test papers 21 and 23 **together**: a SPUS-based switch plus a Halal yield on cash
- [ ] Test keeping 50% invested when the switch is off, with the same yield
- [ ] Compare all of them with "always invested" on the new book
- [ ] Replace the fixed 4% with a **real vehicle**: research sukuk funds and Islamic money-market options, their costs, history and access
- [ ] Allow the chosen settings in the rules process, and fix repeat confirmations (issue 6)

**Done when:** one overlay and one named cash vehicle are chosen, or the overlay is removed.

## September: execution

**Must**
- [ ] Adopt a drift band or minimum trade size. Paper 18 cut fills by about 90% with almost no change in results
- [ ] Connect the production path to the **Alpaca paper account** (issue 8). The old client can be recovered from commit `6d1d37dc`
- [ ] Reconcile broker holdings with the ledger daily, and halt on a mismatch
- [ ] Compare actual paper fills with the assumed 0.10% cost
- [ ] Practise failures: missing prices, rejected order, the job running twice

**Stretch**
- [ ] Make deposits and withdrawals work properly (issue 7)
- [ ] Spread large switch trades over several days

**Done when:** 15 trading days in a row reconcile with no unexplained difference.

### Gate 3, end of September
Could it run for a month while you are away? If not, fix that before starting v3.

---

# October to December: prove it · about 30 hours a month

## October: build v3 and sit the exam

**Must**
- [ ] Combine the winners of February to September into `fcf-sma-v3` or a better name
- [ ] Remove each piece in turn. Anything that does not earn its place comes out
- [ ] Freeze the spec, record its hash, and write down the pass rules
- [ ] **Open 2012–2018 and run v3 once**, next to v2 and the Halal benchmark. Report 2012–2014 and 2015–2018 separately
- [ ] Publish the result in the repo, good or bad

**If it fails:** do not adjust v3 until it passes, because that destroys the only clean test. Keep v2 live, record why, and plan a v4 to be judged on new paper results.

**Done when:** v3 has a written pass or fail against rules set beforehand.

## November: monitor and report like a firm

**Must**
- [ ] Run v3 as a second paper book beside v2
- [ ] Automate a one-page monthly report: return against SPUS, what drove it, risk, trading cost, Halal status, purification owed
- [ ] Set warning levels that trigger a review, such as a fall larger than any in testing
- [ ] Write a short operations manual: daily checks, what to do in a halt, how to restore from backup

**Stretch**
- [ ] A simple web page for the report

**Done when:** November's report builds itself from the ledger.

## December: the annual review

**Must**
- [ ] Write the year's letter, as if to an investor: what worked, what failed, what you learned
- [ ] Fill in both scoreboards for the year
- [ ] Compare 2027's *live* paper results with SPUS and with what the backtest predicted
- [ ] Go through "Before real money" in FUND.md line by line
- [ ] Decide: **no**, **not yet**, or **yes with a small amount** and a written loss limit
- [ ] Get tax and legal advice for your country if the answer is yes
- [ ] Write the 2028 roadmap

**Done when:** the decision and its reasons are written in CONTEXT.md.

---

## What 2027 is not for

Park these unless the plan is finished: options or shorting (outside the rules), intraday trading, machine-learning models, a full investor app, outside investors, and non-US markets.

## Progress log

| Month | Infra (of 10) | NAV vs SPUS | Finished | Slipped | Lesson |
| --- | --- | --- | --- | --- | --- |
| Dec 2026 | 0 | | | | |

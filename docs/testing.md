# Testing

How the project is tested: what each test checks, when tests run, and how to run them yourself.

Last reviewed 2026-12-19: **88 tests in 11 files**. Every test runs offline on small, hand-made data except the v1 parity test, which needs the market cache.

---

## Run them locally

From the repo root, with the dev install (`pip install -e ".[dev]"`):

```bash
pytest                                   # everything (88 tests, about 30 s)
pytest -q                                # same, one line of dots
pytest -v                                # one line per test, with its name
pytest --durations=5                     # also show the five slowest tests

pytest monterey/tests                    # one folder
pytest ops/tests/test_safety.py          # one file
pytest ops/tests/test_safety.py::test_negative_cash_halts   # one test
pytest -k halt                           # every test whose name contains "halt"

pytest -x                                # stop at the first failure
pytest --lf                              # rerun only the tests that failed last time
```

`pytest.ini` at the root sets the search paths (`monterey/tests`, `ops/tests`, `desk/tests`, `Research/sleeves/tests`) and puts the repo root and `Research/` on the import path, so a bare `pytest` finds everything.

To run the suite the way GitHub does, without the market cache:

```bash
HALALQUANT_DATA_DIR=$(mktemp -d) pytest monterey/tests ops/tests desk/tests
```

The parity test then reports as skipped, not failed.

**Speed.** The suite takes about 30 seconds. The v1 parity test takes about 19 of them, because it replays the real market cache; the desk test takes about 4 seconds. Everything else is well under a second. To skip the parity test while working: `pytest -k "not parity"`.

**Side effect.** `desk/tests/test_desk.py` rewrites `desk/tests/desk-book.svg` on every run. Leave that file out of commits.

---

## When they run

| Where | Trigger | What runs | Workflow |
| --- | --- | --- | --- |
| Your machine | When you type `pytest` | All 88 tests | `pytest.ini` |
| GitHub | Every push and every pull request, any branch | `monterey/tests`, `ops/tests`, `desk/tests` (75 tests; parity skips) | `.github/workflows/tests.yml` |
| GitHub, nightly | Weekdays 22:30 UTC | No tests. The fund job runs its own live checks instead (below) | `.github/workflows/main.yml` |

The GitHub run needs no secrets and takes about a minute. A red run on the **Tests** workflow means a push broke something. The `Research/sleeves` tests run locally only.

Pushes made by the nightly bot (the "Mark paper NAV" commits) do not trigger the test workflow, because GitHub does not start workflows from its own token.

### Live checks in the nightly job

These are not pytest tests. They run inside `ops.fund.daily_run` on the real book every night, and they fail the job before anything is uploaded or committed:

- **Freshness** (`check_fresh`): market data must reach the session (holidays allowed), and the ledger must reach the data.
- **Safety halt** (`ops/safety.py`): every session the job marks must have positive NAV, cash no lower than −$1, a price for every holding, and NAV equal to cash plus holdings. A failure halts the book until `python -m ops halt clear --actor … --reason …`.

---

## Every test

### `monterey/tests/test_brain.py`: the live brain and construction (12)

Rule by rule, on hand-made companies.

| Test | Checks that |
| --- | --- |
| `test_keeps_the_top_half_by_fcf_margin` | The brain keeps the top half of names by FCF margin |
| `test_tops_up_to_min_holdings_with_the_next_best` | Below 20 picks, it tops up with the next-best margins |
| `test_too_few_candidates_means_no_selection` | Fewer than 20 qualifying names returns nothing, so the book holds cash |
| `test_drops_negative_fcf_zero_revenue_and_missing_market_cap` | Names with negative FCF, zero revenue or no market cap are never candidates |
| `test_never_selects_a_name_the_screen_layer_failed` | A name the Halal screen failed is never picked, even with the best margin |
| `test_margin_floor_keeps_the_line_and_never_tops_up` | With `margin_floor` set, only names above it are kept and nothing is added |
| `test_output_is_ranked_by_score_with_the_required_columns` | Output is sorted by score and has `symbol`, `score`, `market_cap` |
| `test_name_cap_holds_and_the_excess_moves_to_the_rest` | No name passes the 10% cap; the excess goes to the other names |
| `test_both_share_classes_are_never_held` | GOOG and GOOGL (and FOX/FOXA, NWS/NWSA) are never both held |
| `test_live_path_loads_no_legacy_code` | Importing the simulator and ops loads no `monterey.legacy` module |
| `test_research_brains_still_load_by_name` | A research brain (`fcf_layers`) still loads when a spec names it |
| `test_unknown_brain_is_an_error` | A misspelled brain name raises an error instead of running nothing |

### `monterey/tests/test_core.py`: spec, layers, simulator, ledger (30)

On a small synthetic market with known prices, filings and dividends (`monterey/tests/synthetic.py`).

| Test | Checks that |
| --- | --- |
| `test_spec_hash_tracks_rules_not_labels` | Changing a rule changes the spec hash; changing a label does not |
| `test_spec_round_trips_through_yaml` | A spec written to YAML reads back identical |
| `test_halal_list_applies_sector_and_membership` | The screen removes banned sectors and non-members |
| `test_first_session_fills_at_close_then_next_open` | Day one fills at the close; after that, orders fill at the next open |
| `test_switch_off_day_is_still_invested_and_cash_follows` | The close that turns the switch off is not avoided: the book takes that day's loss, then moves to cash |
| `test_dividends_are_credited_and_purified` | Dividends are credited on the ex-date and the impure share is removed |
| `test_costs_are_charged_on_every_fill` | 10 bp is charged on every fill |
| `test_filing_breach_sells_at_the_next_open_until_the_next_snapshot` | A failed filing sells at the next open and the name stays out until the next passing snapshot |
| `test_breach_complete_off_keeps_the_v2_hash` | The breach-completeness option, when off, leaves the v2 hash unchanged |
| `test_breach_complete_sells_a_fractional_residual` | With it on, leftover fractional shares are sold too |
| `test_fractional_residual_stays_when_completeness_is_off` | With it off, the leftover stays, as v2 does |
| `test_breach_complete_waits_for_the_next_real_print` | The residual sells at the next real price, not a stale one |
| `test_breach_complete_still_reenters_after_the_next_passing_snapshot` | A breached name can return after it passes again |
| `test_point_in_time_name_is_not_held_before_it_joins` | A stock is never held before it joined the S&P 500 |
| `test_pit_book_refuses_data_without_membership` | A point-in-time book fails rather than silently using today's list |
| `test_delisted_name_is_cashed_at_last_close` | A stock with no price for a week is cashed at its last close |
| `test_state_round_trip_continues_the_same_path` | Stopping and resuming from saved state gives the same NAV as one run |
| `test_margin_floor_keeps_the_line_and_does_not_backfill` | The margin floor works end to end in the simulator |
| `test_sector_cap_holds` | No sector exceeds the sector cap |
| `test_sector_floors_off_keeps_the_v2_hash` | Sector floors, when off, leave the v2 hash unchanged |
| `test_sector_floors_lift_names_already_on_the_list` | Sector floors raise weights only for names already selected |
| `test_sector_floors_skip_a_sector_with_no_names` | A floor for an empty sector is skipped, not an error |
| `test_sector_floors_respect_the_name_cap` | Floors never push a name past the name cap |
| `test_cash_yield_off_keeps_the_v2_hash` | Cash yield, when off, leaves the v2 hash unchanged |
| `test_cash_yield_credits_idle_cash` | With cash yield on, idle cash earns it |
| `test_nav_brake_off_keeps_the_v2_hash` | The NAV brake, when off, leaves the v2 hash unchanged |
| `test_nav_brake_cuts_after_the_book_falls` | With the brake on, exposure is cut after a drawdown |
| `test_either_and_both_sma_kinds_run` | The `either_sma` and `both_sma` throttle kinds run |
| `test_snapshot_round_trip` | A frozen data snapshot reads back identical |
| `test_ledger_writes_reads_and_diagnoses` | A ledger writes, reads back, and produces diagnostics |

### `monterey/tests/test_parity.py`: real-data replay (1)

| Test | Checks that |
| --- | --- |
| `test_v1_parity_month_end_nav` | Replaying the archived v1 spec on the real cache matches the frozen v1 ledger's month-end NAV. **Skips** when the market cache or the v1 ledger is missing, as on GitHub |

### `monterey/tests/test_sprints.py`: research sprint tooling (2)

| Test | Checks that |
| --- | --- |
| `test_write_notebooks` | The sprint notebook generator writes all five notebooks with the right imports |
| `test_paper_17_survivorship_variant` | Paper 17's "today's list" variant runs beside the point-in-time book and the two compare in one table |

### `ops/tests/test_safety.py`: the safety halt (8)

| Test | Checks that |
| --- | --- |
| `test_a_normal_book_passes_every_session` | A healthy simulated book never trips the halt |
| `test_negative_cash_halts` | Cash below −$1 halts |
| `test_bad_nav_halts` | Zero, missing or non-numeric NAV halts |
| `test_a_held_name_without_a_price_halts` | Holding a stock with no price halts, naming the stock |
| `test_holdings_that_do_not_add_up_to_nav_halt` | NAV that differs from cash plus holdings halts |
| `test_only_sessions_after_the_last_mark_are_checked` | Each run checks only the sessions it marked, not all of history |
| `test_halt_and_clear_are_audited` | Halting and clearing both write audit events; clearing needs a person and a reason |
| `test_the_daily_job_refuses_to_run_while_halted` | The nightly job stops at once if the book is halted, before fetching data |

### `ops/tests/test_daily_run.py`: the nightly job (7)

| Test | Checks that |
| --- | --- |
| `test_fresh_book_passes` | Data and NAV on the same day pass the freshness check |
| `test_holiday_gap_is_allowed` | A market holiday is not treated as stale data |
| `test_stale_data_fails` | Data weeks behind fails the job |
| `test_book_behind_its_data_fails` | NAV behind the data fails the job |
| `test_no_prices_fails` | No SPY prices at all fails the job |
| `test_caught_up_sessions_are_labelled_replayed` | Missed sessions filled in later are recorded as replayed, not live |
| `test_a_normal_day_records_nothing` | A normal single-day run records no catch-up |

### `ops/tests/test_session_date.py`: what "today" means (7)

| Test | Checks that |
| --- | --- |
| `test_weekday_before_the_close_is_the_previous_session` | Before the close, "today" is the previous session |
| `test_weekday_after_the_close_settles_is_that_day` | After the close settles, it is that day |
| `test_just_after_the_bell_is_not_settled_yet` | Right after 4 pm it is still the previous session |
| `test_weekend_is_friday` | On a weekend it is Friday |
| `test_monday_morning_is_friday` | Monday before the close is Friday |
| `test_utc_clock_is_judged_in_new_york` | A UTC clock is converted to New York time first |
| `test_explicit_dates_pass_through` | A date given explicitly is used as is |

### `ops/tests/test_ops_tools.py`: operator tools (5)

| Test | Checks that |
| --- | --- |
| `test_rules_bump_waits_for_confirm_and_rejects_other_sleeves` | A rule change applies only after confirm; research sleeves cannot enter the live book |
| `test_older_account_files_still_load` | Old `account.json` files with retired fields still load |
| `test_health_stays_blank_until_the_series_is_long_enough` | Risk figures stay blank until there are 20 sessions |
| `test_cli_lists_only_live_commands` | `python -m ops --help` lists the live commands and none of the removed ones |
| `test_account_mirror_clears_positions_when_the_book_goes_to_cash` | When the book goes to cash, `account.json` drops its positions |

### `ops/tests/test_fund.py`: the live spec (1)

| Test | Checks that |
| --- | --- |
| `test_live_spec_is_the_v2_baseline` | The traded book is `fcf-sma-v2-baseline` with hash `6ca86844209e` |

### `desk/tests/test_desk.py`: the terminal (2)

| Test | Checks that |
| --- | --- |
| `test_desk_loads_a_simulated_ledger` | The desk loads a ledger made by the simulator |
| `test_every_tab_is_filled` | Every tab renders with data (writes `desk-book.svg` as a snapshot) |

### `Research/sleeves/tests/test_sleeves.py`: legacy research code (13, local only)

These cover the old sleeve code that papers 01–15 and the research brains still use. They are not part of the live path and do not run on GitHub.

| Test | Checks that |
| --- | --- |
| `test_fcf_keeps_top_half` | The old FCF sleeve keeps the top half |
| `test_roic_floor_drops_low_roic` | The ROIC sleeve drops names below its floor |
| `test_sma_trigger_off_when_below_average` | The SMA trigger turns off below the average |
| `test_name_cap_and_blend` | Name cap and sleeve blending |
| `test_sue_hold_window` | Earnings-surprise names are held for their window |
| `test_lab_evaluate_dual_momentum_cash` | Dual momentum goes to cash when it should |
| `test_dual_momentum_empty_snapshot_no_keyerror` | An empty snapshot does not crash dual momentum |
| `test_run_sleeve_ignores_sue_dates_for_core` | Core sleeves ignore SUE event dates |
| `test_exit_session_lags` | Exits happen one session later |
| `test_filing_breach_and_same_day_drop` | Filing breaches and same-day drops |
| `test_purify_ex_date_vs_year_end` | Purification on the ex-date versus at year end |
| `test_turnover_to_cash_and_flat_cost` | Turnover to cash and a flat cost |
| `test_overlap_cvar_boundary` | Overlap and CVaR edge cases |

---

## Adding a test

- Put it beside the code it tests: `monterey/tests` for layers and the simulator, `ops/tests` for the daily job, `desk/tests` for the terminal.
- Use the synthetic market (`from monterey.tests.synthetic import make_data`, or the `data` fixture) so it runs offline in under a second.
- Name it as a sentence about the rule (`test_negative_cash_halts`), and give the file a one-line docstring.
- Anything that needs the real cache must skip without it, like `test_parity.py`, or GitHub will fail.
- A change to the live book's behaviour should also be checked with a full replay against the committed ledger. Tests cover rules; the replay covers the real history.
- Update the count and the tables in this file when you add or remove tests.

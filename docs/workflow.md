# Workflow: adding a feature to the fund

How a new idea, such as a risk-based sizing rule or a portfolio optimiser, goes from a thought to the live book. Follow the steps in order. Each one is short; skipping one is how bad rules reach a fund.

Related: [`docs/fund.md`](fund.md) (every function and spec key), [`docs/testing.md`](testing.md) (tests), [`Research/pipeline.md`](../Research/pipeline.md) (notebook helpers).

---

## The idea in one picture

```text
question → design → test → code → experiment → verdict → promote (or park)
  you        both     you    you      you          you        you + audit log
```

- **Code lives in a layer.** A new rule is an option inside one of the seven layers in `monterey/layers/`, chosen by a key in the book's YAML. Sizing and optimisation belong in **construction** (`construction.py`, `construction.weight`). Risk limits that scale the whole book belong in **overlay**.
- **Research is evidence, not code.** Each idea gets one notebook and a one-page verdict. No new modules under `Research/`, no copies of layer code.
- **The live book never changes by accident.** A new option is off by default, and v2's spec hash (`6ca86844209e`) must stay the same until the option is promoted.

---

## The steps

### 1. Write the question (10 minutes)

One paragraph, written before any code:

> Sizing by inverse 60-day volatility instead of market cap lowers the 2020–2022 drawdown without giving up more than 2 points of CAGR.
> **Keep it if:** it passes the kill rules and its Calmar beats v2.

The keep rule is decided now, not after seeing results. That stops tuning until something looks good.

### 2. Design the change

Answer in a few lines before coding:

- **Which layer?** Who-we-own questions go to the brain; how-much-of-each to construction; how-much-invested to overlay.
- **What does it need that the layer doesn't have yet?** Example: `build_weights(selected, spec, sectors)` sees no prices, so inverse volatility needs either a `vol` column from the brain or price history passed to construction. This is usually the hardest decision; talk it through before writing code.
- **What is the spec key?** For example `construction.weight: inverse_vol`, with a `vol_window: 60` setting.
- **What stays the same when it's off?** Everything, including v2's hash.

### 3. Write the tests first

In `monterey/tests/`, on hand-made data where you know the right answer:

- **Off keeps v2.** Copy `test_sector_floors_off_keeps_the_v2_hash` in `test_core.py`: load v2, assert the hash is still `6ca86844209e`, and assert the new key changes the hash when set.
- **The rule works.** Two stocks, one twice as volatile, so it gets about a third of the book. One test per rule; name each as a sentence (`test_inverse_vol_gives_the_calmer_stock_more_weight`).
- **Limits still hold.** The 10% name cap and the share-class rule still apply after the new weighting.

Run them and watch them fail: `pytest -k inverse_vol`.

### 4. Write the code

Usually a new branch in an existing function, for example `elif kind == "inverse_vol":` in `build_weights`, plus whatever step 2 decided. Keep it small: tens of lines, not hundreds.

```bash
pytest -k inverse_vol      # the new tests pass
pytest                     # nothing else broke
```

Then push to a branch. The **Tests** workflow on GitHub runs the suite again.

### 5. Run the experiment

In a notebook, `Research/2027/<nn-short-name>/notebook.ipynb`:

```python
from monterey.research import boot, run_book, compare
from monterey.sprints import score_against_baseline, v2_baseline_ledger

rd = boot("2027-01-inverse-vol")
trial = run_book("fcf-sma-v2-baseline", rd, id="inv-vol", construction={"weight": "inverse_vol"})
base = v2_baseline_ledger()
compare([base, trial], data=rd)                 # side by side, with SPUS
score_against_baseline(trial, base, rd)         # kill rules: pass or fail, and why
```

The trial's ledger goes to `ledgers/experiments/`, never to the live folder. Change one thing per trial. If you try three settings, that's three trials in the same notebook, not three notebooks.

### 6. Write the verdict

`Research/2027/<nn-short-name>/verdict.md`, one page:

```markdown
# Inverse-volatility sizing: keep / park / drop

**Question:** (from step 1)
**Keep rule:** (from step 1)
**Result:** CAGR, max drawdown, Calmar, 2022 return, turnover and costs, against v2 and SPUS
**Kill rules:** pass / fail (which one)
**Why it worked or didn't:** two or three sentences
**Decision:** keep → promote / park → leave the option off / drop → delete the code
```

Snapshot hash and date go at the top, so the numbers can be reproduced.

### 7. Promote or park

- **Keep:** change the live book through the audited path: `python -m ops rules propose …`, then `python -m ops rules confirm …`. That gives a new spec hash and a new live ledger folder, and the change is recorded in the audit log. A key the rules tool doesn't allow yet has to be added to `ALLOWED` in `ops/ruleset.py` first (see FUND.md issue 6).
- **Park:** leave the option in the code, off by default. It costs nothing.
- **Drop:** delete the code and its tests. The verdict stays as the record.

Either way, update the docs: `docs/fund.md` for the new key, `docs/testing.md` for the new tests, FUND.md if the live book changed.

---

## Who does what

This project is also how the owner learns to code it. The split:

| Step | Owner | Claude |
| --- | --- | --- |
| Question and keep rule | Writes it | Pushes back if it is vague or can't be tested |
| Design | Proposes an approach | Lays out options and trade-offs; the owner chooses |
| Tests | Writes them | Reviews: does each test really check the rule? |
| Code under `monterey/layers/` | Writes it | Hints first; full code only when asked |
| Review | Opens the diff | Line-by-line review that explains *why* (`/code-review`) |
| Experiment and verdict | Runs and reads it | Helps interpret; flags anything suspicious |
| Plumbing (CI, docs, data, ops) | Optional | Fine to do |

**Rule of thumb:** the owner writes anything under `monterey/layers/` and its tests. That code is what the fund *is*.

When stuck, ask for the level of help wanted:

- "Give me a hint."
- "Which function should I look at?"
- "Write only this function and explain it line by line."
- "Review my diff."

---

## Practice ladder for 2027

Small to large, each one using every step above:

1. **`weight: sqrt_cap`.** Weight by the square root of market cap, between cap and equal weight. About 5 lines and two tests, and no new data needed. Learn the loop on this one.
2. **`weight: inverse_vol`.** Needs price history in construction: the first real design decision.
3. **Risk limits in overlay.** For example, cut exposure when the book's own volatility runs high (the vol-target option is a starting point).
4. **Real optimisation.** Minimum variance or risk parity, with the name cap and sector cap as constraints.

---

## Checklist

```text
[ ] Question and keep rule written before any code
[ ] Design: layer, spec key, what it needs, off = unchanged
[ ] Tests written first: off keeps v2's hash, rule works, limits hold
[ ] Code written; pytest all green locally and on GitHub
[ ] Experiment ledger under ledgers/experiments/, one change per trial
[ ] Kill rules run; compared with v2 and SPUS
[ ] verdict.md written: keep / park / drop
[ ] Promoted via ops rules propose/confirm, or parked off, or deleted
[ ] docs/fund.md, docs/testing.md and FUND.md updated
```

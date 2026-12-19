"""python -m ops: run or replay the paper fund, and the operator actions around it."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Optional, Sequence


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m ops",
        description="Run the paper fund, replay its history, or read and record operator actions.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", help="One session: refresh facts, step the simulator, mark NAV in the live ledger.")
    _add_run_flags(run)

    replay = sub.add_parser("replay", help="Walk a date range in one process, loading the market cache once.")
    replay.add_argument("--start", required=True, help="YYYY-MM-DD.")
    replay.add_argument("--end", required=True, help="YYYY-MM-DD.")

    audit = sub.add_parser("audit", help="Read the audit log, or record a note.")
    audit_sub = audit.add_subparsers(dest="audit_cmd", required=True)
    listing = audit_sub.add_parser("list")
    listing.add_argument("--type", default="")
    listing.add_argument("--since", default="")
    note = audit_sub.add_parser("note")
    note.add_argument("--actor", required=True)
    note.add_argument("--reason", required=True)
    note.add_argument("--symbol", default="")
    note.add_argument("--attachment", default="")

    rules = sub.add_parser("rules", help="Propose or confirm a frozen-rule change.")
    rules_sub = rules.add_subparsers(dest="rules_cmd", required=True)
    propose = rules_sub.add_parser("propose")
    propose.add_argument("--actor", required=True)
    propose.add_argument("--reason", required=True)
    propose.add_argument("--name-cap", type=float, default=None)
    propose.add_argument("--cost-bps", type=float, default=None)
    propose.add_argument("--throttle", default=None)
    propose.add_argument("--breach-exit", default=None)
    propose.add_argument("--purify-schedule", default=None)
    propose.add_argument("--rebalance-freq", default=None)
    confirm = rules_sub.add_parser("confirm")
    confirm.add_argument("--id", required=True)
    confirm.add_argument("--actor", required=True)

    sub.add_parser("health", help="Risk figures from the paper NAV ledger.")

    halt = sub.add_parser("halt", help="Show or clear the safety halt.")
    halt_sub = halt.add_subparsers(dest="halt_cmd", required=True)
    halt_sub.add_parser("status")
    clear = halt_sub.add_parser("clear")
    clear.add_argument("--actor", required=True)
    clear.add_argument("--reason", required=True)

    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        return _dispatch(args)
    except Exception as exc:
        sys.stderr.write(f"ops {args.cmd} failed: {exc}\n")
        return 1


def _add_run_flags(run: argparse.ArgumentParser) -> None:
    run.add_argument("--as-of", default="today", help="YYYY-MM-DD or today.")
    run.add_argument("--skip-refresh", action="store_true", help="Do not call halalquant refresh.")
    run.add_argument("--capital", type=float, default=1_000_000, help="Starting paper cash if the account is new.")
    run.add_argument("--no-persist", action="store_true", help="Print only; do not write the ledger.")


def _dispatch(args) -> int:
    if args.cmd == "run":
        return _cmd_run(args)
    if args.cmd == "replay":
        return _cmd_replay(args)
    if args.cmd == "audit":
        return _cmd_audit(args)
    if args.cmd == "rules":
        return _cmd_rules(args)
    if args.cmd == "halt":
        return _cmd_halt(args)
    if args.cmd == "health":
        from ops.health import health_report

        print(json.dumps(health_report(), indent=2, default=str))
        return 0
    raise ValueError(f"unknown command {args.cmd}")


def _cmd_run(args) -> int:
    from ops.fund import run_live_session

    print(json.dumps(run_live_session(
        args.as_of,
        refresh=not args.skip_refresh,
        capital=args.capital,
        persist=not args.no_persist,
    ), indent=2, default=str))
    return 0


def _cmd_replay(args) -> int:
    from ops.fund import replay_book

    ledger = replay_book(
        args.start,
        args.end,
        progress=True,
    )
    print(json.dumps({
        "book": ledger.spec.id,
        "hash": ledger.spec.hash(),
        "sessions": int(len(ledger.nav)),
        "last_nav": None if ledger.nav.empty else float(ledger.nav["nav"].iloc[-1]),
        "path": str(ledger.path),
    }, indent=2))
    return 0


def _cmd_audit(args) -> int:
    from ops.audit import append_event, read_events

    if args.audit_cmd == "note":
        row = append_event(
            "override",
            actor=args.actor,
            reason=args.reason,
            symbol=args.symbol,
            attachment=args.attachment,
        )
        print(json.dumps(row, indent=2))
        return 0
    rows = read_events(
        event_type=args.type or None,
        since=args.since or None,
    )
    print(json.dumps(rows, indent=2, default=str))
    return 0


def _cmd_halt(args) -> int:
    from ops.account import load_account
    from ops.safety import clear_halt

    if args.halt_cmd == "clear":
        clear_halt(actor=args.actor, reason=args.reason)
    account = load_account()
    print(json.dumps({"halted": account.halted, "halt_reason": account.halt_reason}, indent=2))
    return 0


def _cmd_rules(args) -> int:
    from ops.ruleset import confirm, propose

    if args.rules_cmd == "confirm":
        print(json.dumps(confirm(args.id, actor=args.actor), indent=2, default=str))
        return 0
    changes = {}
    for key, value in (
        ("name_cap", args.name_cap),
        ("cost_bps", args.cost_bps),
        ("throttle", args.throttle),
        ("breach_exit", args.breach_exit),
        ("purify_schedule", args.purify_schedule),
        ("rebalance_freq", args.rebalance_freq),
    ):
        if value is not None:
            changes[key] = value
    print(json.dumps(propose(changes, actor=args.actor, reason=args.reason), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

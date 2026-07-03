"""
Rogue Waves Phase 1 — CLI entry point.

Usage:
    python scripts/run_rogue_waves.py
    python scripts/run_rogue_waves.py --scenario drift_high
    python scripts/run_rogue_waves.py --skip-preflight
    python scripts/run_rogue_waves.py --list-scenarios
    python scripts/run_rogue_waves.py --dry-run

Read-only against FlexxCore: preflight uses safe GETs only.
Scenarios run entirely in-process. No data is written to FlexxCore.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = REPO_ROOT / "rogue-waves" / "output"

DEFAULT_BASE_URL = "http://flexxcore.app.local:7081"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Rogue Waves Phase 1 — external fault-injection simulator. "
            "Reads FlexxCore via safe GETs, then runs scenarios in-process only."
        )
    )
    parser.add_argument(
        "--scenario",
        metavar="NAME",
        help="Run a single named scenario (default: run all).",
    )
    parser.add_argument(
        "--skip-preflight",
        action="store_true",
        help="Skip live FlexxCore pre-flight checks. Scenarios still run.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print events to stdout without writing output files.",
    )
    parser.add_argument(
        "--list-scenarios",
        action="store_true",
        help="List available scenario names and exit.",
    )
    return parser


def main() -> None:
    load_dotenv()

    # Defer imports so the module can be imported without side-effects
    from rogue_waves.preflight import check_preflight
    from rogue_waves.scenarios import ALL_SCENARIOS, new_run

    parser = _build_parser()
    args = parser.parse_args()

    if args.list_scenarios:
        print("Available scenarios:")
        for name in ALL_SCENARIOS:
            print(f"  {name}")
        sys.exit(0)

    base_url = os.environ.get("FLEXXCORE_BASE_URL", DEFAULT_BASE_URL).rstrip("/")

    # --- Pre-flight ---
    if not args.skip_preflight:
        print(f"[rogue-waves] Pre-flight check against {base_url} ...")
        result = check_preflight(base_url)
        print(f"  WorkCell confirmed:    {result.workcell_confirmed}")
        print(f"  Device confirmed:      {result.device_confirmed}")
        print(f"  Run config confirmed:  {result.run_config_confirmed}")
        for w in result.warnings:
            print(f"  [WARN] {w}")
        for e in result.errors:
            print(f"  [ERROR] {e}")
        if not result.passed:
            print(
                "\n[rogue-waves] Pre-flight FAILED. Fix the errors above or use "
                "--skip-preflight to bypass.\n"
            )
            sys.exit(1)
        print("[rogue-waves] Pre-flight passed.\n")
    else:
        print("[rogue-waves] Pre-flight skipped (--skip-preflight).\n")

    # --- Select scenarios ---
    if args.scenario:
        if args.scenario not in ALL_SCENARIOS:
            print(
                f"[rogue-waves] Unknown scenario '{args.scenario}'. "
                f"Available: {list(ALL_SCENARIOS.keys())}"
            )
            sys.exit(1)
        scenarios_to_run = {args.scenario: ALL_SCENARIOS[args.scenario]}
    else:
        scenarios_to_run = ALL_SCENARIOS

    # --- Run scenarios ---
    if not args.dry_run:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results = []
    for name, fn in scenarios_to_run.items():
        print(f"[rogue-waves] Running scenario: {name} ... ", end="", flush=True)
        sim_run = new_run(name)
        fn(sim_run)
        results.append(sim_run)
        print(f"{sim_run.outcome} ({len(sim_run.events)} events)")

        if args.dry_run:
            for evt in sim_run.events:
                print(f"  [{evt.level.value:5s}] {evt.event_type}: {evt.message}")
        else:
            out_path = OUTPUT_DIR / f"{sim_run.run_id}.json"
            out_path.write_text(
                json.dumps(sim_run.to_dict(), indent=2), encoding="utf-8"
            )

    # --- Summary ---
    print(f"\n[rogue-waves] {len(results)} scenario(s) complete.")
    completed = sum(1 for r in results if r.outcome == "completed")
    faulted = sum(1 for r in results if r.outcome == "faulted")
    print(f"  completed: {completed}  faulted: {faulted}")

    if not args.dry_run:
        print(f"\n[rogue-waves] Output written to: {OUTPUT_DIR}")
        print("  (rogue-waves/output/ is gitignored — local only)")


if __name__ == "__main__":
    main()

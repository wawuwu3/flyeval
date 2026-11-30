#!/usr/bin/env python3
"""Compare the staged Selection V2 solver with its exhaustive oracle."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path


CASES = (
    ("default_all", "4:1,0,3,20,0,3,0,9,10,2,2.4"),
    ("medium_all", "4:1,0,8,25,0,7,0,9,10,2,2.4"),
    ("heavy_all", "4:1,0,40,17,0,1,0,9,10,2,2.4"),
    ("high_altitude", "4:1,0,8,20,3000,3,0,9,10,2,2.4"),
    ("payload_mode", "4:1,1,2,20,0,1,0,9,10,2,2.4"),
    ("frame_payload_mode", "4:1,2,2,20,0,6,0,9,10,2,2.4"),
    ("measured_database", "4:1,0,3,20,0,3,0,0,10,2,2.4"),
    ("lihv", "4:1,0,3,20,0,3,1,9,10,2,2.4"),
    ("liion", "4:1,0,3,20,0,3,2,9,10,2,2.4"),
    ("lfp", "4:1,0,3,20,0,3,3,9,10,2,2.4"),
)


def run_solver(site_root: Path, php: str, key: str, exhaustive: bool) -> tuple[str, float, dict[str, object]]:
    env = os.environ.copy()
    env["RFLYSIM_SELECTION_V2_DISABLE_LOG"] = "1"
    env["RFLYSIM_SELECTION_V2_TIMING"] = "1"
    if exhaustive:
        env["RFLYSIM_SELECTION_V2_EXHAUSTIVE"] = "1"
    else:
        env.pop("RFLYSIM_SELECTION_V2_EXHAUSTIVE", None)

    command = [
        php,
        str(site_root / "php" / "run_recalc_cli_test.php"),
        str(site_root / "php" / "ReCalcReq_v2.php"),
        key,
    ]
    started = time.perf_counter()
    completed = subprocess.run(
        command,
        cwd=str(site_root.parent),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or "endpoint subprocess failed")

    timing: dict[str, object] = {}
    for line in reversed(completed.stderr.splitlines()):
        line = line.strip()
        if line.startswith("{") and "candidate_limit" in line:
            timing = json.loads(line)
            break
    return completed.stdout.strip(), elapsed_ms, timing


def result_items(raw: str) -> tuple[str, ...]:
    parts = raw.split(";")
    if len(parts) < 4 or parts[1].strip():
        raise AssertionError("invalid endpoint response: %s" % raw[:120])
    return tuple(item.strip() for item in parts[3:] if item.strip())


def main() -> int:
    script_path = Path(__file__).resolve()
    default_root = script_path.parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--site-root", default=str(default_root))
    parser.add_argument("--php", default=r"C:\wamp\bin\php\php5.5.12\php.exe")
    parser.add_argument("--max-optimized-ms", type=float, default=3000.0)
    parser.add_argument("--max-average-score-gap", type=float, default=0.03)
    parser.add_argument("--case", action="append", dest="case_names")
    args = parser.parse_args()

    site_root = Path(args.site_root).resolve()
    failures: list[str] = []
    optimized_times: list[float] = []
    exhaustive_times: list[float] = []

    cases = [case for case in CASES if not args.case_names or case[0] in args.case_names]
    for name, key in cases:
        try:
            optimized_raw, optimized_ms, optimized_timing = run_solver(site_root, args.php, key, False)
            exhaustive_raw, exhaustive_ms, exhaustive_timing = run_solver(site_root, args.php, key, True)
            optimized_items = result_items(optimized_raw)
            exhaustive_items = result_items(exhaustive_raw)
            exact = optimized_items == exhaustive_items
            optimized_debug = optimized_timing.get("selected", [])
            exhaustive_debug = exhaustive_timing.get("selected", [])
            optimized_uids = [str(item.get("uid", "")) for item in optimized_debug]
            exhaustive_uids = [str(item.get("uid", "")) for item in exhaustive_debug]
            overlap = len(set(optimized_uids) & set(exhaustive_uids))
            optimized_scores = [float(item.get("score", 0)) for item in optimized_debug]
            exhaustive_scores = [float(item.get("score", 0)) for item in exhaustive_debug]
            optimized_average = sum(optimized_scores) / len(optimized_scores) if optimized_scores else 0.0
            exhaustive_average = sum(exhaustive_scores) / len(exhaustive_scores) if exhaustive_scores else 0.0
            score_gap = max(0.0, exhaustive_average - optimized_average)
            equivalent = bool(
                len(optimized_uids) == 8
                and len(exhaustive_uids) == 8
                and optimized_uids[0] == exhaustive_uids[0]
                and score_gap <= args.max_average_score_gap
            )
            fast = optimized_ms <= args.max_optimized_ms
            if not equivalent:
                failures.append(
                    "%s: optimized pool changed the exhaustive first choice, returned fewer than 8 items, or exceeded the score-gap limit"
                    % name
                )
                optimized_set = set(optimized_items)
                missing = [item for item in exhaustive_items if item not in optimized_set]
                print("  missing=%d exhaustive_ranks=%s" % (
                    len(missing),
                    ", ".join(
                        "%s#%s/brand#%s/T%.2f/S%.3f" % (
                            item.get("motor", "?"),
                            item.get("coarse_rank", "?"),
                            item.get("coarse_brand_rank", "?"),
                            float(item.get("true_max_thrust", 0)),
                            float(item.get("score", 0)),
                        )
                        for item in exhaustive_debug
                    ),
                ))
                print("  optimized=%s" % " | ".join(item.split(",", 1)[0] for item in optimized_items))
                print("  exhaustive=%s" % " | ".join(item.split(",", 1)[0] for item in exhaustive_items))
            if not fast:
                failures.append("%s: optimized runtime %.1f ms exceeds limit" % (name, optimized_ms))
            optimized_times.append(optimized_ms)
            exhaustive_times.append(exhaustive_ms)
            print(
                "%s %s: optimized=%.1f ms (%s evaluated), exhaustive=%.1f ms (%s evaluated), recall=%d/8, score_gap=%.4f%s"
                % (
                    "PASS" if equivalent and fast else "FAIL",
                    name,
                    optimized_ms,
                    optimized_timing.get("evaluated_count", "?"),
                    exhaustive_ms,
                    exhaustive_timing.get("evaluated_count", exhaustive_timing.get("fetched_count", "?")),
                    overlap,
                    score_gap,
                    " exact" if exact else "",
                )
            )
        except Exception as exc:
            failures.append("%s: %s" % (name, exc))
            print("FAIL %s: %s" % (name, exc))

    if optimized_times and exhaustive_times:
        optimized_avg = sum(optimized_times) / len(optimized_times)
        exhaustive_avg = sum(exhaustive_times) / len(exhaustive_times)
        speedup = exhaustive_avg / optimized_avg if optimized_avg > 0 else 0.0
        print("Average: optimized=%.1f ms, exhaustive=%.1f ms, speedup=%.2fx" % (optimized_avg, exhaustive_avg, speedup))

    if failures:
        for failure in failures:
            print("ERROR: %s" % failure)
        return 1
    print("All staged results preserve the exhaustive first choice and stay within the average-score gap limit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Regression checks for endurance-first, purpose-driven Selection V2 ranking."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


BASE_KEY = "4:1,0,1.2,17,50,{design},0,9,{legacy_speed},2,2.4"
LEGACY_SPEED_VALUES = (0, 10, 15, 20)


def run_solver(site_root: Path, php: str, design: int, legacy_speed: float) -> str:
    env = os.environ.copy()
    env["RFLYSIM_SELECTION_V2_DISABLE_LOG"] = "1"
    command = [
        php,
        str(site_root / "php" / "run_recalc_cli_test.php"),
        str(site_root / "php" / "ReCalcReq_v2.php"),
        BASE_KEY.format(design=design, legacy_speed=legacy_speed),
    ]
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
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or "endpoint subprocess failed")
    return completed.stdout.strip()


def parse_result(raw: str) -> tuple[str, list[dict[str, object]]]:
    parts = raw.split(";")
    if len(parts) < 4 or parts[1].strip():
        raise AssertionError("invalid endpoint response: %s" % raw[:160])
    warning = parts[2].strip()
    rows: list[dict[str, object]] = []
    for item in parts[3:]:
        if not item.strip():
            continue
        fields = item.split(",")
        if len(fields) < 10:
            raise AssertionError("invalid result row: %s" % item)
        rows.append(
            {
                "motor": fields[0],
                "frame_mm": float(fields[4].removesuffix("mm")),
                "hover_min": float(fields[5].removesuffix("min.")),
                "max_speed_mps": float(fields[7].removesuffix("m/s")),
                "combo": fields[-1],
            }
        )
    return warning, rows


def assert_valid_rows(label: str, warning: str, rows: list[dict[str, object]]) -> None:
    if len(rows) != 8:
        raise AssertionError("%s returned %d rows instead of 8" % (label, len(rows)))
    if warning == "34":
        raise AssertionError("%s returned removed target-speed warning 34" % label)
    for row in rows:
        if float(row["max_speed_mps"]) <= 0:
            raise AssertionError("%s returned an invalid maximum-speed result: %s" % (label, row))


def main() -> int:
    script_path = Path(__file__).resolve()
    parser = argparse.ArgumentParser()
    parser.add_argument("--site-root", default=str(script_path.parents[1]))
    parser.add_argument("--php", default=r"C:\wamp\bin\php\php5.5.12\php.exe")
    args = parser.parse_args()

    site_root = Path(args.site_root).resolve()
    baseline: tuple[str, list[dict[str, object]]] | None = None
    for legacy_speed in LEGACY_SPEED_VALUES:
        result = parse_result(run_solver(site_root, args.php, design=0, legacy_speed=legacy_speed))
        assert_valid_rows("legacy speed %s" % legacy_speed, result[0], result[1])
        if baseline is None:
            baseline = result
        elif result != baseline:
            raise AssertionError(
                "legacy speed field still changes recommendations: 0 versus %s" % legacy_speed
            )
        print(
            "PASS ignored legacy_speed=%s first=%s %.0fmm max=%.1fm/s hover=%.1fmin"
            % (
                legacy_speed,
                result[1][0]["motor"],
                result[1][0]["frame_mm"],
                result[1][0]["max_speed_mps"],
                result[1][0]["hover_min"],
            )
        )

    assert baseline is not None
    high_speed = parse_result(run_solver(site_root, args.php, design=4, legacy_speed=0))
    assert_valid_rows("high-speed purpose", high_speed[0], high_speed[1])
    baseline_avg_speed = sum(float(row["max_speed_mps"]) for row in baseline[1][:3]) / 3.0
    high_speed_avg_speed = sum(float(row["max_speed_mps"]) for row in high_speed[1][:3]) / 3.0
    if high_speed_avg_speed + 0.1 < baseline_avg_speed:
        raise AssertionError(
            "high-speed purpose reduced top-3 average maximum speed: %.2f < %.2f"
            % (high_speed_avg_speed, baseline_avg_speed)
        )

    profiles = json.loads(
        (site_root / "php" / "config" / "selection_profiles.json").read_text(encoding="utf-8")
    )
    hover_weights = profiles["hover"]["weights"]
    high_speed_weights = profiles["high_speed"]["weights"]
    if float(high_speed_weights["speed"]) <= float(hover_weights["speed"]):
        raise AssertionError("high-speed purpose does not increase maximum-speed weight")
    if float(high_speed_weights["thrust_margin"]) <= float(hover_weights["thrust_margin"]):
        raise AssertionError("high-speed purpose does not increase thrust-margin weight")

    recalc_text = (site_root / "recalc.html").read_text(encoding="utf-8")
    ajax_text = (site_root / "js" / "ajaxReCalc.js").read_text(encoding="utf-8")
    engine_text = (site_root / "php" / "selection_v2_engine.php").read_text(encoding="utf-8")
    lang_text = (site_root / "js" / "langData.js").read_text(encoding="utf-8")
    if 'id="reSpeed"' in recalc_text or "#reSpeed" in ajax_text:
        raise AssertionError("the removed speed input is still referenced by the reverse-design page")
    if "mission['speed']" in engine_text or "speed_target_met" in engine_text:
        raise AssertionError("the removed numeric speed target is still used by the solver")
    if 'langDict["reTabSpeedText"]="最大前飞速度"' not in lang_text:
        raise AssertionError("the result column is not labeled 最大前飞速度")

    print(
        "PASS purpose-driven speed ranking top3 hover=%.2fm/s high-speed=%.2fm/s"
        % (baseline_avg_speed, high_speed_avg_speed)
    )
    print("All endurance-first and purpose-driven maximum-speed checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

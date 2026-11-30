#!/usr/bin/env python3
"""Verify Selection V2 battery profiles against the real PHP endpoint."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path


BATTERIES = (
    (0, "lipo", "LiPo", 3.70),
    (1, "lihv", "LiHV", 3.95),
    (2, "liion", "Li-ion", 3.60),
    (3, "lfp", "LFP", 3.30),
)


def run_endpoint(site_root: Path, php: str, battery_id: int) -> str:
    key = "4:1,0,3,20,0,3,%d,9,0" % battery_id
    command = [
        php,
        str(site_root / "php" / "run_recalc_cli_test.php"),
        str(site_root / "php" / "ReCalcReq_v2.php"),
        key,
    ]
    completed = subprocess.run(
        command,
        cwd=str(site_root.parent),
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


def validate_response(raw: str, key: str, label: str, nominal_cell_v: float) -> tuple[int, tuple[str, ...]]:
    if "nan" in raw.lower() or "inf" in raw.lower():
        raise AssertionError("response contains NaN or Inf")
    parts = raw.split(";")
    if len(parts) < 4:
        raise AssertionError("invalid response format")
    if parts[1].strip():
        raise AssertionError("endpoint error code: %s" % parts[1].strip())

    items = [item for item in parts[3:] if item.strip()]
    if not items:
        raise AssertionError("no recommendation returned")
    first_signature: tuple[str, ...] | None = None
    for item in items:
        columns = [column.strip() for column in item.split(",")]
        if len(columns) < 10:
            raise AssertionError("result does not contain the location bundle")
        battery = columns[3]
        match = re.match(r"^%s\s+(\d+)S-([0-9.]+)V-" % re.escape(label), battery)
        if not match:
            raise AssertionError("unexpected battery label: %s" % battery)
        series = int(match.group(1))
        nominal_voltage = float(match.group(2))
        if abs(nominal_voltage - series * nominal_cell_v) > 0.11:
            raise AssertionError("nominal voltage mismatch: %s" % battery)
        location = columns[-1].split("|")
        if len(location) != 6 or location[5] != key:
            raise AssertionError("battery type missing from location bundle")
        if first_signature is None:
            first_signature = (columns[0], columns[2], location[2], location[4])
    if first_signature is None:
        raise AssertionError("first recommendation signature is missing")
    return len(items), first_signature


def main() -> int:
    script_path = Path(__file__).resolve()
    default_root = script_path.parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--site-root", default=str(default_root))
    parser.add_argument("--php", default=r"C:\wamp\bin\php\php5.5.12\php.exe")
    args = parser.parse_args()

    site_root = Path(args.site_root).resolve()
    failures = []
    signatures = []
    for battery_id, key, label, nominal_cell_v in BATTERIES:
        try:
            raw = run_endpoint(site_root, args.php, battery_id)
            count, signature = validate_response(raw, key, label, nominal_cell_v)
            signatures.append(signature)
            print("PASS %s: %d recommendations" % (label, count))
        except Exception as exc:
            failures.append("%s: %s" % (label, exc))
            print("FAIL %s: %s" % (label, exc))

    if not failures and len(set(signatures)) != len(BATTERIES):
        failures.append("battery profiles produced duplicate first-result signatures")
        print("FAIL battery profiles did not all affect the first recommendation")
    if failures:
        return 1
    print("All four battery profiles passed for %s" % site_root)
    return 0


if __name__ == "__main__":
    sys.exit(main())

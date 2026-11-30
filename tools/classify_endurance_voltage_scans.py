#!/usr/bin/env python3
"""Classify contiguous voltage/throttle scans in the endurance curve CSV."""

from __future__ import annotations

import argparse
import csv
import os
import tempfile
from collections import defaultdict
from pathlib import Path


MODEL_COLUMN = "\u578b\u53f7"
PROP_COLUMN = "\u87ba\u65cb\u6868"
VOLTAGE_COLUMN = "\u7535\u538b"
THROTTLE_COLUMN = "\u6cb9\u95e8\u70b9_\u8865\u51680\u52301"
SCAN_GROUP_COLUMN = "\u7535\u538b\u626b\u63cf\u7ec4"
SCAN_REFERENCE_COLUMN = "\u626b\u63cf\u53c2\u8003\u7535\u538b(V)"
REQUIRED_COLUMNS = (MODEL_COLUMN, PROP_COLUMN, VOLTAGE_COLUMN, THROTTLE_COLUMN)


def parse_number(value: object) -> float | None:
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def format_number(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".")


def split_scans(indexed_rows: list[tuple[int, dict[str, str]]]) -> list[list[int]]:
    scans: list[list[int]] = []
    current: list[int] = []
    previous_throttle: float | None = None

    for index, row in indexed_rows:
        throttle = parse_number(row.get(THROTTLE_COLUMN))
        if (
            current
            and throttle is not None
            and previous_throttle is not None
            and throttle < previous_throttle - 1e-6
        ):
            scans.append(current)
            current = []
        current.append(index)
        if throttle is not None:
            previous_throttle = throttle

    if current:
        scans.append(current)
    return scans


def common_throttle_count(rows: list[dict[str, str]], left: list[int], right: list[int]) -> int:
    left_values = {
        round(value, 4)
        for index in left
        if (value := parse_number(rows[index].get(THROTTLE_COLUMN))) is not None
    }
    right_values = {
        round(value, 4)
        for index in right
        if (value := parse_number(rows[index].get(THROTTLE_COLUMN))) is not None
    }
    return len(left_values & right_values)


def classify_rows(rows: list[dict[str, str]]) -> dict[str, int]:
    combinations: dict[tuple[str, str], list[tuple[int, dict[str, str]]]] = defaultdict(list)
    for index, row in enumerate(rows):
        key = (row.get(MODEL_COLUMN, "").strip(), row.get(PROP_COLUMN, "").strip())
        combinations[key].append((index, row))

    total_scan_groups = 0
    multi_scan_combinations = 0
    legacy_missed_combinations = 0

    for indexed_rows in combinations.values():
        scans = split_scans(indexed_rows)
        total_scan_groups += len(scans)
        if len(scans) > 1:
            multi_scan_combinations += 1

        references: list[float] = []
        for scan_number, scan_indices in enumerate(scans, 1):
            voltages = [
                value
                for index in scan_indices
                if (value := parse_number(rows[index].get(VOLTAGE_COLUMN))) is not None and value > 0
            ]
            reference_voltage = max(voltages) if voltages else 0.0
            references.append(reference_voltage)
            group_name = f"scan_{scan_number:02d}"
            reference_text = format_number(reference_voltage) if reference_voltage > 0 else ""
            for index in scan_indices:
                rows[index][SCAN_GROUP_COLUMN] = group_name
                rows[index][SCAN_REFERENCE_COLUMN] = reference_text

        if len(scans) < 2:
            continue
        max_overlap = max(
            (
                common_throttle_count(rows, scans[left], scans[right])
                for left in range(len(scans))
                for right in range(left + 1, len(scans))
            ),
            default=0,
        )
        rounded_voltages = {
            round(value, 1)
            for _, row in indexed_rows
            if (value := parse_number(row.get(VOLTAGE_COLUMN))) is not None
        }
        reference_spread = max(references) - min(references) if references else 0.0
        if (
            max_overlap >= 3
            and reference_spread >= 0.75
            and len(rounded_voltages) > len(indexed_rows) * 0.5
        ):
            legacy_missed_combinations += 1

    return {
        "rows": len(rows),
        "combinations": len(combinations),
        "scan_groups": total_scan_groups,
        "multi_scan_combinations": multi_scan_combinations,
        "legacy_missed_combinations": legacy_missed_combinations,
    }


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"CSV has no header: {path}")
        missing = [column for column in REQUIRED_COLUMNS if column not in reader.fieldnames]
        if missing:
            raise ValueError(f"CSV is missing required columns {missing}: {path}")
        return list(reader.fieldnames), list(reader)


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    output_fields = [
        column
        for column in fieldnames
        if column not in (SCAN_GROUP_COLUMN, SCAN_REFERENCE_COLUMN)
    ] + [SCAN_GROUP_COLUMN, SCAN_REFERENCE_COLUMN]

    file_descriptor, temp_name = tempfile.mkstemp(
        prefix=path.name + ".",
        suffix=".tmp",
        dir=str(path.parent),
    )
    try:
        with os.fdopen(file_descriptor, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=output_fields,
                extrasaction="ignore",
                lineterminator="\n",
            )
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def process(path: Path, write: bool) -> bool:
    fieldnames, rows = read_csv(path)
    previous = [
        (row.get(SCAN_GROUP_COLUMN, ""), row.get(SCAN_REFERENCE_COLUMN, ""))
        for row in rows
    ]
    stats = classify_rows(rows)
    expected = [
        (row.get(SCAN_GROUP_COLUMN, ""), row.get(SCAN_REFERENCE_COLUMN, ""))
        for row in rows
    ]
    current = previous == expected and all(
        column in fieldnames for column in (SCAN_GROUP_COLUMN, SCAN_REFERENCE_COLUMN)
    )

    if write:
        write_csv(path, fieldnames, rows)
        state = "written"
    else:
        state = "current" if current else "needs-update"

    details = " ".join(f"{key}={value}" for key, value in stats.items())
    print(f"{path}: {state} {details}")
    return current or write


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--write", action="store_true", help="write scan metadata to each CSV")
    args = parser.parse_args()

    success = True
    for path in args.paths:
        success = process(path.resolve(), args.write) and success
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())

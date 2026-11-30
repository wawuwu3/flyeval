#!/usr/bin/env python3
"""Generate the static dropdown catalog used by the endurance evaluator."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import OrderedDict
from pathlib import Path

from build_forward_v2_from_remodel import parse_remodel_sql


DB_BACKUP_DIR = "\u6570\u636e\u5e93\u6587\u4ef6/\u5907\u4efd"
TMOTOR_HOBBY_MODELS = frozenset({
    "F1204 KV6500",
    "F100 1100KV",
    "F2004 KV1700",
    "F50 2150KV",
    "F30 3S",
    "F30 4S",
    "F30 6S",
})


def text_key(value: str) -> tuple[str, str]:
    return (value.casefold(), value)


def voltage_key(value: str) -> tuple[int, float | str]:
    try:
        return (0, float(value))
    except ValueError:
        return (1, value.casefold())


def row_key(row: dict[str, str]) -> tuple[str, str, str, str]:
    return (row["MotorBrand"], row["MotorModel"], row["PropModel"], row["VoltageV"])


def number(value: str) -> float:
    try:
        text = str(value).strip()
        if not text or text.upper() == "NULL":
            return 0.0
        return float(text)
    except (TypeError, ValueError):
        return 0.0


def air_density(altitude: float = 0.0, temperature: float = 25.0) -> float:
    rho0 = 1.293
    base = 288.15 - 0.0065 * altitude
    if base <= 0:
        return rho0
    pressure = math.exp(5.25885 * math.log(base) - 18.2573) / 1_000_000
    return rho0 * 273 / (273 + temperature) * pressure / 0.1013


def thrust_at_half_throttle(row: dict[str, str]) -> float | None:
    """Mirror EnduranceEval.php's formula-only 50% dropdown hint."""
    rho0 = 1.293
    rho = air_density()
    kv = number(row["MotorKV"])
    voltage_s = number(row["VoltageV"])
    calc_voltage = voltage_s * 4.0
    max_speed = number(row["MaxSpeed"])
    max_thrust_kg = number(row["MaxThrustKg"]) / 1000.0

    true_max = max_thrust_kg
    ke = 0.0
    kn = 0.0
    nmax = max_speed
    if kv > 0 and calc_voltage > 0 and max_speed > 0 and max_thrust_kg > 0 and rho > 0:
        ke = 0.97 / kv
        kn = (calc_voltage - ke * max_speed) / rho0 / max_speed / max_speed
        if kn > 0:
            disc = ke * ke + 4 * rho * kn * calc_voltage
            if disc > 0:
                nmax = (-ke + math.sqrt(disc)) / 2 / rho / kn
                if nmax <= 0:
                    nmax = max_speed
                true_max = max_thrust_kg * (rho / rho0) * (nmax / max_speed) ** 2

    if true_max <= 0:
        return None
    target_voltage = calc_voltage * 0.5
    if ke > 0 and kn > 0 and rho > 0 and nmax > 0 and target_voltage > 0:
        disc = ke * ke + 4 * rho * kn * target_voltage
        if disc > 0:
            speed = (-ke + math.sqrt(disc)) / 2 / rho / kn
            if speed > 0:
                return max(0.0, min(true_max, true_max * (speed / nmax) ** 2))
    return max(0.0, true_max * 0.25)


def drop_legacy_tmotor_hobby_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return [
        row
        for row in rows
        if not (
            row["MotorBrand"] == "T-MOTOR"
            and row["MotorModel"] in TMOTOR_HOBBY_MODELS
        )
    ]


def merge_sources(
    base_rows: list[dict[str, str]],
    extras: list[tuple[str, list[dict[str, str]]]],
) -> list[dict[str, str]]:
    rows = list(base_rows)
    for mode, extra_rows in extras:
        if mode == "replace_brand":
            brands = {row["MotorBrand"] for row in extra_rows}
            rows = [row for row in rows if row["MotorBrand"] not in brands]
        elif mode == "replace_models":
            models = {(row["MotorBrand"], row["MotorModel"]) for row in extra_rows}
            rows = [row for row in rows if (row["MotorBrand"], row["MotorModel"]) not in models]

        by_key = OrderedDict((row_key(row), row) for row in rows)
        for row in extra_rows:
            by_key[row_key(row)] = row
        rows = list(by_key.values())
    return rows


def build_catalog(rows: list[dict[str, str]], measured_path: Path, source_paths: list[Path]) -> dict[str, object]:
    combinations: dict[str, dict[str, dict[str, dict[str, tuple[str, float | None]]]]] = {}
    for row in rows:
        brand = row["MotorBrand"].strip()
        model = row["MotorModel"].strip()
        prop = row["PropModel"].strip()
        voltage = row["VoltageV"].strip()
        esc = row["RecESC"].strip()
        if not brand or not model or not prop or not voltage:
            continue
        voltage_map = combinations.setdefault(brand, {}).setdefault(model, {}).setdefault(prop, {})
        voltage_map.setdefault(voltage, (esc, thrust_at_half_throttle(row)))

    ordered_combinations: OrderedDict[str, object] = OrderedDict()
    combo_count = 0
    voltage_count = 0
    thrust_50_count = 0
    for brand in sorted(combinations, key=text_key):
        ordered_models: OrderedDict[str, object] = OrderedDict()
        for model in sorted(combinations[brand], key=text_key):
            ordered_props: OrderedDict[str, object] = OrderedDict()
            for prop in sorted(combinations[brand][model], key=text_key):
                voltage_map = combinations[brand][model][prop]
                ordered_props[prop] = [
                    [
                        voltage,
                        voltage_map[voltage][0],
                        round(voltage_map[voltage][1], 2)
                        if voltage_map[voltage][1] is not None
                        else None,
                    ]
                    for voltage in sorted(voltage_map, key=voltage_key)
                ]
                combo_count += 1
                voltage_count += len(voltage_map)
                thrust_50_count += sum(1 for _, thrust in voltage_map.values() if thrust is not None)
            ordered_models[model] = ordered_props
        ordered_combinations[brand] = ordered_models

    measured_raw = json.loads(measured_path.read_text(encoding="utf-8"))
    measured: OrderedDict[str, object] = OrderedDict()
    measured_combo_count = 0
    for brand in sorted(measured_raw, key=text_key):
        if brand not in combinations:
            continue
        measured_models: OrderedDict[str, list[str]] = OrderedDict()
        for model in sorted(measured_raw[brand], key=text_key):
            if model not in combinations[brand]:
                continue
            allowed = set(measured_raw[brand][model])
            props = [
                prop
                for prop in sorted(combinations[brand][model], key=text_key)
                if prop in allowed
            ]
            if props:
                measured_models[model] = props
                measured_combo_count += len(props)
        if measured_models:
            measured[brand] = measured_models

    digest_builder = hashlib.sha256()
    for source_path in source_paths:
        digest_builder.update(source_path.name.encode("utf-8"))
        digest_builder.update(source_path.read_bytes())
    digest = digest_builder.hexdigest()[:16]
    return {
        "schemaVersion": 1,
        "meta": {
            "sources": [source_path.name for source_path in source_paths],
            "sourceSha256": digest,
            "sourceRows": len(rows),
            "brands": len(ordered_combinations),
            "combinations": combo_count,
            "voltageVariants": voltage_count,
            "thrust50Values": thrust_50_count,
            "measuredBrands": len(measured),
            "measuredCombinations": measured_combo_count,
        },
        "combinations": ordered_combinations,
        "measured": measured,
    }


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source-sql",
        default=str(repo_root / DB_BACKUP_DIR / "FlyEval_Final_Database_20260706" / "sql" / "remodel_uavprop10k_test.sql"),
    )
    parser.add_argument(
        "--measured-json",
        default=str(repo_root / "php" / "config" / "shice_combo_whitelist.json"),
    )
    parser.add_argument(
        "--output",
        default=str(repo_root / "data" / "endurance-catalog.js"),
    )
    args = parser.parse_args()

    source_path = Path(args.source_sql).resolve()
    measured_path = Path(args.measured_json).resolve()
    output_path = Path(args.output).resolve()
    incremental_sources = [
        ("replace_brand", repo_root / "数据库文件" / "导入" / "kaiyue_remodel.sql"),
        ("replace_models", repo_root / "数据库文件" / "导入" / "tmotor_hobby_remodel.sql"),
        ("append", repo_root / "数据库文件" / "导入" / "tmotor_store_new_remodel.sql"),
    ]
    source_paths = [source_path] + [path.resolve() for _, path in incremental_sources]
    extras = [(mode, parse_remodel_sql(path)) for mode, path in incremental_sources]
    base_rows = drop_legacy_tmotor_hobby_rows(parse_remodel_sql(source_path))
    rows = merge_sources(base_rows, extras)
    catalog = build_catalog(rows, measured_path, source_paths)
    payload = json.dumps(catalog, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        "// Auto-generated by tools/build_endurance_catalog.py.\n"
        "window.FLYEVAL_CATALOG=" + payload + ";\n",
        encoding="utf-8",
    )

    print("Endurance catalog generated.")
    for key, value in catalog["meta"].items():
        print(f"{key}: {value}")
    print(f"Wrote: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

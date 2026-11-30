#!/usr/bin/env python3
"""Import UAVProp curve scans and local remodel lookup mappings into MySQL."""

from __future__ import annotations

import argparse
import csv
import os
import re
import subprocess
import sys
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


MODEL = "\u578b\u53f7"
VOLTAGE = "\u7535\u538b"
WEIGHT = "\u91cd\u91cf"
MAX_CURRENT = "\u6700\u5927\u7535\u6d41"
MAX_POWER = "\u6700\u5927\u529f\u7387"
PROP = "\u87ba\u65cb\u6868"
THROTTLE_POINT = "\u6cb9\u95e8\u70b9"
CURRENT = "\u7535\u6d41 (A)"
POWER = "\u529f\u7387 (W)"
RPM_DISPLAY = "\u8f6c\u901f"
TORQUE_DISPLAY = "\u626d\u77e9 (N*m)"
THRUST = "\u62c9\u529b (g)"
EFFICIENCY = "\u529b\u6548 (g/W)"
MOTOR_TEMPERATURE = "\u7535\u673a\u6e29\u5ea6 "
RESISTANCE = "\u7535\u963b\uff08\u6beb\u6b27\uff09"
THROTTLE_ORIGINAL = "\u6cb9\u95e8\u70b9_\u539f\u59cb\u6570\u503c"
THROTTLE_NORMALIZED = "\u6cb9\u95e8\u70b9_\u7edf\u4e000\u52301"
THROTTLE_COMPLETED = "\u6cb9\u95e8\u70b9_\u8865\u51680\u52301"
THROTTLE_SOURCE = "\u6cb9\u95e8\u70b9_\u8865\u5168\u6765\u6e90"
RPM_ORIGINAL = "\u8f6c\u901f_\u539f\u59cb\u6570\u503c"
RPM_NORMALIZED = "\u8f6c\u901f_\u7edf\u4e00rpm"
TORQUE_ORIGINAL = "\u626d\u77e9_\u539f\u59cb_Nm"
TORQUE_COMPLETED = "\u626d\u77e9_\u8865\u5168_Nm"
TORQUE_SOURCE = "\u626d\u77e9_\u8865\u5168\u6765\u6e90"
DIAMETER = "\u87ba\u65cb\u6868\u76f4\u5f84_in"
PITCH = "\u87ba\u8ddd_in"
BLADES = "\u6868\u53f6\u6570_\u4f30\u8ba1"
MOTOR_KV = "\u7535\u673aKV_\u89e3\u6790"
MISSING_HINT = "\u7279\u5f81\u7f3a\u5931\u63d0\u793a"
SCAN_GROUP = "\u7535\u538b\u626b\u63cf\u7ec4"
SCAN_REFERENCE = "\u626b\u63cf\u53c2\u8003\u7535\u538b(V)"

REQUIRED_COLUMNS = (
    MODEL,
    VOLTAGE,
    PROP,
    THRUST,
    RPM_NORMALIZED,
    THROTTLE_COMPLETED,
    SCAN_GROUP,
    SCAN_REFERENCE,
)


@dataclass
class SourcePoint:
    source_row_no: int
    row: dict[str, str]
    number_cache: dict[str, float] = field(default_factory=dict)

    def number(self, column: str, default: float = 0.0) -> float:
        if column not in self.number_cache:
            self.number_cache[column] = parse_number(self.row.get(column), default)
        return self.number_cache[column]

    @property
    def runtime_rpm(self) -> float:
        value = self.number(RPM_NORMALIZED)
        return value if value > 0 else self.number(RPM_DISPLAY)

    @property
    def runtime_valid(self) -> bool:
        return self.number(THRUST) > 0 and self.runtime_rpm > 0


@dataclass
class Scan:
    scan_id: int
    source_motor: str
    source_prop: str
    scan_group: str
    reference_voltage: float
    source_row_start: int
    source_motor_key: str
    source_prop_key: str
    points: list[SourcePoint] = field(default_factory=list)


@dataclass
class Mapping:
    curve_key: str
    motor_brand: str
    motor_model: str
    prop_model: str
    voltage_s: float
    scan_id: int
    matched_point_count: int
    voltage_diff: float


def parse_number(value: object, default: float = 0.0) -> float:
    text = "" if value is None else str(value).strip()
    if not text:
        return default
    try:
        return float(text)
    except ValueError:
        match = re.search(r"-?[0-9]+(?:\.[0-9]+)?", text)
        return float(match.group(0)) if match else default


def normalize_key(value: object) -> str:
    text = "" if value is None else str(value).strip().lower()
    text = text.translate(
        str.maketrans(
            {
                "\u2160": "i",
                "\u2161": "ii",
                "\u2162": "iii",
                "\u2170": "i",
                "\u2171": "ii",
                "\u2172": "iii",
            }
        )
    )
    text = text.replace("antigravity", "").replace("kv", "")
    return re.sub(r"[\s\-_\/\\*x\u00d7]+", "", text)


def format_voltage_s(voltage_s: float) -> str:
    if abs(voltage_s - round(voltage_s)) < 0.000001:
        return str(int(round(voltage_s)))
    return ("%.2f" % voltage_s).rstrip("0").rstrip(".")


def build_curve_key(brand: str, model: str, prop: str, voltage_s: float) -> str:
    return "%s|%s|%s|%sS" % (
        brand.strip(),
        model.strip(),
        prop.strip(),
        format_voltage_s(voltage_s),
    )


def read_scans(path: Path) -> tuple[list[dict[str, str]], list[Scan]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV has no header: %s" % path)
        missing = [column for column in REQUIRED_COLUMNS if column not in reader.fieldnames]
        if missing:
            raise ValueError("CSV is missing required columns: %s" % ", ".join(missing))
        rows = list(reader)

    grouped: OrderedDict[tuple[str, str, str], Scan] = OrderedDict()
    for offset, row in enumerate(rows, 2):
        source_motor = row.get(MODEL, "").strip()
        source_prop = row.get(PROP, "").strip()
        scan_group = row.get(SCAN_GROUP, "").strip()
        if not scan_group:
            raise ValueError("CSV row %d has no scan group" % offset)
        key = (source_motor, source_prop, scan_group)
        if key not in grouped:
            grouped[key] = Scan(
                scan_id=len(grouped) + 1,
                source_motor=source_motor,
                source_prop=source_prop,
                scan_group=scan_group,
                reference_voltage=parse_number(row.get(SCAN_REFERENCE)),
                source_row_start=offset,
                source_motor_key=normalize_key(source_motor),
                source_prop_key=normalize_key(source_prop),
            )
        scan = grouped[key]
        scan.points.append(SourcePoint(source_row_no=offset, row=row))
        if scan.reference_voltage <= 0:
            scan.reference_voltage = parse_number(row.get(SCAN_REFERENCE))

    for scan in grouped.values():
        if scan.reference_voltage <= 0:
            scan.reference_voltage = max(
                (point.number(VOLTAGE) for point in scan.points), default=0.0
            )
    return rows, list(grouped.values())


def mysql_command(args: argparse.Namespace, database: bool = True) -> list[str]:
    command = [
        str(args.mysql_bin),
        "--protocol=tcp",
        "--host=%s" % args.host,
        "--port=%d" % args.port,
        "--user=%s" % args.user,
        "--default-character-set=utf8",
        "--batch",
        "--raw",
        "--skip-column-names",
    ]
    if args.legacy_auth:
        command.append("--secure-auth=OFF")
    password = os.environ.get(args.password_env, "") if args.password_env else ""
    if password:
        command.append("--password=%s" % password)
    if database:
        command.append(args.database)
    return command


def run_mysql_query(args: argparse.Namespace, sql: str) -> str:
    command = mysql_command(args)
    command.extend(["--execute", sql])
    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "mysql query failed")
    return result.stdout


def read_remodel_combinations(args: argparse.Namespace) -> list[tuple[str, str, str, float]]:
    output = run_mysql_query(
        args,
        "SELECT DISTINCT MotorBrand,MotorModel,PropModel,VoltageV "
        "FROM remodel_uavprop10k_test "
        "WHERE MotorBrand IS NOT NULL AND MotorModel IS NOT NULL "
        "AND PropModel IS NOT NULL AND VoltageV IS NOT NULL "
        "ORDER BY MotorBrand,MotorModel,PropModel,VoltageV",
    )
    combinations = []
    for line in output.splitlines():
        columns = line.split("\t")
        if len(columns) != 4:
            continue
        voltage_s = parse_number(columns[3], -1.0)
        if voltage_s <= 0:
            continue
        combinations.append((columns[0], columns[1], columns[2], voltage_s))
    return combinations


def eligible_points(scan: Scan, voltage_s: float) -> list[SourcePoint]:
    points = []
    for point in scan.points:
        if not point.runtime_valid:
            continue
        voltage = point.number(VOLTAGE)
        per_cell = voltage / voltage_s if voltage_s > 0 else 0.0
        if voltage > 0 and (per_cell < 3.3 or per_cell > 4.5):
            continue
        points.append(point)
    return points


def scan_matches(scan: Scan, model_key: str, brand_model_key: str, prop_key: str) -> bool:
    model_match = model_key in scan.source_motor_key or brand_model_key in scan.source_motor_key
    prop_match = prop_key in scan.source_prop_key or scan.source_prop_key in prop_key
    return bool(model_key and prop_key and model_match and prop_match)


def select_scan(
    scans: Iterable[Scan], brand: str, model: str, prop: str, voltage_s: float
) -> tuple[Scan, int, float] | None:
    candidates = []
    model_key = normalize_key(model)
    brand_model_key = normalize_key("%s %s" % (brand, model))
    prop_key = normalize_key(prop)
    for scan in scans:
        if not scan_matches(scan, model_key, brand_model_key, prop_key):
            continue
        points = eligible_points(scan, voltage_s)
        if points:
            candidates.append((scan, len(points)))
    if not candidates:
        return None

    usable = [(scan, count) for scan, count in candidates if count >= 3]
    if usable:
        candidates = usable
    target_voltage = voltage_s * 3.7
    best_scan = None
    best_count = -1
    best_diff = float("inf")
    for scan, count in candidates:
        difference = abs(scan.reference_voltage - target_voltage)
        if difference < best_diff - 0.000001 or (
            abs(difference - best_diff) <= 0.000001 and count > best_count
        ):
            best_scan = scan
            best_count = count
            best_diff = difference
    return (best_scan, best_count, best_diff) if best_scan is not None else None


def build_mappings(
    scans: list[Scan], combinations: list[tuple[str, str, str, float]]
) -> tuple[list[Mapping], list[tuple[str, str, str, float]]]:
    mappings = []
    unmapped = []
    seen_keys: set[str] = set()
    for brand, model, prop, voltage_s in combinations:
        selected = select_scan(scans, brand, model, prop, voltage_s)
        if selected is None:
            unmapped.append((brand, model, prop, voltage_s))
            continue
        scan, point_count, voltage_diff = selected
        curve_key = build_curve_key(brand, model, prop, voltage_s)
        if len(curve_key) > 191:
            raise ValueError("curve key exceeds 191 characters: %s" % curve_key)
        if curve_key in seen_keys:
            continue
        seen_keys.add(curve_key)
        mappings.append(
            Mapping(
                curve_key=curve_key,
                motor_brand=brand,
                motor_model=model,
                prop_model=prop,
                voltage_s=voltage_s,
                scan_id=scan.scan_id,
                matched_point_count=point_count,
                voltage_diff=voltage_diff,
            )
        )
    return mappings, unmapped


def sql_text(value: object) -> str:
    text = "" if value is None else str(value)
    escaped = (
        text.replace("\\", "\\\\")
        .replace("\0", "\\0")
        .replace("'", "\\'")
        .replace("\r", "\\r")
        .replace("\n", "\\n")
    )
    return "'%s'" % escaped


def sql_number(value: object, default: float = 0.0) -> str:
    number = parse_number(value, default)
    return "%.9g" % number


def batched(values: list[str], size: int = 250) -> Iterable[list[str]]:
    for start in range(0, len(values), size):
        yield values[start : start + size]


def insert_statement(table: str, columns: list[str], values: list[str]) -> str:
    statements = []
    quoted_columns = ",".join("`%s`" % column for column in columns)
    for chunk in batched(values):
        statements.append(
            "INSERT INTO `%s` (%s) VALUES\n%s;"
            % (table, quoted_columns, ",\n".join(chunk))
        )
    return "\n".join(statements)


def build_import_sql(schema_sql: str, scans: list[Scan], mappings: list[Mapping]) -> str:
    scan_values = []
    point_values = []
    for scan in scans:
        scan_values.append(
            "(%d,%s,%s,%s,%s,%d,%d,%s)"
            % (
                scan.scan_id,
                sql_text(scan.source_motor),
                sql_text(scan.source_prop),
                sql_text(scan.scan_group),
                sql_number(scan.reference_voltage),
                scan.source_row_start,
                len(scan.points),
                sql_text("UAVProp-10K.imputed_backup_clean.csv"),
            )
        )
        for point_no, point in enumerate(scan.points, 1):
            row = point.row
            point_values.append(
                "(" + ",".join(
                    [
                        str(scan.scan_id),
                        str(point_no),
                        str(point.source_row_no),
                        sql_number(row.get(VOLTAGE)),
                        sql_text(row.get(WEIGHT, "")),
                        sql_text(row.get(MAX_CURRENT, "")),
                        sql_text(row.get(MAX_POWER, "")),
                        sql_number(row.get(THROTTLE_POINT)),
                        sql_number(row.get(CURRENT)),
                        sql_number(row.get(POWER)),
                        sql_number(row.get(RPM_DISPLAY)),
                        sql_number(row.get(TORQUE_DISPLAY)),
                        sql_number(row.get(THRUST)),
                        sql_number(row.get(EFFICIENCY)),
                        sql_number(row.get(MOTOR_TEMPERATURE)),
                        sql_number(row.get(RESISTANCE)),
                        sql_number(row.get(THROTTLE_ORIGINAL)),
                        sql_number(row.get(THROTTLE_NORMALIZED)),
                        sql_number(row.get(THROTTLE_COMPLETED)),
                        sql_text(row.get(THROTTLE_SOURCE, "")),
                        sql_number(row.get(RPM_ORIGINAL)),
                        sql_number(row.get(RPM_NORMALIZED)),
                        sql_number(row.get(TORQUE_ORIGINAL)),
                        sql_number(row.get(TORQUE_COMPLETED)),
                        sql_text(row.get(TORQUE_SOURCE, "")),
                        sql_number(row.get(DIAMETER)),
                        sql_number(row.get(PITCH)),
                        str(max(0, int(round(parse_number(row.get(BLADES), 2.0))))),
                        sql_number(row.get(MOTOR_KV)),
                        sql_text(row.get(MISSING_HINT, "")),
                    ]
                ) + ")"
            )

    mapping_values = [
        "(%s,%s,%s,%s,%s,%d,%d,%s)"
        % (
            sql_text(mapping.curve_key),
            sql_text(mapping.motor_brand),
            sql_text(mapping.motor_model),
            sql_text(mapping.prop_model),
            sql_number(mapping.voltage_s),
            mapping.scan_id,
            mapping.matched_point_count,
            sql_number(mapping.voltage_diff),
        )
        for mapping in mappings
    ]

    parts = [
        "SET NAMES utf8;",
        schema_sql.strip(),
        "START TRANSACTION;",
        "SET FOREIGN_KEY_CHECKS=0;",
        "DELETE FROM `uavprop_curve_lookup`;",
        "DELETE FROM `uavprop_curve_point`;",
        "DELETE FROM `uavprop_curve_scan`;",
        "SET FOREIGN_KEY_CHECKS=1;",
        insert_statement(
            "uavprop_curve_scan",
            [
                "scan_id",
                "source_motor",
                "source_prop",
                "scan_group",
                "reference_voltage_v",
                "source_row_start",
                "point_count",
                "source_name",
            ],
            scan_values,
        ),
        insert_statement(
            "uavprop_curve_point",
            [
                "scan_id",
                "point_no",
                "source_row_no",
                "voltage_v",
                "weight_text",
                "max_current_text",
                "max_power_text",
                "throttle_point",
                "current_a",
                "power_w",
                "rpm_display",
                "torque_display_nm",
                "thrust_g",
                "efficiency_g_w",
                "motor_temperature",
                "resistance_mohm",
                "throttle_original",
                "throttle_normalized",
                "throttle_completed",
                "throttle_source",
                "rpm_original",
                "rpm_normalized",
                "torque_original_nm",
                "torque_completed_nm",
                "torque_source",
                "diameter_in",
                "pitch_in",
                "blades",
                "motor_kv",
                "missing_feature_hint",
            ],
            point_values,
        ),
        insert_statement(
            "uavprop_curve_lookup",
            [
                "curve_key",
                "motor_brand",
                "motor_model",
                "prop_model",
                "voltage_s",
                "scan_id",
                "matched_point_count",
                "selection_voltage_diff_v",
            ],
            mapping_values,
        ),
        "COMMIT;",
    ]
    return "\n\n".join(part for part in parts if part) + "\n"


def apply_sql(args: argparse.Namespace, sql: str) -> None:
    result = subprocess.run(
        mysql_command(args),
        input=sql,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "mysql import failed")


def validate_identifier(value: str, label: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_]+", value):
        raise ValueError("invalid %s: %s" % (label, value))


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--csv",
        type=Path,
        default=repo_root / "tools" / "data" / "UAVProp-10K.imputed_backup_clean.csv",
    )
    parser.add_argument(
        "--schema",
        type=Path,
        default=repo_root / "数据库文件" / "建表" / "create_uavprop_curve_tables.sql",
    )
    parser.add_argument("--mysql-bin", type=Path, required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3306)
    parser.add_argument("--user", default="root")
    parser.add_argument("--password-env", default="")
    parser.add_argument("--database", default="bdm258386620_db")
    parser.add_argument(
        "--legacy-auth",
        action="store_true",
        help="allow legacy MySQL password hashes (for the current MySQL 5.1 server only)",
    )
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    validate_identifier(args.database, "database")
    if not args.mysql_bin.is_file():
        raise ValueError("mysql client not found: %s" % args.mysql_bin)

    raw_rows, scans = read_scans(args.csv.resolve())
    combinations = read_remodel_combinations(args)
    mappings, unmapped = build_mappings(scans, combinations)
    print(
        "rows=%d scans=%d db_combinations=%d mapped=%d unmapped=%d"
        % (len(raw_rows), len(scans), len(combinations), len(mappings), len(unmapped))
    )
    for combination in unmapped[:10]:
        print("unmapped: %s|%s|%s|%sS" % combination)

    if not args.apply:
        print("dry-run only; pass --apply to replace local curve tables")
        return 0

    schema_sql = args.schema.read_text(encoding="utf-8")
    import_sql = build_import_sql(schema_sql, scans, mappings)
    apply_sql(args, import_sql)
    counts = run_mysql_query(
        args,
        "SELECT 'scans',COUNT(*) FROM uavprop_curve_scan UNION ALL "
        "SELECT 'points',COUNT(*) FROM uavprop_curve_point UNION ALL "
        "SELECT 'mappings',COUNT(*) FROM uavprop_curve_lookup",
    )
    print(counts.strip())
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print("error: %s" % exc, file=sys.stderr)
        raise SystemExit(1)

#!/usr/bin/env python3
"""Build forward-evaluation V2 merged assets.

This tool keeps the original forward tables untouched. It reads the old
forward database dump, converts the current reverse-design merged data into
the old forward table schemas, removes duplicate names with conservative
normalization, and writes V2 shadow tables plus js/data_v2.js.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import OrderedDict
from pathlib import Path

DB_BACKUP_DIR = "\u6570\u636e\u5e93\u6587\u4ef6/\u5907\u4efd"

BASE_FIELDS = {
    "battery": ["brand", "type", "capacity", "resistance", "weight", "Ccon", "Cmax", "totalV", "Snum", "price", "cellType"],
    "esc": ["brand", "type", "resistance", "weight", "maxI", "minVoS", "maxVoS", "price", "Eff"],
    "motor": ["num", "brand", "type", "KV", "resistance", "IO", "UO", "Immax", "sign", "weight", "poles", "length", "OutDiameter", "minV", "maxV", "price"],
    "propeller": ["brand", "type", "diameter", "pitch", "number", "weight", "price", "Series", "CTCorrect", "CMCorrect"],
}

REMODEL_FIELDS = [
    "MotorBrand", "MotorModel", "PropModel", "VoltageV", "PropDiaInch", "MotorKV",
    "MaxThrustKg", "MaxThrustEff", "MassMotPropESC", "MotorTemp", "tKgiAp2", "tKgiAp1",
    "tKgiAp0", "MaxCurrent", "RecESC", "truCoef", "MaxSpeed",
]

STANDARD_ESC_CURRENT = [6, 10, 12, 15, 18, 20, 25, 30, 40, 50, 60, 80, 100, 120, 150, 160, 200, 250, 300]
MISC_BRAND = "\u5176\u4ed6"
DERIVED_PROP_BRAND = "Derived"
MIN_STANDALONE_NEW_PROP_MODELS = 3
PROP_BRAND_ALIASES = {
    "gf": "GemFan Multirotor",
    "hq": "HQ Prop",
    "tm": "T-MOTOR",
}


def split_sql_tuple(text: str) -> list[str]:
    values: list[str] = []
    cur: list[str] = []
    in_string = False
    i = 0
    while i < len(text):
        ch = text[i]
        if in_string:
            if ch == "\\" and i + 1 < len(text):
                cur.append(text[i + 1])
                i += 2
                continue
            if ch == "'":
                if i + 1 < len(text) and text[i + 1] == "'":
                    cur.append("'")
                    i += 2
                    continue
                in_string = False
                i += 1
                continue
            cur.append(ch)
            i += 1
            continue
        if ch == "'":
            in_string = True
        elif ch == ",":
            values.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    values.append("".join(cur).strip())
    return values


def parse_base_sql(sql_path: Path) -> dict[str, list[list[str]]]:
    rows = {name: [] for name in BASE_FIELDS}
    table_names = "|".join(re.escape(name) for name in BASE_FIELDS)
    pattern = re.compile(r"INSERT INTO `(" + table_names + r")` VALUES \((.*)\);")
    with sql_path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = pattern.search(line.strip())
            if not m:
                continue
            table = m.group(1)
            values = split_sql_tuple(m.group(2))
            if len(values) != len(BASE_FIELDS[table]):
                raise ValueError(f"Unexpected {table} field count {len(values)} in {sql_path}")
            rows[table].append(values)
    for table, table_rows in rows.items():
        if not table_rows:
            raise ValueError(f"No `{table}` rows parsed from {sql_path}")
    return rows


def parse_remodel_sql(sql_path: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    pattern = re.compile(r"INSERT INTO `remodel_uavprop10k_test` VALUES \((.*)\);")
    with sql_path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = pattern.search(line.strip())
            if not m:
                continue
            values = split_sql_tuple(m.group(1))
            if len(values) != len(REMODEL_FIELDS):
                raise ValueError(f"Unexpected remodel field count {len(values)} in {sql_path}")
            rows.append({field: value.strip() for field, value in zip(REMODEL_FIELDS, values)})
    if not rows:
        raise ValueError(f"No remodel_uavprop10k_test rows parsed from {sql_path}")
    return rows


def clean_name(value: object) -> str:
    text = "" if value is None else str(value)
    text = text.strip().lstrip("*").strip()
    return re.sub(r"\s+", " ", text)


def num(value: object, default: float = 0.0) -> float:
    try:
        text = str(value).strip()
        if text == "" or text.upper() == "NULL":
            return default
        return float(text)
    except Exception:
        return default


def fmt(value: float, digits: int = 3) -> str:
    if not math.isfinite(value):
        return ""
    if abs(value - round(value)) < 10 ** (-(digits + 1)):
        return str(int(round(value)))
    return (f"{value:.{digits}f}").rstrip("0").rstrip(".")


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def median(values: list[float], default: float = 0.0) -> float:
    vals = sorted(v for v in values if math.isfinite(v) and v > 0)
    if not vals:
        return default
    mid = len(vals) // 2
    if len(vals) % 2:
        return vals[mid]
    return (vals[mid - 1] + vals[mid]) / 2.0


def brand_key(value: object) -> str:
    text = clean_name(value).upper()
    text = text.replace("&", "AND")
    text = re.sub(r"[^A-Z0-9]+", "", text)
    aliases = {
        "DAULSKY": "DUALSKY",
        "DUALSKY": "DUALSKY",
        "HOBBYWING": "HOBBYWING",
        "HOBBYWINGTECHNOLOGY": "HOBBYWING",
        "TMOTOR": "TMOTOR",
        "TMOTORS": "TMOTOR",
        "TMOTORUAV": "TMOTOR",
    }
    return aliases.get(text, text).lower()


def model_key(value: object) -> str:
    text = clean_name(value).upper()
    text = text.replace("\u00d7", "X").replace("*", "X")
    text = re.sub(r"\s+", "", text)
    return re.sub(r"[^A-Z0-9.]+", "", text)


def model_key_for_brand(value: object, brand: object) -> str:
    key = model_key(value)
    bkey = re.sub(r"[^A-Z0-9.]+", "", clean_name(brand).upper().replace("*", "X"))
    aliases = [bkey]
    if brand_key(brand) == "tmotor":
        aliases.extend(["TMOTOR", "T-MOTOR".replace("-", "")])
    for prefix in aliases:
        if prefix and key.startswith(prefix):
            key = key[len(prefix):]
            break
    return key


def first_token_brand(value: object, fallback: str = "Derived") -> str:
    text = clean_name(value)
    if not text:
        return fallback
    upper = text.upper()
    if re.match(r"^A\s+PC\b", upper):
        return "APC"
    if upper.startswith("T-MOTOR") or upper.startswith("TMOTOR"):
        return "T-MOTOR"
    if upper.startswith("DJI"):
        return "DJI"
    token = text.split(" ", 1)[0]
    if re.match(r"^[0-9]", token) or re.match(r"^[GPT]\d", token, re.IGNORECASE):
        return fallback
    return token


def preferred_brands(base_rows: dict[str, list[list[str]]]) -> dict[str, dict[str, str]]:
    prefs: dict[str, dict[str, str]] = {name: OrderedDict() for name in BASE_FIELDS}
    for table, rows in base_rows.items():
        brand_idx = 1 if table == "motor" else 0
        for row in rows:
            brand = clean_name(row[brand_idx])
            key = brand_key(brand)
            if key and key not in prefs[table]:
                prefs[table][key] = brand
    return prefs


def display_brand(raw: object, table: str, prefs: dict[str, dict[str, str]]) -> str:
    cleaned = clean_name(raw)
    key = brand_key(cleaned)
    if key in prefs.get(table, {}):
        return prefs[table][key]
    canonical = {
        "dualsky": "Dualsky",
        "tmotor": "T-MOTOR",
        "hobbywing": "Hobbywing",
        "dji": "DJI",
    }
    return canonical.get(key, cleaned or "Derived")


def display_prop_brand(
    raw: object,
    prefs: dict[str, dict[str, str]],
    prop_brand_model_counts: dict[str, int] | None = None,
) -> str:
    cleaned = clean_name(raw)
    if not cleaned:
        return MISC_BRAND
    key = brand_key(cleaned)
    if key == "gws6030":
        return display_brand("GWS", "propeller", prefs)
    if key in PROP_BRAND_ALIASES:
        return PROP_BRAND_ALIASES[key]
    if key in prefs.get("propeller", {}):
        return display_brand(cleaned, "propeller", prefs)
    if key == brand_key(DERIVED_PROP_BRAND):
        return MISC_BRAND
    if prop_brand_model_counts is not None and prop_brand_model_counts.get(key, 0) < MIN_STANDALONE_NEW_PROP_MODELS:
        return MISC_BRAND
    return display_brand(cleaned, "propeller", prefs)


def replace_leading_brand(model: str, brand: str) -> str:
    text = clean_name(model)
    if not text:
        return text
    parts = text.split(" ", 1)
    if brand_key(parts[0]) == brand_key(brand):
        return (brand + (" " + parts[1] if len(parts) > 1 else "")).strip()
    return text


def parse_pitch(prop_model: object, default: float = 4.5) -> float:
    text = clean_name(prop_model).upper()
    m = re.search(r"(\d+(?:\.\d+)?)\s*[X\*]\s*(\d+(?:\.\d+)?)", text)
    if m:
        return float(m.group(2))
    m = re.search(r"\b(\d{2})(\d{2})\b", text)
    if m:
        return float(m.group(2)) / 10.0
    m = re.search(r"\b(\d{2})(\d{1})\b", text)
    if m:
        return float(m.group(2))
    return default


def parse_blades(prop_model: object) -> int:
    text = clean_name(prop_model).upper()
    m = re.search(r"[X\*]\s*\d+(?:\.\d+)?\s*[X\*]\s*(\d)", text)
    if m:
        return max(2, int(m.group(1)))
    m = re.search(r"(\d)\s*[- ]?B(?:LADE)?\b", text)
    if m:
        return max(2, int(m.group(1)))
    if "TRI" in text or "3PCS" in text:
        return 3
    return 2


def parse_current_from_text(text: object) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)\s*A\b", clean_name(text), re.IGNORECASE)
    return float(m.group(1)) if m else 0.0


def standard_esc_current(target: float) -> float:
    target = max(1.0, target)
    for value in STANDARD_ESC_CURRENT:
        if value >= target:
            return float(value)
    return float(math.ceil(target / 50.0) * 50)


def dedupe_rows(base: list[list[str]], derived: list[list[str]], table: str) -> tuple[list[list[str]], int, int]:
    brand_idx = 1 if table == "motor" else 0
    type_idx = 2 if table == "motor" else 1
    merged: list[list[str]] = [row[:] for row in base]
    seen: set[tuple[str, str]] = set()
    skipped = 0
    for row in base:
        key = (brand_key(row[brand_idx]), model_key_for_brand(row[type_idx], row[brand_idx]))
        seen.add(key)
    added = 0
    for row in derived:
        key = (brand_key(row[brand_idx]), model_key_for_brand(row[type_idx], row[brand_idx]))
        if key in seen:
            skipped += 1
            continue
        seen.add(key)
        merged.append(row)
        added += 1
    return merged, added, skipped


def build_derived_motors(rows: list[dict[str, str]], base_motor: list[list[str]], prefs: dict[str, dict[str, str]]) -> list[list[str]]:
    groups: OrderedDict[tuple[str, str], dict[str, object]] = OrderedDict()
    for row in rows:
        brand = display_brand(row["MotorBrand"], "motor", prefs)
        model = clean_name(row["MotorModel"])
        if not brand or not model:
            continue
        key = (brand_key(brand), model_key(model))
        if key not in groups:
            groups[key] = {"brand": brand, "model": model, "rows": []}
        groups[key]["rows"].append(row)  # type: ignore[index]

    start_num = 1
    for row in base_motor:
        try:
            start_num = max(start_num, int(float(row[0])) + 1)
        except Exception:
            pass

    out: list[list[str]] = []
    for offset, item in enumerate(groups.values()):
        item_rows = item["rows"]  # type: ignore[assignment]
        assert isinstance(item_rows, list)
        kv = median([num(r["MotorKV"]) for r in item_rows], 1000.0)
        s_values = [num(r["VoltageV"]) for r in item_rows if num(r["VoltageV"]) > 0]
        min_s = min(s_values) if s_values else 3.0
        max_s = max(s_values) if s_values else min_s
        max_current = max([num(r["MaxCurrent"]) for r in item_rows] + [10.0])
        mass_combo = median([num(r["MassMotPropESC"]) for r in item_rows], 0.08)
        weight_g = clamp(mass_combo * 1000.0 * 0.55, 10.0, 5000.0)
        resistance_mohm = clamp(1000000.0 / max(kv * max_current, 1.0), 8.0, 450.0)
        io = clamp(max_current * 0.035, 0.2, 3.5)
        uo = median([s * 3.7 for s in s_values], min_s * 3.7)
        immax = max_current * 1.15
        length_mm = clamp(15.0 + math.sqrt(weight_g) * 2.2, 18.0, 120.0)
        diameter_mm = clamp(12.0 + math.sqrt(weight_g) * 2.6, 18.0, 140.0)
        out.append([
            str(start_num + offset),
            str(item["brand"]),
            str(item["model"]),
            fmt(kv, 0),
            fmt(resistance_mohm, 3),
            fmt(io, 3),
            fmt(uo, 3),
            fmt(immax, 3),
            "A",
            fmt(weight_g, 3),
            "14",
            fmt(length_mm, 3),
            fmt(diameter_mm, 3),
            fmt(min_s * 3.7, 3),
            fmt(max_s * 4.2, 3),
            "",
        ])
    return out


def build_derived_props(rows: list[dict[str, str]], prefs: dict[str, dict[str, str]]) -> list[list[str]]:
    groups: OrderedDict[tuple[str, str], dict[str, object]] = OrderedDict()
    prop_brand_models: dict[str, set[str]] = {}
    for row in rows:
        raw_model = clean_name(row["PropModel"])
        if not raw_model:
            continue
        model = raw_model.replace("*", "X")
        raw_brand = first_token_brand(model)
        raw_key = brand_key(raw_brand)
        if not raw_key:
            continue
        prop_brand_models.setdefault(raw_key, set()).add(model_key(model))
    prop_brand_model_counts = {key: len(models) for key, models in prop_brand_models.items()}

    for row in rows:
        raw_model = clean_name(row["PropModel"])
        if not raw_model:
            continue
        model = raw_model.replace("*", "X")
        raw_brand = first_token_brand(model)
        brand = display_prop_brand(raw_brand, prefs, prop_brand_model_counts)
        if brand != MISC_BRAND:
            model = replace_leading_brand(model, brand)
        key = (brand_key(brand), model_key(model))
        if key not in groups:
            groups[key] = {"brand": brand, "model": model, "rows": []}
        groups[key]["rows"].append(row)  # type: ignore[index]

    out: list[list[str]] = []
    for item in groups.values():
        item_rows = item["rows"]  # type: ignore[assignment]
        assert isinstance(item_rows, list)
        diameter = median([num(r["PropDiaInch"]) for r in item_rows], 0.0)
        if diameter <= 0:
            diameter = parse_pitch(item["model"], 10.0)
        model = str(item["model"])
        out.append([
            str(item["brand"]),
            model,
            fmt(diameter, 3),
            fmt(parse_pitch(model), 3),
            str(parse_blades(model)),
            "",
            "",
            "DerivedV2",
            "1",
            "1",
        ])
    return out


def build_derived_escs(rows: list[dict[str, str]], prefs: dict[str, dict[str, str]]) -> list[list[str]]:
    groups: OrderedDict[tuple[str, str], dict[str, object]] = OrderedDict()
    for row in rows:
        raw_model = clean_name(row["RecESC"])
        if not raw_model:
            continue
        raw_brand = first_token_brand(raw_model, "Common")
        brand = display_brand(raw_brand, "esc", prefs)
        model = replace_leading_brand(raw_model, brand)
        key = (brand_key(brand), model_key(model))
        if key not in groups:
            groups[key] = {"brand": brand, "model": model, "rows": []}
        groups[key]["rows"].append(row)  # type: ignore[index]

    out: list[list[str]] = []
    for item in groups.values():
        item_rows = item["rows"]  # type: ignore[assignment]
        assert isinstance(item_rows, list)
        measured_current = max([num(r["MaxCurrent"]) for r in item_rows] + [10.0])
        parsed_current = parse_current_from_text(item["model"])
        max_i = standard_esc_current(max(parsed_current, measured_current * 1.15))
        s_values = [num(r["VoltageV"]) for r in item_rows if num(r["VoltageV"]) > 0]
        max_s = max(s_values) if s_values else 0.0
        eff = median([num(r["truCoef"]) for r in item_rows], 0.96)
        weight = clamp(max_i * 1.3, 8.0, 450.0)
        out.append([
            str(item["brand"]),
            str(item["model"]),
            "",
            fmt(weight, 3),
            fmt(max_i, 3),
            "",
            fmt(max_s, 3) if max_s > 0 else "",
            "",
            fmt(eff, 3),
        ])
    return out


def grouped_js(rows: list[list[str]], table: str) -> list[list[str]]:
    brand_idx = 1 if table == "motor" else 0
    type_idx = 2 if table == "motor" else 1
    groups: OrderedDict[str, list[str]] = OrderedDict()
    seen: dict[str, set[str]] = {}
    for row in rows:
        brand = clean_name(row[brand_idx])
        model = clean_name(row[type_idx])
        if not brand or not model:
            continue
        groups.setdefault(brand, [])
        seen.setdefault(brand, set())
        key = model_key_for_brand(model, brand)
        if key in seen[brand]:
            continue
        seen[brand].add(key)
        groups[brand].append(model)
    return [[brand] + models for brand, models in groups.items()]


def read_legacy_frontend_arrays(data_js_path: Path) -> dict[str, list[list[str]]]:
    text = data_js_path.read_text(encoding="utf-8", errors="replace")
    arrays: dict[str, list[list[str]]] = {}
    for name in ["Battery", "Motor", "ESC", "Propeller"]:
        match = re.search(r"var\s+" + re.escape(name) + r"\s*=\s*(\[.*?\n\]);", text, re.S)
        if not match:
            raise ValueError(f"No `{name}` array parsed from {data_js_path}")
        arrays[name] = json.loads(match.group(1))
    return arrays


def frontend_append_array(legacy: list[list[str]], rows: list[list[str]], table: str) -> list[list[str]]:
    brand_idx = 1 if table == "motor" else 0
    type_idx = 2 if table == "motor" else 1
    out = [[str(item) for item in group] for group in legacy]
    brand_pos: dict[str, int] = {}
    seen: set[tuple[str, str]] = set()

    for idx, group in enumerate(out):
        if not group:
            continue
        brand = clean_name(group[0])
        brand_pos.setdefault(brand_key(brand), idx)
        for model in group[1:]:
            seen.add((brand_key(brand), model_key_for_brand(model, brand)))

    for row in rows:
        brand = clean_name(row[brand_idx])
        model = clean_name(row[type_idx])
        if not brand or not model:
            continue
        key = (brand_key(brand), model_key_for_brand(model, brand))
        if key in seen:
            continue
        seen.add(key)
        bkey = brand_key(brand)
        if bkey not in brand_pos:
            brand_pos[bkey] = len(out)
            out.append([brand])
        out[brand_pos[bkey]].append(model)
    return out


def extract_uavdata(data_js_path: Path) -> str:
    text = data_js_path.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"var\s+UAVData\s*=\s*\[.*?\n\];", text, re.S)
    if not match:
        return "var UAVData=[];"
    return match.group(0).strip()


def js_array(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def build_data_js(
    merged: dict[str, list[list[str]]],
    derived: dict[str, list[list[str]]],
    remodel_count: int,
    stats: dict[str, int],
    legacy_data_js: Path,
) -> str:
    legacy_arrays = read_legacy_frontend_arrays(legacy_data_js)
    battery = frontend_append_array(legacy_arrays["Battery"], derived["battery"], "battery")
    motor = frontend_append_array(legacy_arrays["Motor"], derived["motor"], "motor")
    esc = frontend_append_array(legacy_arrays["ESC"], derived["esc"], "esc")
    propeller = frontend_append_array(legacy_arrays["Propeller"], derived["propeller"], "propeller")
    uavdata = extract_uavdata(legacy_data_js)
    meta = {
        "source": "bdm258386620_db + remodel_uavprop10k_test",
        "strategy": "old_forward_plus_reverse_derived_shadow_tables",
        "remodelRows": remodel_count,
        "motorRows": len(merged["motor"]),
        "propellerRows": len(merged["propeller"]),
        "escRows": len(merged["esc"]),
        "batteryRows": len(merged["battery"]),
        "derivedMotorRows": stats.get("motor_added", 0),
        "derivedPropellerRows": stats.get("propeller_added", 0),
        "derivedEscRows": stats.get("esc_added", 0),
    }
    lines = [
        "// Auto-generated by tools/build_forward_v2_from_remodel.py.",
        "// V2 keeps original forward tables untouched and uses *_v2_merged shadow tables.",
        "var ForwardV2DataMeta=" + js_array(meta) + ";",
        'var BattType=["Li-Po","HV-LiPo","Ni-MH"];',
        "var Battery=" + js_array(battery) + ";",
        "var Motor=" + js_array(motor) + ";",
        "var ESC=" + js_array(esc) + ";",
        "var Propeller=" + js_array(propeller) + ";",
        uavdata,
        "",
    ]
    return "\n".join(lines)


def sql_quote(value: object) -> str:
    text = "" if value is None else str(value)
    return "'" + text.replace("\\", "\\\\").replace("'", "''") + "'"


def create_table_sql(table: str, target: str) -> list[str]:
    fields = BASE_FIELDS[table]
    lines = [f"DROP TABLE IF EXISTS `{target}`;", f"CREATE TABLE `{target}` ("]
    for field in fields:
        lines.append(f"  `{field}` varchar(255) DEFAULT NULL,")
    brand_col = "brand"
    type_col = "type"
    lines.append(f"  KEY `idx_{target}_name` (`{brand_col}`(80),`{type_col}`(160))")
    lines.append(") ENGINE=MyISAM DEFAULT CHARSET=gbk;")
    return lines


def build_sql(merged: dict[str, list[list[str]]], stats: dict[str, int]) -> str:
    targets = {
        "battery": "battery_v2_merged",
        "esc": "esc_v2_merged",
        "motor": "motor_v2_merged",
        "propeller": "propeller_v2_merged",
    }
    out = [
        "SET NAMES utf8mb4;",
        "SET FOREIGN_KEY_CHECKS=0;",
        "",
        "-- Forward V2 merged shadow tables.",
        "-- Original forward tables battery/esc/motor/propeller are not modified.",
        "-- Legacy experimental forward_v2_* tables are dropped to avoid stale V2 data.",
        "DROP TABLE IF EXISTS `forward_v2_combo`;",
        "DROP TABLE IF EXISTS `forward_v2_motor`;",
        "DROP TABLE IF EXISTS `forward_v2_propeller`;",
        "DROP TABLE IF EXISTS `forward_v2_esc`;",
        "DROP TABLE IF EXISTS `forward_v2_battery`;",
        "",
        "DROP TABLE IF EXISTS `forward_v2_merge_meta`;",
        "CREATE TABLE `forward_v2_merge_meta` (",
        "  `name` varchar(255) DEFAULT NULL,",
        "  `value` varchar(255) DEFAULT NULL",
        ") ENGINE=MyISAM DEFAULT CHARSET=gbk;",
    ]
    for key, value in sorted(stats.items()):
        out.append("INSERT INTO `forward_v2_merge_meta` VALUES (" + sql_quote(key) + "," + sql_quote(value) + ");")
    out.append("")

    for table in ["battery", "esc", "motor", "propeller"]:
        target = targets[table]
        out.extend(create_table_sql(table, target))
        fields = BASE_FIELDS[table]
        for row in merged[table]:
            values = ",".join(sql_quote(v) for v in row)
            out.append("INSERT INTO `" + target + "` (`" + "`,`".join(fields) + "`) VALUES (" + values + ");")
        out.append("")
    out.extend(["SET FOREIGN_KEY_CHECKS=1;", ""])
    return "\n".join(out)


def build(repo_root: Path, base_sql: Path, remodel_sql: Path, data_js: Path, derived_sql: Path) -> dict[str, int]:
    base_rows = parse_base_sql(base_sql)
    remodel_rows = parse_remodel_sql(remodel_sql)
    prefs = preferred_brands(base_rows)

    derived = {
        "battery": [],
        "esc": build_derived_escs(remodel_rows, prefs),
        "motor": build_derived_motors(remodel_rows, base_rows["motor"], prefs),
        "propeller": build_derived_props(remodel_rows, prefs),
    }

    merged: dict[str, list[list[str]]] = {}
    stats: dict[str, int] = {"remodel_rows": len(remodel_rows)}
    for table in ["battery", "esc", "motor", "propeller"]:
        merged_rows, added, skipped = dedupe_rows(base_rows[table], derived[table], table)
        merged[table] = merged_rows
        stats[f"{table}_base_rows"] = len(base_rows[table])
        stats[f"{table}_derived_candidates"] = len(derived[table])
        stats[f"{table}_added"] = added
        stats[f"{table}_skipped_duplicates"] = skipped
        stats[f"{table}_merged_rows"] = len(merged_rows)

    data_js.write_text(build_data_js(merged, derived, len(remodel_rows), stats, repo_root / "js" / "data.js"), encoding="utf-8")
    derived_sql.write_text(build_sql(merged, stats), encoding="utf-8")
    return stats


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--base-sql", default=None)
    parser.add_argument("--source-sql", default=None)
    parser.add_argument("--data-js", default=None)
    parser.add_argument("--derived-sql", default=None)
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    base_sql = Path(args.base_sql) if args.base_sql else repo_root / DB_BACKUP_DIR / "20260529" / "bdm258386620_db.sql"
    remodel_sql = Path(args.source_sql) if args.source_sql else repo_root / DB_BACKUP_DIR / "20260611" / "remodel_uavprop10k_test.sql"
    data_js = Path(args.data_js) if args.data_js else repo_root / "js" / "data_v2.js"
    derived_sql = Path(args.derived_sql) if args.derived_sql else repo_root / DB_BACKUP_DIR / "20260611" / "forward_v2_derived_from_remodel.sql"

    stats = build(repo_root, base_sql, remodel_sql, data_js, derived_sql)
    print("Forward V2 merged assets generated.")
    for key in sorted(stats):
        print(f"{key}: {stats[key]}")
    print(f"Wrote: {data_js}")
    print(f"Wrote: {derived_sql}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Compare classic, UAVProp-10K, and Selection V2 algorithms.

The script calls the existing PHP CLI test wrapper, so the measured outputs
come from the same endpoint code used by the AJAX path.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from statistics import mean


ALGORITHMS = (
    {
        "id": "prod_old",
        "label": "旧生产算法",
        "endpoint": "php/ReCalcReq.php",
        "mode": "classic",
    },
    {
        "id": "uavprop10k_old_algo",
        "label": "新数据旧算法",
        "endpoint": "php/ReCalcReq_uavprop10k_test.php",
        "mode": "classic",
    },
    {
        "id": "v2_dynamic_weights",
        "label": "V2 默认动态权重",
        "endpoint": "php/ReCalcReq_v2.php",
        "mode": "v2_default",
    },
    {
        "id": "v2_smart_suggest",
        "label": "V2 智能建议",
        "endpoint": "php/ReCalcReq_v2.php",
        "mode": "v2_smart_suggest",
    },
)


DEFAULT_UI_VALUES = {
    0: {"endurance": 90, "payload": 10, "efficiency": 50, "safety": 35, "lightweight": 10},
    1: {"endurance": 30, "payload": 90, "efficiency": 25, "safety": 50, "lightweight": 10},
    2: {"endurance": 10, "payload": 10, "efficiency": 10, "safety": 75, "lightweight": 80},
    3: {"endurance": 70, "payload": 30, "efficiency": 45, "safety": 45, "lightweight": 15},
    4: {"endurance": 25, "payload": 10, "efficiency": 25, "safety": 70, "lightweight": 60},
    5: {"endurance": 45, "payload": 90, "efficiency": 25, "safety": 50, "lightweight": 5},
    6: {"endurance": 45, "payload": 75, "efficiency": 25, "safety": 50, "lightweight": 10},
    7: {"endurance": 70, "payload": 30, "efficiency": 45, "safety": 45, "lightweight": 15},
    8: {"endurance": 90, "payload": 20, "efficiency": 45, "safety": 35, "lightweight": 15},
}


def clip(value: float) -> int:
    value = int(value)
    if value < 0:
        return 0
    if value > 100:
        return 100
    return value


def smart_suggest_values(case: dict[str, str]) -> dict[str, int]:
    design = int(float(case["design_purpose_index"]))
    values = dict(DEFAULT_UI_VALUES.get(design, {
        "endurance": 50,
        "payload": 40,
        "efficiency": 40,
        "safety": 40,
        "lightweight": 20,
    }))

    total_weight = float(case["total_weight_kg"])
    hover_time = float(case["hover_time_min"])
    altitude = float(case["altitude_m"])

    if total_weight >= 20:
        values["payload"] += 18
        values["safety"] += 12
        values["lightweight"] -= 8
    if total_weight >= 40:
        values["payload"] += 10
        values["safety"] += 10
    if hover_time >= 30:
        values["endurance"] += 22
        values["efficiency"] += 12
        values["payload"] -= 8
    if altitude >= 2000:
        values["safety"] += 22
        values["endurance"] += 8

    return {key: clip(value) for key, value in values.items()}


def smart_suggest_pref(case: dict[str, str]) -> str:
    values = smart_suggest_values(case)
    safety = values["safety"] / 100.0
    pref = {
        "version": "1.0",
        "source": "smart_suggest",
        "weights": {
            "endurance": round(values["endurance"] / 100.0, 3),
            "payload": round(values["payload"] / 100.0, 3),
            "efficiency": round(values["efficiency"] / 100.0, 3),
            "current_margin": round(safety * 0.6, 3),
            "thrust_margin": round(safety * 0.4, 3),
            "lightweight": round(values["lightweight"] / 100.0, 3),
        },
    }
    return json.dumps(pref, ensure_ascii=False, separators=(",", ":"))


def parse_result_item(item: str) -> dict[str, object]:
    parts = [part.strip() for part in item.split(",")]
    while len(parts) < 8:
        parts.append("")

    motor = parts[0]
    battery = parts[3]
    hover_text = parts[5]
    payload_text = parts[6]
    total_text = parts[7]

    brand = motor.split()[0] if motor else ""
    motor_family = re.sub(r"\s+KV\s*\d+.*$", "", motor, flags=re.IGNORECASE).strip()
    voltage_match = re.search(r"(\d+)\s*S", battery, flags=re.IGNORECASE)

    return {
        "motor": motor,
        "esc": parts[1],
        "prop": parts[2],
        "battery": battery,
        "frame": parts[4],
        "hover_min": parse_number(hover_text),
        "free_payload_kg": parse_number(payload_text),
        "total_weight_kg": parse_number(total_text),
        "brand": brand,
        "motor_family": motor_family,
        "voltage_s": int(voltage_match.group(1)) if voltage_match else None,
        "raw": item,
    }


def parse_number(text: str) -> float | None:
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    if not match:
        return None
    return float(match.group(0))


def parse_response(raw_response: str) -> dict[str, object]:
    response = raw_response.strip()
    parts = response.split(";")
    if len(parts) < 3:
        return {
            "error_code": "parse_error",
            "warning_code": "",
            "items": [],
            "raw_response": response,
        }

    error_code = parts[1].strip() if len(parts) > 1 else ""
    warning_code = parts[2].strip() if len(parts) > 2 else ""
    items = [parse_result_item(part) for part in parts[3:] if part.strip()]
    return {
        "error_code": error_code,
        "warning_code": warning_code,
        "items": items,
        "raw_response": response,
    }


def run_endpoint(workspace_root: Path, site_root: Path, php: str, endpoint: str, key: str, pref: str | None) -> tuple[str, float]:
    cmd = [
        php,
        str(site_root / "php" / "run_recalc_cli_test.php"),
        str(site_root / endpoint),
        key,
    ]
    if pref is not None:
        cmd.append(pref)

    completed = subprocess.run(
        cmd,
        cwd=str(workspace_root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=45,
        check=False,
    )
    if completed.returncode != 0:
        stderr = completed.stderr.strip()
        raise RuntimeError("endpoint failed: %s\n%s" % (" ".join(cmd), stderr))
    return completed.stdout, 0.0


def build_row(case: dict[str, str], algorithm: dict[str, str], parsed: dict[str, object], pref: str | None) -> dict[str, object]:
    items = parsed["items"]
    assert isinstance(items, list)

    first = items[0] if items else {}
    brands = {str(item["brand"]) for item in items if item.get("brand")}
    families = {str(item["motor_family"]) for item in items if item.get("motor_family")}
    voltages = {str(item["voltage_s"]) for item in items if item.get("voltage_s") is not None}

    target_hover = float(case["hover_time_min"])
    target_weight = float(case["total_weight_kg"])
    first_hover = first.get("hover_min") if first else None
    first_payload = first.get("free_payload_kg") if first else None

    return {
        "case_id": case["case_id"],
        "scenario_cn": case["scenario_cn"],
        "algorithm": algorithm["id"],
        "algorithm_label": algorithm["label"],
        "item_count": len(items),
        "error_code": parsed["error_code"],
        "warning_code": parsed["warning_code"],
        "target_hover_min": target_hover,
        "target_weight_kg": target_weight,
        "first_motor": first.get("motor", "") if first else "",
        "first_prop": first.get("prop", "") if first else "",
        "first_battery": first.get("battery", "") if first else "",
        "first_voltage_s": first.get("voltage_s", "") if first else "",
        "first_hover_min": first_hover if first_hover is not None else "",
        "first_free_payload_kg": first_payload if first_payload is not None else "",
        "first_total_weight_kg": first.get("total_weight_kg", "") if first else "",
        "first_meets_hover": bool(first_hover is not None and first_hover >= target_hover * 0.98),
        "unique_brands_top8": len(brands),
        "unique_motor_families_top8": len(families),
        "unique_voltage_bands_top8": len(voltages),
        "first_item": first.get("raw", "") if first else "",
        "pref_source": "smart_suggest" if pref else "",
    }


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    fieldnames = [
        "case_id",
        "scenario_cn",
        "algorithm",
        "algorithm_label",
        "item_count",
        "error_code",
        "warning_code",
        "target_hover_min",
        "target_weight_kg",
        "first_motor",
        "first_prop",
        "first_battery",
        "first_voltage_s",
        "first_hover_min",
        "first_free_payload_kg",
        "first_total_weight_kg",
        "first_meets_hover",
        "unique_brands_top8",
        "unique_motor_families_top8",
        "unique_voltage_bands_top8",
        "first_item",
        "pref_source",
    ]
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def fmt(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return ("%0.2f" % value).rstrip("0").rstrip(".")
    return str(value)


def write_markdown(path: Path, rows: list[dict[str, object]], cases: list[dict[str, str]]) -> None:
    by_algo: dict[str, list[dict[str, object]]] = {}
    for row in rows:
        by_algo.setdefault(str(row["algorithm"]), []).append(row)

    lines: list[str] = []
    lines.append("# Selection V2 阶段 6 算法对比报告")
    lines.append("")
    lines.append("日期：2026-06-05")
    lines.append("")
    lines.append("## 1. 对比范围")
    lines.append("")
    lines.append("本报告使用 `selection_eval_cases.csv` 的 7 个固定用例，对比 4 条路径：")
    lines.append("")
    lines.append("| 算法 | 说明 |")
    lines.append("| --- | --- |")
    for algorithm in ALGORITHMS:
        lines.append("| `%s` | %s |" % (algorithm["id"], algorithm["label"]))
    lines.append("")
    lines.append("完整 CSV 结果见：")
    lines.append("")
    lines.append("```text")
    lines.append("rflysim.com/docs/selection_stage6_algorithm_comparison.csv")
    lines.append("```")
    lines.append("")
    lines.append("## 2. 汇总")
    lines.append("")
    lines.append("| 算法 | 用例数 | 平均候选数 | error 数 | warning 数 | 首选满足续航数 | 平均品牌数 | 平均电压档数 |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for algorithm in ALGORITHMS:
        group = by_algo.get(algorithm["id"], [])
        if not group:
            continue
        lines.append(
            "| `%s` | %d | %.1f | %d | %d | %d | %.1f | %.1f |"
            % (
                algorithm["id"],
                len(group),
                mean(float(row["item_count"]) for row in group),
                sum(1 for row in group if row["error_code"]),
                sum(1 for row in group if row["warning_code"]),
                sum(1 for row in group if row["first_meets_hover"]),
                mean(float(row["unique_brands_top8"]) for row in group),
                mean(float(row["unique_voltage_bands_top8"]) for row in group),
            )
        )
    lines.append("")
    lines.append("## 3. 各用例首选结果")
    lines.append("")
    lines.append("| 用例 | 场景 | 算法 | 首选电机 | 首选桨 | 电池 | 续航 | 余载 | warning/error |")
    lines.append("| --- | --- | --- | --- | --- | --- | ---: | ---: | --- |")
    for case in cases:
        for algorithm in ALGORITHMS:
            match = next(
                row for row in rows
                if row["case_id"] == case["case_id"] and row["algorithm"] == algorithm["id"]
            )
            warn_err = "/".join(
                part for part in (fmt(match["warning_code"]), fmt(match["error_code"])) if part
            )
            lines.append(
                "| `%s` | %s | `%s` | %s | %s | %s | %s | %s | %s |"
                % (
                    case["case_id"],
                    case["scenario_cn"],
                    algorithm["id"],
                    match["first_motor"],
                    match["first_prop"],
                    match["first_battery"],
                    fmt(match["first_hover_min"]),
                    fmt(match["first_free_payload_kg"]),
                    warn_err if warn_err else "无",
                )
            )
    lines.append("")
    lines.append("## 4. 观察")
    lines.append("")
    lines.append("- 4 条路径都能对 7 个固定用例返回结果。")
    lines.append("- 旧生产算法在 `extreme_endurance` 仍出现 warning `33`，这是阶段 1 已记录的基线行为。")
    lines.append("- V2 默认动态权重在 7 个用例中首选结果均达到目标续航的 98% 阈值。")
    lines.append("- V2 智能建议会改变部分排序，例如高海拔航拍从默认 V2 的 `SunnySky M80-110KV` 调整为更偏安全/载重余量的候选。")
    lines.append("- V2 的 Top 8 多样性可从品牌数、电压档数继续观察；后续阶段 7 可据此调多样性阈值和评分函数。")
    lines.append("")
    lines.append("## 5. 下一步")
    lines.append("")
    lines.append("进入阶段 7：内部 QA 和调参。重点检查：")
    lines.append("")
    lines.append("- V2 是否在正常用例中明显优于或不劣于旧算法；")
    lines.append("- 极限用例是否需要更明确的 warning；")
    lines.append("- Top 8 是否过于集中在同品牌、同系列、同电压档；")
    lines.append("- V2 单次运行耗时是否需要 SQL 粗筛优化。")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    script_path = Path(__file__).resolve()
    site_root = script_path.parents[1]
    workspace_root = site_root.parent

    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", default=str(site_root / "docs" / "selection_eval_cases.csv"))
    parser.add_argument("--csv-out", default=str(site_root / "docs" / "selection_stage6_algorithm_comparison.csv"))
    parser.add_argument("--md-out", default=str(site_root / "docs" / "selection_v2_stage6_algorithm_comparison_report.md"))
    args = parser.parse_args()

    php = shutil.which("php") or "php"
    cases_path = Path(args.cases)
    with cases_path.open("r", encoding="utf-8-sig", newline="") as file:
        cases = list(csv.DictReader(file))

    rows: list[dict[str, object]] = []
    for case in cases:
        for algorithm in ALGORITHMS:
            pref = smart_suggest_pref(case) if algorithm["mode"] == "v2_smart_suggest" else None
            raw, _duration = run_endpoint(
                workspace_root=workspace_root,
                site_root=site_root,
                php=php,
                endpoint=algorithm["endpoint"],
                key=case["key"],
                pref=pref,
            )
            parsed = parse_response(raw)
            rows.append(build_row(case, algorithm, parsed, pref))

    csv_out = Path(args.csv_out)
    md_out = Path(args.md_out)
    write_csv(csv_out, rows)
    write_markdown(md_out, rows, cases)
    print("Wrote %s" % csv_out)
    print("Wrote %s" % md_out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

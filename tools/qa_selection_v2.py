#!/usr/bin/env python3
"""Selection V2 QA checks for stage 7."""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import compare_selection_algorithms as compare


V2_ALGORITHMS = (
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


def run_endpoint(workspace_root: Path, site_root: Path, php: str, endpoint: str, key: str, pref: str | None) -> tuple[str, float]:
    cmd = [
        php,
        str(site_root / "php" / "run_recalc_cli_test.php"),
        str(site_root / endpoint),
        key,
    ]
    if pref is not None:
        cmd.append(pref)

    started = time.perf_counter()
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
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    if completed.returncode != 0:
        return ";subprocess_error;", elapsed_ms
    return completed.stdout, elapsed_ms


def check_case(case: dict[str, str], algorithm: dict[str, str], parsed: dict[str, object], elapsed_ms: float, pref: str | None) -> dict[str, object]:
    items = parsed["items"]
    assert isinstance(items, list)
    first = items[0] if items else {}

    target_hover = float(case["hover_time_min"])
    target_weight = float(case["total_weight_kg"])
    first_hover = first.get("hover_min") if first else None
    first_payload = first.get("free_payload_kg") if first else None
    brands = {str(item["brand"]) for item in items if item.get("brand")}
    families = {str(item["motor_family"]) for item in items if item.get("motor_family")}
    voltages = {str(item["voltage_s"]) for item in items if item.get("voltage_s") is not None}

    hover_ok = bool(first_hover is not None and first_hover >= target_hover * 0.98)
    payload_floor = max(0.1, target_weight * 0.05)
    payload_ok = bool(first_payload is not None and first_payload >= payload_floor)
    runtime_ok = elapsed_ms <= 3000
    diversity_ok = len(brands) >= 3 and len(families) >= 4 and len(voltages) >= 3
    count_ok = len(items) == 8
    error_ok = parsed["error_code"] == ""
    fatal_ok = parsed["error_code"] != "subprocess_error"

    passed = all((hover_ok, payload_ok, runtime_ok, diversity_ok, count_ok, error_ok, fatal_ok))
    notes = []
    if not hover_ok:
        notes.append("hover_below_target")
    if not payload_ok:
        notes.append("payload_below_floor")
    if not runtime_ok:
        notes.append("runtime_slow")
    if not diversity_ok:
        notes.append("low_diversity")
    if not count_ok:
        notes.append("item_count_not_8")
    if not error_ok:
        notes.append("error_code")

    return {
        "check_type": "case",
        "case_id": case["case_id"],
        "scenario_cn": case["scenario_cn"],
        "algorithm": algorithm["id"],
        "item_count": len(items),
        "error_code": parsed["error_code"],
        "warning_code": parsed["warning_code"],
        "elapsed_ms": round(elapsed_ms, 2),
        "target_hover_min": target_hover,
        "first_hover_min": first_hover if first_hover is not None else "",
        "first_free_payload_kg": first_payload if first_payload is not None else "",
        "payload_floor_kg": round(payload_floor, 3),
        "unique_brands_top8": len(brands),
        "unique_motor_families_top8": len(families),
        "unique_voltage_bands_top8": len(voltages),
        "first_motor": first.get("motor", "") if first else "",
        "first_prop": first.get("prop", "") if first else "",
        "pref_source": "smart_suggest" if pref else "profile",
        "passed": passed,
        "notes": ";".join(notes),
    }


def check_special(workspace_root: Path, site_root: Path, php: str, name: str, key: str, pref: str | None, expected: str) -> dict[str, object]:
    raw, elapsed_ms = run_endpoint(workspace_root, site_root, php, "php/ReCalcReq_v2.php", key, pref)
    parsed = compare.parse_response(raw)
    items = parsed["items"]
    assert isinstance(items, list)

    if expected == "error_12":
        passed = parsed["error_code"] == "12"
    elif expected == "valid_results":
        passed = parsed["error_code"] == "" and len(items) == 8
    else:
        passed = False

    return {
        "check_type": "special",
        "case_id": name,
        "scenario_cn": name,
        "algorithm": "v2_dynamic_weights",
        "item_count": len(items),
        "error_code": parsed["error_code"],
        "warning_code": parsed["warning_code"],
        "elapsed_ms": round(elapsed_ms, 2),
        "target_hover_min": "",
        "first_hover_min": items[0]["hover_min"] if items else "",
        "first_free_payload_kg": items[0]["free_payload_kg"] if items else "",
        "payload_floor_kg": "",
        "unique_brands_top8": len({str(item["brand"]) for item in items if item.get("brand")}),
        "unique_motor_families_top8": len({str(item["motor_family"]) for item in items if item.get("motor_family")}),
        "unique_voltage_bands_top8": len({str(item["voltage_s"]) for item in items if item.get("voltage_s") is not None}),
        "first_motor": items[0]["motor"] if items else "",
        "first_prop": items[0]["prop"] if items else "",
        "pref_source": "test",
        "passed": passed,
        "notes": "" if passed else "special_check_failed",
    }


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    fieldnames = [
        "check_type",
        "case_id",
        "scenario_cn",
        "algorithm",
        "item_count",
        "error_code",
        "warning_code",
        "elapsed_ms",
        "target_hover_min",
        "first_hover_min",
        "first_free_payload_kg",
        "payload_floor_kg",
        "unique_brands_top8",
        "unique_motor_families_top8",
        "unique_voltage_bands_top8",
        "first_motor",
        "first_prop",
        "pref_source",
        "passed",
        "notes",
    ]
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_report(path: Path, rows: list[dict[str, object]]) -> None:
    case_rows = [row for row in rows if row["check_type"] == "case"]
    special_rows = [row for row in rows if row["check_type"] == "special"]
    failed = [row for row in rows if str(row["passed"]) != "True" and row["passed"] is not True]
    elapsed = [float(row["elapsed_ms"]) for row in case_rows]

    lines: list[str] = []
    lines.append("# Selection V2 阶段 7 内部 QA 和调参报告")
    lines.append("")
    lines.append("日期：2026-06-05")
    lines.append("")
    lines.append("## 1. QA 范围")
    lines.append("")
    lines.append("本阶段用固定 7 个用例检查 V2 默认动态权重和 V2 智能建议，并额外检查错误 key、非法 `pref` 和零权重 `pref`。")
    lines.append("")
    lines.append("完整 CSV：")
    lines.append("")
    lines.append("```text")
    lines.append("rflysim.com/docs/selection_stage7_v2_qa_results.csv")
    lines.append("```")
    lines.append("")
    lines.append("## 2. 验收规则")
    lines.append("")
    lines.append("| 指标 | 阈值 |")
    lines.append("| --- | --- |")
    lines.append("| 候选数量 | Top 8 返回完整 |")
    lines.append("| error | 为空 |")
    lines.append("| 首选续航 | 不低于目标续航的 98% |")
    lines.append("| 首选余载 | 不低于 `max(0.1 kg, 总重 * 5%)` |")
    lines.append("| Top 8 品牌数 | 至少 3 |")
    lines.append("| Top 8 电机系列数 | 至少 4 |")
    lines.append("| Top 8 电压档数 | 至少 3 |")
    lines.append("| CLI 单次耗时 | 不超过 3000 ms |")
    lines.append("")
    lines.append("## 3. 汇总")
    lines.append("")
    lines.append("| 项目 | 数值 |")
    lines.append("| --- | ---: |")
    lines.append("| case 检查数 | %d |" % len(case_rows))
    lines.append("| special 检查数 | %d |" % len(special_rows))
    lines.append("| 失败项 | %d |" % len(failed))
    lines.append("| 平均耗时 ms | %.1f |" % (sum(elapsed) / len(elapsed) if elapsed else 0))
    lines.append("| 最大耗时 ms | %.1f |" % (max(elapsed) if elapsed else 0))
    lines.append("")
    lines.append("## 4. V2 用例结果")
    lines.append("")
    lines.append("| 用例 | 算法 | 续航 | 余载 | 品牌/系列/电压 | 耗时 ms | 结论 |")
    lines.append("| --- | --- | ---: | ---: | --- | ---: | --- |")
    for row in case_rows:
        lines.append(
            "| `%s` | `%s` | %s | %s | %s/%s/%s | %s | %s |"
            % (
                row["case_id"],
                row["algorithm"],
                row["first_hover_min"],
                row["first_free_payload_kg"],
                row["unique_brands_top8"],
                row["unique_motor_families_top8"],
                row["unique_voltage_bands_top8"],
                row["elapsed_ms"],
                "通过" if row["passed"] else "未通过: " + str(row["notes"]),
            )
        )
    lines.append("")
    lines.append("## 5. 异常输入")
    lines.append("")
    lines.append("| 检查 | error | 候选数 | 耗时 ms | 结论 |")
    lines.append("| --- | --- | ---: | ---: | --- |")
    for row in special_rows:
        lines.append(
            "| `%s` | `%s` | %s | %s | %s |"
            % (
                row["case_id"],
                row["error_code"],
                row["item_count"],
                row["elapsed_ms"],
                "通过" if row["passed"] else "未通过",
            )
        )
    lines.append("")
    lines.append("## 6. 调参结论")
    lines.append("")
    if failed:
        lines.append("本轮 QA 存在未通过项，应优先修复：")
        lines.append("")
        for row in failed:
            lines.append("- `%s` / `%s`: %s" % (row["case_id"], row["algorithm"], row["notes"]))
    else:
        lines.append("本轮 QA 未发现必须立即调整的失败项，暂不修改 profile 和评分函数。")
        lines.append("")
        lines.append("已完成的工程调参准备：")
        lines.append("")
        lines.append("- Top 8 多样性阈值已改为读取 `selection_v2_defaults.json` 中的 `diversity_limits`，默认值仍为品牌 3、系列 2、电压档 3，不改变本轮默认结果。")
        lines.append("")
        lines.append("保留的调参观察：")
        lines.append("")
        lines.append("- V2 在重载/植保场景首选余载低于旧算法，但仍高于 QA 余载底线；这更像是安全余量和多样性排序带来的取舍，阶段 8 灰度前可结合人工偏好继续调。")
        lines.append("- V2 单次 CLI 耗时低于 3000 ms，短期可接受；上线前仍建议做 SQL 粗筛优化。")
        lines.append("- `extreme_endurance` 当前 V2 能返回满足续航的首选，不需要沿用旧算法 warning `33`。")
    lines.append("")
    lines.append("## 7. 下一步")
    lines.append("")
    lines.append("进入阶段 8：灰度发布准备。建议补充内部使用说明、V2 日志观察方式和回退说明。")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    script_path = Path(__file__).resolve()
    site_root = script_path.parents[1]
    workspace_root = site_root.parent

    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", default=str(site_root / "docs" / "selection_eval_cases.csv"))
    parser.add_argument("--csv-out", default=str(site_root / "docs" / "selection_stage7_v2_qa_results.csv"))
    parser.add_argument("--md-out", default=str(site_root / "docs" / "selection_v2_stage7_qa_tuning_report.md"))
    args = parser.parse_args()

    php = shutil.which("php") or "php"
    with Path(args.cases).open("r", encoding="utf-8-sig", newline="") as file:
        cases = list(csv.DictReader(file))

    rows: list[dict[str, object]] = []
    for case in cases:
        for algorithm in V2_ALGORITHMS:
            pref = compare.smart_suggest_pref(case) if algorithm["mode"] == "v2_smart_suggest" else None
            raw, elapsed_ms = run_endpoint(
                workspace_root,
                site_root,
                php,
                algorithm["endpoint"],
                case["key"],
                pref,
            )
            parsed = compare.parse_response(raw)
            rows.append(check_case(case, algorithm, parsed, elapsed_ms, pref))

    valid_key = "4:1,0,3,20,0,3,0,0"
    rows.append(check_special(workspace_root, site_root, php, "invalid_key", "bad", None, "error_12"))
    rows.append(check_special(workspace_root, site_root, php, "invalid_pref", valid_key, "{bad json}", "valid_results"))
    rows.append(check_special(
        workspace_root,
        site_root,
        php,
        "zero_weight_pref",
        valid_key,
        json.dumps({
            "source": "smart_suggest",
            "weights": {
                "endurance": 0,
                "payload": 0,
                "efficiency": 0,
                "current_margin": 0,
                "thrust_margin": 0,
                "lightweight": 0,
            },
        }, separators=(",", ":")),
        "valid_results",
    ))

    csv_out = Path(args.csv_out)
    md_out = Path(args.md_out)
    write_csv(csv_out, rows)
    write_report(md_out, rows)
    print("Wrote %s" % csv_out)
    print("Wrote %s" % md_out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

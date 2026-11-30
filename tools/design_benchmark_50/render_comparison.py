"""Render side-by-side configurations from the frozen 50-case run records."""

from __future__ import annotations

import csv
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / "artifacts" / "design-benchmark-50"
BATTERY = {"lipo": "LiPo", "liion": "Li-ion", "lihv": "LiHV", "lfp": "LFP"}
AIRFRAME = {"4:1": "四旋翼", "6:1": "六旋翼", "8:1": "八旋翼"}


def text(value):
    if value is None or value == "":
        return "未提供"
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def number(value, digits=1):
    if value is None:
        return "未提供"
    try:
        return ("%%.%df" % digits) % float(value)
    except (TypeError, ValueError):
        return text(value)


def read_record(group, case_id):
    path = OUT / group / (case_id + ".json")
    return json.loads(path.read_text(encoding="utf-8"))


def method_values(record, target):
    candidate = record.get("candidate")
    if not candidate:
        return {"motor": "无候选", "prop": "-", "esc": "-", "battery": "-",
                "frame": "-", "internal_hover": "-", "forward_hover": "-",
                "price": "-", "status": text(record.get("engine_error"))}
    motor = candidate["motor"]
    battery = candidate["battery"]
    aircraft = candidate["aircraft"]
    forward = record.get("forward") or {}
    hover = forward.get("hover_time_min")
    warnings = forward.get("safety_warnings") or []
    strict = bool(forward.get("success") and hover is not None
                  and float(hover) >= float(target) and not warnings
                  and record.get("battery_type_match") is True)
    if not forward.get("success"):
        status = "正向评估失败"
    elif strict:
        status = "严格预测通过"
    else:
        reasons = []
        if hover is None or float(hover) < float(target):
            reasons.append("复算悬停不足")
        if warnings:
            reasons.append("安全提示：" + "；".join(map(str, warnings)))
        if record.get("battery_type_match") is not True:
            reasons.append("电池类型与任务不符")
        status = "；".join(reasons) or "未严格通过"
    price = motor.get("set_price_cny")
    if price is not None:
        price_text = "电机组 %s 元；来源：%s" % (
            number(price, 2), text(motor.get("price_source_name")))
    else:
        price_text = "电机组价格未知"
    return {
        "motor": text(motor["brand"] + " " + motor["model"]),
        "prop": text(candidate["propeller"]["model"]),
        "esc": text(candidate["esc"]["model"]),
        "battery": "%s %sS / %smAh" % (
            BATTERY.get(battery["type"], battery["type"]), battery["cells"],
            battery["capacity_mah"]),
        "frame": "%s mm" % aircraft["frame_mm"],
        "internal_hover": number(aircraft.get("hover_time_min")) + " min",
        "forward_hover": number(hover) + " min" if hover is not None else "未复算",
        "price": price_text,
        "status": status,
    }


def llm_values(record):
    design = record.get("design")
    if not design:
        return {"motor": "未生成有效结构化配置", "prop": "-", "esc": "-",
                "battery": "-", "frame": "-", "estimate": "-", "status": "无法核验"}
    battery_type = BATTERY.get(design.get("battery_type"), design.get("battery_type"))
    status = ("完整组合精确匹配本地目录" if record.get("catalog_match") else
              "完整电机-桨-电压组合未精确匹配本地目录；未复算")
    return {
        "motor": text(str(design.get("motor_brand") or "") + " "
                      + str(design.get("motor_model") or "")),
        "prop": text(design.get("propeller_model")),
        "esc": text(design.get("esc_model")),
        "battery": "%s %sS / %smAh" % (
            text(battery_type), text(design.get("voltage_s")),
            text(design.get("battery_capacity_mah"))),
        "frame": text(design.get("frame_mm")) + " mm",
        "estimate": number(design.get("predicted_hover_min")) + " min",
        "status": status,
    }


def main():
    with (HERE / "cases.csv").open(encoding="utf-8-sig", newline="") as handle:
        cases = list(csv.DictReader(handle))
    lines = ["# 50 个任务：FlyEval 与大模型直接选型配置对比", "",
             "FlyEval 列采用“项目大模型解析任务 → Selection V2”完整链路的首选方案。",
             "两组输入为同一任务文本；所有配置均为设计输出，尚未装机或实飞。",
             "FlyEval 续航同时列出选型器原值和项目正向评估器复算值；大模型续航仅为其自行估计，",
             "由于原电机-桨-电压组合均未精确匹配本地目录，不能与复算值视为同等证据。", "",
             "## 任务索引", "",
             "| 案例 | 领域 / 任务 | 目标悬停 | FlyEval 电机 | 大模型电机 |",
             "| --- | --- | ---: | --- | --- |"]
    detail = []
    csv_rows = []
    for case in cases:
        case_id = case["case_id"]
        method_record = read_record("pipeline", case_id)
        llm_record = read_record("llm_only", case_id)
        method = method_values(method_record, case["hover_min"])
        llm = llm_values(llm_record)
        title = case["domain"] + " / " + case["scenario"]
        lines.append("| [%s](#%s) | %s | %s min | %s | %s |" % (
            case_id, case_id.lower(), text(title), case["hover_min"],
            method["motor"], llm["motor"]))
        detail.extend([
            "### " + case_id, "", "**领域 / 任务：** " + title, "",
            "任务条件：%s，整机总重 %s kg，目标悬停 %s min，起飞地海拔 %s m，指定 %s。" % (
                AIRFRAME[case["airframe"]], case["allup_weight_kg"], case["hover_min"],
                case["altitude_m"], BATTERY[case["battery_type"]]), "",
            "| 配置项目 | FlyEval 完整链路 | 仅大模型直接生成 |",
            "| --- | --- | --- |",
            "| 电机 | %s | %s |" % (method["motor"], llm["motor"]),
            "| 螺旋桨 | %s | %s |" % (method["prop"], llm["prop"]),
            "| 电调 | %s | %s |" % (method["esc"], llm["esc"]),
            "| 电池 | %s | %s |" % (method["battery"], llm["battery"]),
            "| 机架 | %s | %s |" % (method["frame"], llm["frame"]),
            "| 选型器预测悬停 | %s | 不适用 |" % method["internal_hover"],
            "| 统一正向评估悬停 | %s | 未复算 |" % method["forward_hover"],
            "| 大模型自行估计悬停 | 不适用 | %s |" % llm["estimate"],
            "| 电机组报价 | %s | 未提供可核验报价 |" % method["price"],
            "| 核验状态 | %s | %s |" % (text(method["status"]), text(llm["status"])),
            "",
        ])
        csv_rows.append({
            "case_id": case_id, "domain": case["domain"], "scenario": case["scenario"],
            "airframe": case["airframe"], "allup_weight_kg": case["allup_weight_kg"],
            "target_hover_min": case["hover_min"], "altitude_m": case["altitude_m"],
            "flyeval_motor": method["motor"], "flyeval_prop": method["prop"],
            "flyeval_esc": method["esc"], "flyeval_battery": method["battery"],
            "flyeval_frame": method["frame"], "flyeval_internal_hover": method["internal_hover"],
            "flyeval_forward_hover": method["forward_hover"], "flyeval_status": method["status"],
            "flyeval_motor_price": method["price"], "llm_motor": llm["motor"],
            "llm_prop": llm["prop"], "llm_esc": llm["esc"],
            "llm_battery": llm["battery"], "llm_frame": llm["frame"],
            "llm_self_estimated_hover": llm["estimate"], "llm_status": llm["status"],
        })
    output = OUT / "configuration_comparison.md"
    output.write_text("\n".join(lines + ["", "## 逐案配置", ""] + detail), encoding="utf-8")
    with (OUT / "configuration_comparison.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(csv_rows[0]))
        writer.writeheader()
        writer.writerows(csv_rows)
    print("Rendered %d paired configurations." % len(csv_rows))


if __name__ == "__main__":
    main()

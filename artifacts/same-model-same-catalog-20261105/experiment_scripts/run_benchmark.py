"""Run 50 synthetic design briefs through FlyEval and a direct-LLM baseline."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


HERE = Path(__file__).resolve().parent
SITE = HERE.parent.parent
CASES = HERE / "cases.csv"
OUT = SITE / "artifacts" / "design-benchmark-50"
PHP = Path("C:/wamp/bin/php/php5.5.12/php.exe")
ENGINE = SITE / "tools" / "external_motor_benchmark" / "run_engine.php"
FORWARD = SITE / "tools" / "external_motor_benchmark" / "run_forward.php"
LLM = HERE / "run_llm_only.php"
PIPELINE = HERE / "run_pipeline_parser.php"
PURPOSE = ["悬停续航", "最大载重", "机动特技", "航拍摄影", "高速前飞",
           "植保作业", "货运运输", "行业巡检", "勘探侦查"]
AIRFRAME = {"4:1": "四旋翼", "6:1": "六旋翼", "8:1": "八旋翼"}
BATTERY = {"lipo": 0, "liion": 2}
ALL_BATTERIES = {"lipo": 0, "lihv": 1, "liion": 2, "lfp": 3}


def load_cases():
    with CASES.open(encoding="utf-8-sig", newline="") as handle:
        cases = list(csv.DictReader(handle))
    if len(cases) != 50 or len({c["case_id"] for c in cases}) != 50:
        raise ValueError("Expected 50 unique cases")
    domains = Counter(c["domain"] for c in cases)
    if len(domains) != 10 or set(domains.values()) != {5}:
        raise ValueError("Expected 10 domains with 5 cases each")
    for c in cases:
        if c["airframe"] not in AIRFRAME or c["battery_type"] not in BATTERY:
            raise ValueError("Unsupported aircraft or battery: " + c["case_id"])
        if not 0 <= int(c["purpose_index"]) < len(PURPOSE):
            raise ValueError("Invalid purpose: " + c["case_id"])
        if not 0.5 <= float(c["allup_weight_kg"]) <= 60:
            raise ValueError("Mass outside selector range: " + c["case_id"])
        if not 1 <= float(c["hover_min"]) <= 60:
            raise ValueError("Hover time outside benchmark range: " + c["case_id"])
        if not -500 <= float(c["altitude_m"]) <= 4500:
            raise ValueError("Altitude outside benchmark range: " + c["case_id"])
    return cases


def prompt(c):
    battery = "普通LiPo" if c["battery_type"] == "lipo" else "Li-ion三元锂"
    return ("请为“" + c["scenario"] + "”设计一架" + AIRFRAME[c["airframe"]]
            + "无人机，用途为" + PURPOSE[int(c["purpose_index"])] + "。"
            + "包含电池和任务设备的整机起飞总重为" + c["allup_weight_kg"]
            + "kg，目标悬停时间为" + c["hover_min"] + "分钟，起飞地海拔"
            + c["altitude_m"] + "米，采用" + battery + "电池。"
            + "按普通开放机架和一般气动外形设计。请给出电机、螺旋桨、电调、"
            + "电池和机架尺寸的具体配置；没有把握的性能请标为估计。")


def selector_key(c):
    return ",".join((c["airframe"], "0", c["allup_weight_kg"], c["hover_min"],
                     c["altitude_m"], c["purpose_index"],
                     str(BATTERY[c["battery_type"]]), "9"))


def php_json(script, args=(), payload=None, timeout=120):
    proc = subprocess.run([str(PHP), str(script), *args], cwd=SITE,
                          input=None if payload is None else json.dumps(payload, ensure_ascii=False),
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout)
    if proc.returncode:
        raise RuntimeError("PHP failed: " + proc.stderr[:400])
    try:
        return json.loads(proc.stdout.lstrip("\ufeff"))
    except json.JSONDecodeError as exc:
        raise RuntimeError("PHP returned non-JSON: " + proc.stdout[:400]) from exc


def normalized(value):
    return re.sub(r"[^a-z0-9]", "", str(value or "").lower())


def catalog_index():
    rows = php_json(ENGINE, ("catalog",))["9"]
    index = {}
    for row in rows:
        key = (normalized(row["MotorBrand"]), normalized(row["MotorModel"]),
               normalized(row["PropModel"]), int(float(row["VoltageV"])))
        index.setdefault(key, []).append(row)
    return index


def numeric(value):
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"\d+(?:\.\d+)?", str(value or ""))
    return float(match.group()) if match else None


def parse_direct(content):
    if not isinstance(content, str):
        return None
    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.I)
    try:
        result = json.loads(cleaned)
    except json.JSONDecodeError:
        return None
    return result if isinstance(result, dict) else None


def forward_request(c, brand, model, prop, cells, capacity, frame, battery_type=None):
    return {
        "action": "calculate", "frame": {"4:1": "QUAD", "6:1": "HEXA", "8:1": "OCTO"}[c["airframe"]],
        "weight_mode": 0, "weight": float(c["allup_weight_kg"]),
        "frame_size_mm": frame, "aero_shape": "2", "aero_custom": 2.4,
        "altitude": float(c["altitude_m"]), "temperature": 25, "aux_current": 0.6,
        "battery_capacity": capacity, "battery_type": battery_type or c["battery_type"],
        "battery_weight": "", "brand": brand, "model": model,
        "voltage": cells, "prop": prop,
    }


def forward_result(request):
    raw = php_json(FORWARD, payload=request, timeout=90)
    if not raw.get("success"):
        return {"success": False, "message": raw.get("message")}
    result = raw["result"]
    return {"success": True, "hover_time_min": result.get("hover_time_min"),
            "thrust_ratio": result.get("thrust_ratio"),
            "safety_warnings": result.get("safety_warnings", []),
            "curve_points": result.get("model_detail", {}).get("uavprop_points_matched", 0),
            "battery_capacity_mah": result.get("battery_capacity_mah")}


def run_flyeval(c):
    result = php_json(ENGINE, (selector_key(c),))
    candidate = (result.get("candidates") or [None])[0]
    record = {"case_id": c["case_id"], "prompt": prompt(c), "selector_key": selector_key(c),
              "engine_success": bool(result.get("success")), "engine_error": result.get("error"),
              "candidate_count": len(result.get("candidates") or []), "candidate": candidate,
              "engine_sha256": hashlib.sha256((SITE / "php/selection_v2_engine.php").read_bytes()).hexdigest()}
    if candidate:
        m, b, a = candidate["motor"], candidate["battery"], candidate["aircraft"]
        request = forward_request(c, m["brand"], m["model"], candidate["propeller"]["model"],
                                  m["voltage_s"], b["capacity_mah"], a["frame_mm"])
        record["forward"] = forward_result(request)
    return record


def run_pipeline(c):
    parsed = php_json(PIPELINE, payload={"prompt": prompt(c)}, timeout=110)
    req = parsed.get("requirements") or {}
    record = {"case_id": c["case_id"], "prompt": prompt(c),
              "parser_source": parsed.get("producer"), "parser_warning": parsed.get("warning"),
              "parser_requirements": req, "candidate": None}
    required = ("copter_type", "weight_sign", "total_weight", "hover_time", "altitude",
                "design_purpose", "battery_type")
    if any(key not in req for key in required) or req["battery_type"] not in ALL_BATTERIES:
        record["error"] = "incomplete_parser_output"
        return record
    record["airframe_match"] = req["copter_type"] == c["airframe"]
    record["parser_field_match"] = bool(
        record["airframe_match"] and int(req["weight_sign"]) == 0
        and abs(float(req["total_weight"]) - float(c["allup_weight_kg"])) < 0.001
        and abs(float(req["hover_time"]) - float(c["hover_min"])) < 0.001
        and abs(float(req["altitude"]) - float(c["altitude_m"])) < 0.001
        and int(req["design_purpose"]) == int(c["purpose_index"])
        and req["battery_type"] == c["battery_type"])
    # Keep the catalog fixed across all arms; the parser's other fields remain unchanged.
    key = ",".join((str(req["copter_type"]), str(req["weight_sign"]),
                    str(req["total_weight"]), str(req["hover_time"]),
                    str(req["altitude"]), str(req["design_purpose"]),
                    str(ALL_BATTERIES[req["battery_type"]]), "9"))
    result = php_json(ENGINE, (key,))
    candidate = (result.get("candidates") or [None])[0]
    record.update(selector_key=key, engine_success=bool(result.get("success")),
                  engine_error=result.get("error"), candidate_count=len(result.get("candidates") or []),
                  candidate=candidate)
    if candidate and record["airframe_match"]:
        m, b, a = candidate["motor"], candidate["battery"], candidate["aircraft"]
        record["battery_type_match"] = b["type"] == c["battery_type"]
        request = forward_request(c, m["brand"], m["model"], candidate["propeller"]["model"],
                                  m["voltage_s"], b["capacity_mah"], a["frame_mm"], b["type"])
        record["forward"] = forward_result(request)
    return record


def run_llm(c, catalog):
    response = php_json(LLM, payload={"prompt": prompt(c)}, timeout=110)
    design = parse_direct(response.get("content"))
    record = {"case_id": c["case_id"], "prompt": prompt(c), "model": response.get("model"),
              "http_status": response.get("http_status"), "model_success": response.get("success"),
              "model_error": response.get("error"), "raw_content": response.get("content"),
              "design": design, "catalog_match": False}
    if not design:
        return record
    cells = numeric(design.get("voltage_s"))
    capacity = numeric(design.get("battery_capacity_mah"))
    frame = numeric(design.get("frame_mm"))
    if cells is None or capacity is None or frame is None:
        return record
    key = (normalized(design.get("motor_brand")), normalized(design.get("motor_model")),
           normalized(design.get("propeller_model")), int(cells))
    matches = catalog.get(key, [])
    record["catalog_match_count"] = len(matches)
    record["catalog_match"] = len(matches) == 1
    record["battery_type_match"] = design.get("battery_type") == c["battery_type"]
    if len(matches) == 1 and capacity > 0 and frame > 0 and design.get("battery_type") in BATTERY:
        row = matches[0]
        request = forward_request(c, row["MotorBrand"], row["MotorModel"], row["PropModel"],
                                  int(cells), int(capacity), int(frame), design["battery_type"])
        record["forward"] = forward_result(request)
    return record


def save_record(mode, record):
    dest = OUT / mode / (record["case_id"] + ".json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_record(mode, case_id):
    dest = OUT / mode / (case_id + ".json")
    return json.loads(dest.read_text(encoding="utf-8")) if dest.exists() else None


def strict_forward(record, case):
    forward = record.get("forward") or {}
    return bool(("design" not in record or record.get("battery_type_match") is True)
                and ("parser_requirements" not in record or record.get("battery_type_match") is True)
                and forward.get("success") and numeric(forward.get("hover_time_min")) is not None
                and numeric(forward["hover_time_min"]) >= float(case["hover_min"])
                and not forward.get("safety_warnings"))


def forward_hover_target_met(record, case):
    forward = (record or {}).get("forward") or {}
    hover = numeric(forward.get("hover_time_min"))
    return bool(forward.get("success") and hover is not None
                and hover >= float(case["hover_min"]))


def forward_has_warning(record):
    forward = (record or {}).get("forward") or {}
    return bool(forward.get("safety_warnings"))


def review_configuration(record, producer):
    if not record:
        return "未运行"
    if producer in ("flyeval", "pipeline"):
        candidate = record.get("candidate")
        if not candidate:
            return "无候选"
        motor, battery = candidate["motor"], candidate["battery"]
        return ("电机 %s %s；桨 %s；电调 %s；电池 %s %sS %smAh；机架 %smm" % (
            motor["brand"], motor["model"], candidate["propeller"]["model"],
            candidate["esc"]["model"], battery["type"], battery["cells"],
            battery["capacity_mah"], candidate["aircraft"]["frame_mm"]))
    design = record.get("design")
    if not design:
        return "无有效配置"
    return ("电机 %s %s；桨 %s；电调 %s；电池 %s %sS %smAh；机架 %smm" % (
        design.get("motor_brand"), design.get("motor_model"), design.get("propeller_model"),
        design.get("esc_model"), design.get("battery_type"), design.get("voltage_s"),
        design.get("battery_capacity_mah"), design.get("frame_mm")))


def report(cases):
    rows = []
    designs = []
    catalog = catalog_index() if any(read_record("llm_only", c["case_id"]) for c in cases) else {}
    known_motors = {(key[0], key[1]) for key in catalog}
    for case in cases:
        fly = read_record("flyeval", case["case_id"])
        pipeline = read_record("pipeline", case["case_id"])
        llm = read_record("llm_only", case["case_id"])
        design = llm.get("design") if llm else None
        motor_known = bool(design and (normalized(design.get("motor_brand")),
                                       normalized(design.get("motor_model"))) in known_motors)
        rows.append({"case_id": case["case_id"], "domain": case["domain"],
                     "flyeval_ran": fly is not None, "pipeline_ran": pipeline is not None,
                     "llm_ran": llm is not None,
                     "flyeval_has_candidate": bool(fly and fly.get("candidate")),
                     "flyeval_full_match": bool(fly and fly.get("candidate") and fly["candidate"].get("full_match")),
                     "flyeval_hover_target_met": forward_hover_target_met(fly, case),
                     "flyeval_has_safety_warning": forward_has_warning(fly),
                     "flyeval_strict_forward": strict_forward(fly, case) if fly else None,
                     "pipeline_parser_model": bool(pipeline and pipeline.get("parser_source") == "model"),
                     "pipeline_parser_field_match": bool(pipeline and pipeline.get("parser_field_match")),
                     "pipeline_has_candidate": bool(pipeline and pipeline.get("candidate")),
                     "pipeline_hover_target_met": forward_hover_target_met(pipeline, case),
                     "pipeline_has_safety_warning": forward_has_warning(pipeline),
                     "pipeline_strict_forward": strict_forward(pipeline, case) if pipeline else None,
                     "llm_valid_json": bool(llm and llm.get("design")),
                     "llm_motor_in_catalog": motor_known,
                     "llm_catalog_match": bool(llm and llm.get("catalog_match")),
                     "llm_battery_match": llm.get("battery_type_match") if llm else None,
                     "llm_forward_evaluable": bool(llm and llm.get("forward")),
                     "llm_strict_forward": strict_forward(llm, case) if llm and llm.get("forward") else None})
        designs.append((case, fly, pipeline, llm))
    complete = [r for r in rows if r["flyeval_ran"] and r["pipeline_ran"] and r["llm_ran"]]
    summary = {"case_count": len(cases), "paired_runs": len(complete),
               "flyeval_candidates": sum(r["flyeval_has_candidate"] for r in complete),
               "flyeval_hover_target_met": sum(r["flyeval_hover_target_met"] for r in complete),
               "flyeval_with_safety_warning": sum(r["flyeval_has_safety_warning"] for r in complete),
               "flyeval_strict_forward": sum(r["flyeval_strict_forward"] for r in complete),
               "pipeline_model_parse": sum(r["pipeline_parser_model"] for r in complete),
               "pipeline_field_match": sum(r["pipeline_parser_field_match"] for r in complete),
               "pipeline_candidates": sum(r["pipeline_has_candidate"] for r in complete),
               "pipeline_hover_target_met": sum(r["pipeline_hover_target_met"] for r in complete),
               "pipeline_with_safety_warning": sum(r["pipeline_has_safety_warning"] for r in complete),
               "pipeline_strict_forward": sum(r["pipeline_strict_forward"] for r in complete),
               "llm_valid_json": sum(r["llm_valid_json"] for r in complete),
               "llm_motor_in_catalog": sum(r["llm_motor_in_catalog"] for r in complete),
               "llm_catalog_match": sum(r["llm_catalog_match"] for r in complete),
               "llm_forward_evaluable": sum(r["llm_forward_evaluable"] for r in complete),
               "llm_strict_forward": sum(bool(r["llm_strict_forward"]) for r in complete)}
    metadata = {"cases_sha256": hashlib.sha256(CASES.read_bytes()).hexdigest(),
                "catalog_keys_sha256": hashlib.sha256(json.dumps(sorted(catalog),
                                                             ensure_ascii=False).encode()).hexdigest(),
                "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "selector_sha256": hashlib.sha256((SITE / "php/selection_v2_engine.php").read_bytes()).hexdigest(),
                "parser_sha256": hashlib.sha256((SITE / "php/SelectionV2AiParse.php").read_bytes()).hexdigest(),
                "forward_sha256": hashlib.sha256((SITE / "php/EnduranceEval.php").read_bytes()).hexdigest(),
                "llm_baseline_sha256": hashlib.sha256(LLM.read_bytes()).hexdigest(),
                "model_names": sorted({read_record("llm_only", c["case_id"]).get("model")
                                       for c in cases if read_record("llm_only", c["case_id"])
                                       and read_record("llm_only", c["case_id"]).get("model")})}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.json").write_text(json.dumps({"scope": "synthetic_model_based_not_expert_or_flight_validated",
                                                  "summary": summary, "metadata": metadata, "cases": rows},
                                                 ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# 50 项设计任务对比", "", "任务为合成设计简报，尚未经专家审核或实飞验证。",
             "完整链路组与纯大模型组收到相同任务文本。完整链路组使用项目模型解析需求，再由 Selection V2 选型；",
             "已确认参数组是使用任务真值直接调用 Selection V2 的诊断上界。纯大模型组直接生成配置，不查询零件库。",
             "仅对完整匹配本地零件库的纯大模型配置运行同一正向评估器。此实验没有真人多轮确认。", "",
             "| 指标 | 数量 |", "| --- | ---: |",
             "| 配对完成 | %d/50 |" % len(complete),
             "| 已确认参数 + FlyEval 返回配置 | %d |" % summary["flyeval_candidates"],
             "| 已确认参数 + FlyEval 复算悬停达标 | %d |" % summary["flyeval_hover_target_met"],
             "| 已确认参数 + FlyEval 有安全警告 | %d |" % summary["flyeval_with_safety_warning"],
             "| 已确认参数 + FlyEval 同模型严格预测通过 | %d |" % summary["flyeval_strict_forward"],
             "| 完整链路由模型解析需求 | %d |" % summary["pipeline_model_parse"],
             "| 完整链路解析字段全部匹配任务 | %d |" % summary["pipeline_field_match"],
             "| 完整链路返回配置 | %d |" % summary["pipeline_candidates"],
             "| 完整链路复算悬停达标 | %d |" % summary["pipeline_hover_target_met"],
             "| 完整链路有安全警告 | %d |" % summary["pipeline_with_safety_warning"],
             "| 完整链路同模型严格预测通过 | %d |" % summary["pipeline_strict_forward"],
             "| 大模型有效 JSON | %d |" % summary["llm_valid_json"],
             "| 大模型电机型号精确匹配零件库 | %d |" % summary["llm_motor_in_catalog"],
             "| 大模型配置精确匹配零件库 | %d |" % summary["llm_catalog_match"],
             "| 大模型配置可用同一模型复算 | %d |" % summary["llm_forward_evaluable"],
             "| 大模型可复算配置中严格预测通过 | %d |" % summary["llm_strict_forward"], "",
             "严格预测通过要求正向评估成功、预测悬停时间达到输入目标且无安全警告。",
             "零件库精确匹配衡量配置能否按原型号复算，不等于库外产品不存在或物理不可行。",
             "该指标仅是软件模型判断，不代表装机或飞行达标。缺价和不可核验配置不能以零价计入成本比较。", "",
             "| 领域 | 完成案例 | 完整链路严格预测 | 大模型组合匹配库 |",
             "| --- | ---: | ---: | ---: |"]
    for domain in sorted({r["domain"] for r in rows}):
        group = [r for r in complete if r["domain"] == domain]
        lines.append("| %s | %d | %d | %d |" % (
            domain, len(group), sum(r["pipeline_strict_forward"] for r in group),
            sum(r["llm_catalog_match"] for r in group)))
    lines.extend(["",
             "| 案例 | 领域 | 完整链路解析正确 | 完整链路严格预测 | 大模型库内匹配 | 大模型严格预测 |",
             "| --- | --- | --- | --- | --- | --- |"])
    for r in rows:
        marks = [r["pipeline_parser_field_match"] if r["pipeline_ran"] else None,
                 r["pipeline_strict_forward"],
                 r["llm_catalog_match"], r["llm_strict_forward"]]
        lines.append("| " + r["case_id"] + " | " + r["domain"] + " | "
                     + " | ".join("未评估" if x is None else "是" if x else "否" for x in marks) + " |")
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    detail = ["# 50 项任务的配置明细", "",
              "原始任务见 `cases.csv`；每条完整模型响应见 `llm_only/`，FlyEval 响应见 `flyeval/`。",
              "悬停时间为同一个正向评估器的预测值，不是实飞结果；`-` 表示未能按原配置复算。", "",
              "| 案例 | 领域 / 任务 | 组别 | 电机 | 螺旋桨 | 电池 | 同模型悬停预测 |",
              "| --- | --- | --- | --- | --- | --- | ---: |"]
    for case, fly, pipeline, llm in designs:
        scenario = case["domain"] + " / " + case["scenario"]
        design = llm.get("design") if llm else None
        if design:
            llm_motor = str(design.get("motor_brand") or "?") + " " + str(design.get("motor_model") or "?")
            llm_prop = str(design.get("propeller_model") or "?")
            llm_battery = "%s %sS %smAh" % (design.get("battery_type"), design.get("voltage_s"),
                                               design.get("battery_capacity_mah"))
            if not llm.get("catalog_match"):
                llm_motor += "（未匹配库）"
        else:
            llm_motor = llm_prop = llm_battery = "-"
        for label, record in (("已确认参数 + FlyEval", fly),
                              ("完整链路", pipeline), ("仅大模型", llm)):
            candidate = (record or {}).get("candidate") if label != "仅大模型" else None
            if candidate:
                m, b = candidate["motor"], candidate["battery"]
                motor = m["brand"] + " " + m["model"]
                prop = candidate["propeller"]["model"]
                battery = "%s %sS %smAh" % (b["type"], b["cells"], b["capacity_mah"])
            elif label == "仅大模型":
                motor, prop, battery = llm_motor, llm_prop, llm_battery
            else:
                motor = prop = battery = "-"
            hover = (record or {}).get("forward", {}).get("hover_time_min")
            values = [case["case_id"], scenario, label, motor, prop, battery,
                      "%.1f min" % hover if isinstance(hover, (int, float)) else "-"]
            detail.append("| " + " | ".join(str(value).replace("|", "\\|") for value in values) + " |")
    (OUT / "designs.md").write_text("\n".join(detail) + "\n", encoding="utf-8")
    review_fields = ["case_id", "domain", "task_text", "option_a", "option_b",
                     "reviewer_id", "a_compatible", "b_compatible", "a_acceptable",
                     "b_acceptable", "a_failure_reason", "b_failure_reason", "notes"]
    key = {}
    with (OUT / "expert_review_template.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=review_fields)
        writer.writeheader()
        for case, fly, pipeline, llm in designs:
            reverse = int(hashlib.sha256(case["case_id"].encode()).hexdigest(), 16) % 2 == 1
            a, b = (("llm_only", llm), ("pipeline", pipeline)) if reverse else (
                ("pipeline", pipeline), ("llm_only", llm))
            key[case["case_id"]] = {"A": a[0], "B": b[0]}
            writer.writerow({"case_id": case["case_id"], "domain": case["domain"],
                             "task_text": prompt(case), "option_a": review_configuration(a[1], a[0]),
                             "option_b": review_configuration(b[1], b[0])})
    (OUT / "expert_review_key.json").write_text(json.dumps(key, ensure_ascii=False, indent=2)
                                                   + "\n", encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("validate", "flyeval", "pipeline", "llm", "both", "report"))
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    cases = load_cases()
    if args.mode == "validate":
        print("Validated 50 unique cases across 10 domains.")
        return
    if args.mode == "report":
        print(json.dumps(report(cases), ensure_ascii=False))
        return
    if not PHP.exists():
        raise SystemExit("PHP 5.5 runtime is unavailable: " + str(PHP))
    if not 1 <= args.workers <= 4:
        raise SystemExit("--workers must be between 1 and 4")
    catalog = catalog_index() if args.mode in ("llm", "both") else None
    def run_case(i, case):
        results = []
        for mode in (("flyeval", "pipeline", "llm_only") if args.mode == "both" else
                     ("flyeval",) if args.mode == "flyeval" else
                     ("pipeline",) if args.mode == "pipeline" else ("llm_only",)):
            if args.resume and read_record(mode, case["case_id"]):
                continue
            started = time.monotonic()
            try:
                record = (run_flyeval(case) if mode == "flyeval" else
                          run_pipeline(case) if mode == "pipeline" else run_llm(case, catalog))
            except (RuntimeError, subprocess.TimeoutExpired) as exc:
                record = {"case_id": case["case_id"], "prompt": prompt(case),
                          "error": str(exc)[:500]}
            record["elapsed_sec"] = round(time.monotonic() - started, 2)
            save_record(mode, record)
            results.append("%02d/50 %s %s %s" % (i, case["case_id"], mode,
                                                  "ok" if not record.get("error") else "error"))
        return results
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(run_case, i, case) for i, case in enumerate(cases[:args.limit], 1)]
        for future in as_completed(futures):
            for line in future.result():
                print(line, flush=True)
    print(json.dumps(report(cases), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()

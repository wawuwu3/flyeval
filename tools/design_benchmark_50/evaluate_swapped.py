"""Evaluate direct-LLM motors with the paired FlyEval propeller and battery."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from collections import Counter, defaultdict
from pathlib import Path

import run_benchmark as bench


OUT = bench.OUT / "swapped_eval"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def database_catalog():
    catalog = bench.php_json(bench.ENGINE, ("catalog",))["9"]
    by_motor = defaultdict(list)
    for row in catalog:
        key = (bench.normalized(row["MotorBrand"]), bench.normalized(row["MotorModel"]))
        by_motor[key].append(row)
    return catalog, by_motor


def forward(request):
    started = time.monotonic()
    response = bench.php_json(bench.FORWARD, payload=request, timeout=90)
    return {"request": request, "response": response,
            "elapsed_sec": round(time.monotonic() - started, 2)}


def summarize_forward(record, target):
    response = (record or {}).get("response") or {}
    result = response.get("result") or {}
    if not response.get("success"):
        return {"evaluated": False, "message": response.get("message")}
    hover = result.get("hover_time_min")
    warnings = result.get("safety_warnings") or []
    hover_ok = isinstance(hover, (int, float)) and float(hover) >= float(target)
    return {
        "evaluated": True,
        "hover_time_min": hover,
        "normal_time_min": (result.get("overall_perf") or {}).get("normal_time_min"),
        "hover_current_a": result.get("hover_current_total_a"),
        "hover_throttle_pct": result.get("hover_throttle_pct"),
        "thrust_ratio": result.get("thrust_ratio"),
        "remaining_load_kg": (result.get("basic_info") or {}).get("remaining_load_kg"),
        "curve_points": (result.get("model_detail") or {}).get("uavprop_points_matched"),
        "warnings": warnings,
        "hover_target_met": hover_ok,
        "strict_predicted_pass": hover_ok and not warnings,
    }


def evaluate_case(case, by_motor):
    case_id = case["case_id"]
    fly = bench.read_record("pipeline", case_id)
    direct = bench.read_record("llm_only", case_id)
    if not fly or not fly.get("candidate") or not direct:
        raise ValueError("Missing frozen design output for " + case_id)
    candidate = fly["candidate"]
    motor, battery, aircraft = candidate["motor"], candidate["battery"], candidate["aircraft"]
    prop = candidate["propeller"]["model"]
    cells = int(battery["cells"])
    fly_request = bench.forward_request(
        case, motor["brand"], motor["model"], prop, cells,
        int(battery["capacity_mah"]), int(aircraft["frame_mm"]), battery["type"])
    fly_forward = forward(fly_request)
    record = {
        "case_id": case_id, "domain": case["domain"], "scenario": case["scenario"],
        "task": {"airframe": case["airframe"], "allup_weight_kg": float(case["allup_weight_kg"]),
                 "target_hover_min": float(case["hover_min"]),
                 "altitude_m": float(case["altitude_m"])},
        "substitution": {"propeller_model": prop, "battery_type": battery["type"],
                         "battery_cells": cells, "battery_capacity_mah": int(battery["capacity_mah"])},
        "flyeval_design": candidate,
        "flyeval_forward": fly_forward,
        "flyeval_metrics": summarize_forward(fly_forward, case["hover_min"]),
        "llm_original_design": direct.get("design"),
        "llm_motor_kept": None,
        "llm_esc_kept": None,
        "llm_frame_mm_kept": None,
        "llm_match_status": None,
        "llm_swapped_forward": None,
        "llm_swapped_metrics": None,
    }
    design = direct.get("design")
    if not isinstance(design, dict):
        record["llm_match_status"] = "no_structured_design"
        return record
    record["llm_motor_kept"] = {"brand": design.get("motor_brand"),
                                 "model": design.get("motor_model")}
    record["llm_esc_kept"] = design.get("esc_model")
    record["llm_frame_mm_kept"] = design.get("frame_mm")
    frame = bench.numeric(design.get("frame_mm"))
    if frame is None or frame <= 0:
        record["llm_match_status"] = "invalid_frame"
        return record
    motor_key = (bench.normalized(design.get("motor_brand")),
                 bench.normalized(design.get("motor_model")))
    available = by_motor.get(motor_key, [])
    if not available:
        record["llm_match_status"] = "motor_not_in_local_catalog"
        return record
    prop_rows = [row for row in available if row["PropModel"] == prop]
    if not prop_rows:
        record["llm_match_status"] = "swapped_prop_not_tested_with_motor"
        return record
    matches = [row for row in prop_rows if int(float(row["VoltageV"])) == cells]
    if not matches:
        record["llm_match_status"] = "swapped_battery_voltage_not_tested_with_motor_prop"
        return record
    if len(matches) != 1:
        record["llm_match_status"] = "ambiguous_catalog_match"
        return record
    matched = matches[0]
    record["llm_match_status"] = "exact_motor_prop_voltage_combo"
    record["matched_catalog_combo"] = matched
    llm_request = bench.forward_request(
        case, matched["MotorBrand"], matched["MotorModel"], matched["PropModel"], cells,
        int(battery["capacity_mah"]), int(frame), battery["type"])
    record["llm_swapped_forward"] = forward(llm_request)
    record["llm_swapped_metrics"] = summarize_forward(record["llm_swapped_forward"], case["hover_min"])
    return record


def report(cases, catalog):
    rows = [read_json(OUT / (case["case_id"] + ".json")) for case in cases]
    statuses = Counter(row["llm_match_status"] for row in rows)
    summary = {
        "tasks": len(rows),
        "flyeval_evaluated": sum(row["flyeval_metrics"]["evaluated"] for row in rows),
        "flyeval_hover_target_met": sum(row["flyeval_metrics"].get("hover_target_met", False) for row in rows),
        "flyeval_strict_predicted_pass": sum(row["flyeval_metrics"].get("strict_predicted_pass", False) for row in rows),
        "llm_swapped_catalog_matches": statuses["exact_motor_prop_voltage_combo"],
        "llm_swapped_evaluated": sum(bool((row["llm_swapped_metrics"] or {}).get("evaluated")) for row in rows),
        "llm_swapped_hover_target_met": sum(bool((row["llm_swapped_metrics"] or {}).get("hover_target_met")) for row in rows),
        "llm_swapped_strict_predicted_pass": sum(bool((row["llm_swapped_metrics"] or {}).get("strict_predicted_pass")) for row in rows),
        "match_status_counts": dict(statuses),
    }
    provenance = {
        "cases_sha256": hashlib.sha256(bench.CASES.read_bytes()).hexdigest(),
        "catalog_sha256": hashlib.sha256(json.dumps(catalog, ensure_ascii=False,
                                                   sort_keys=True).encode()).hexdigest(),
        "forward_code_sha256": hashlib.sha256((bench.SITE / "php/EnduranceEval.php").read_bytes()).hexdigest(),
        "evaluation_script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    write_json(OUT / "report.json", {"summary": summary, "provenance": provenance,
                                      "scope": "software_model_only_not_real_flight", "cases": rows})
    print(json.dumps(summary, ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    cases = bench.load_cases()
    catalog, by_motor = database_catalog()
    for i, case in enumerate(cases, 1):
        path = OUT / (case["case_id"] + ".json")
        if args.resume and path.exists():
            continue
        record = evaluate_case(case, by_motor)
        write_json(path, record)
        print("%02d/50 %s %s" % (i, case["case_id"], record["llm_match_status"]), flush=True)
    report(cases, catalog)


if __name__ == "__main__":
    main()

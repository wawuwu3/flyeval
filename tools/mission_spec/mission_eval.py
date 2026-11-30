"""Versioned mission contract, legacy adapter, and offline requirement evaluation.

No network requests or propulsion/database calculations are performed here.
"""
import argparse
import copy
import datetime
import hashlib
import json
import math
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
VERSION = "1.0.0"
PURPOSES = ["hover", "payload", "acrobatics", "photography", "speed",
            "agriculture", "delivery", "inspection", "reconnaissance"]
MASS_BASES = ["all_up", "payload", "frame_payload"]


def enum(*values):
    return {"type": "string", "enum": list(values)}


def number(minimum=None, maximum=None, positive=False):
    schema = {"type": "number"}
    if minimum is not None:
        schema["exclusiveMinimum" if positive else "minimum"] = minimum
    if maximum is not None:
        schema["maximum"] = maximum
    return schema


VALUES = {
    "purpose": enum(*PURPOSES),
    "airframe": enum("3:1", "4:1", "6:1", "8:1", "3:2", "4:2", "fixed_wing"),
    "mass_value_kg": number(0, positive=True),
    "mass_basis": enum(*MASS_BASES),
    "target_endurance_min": number(0, positive=True),
    "endurance_basis": enum("hover", "mission", "unspecified"),
    "altitude_asl_m": number(),
    "flight_height_agl_m": number(0),
    "distance_km": number(0, positive=True),
    "distance_kind": enum("one_way", "round_trip", "total", "unspecified"),
    "budget_cny": number(0, positive=True),
    "budget_scope": enum("aircraft", "motor_set", "unspecified"),
    "battery_chemistry": enum("lipo", "lihv", "liion", "lfp"),
    "battery_cells": {"type": "integer", "minimum": 1, "maximum": 30},
    "data_source": enum("measured", "all"),
    "aero_shape": enum("0", "1", "2", "3", "4", "custom"),
    "aero_coef": number(0, positive=True),
    "priority": enum("balanced", "endurance", "cost", "payload", "safety"),
}
REQUIRED = ("purpose", "airframe", "mass_value_kg", "mass_basis",
            "target_endurance_min", "endurance_basis", "altitude_asl_m",
            "battery_chemistry", "data_source", "aero_shape")
SELECTOR_LIMITS = {"mass_value_kg": (0.5, 150), "target_endurance_min": (0.1, 200),
                   "altitude_asl_m": (-1500, 10000), "aero_coef": (0.1, 10)}
# These values are not constraints in the current comparisonSelectionKey.
UNSUPPORTED = {"distance_km", "flight_height_agl_m", "budget_cny", "battery_cells", "priority"}
CONFLICT = {
    "type": "object", "additionalProperties": False,
    "required": ["code", "fields", "evidence"],
    "properties": {"code": {"type": "string", "minLength": 1},
                   "fields": {"type": "array", "minItems": 1, "uniqueItems": True,
                              "items": enum(*VALUES)},
                   "evidence": {"type": "array", "minItems": 1,
                                "items": {"type": "string", "minLength": 1}}},
}


def field(value, evidence, source="user", confirmation="stated"):
    return {"value": value, "source": source, "confirmation": confirmation,
            "evidence": [evidence]}


def mission_schema():
    properties = {}
    for name, value_schema in VALUES.items():
        properties[name] = {
            "type": "object", "additionalProperties": False,
            "required": ["value", "source", "confirmation", "evidence"],
            "properties": {
                "value": value_schema,
                "source": enum("user", "history", "default", "model"),
                "confirmation": enum("stated", "confirmed", "pending"),
                "evidence": {"type": "array", "minItems": 1,
                             "items": {"type": "string", "minLength": 1}},
            },
        }
    names = {"type": "array", "uniqueItems": True, "items": enum(*VALUES)}
    props = {
        "schema_version": {"const": VERSION},
        "task_id": {"type": "string", "minLength": 1},
        "revision": {"type": "integer", "minimum": 1},
        "approved_revision": {"type": ["integer", "null"], "minimum": 1},
        "operation": enum("new", "update"),
        "source_text": {"type": "string", "minLength": 1},
        "fields": {"type": "object", "additionalProperties": False,
                   "properties": properties},
        "missing_fields": names, "unsupported_constraints": names,
        "conflicts": {"type": "array", "items": CONFLICT},
        "decision": enum("ready", "clarify", "conflict", "out_of_scope"),
    }
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": "FlyEval MissionSpec v1", "type": "object",
            "additionalProperties": False, "required": list(props), "properties": props}


def case_schema():
    props = {
        "case_id": {"type": "string", "minLength": 1},
        "group_id": {"type": "string", "minLength": 1},
        "split": enum("train", "dev", "test"),
        "level": enum("L0", "L1", "L2", "L3"),
        "tags": {"type": "array", "uniqueItems": True, "items": {"type": "string"}},
        "review_status": {"const": "draft"},
        "engineering_status": {"const": "not_verified"},
        "context": {"type": ["object", "null"]},
        "gold": mission_schema(),
    }
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": "FlyEval requirement benchmark case v1", "type": "object",
            "additionalProperties": False, "required": list(props), "properties": props}


def value(spec, key):
    return spec["fields"].get(key, {}).get("value")


def policy(spec):
    """Readiness for the current selector, not a physical feasibility result."""
    fields = spec["fields"]
    missing = {key for key in REQUIRED if key not in fields}
    missing.update(key for key, entry in fields.items()
                   if entry["confirmation"] == "pending")
    if value(spec, "endurance_basis") == "unspecified":
        missing.add("endurance_basis")
    for quantity, basis in (("distance_km", "distance_kind"), ("budget_cny", "budget_scope")):
        if quantity in fields and value(spec, basis) in (None, "unspecified"):
            missing.add(basis)
    if value(spec, "aero_shape") == "custom" and "aero_coef" not in fields:
        missing.add("aero_coef")
    unsupported = set(fields) & UNSUPPORTED
    for key, (lo, hi) in SELECTOR_LIMITS.items():
        if key in fields and not lo <= value(spec, key) <= hi:
            unsupported.add(key)
    fixed_coef = {"0": 1.8, "1": 2.1, "2": 2.4, "3": 2.7, "4": 3.0}
    if value(spec, "aero_coef") is not None and value(spec, "aero_shape") in fixed_coef:
        if not equal(value(spec, "aero_coef"), fixed_coef[value(spec, "aero_shape")]):
            unsupported.add("aero_coef")
    if value(spec, "endurance_basis") == "mission":
        unsupported.add("target_endurance_min")
    if spec["conflicts"]:
        decision = "conflict"
    elif value(spec, "airframe") == "fixed_wing":
        decision = "out_of_scope"
    elif missing or unsupported:
        decision = "clarify"
    else:
        decision = "ready"
    return sorted(missing), sorted(unsupported), decision


def new_spec(task_id, text, values, conflicts=None, operation="new", revision=1):
    spec = {"schema_version": VERSION, "task_id": task_id, "revision": revision,
            "approved_revision": None, "operation": operation, "source_text": text,
            "fields": copy.deepcopy(values), "conflicts": conflicts or [],
            "missing_fields": [], "unsupported_constraints": [], "decision": "clarify"}
    spec["missing_fields"], spec["unsupported_constraints"], spec["decision"] = policy(spec)
    return spec


def validator(schema):
    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        raise SystemExit("Install the local dependency: python -m pip install -r requirements.txt") from exc
    return Draft202012Validator(schema)


def validate_spec(spec, context=None, *, snapshot=False):
    errors = [f"{'.'.join(map(str, e.absolute_path))}: {e.message}"
              for e in validator(mission_schema()).iter_errors(spec)]
    if errors:
        return errors
    if context:
        context_errors = validate_spec(context, snapshot=True)
        if context_errors:
            return ["invalid context: " + error for error in context_errors]
    if spec["operation"] == "update" and not context and not snapshot:
        errors.append("update requires the previous mission revision")
    if spec["operation"] == "new" and spec["revision"] != 1:
        errors.append("a new task starts at revision 1")
    if context and spec["operation"] == "new" and spec["task_id"] == context["task_id"]:
        errors.append("a replacement task requires a new task id")
    # JSON permits NaN in some Python encoders; a mission never does.
    for key, entry in spec["fields"].items():
        val = entry["value"]
        if isinstance(val, (float, int)) and not isinstance(val, bool) and not math.isfinite(val):
            errors.append(f"{key}: non-finite number")
        if entry["source"] in ("default", "model") and entry["confirmation"] == "stated":
            errors.append(f"{key}: inferred values cannot be user-stated")
        if entry["source"] == "user" and not all(s in spec["source_text"] for s in entry["evidence"]):
            errors.append(f"{key}: evidence is absent from the user text")
        if entry["source"] == "history":
            # Stored context is a previously validated snapshot. Its ancestors
            # are not needed to validate the next revision's delta.
            if snapshot and spec["operation"] == "update":
                continue
            if spec["operation"] != "update" or not context:
                errors.append(f"{key}: inherited field requires update context")
            elif key not in context["fields"] or not equal(val, value(context, key)):
                errors.append(f"{key}: inherited value differs from the previous revision")
            elif context["fields"][key]["confirmation"] == "pending" and entry["confirmation"] != "pending":
                errors.append(f"{key}: unconfirmed history cannot become confirmed implicitly")
            elif context["fields"][key]["confirmation"] != entry["confirmation"]:
                errors.append(f"{key}: history confirmation must be preserved")
    if context and spec["operation"] == "update":
        if spec["task_id"] != context["task_id"] or spec["revision"] != context["revision"] + 1:
            errors.append("update: task id must match and revision must increment by one")
    if spec["approved_revision"] not in (None, spec["revision"]):
        errors.append("approved_revision must be null or the current revision")
    for conflict in spec["conflicts"]:
        if not all(s in spec["source_text"] for s in conflict["evidence"]):
            errors.append("conflict evidence is absent from the user text")
    missing, unsupported, decision = policy(spec)
    if set(spec["missing_fields"]) != set(missing):
        errors.append("missing_fields disagrees with readiness policy")
    if set(spec["unsupported_constraints"]) != set(unsupported):
        errors.append("unsupported_constraints disagrees with selector capabilities")
    if spec["decision"] != decision:
        errors.append("decision disagrees with readiness policy")
    return errors


def equal(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isfinite(a) and math.isfinite(b) and math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-6)
    return type(a) is type(b) and a == b


def export_legacy(spec, context=None):
    """Build inputs only. Never invoke a solver or silently discard constraints."""
    errors = validate_spec(spec, context)
    if errors:
        raise ValueError("; ".join(errors))
    if spec["decision"] != "ready":
        raise ValueError("Task is not ready: unresolved or unsupported constraints")
    if spec["approved_revision"] != spec["revision"]:
        raise ValueError("The current task revision has not been approved")
    for key, (lo, hi) in SELECTOR_LIMITS.items():
        if key in spec["fields"] and not lo <= value(spec, key) <= hi:
            raise ValueError(f"{key} exceeds current UI range; no clamping is allowed")
    shape = value(spec, "aero_shape")
    coefficient = value(spec, "aero_coef")
    fixed = {"0": 1.8, "1": 2.1, "2": 2.4, "3": 2.7, "4": 3.0}
    if shape == "custom" and not 0.1 <= coefficient <= 10:
        raise ValueError("aero_coef exceeds current profile range; no clamping is allowed")
    if shape != "custom" and coefficient is not None and not equal(coefficient, fixed[shape]):
        raise ValueError("aero_coef conflicts with selected aero_shape")
    if "priority" in spec["fields"]:
        raise ValueError("priority requires a reviewed preference adapter; refusing to drop it")
    return {"copter_type": value(spec, "airframe"),
            "weight_sign": MASS_BASES.index(value(spec, "mass_basis")),
            "total_weight": value(spec, "mass_value_kg"),
            "hover_time": value(spec, "target_endurance_min"),
            "altitude": value(spec, "altitude_asl_m"),
            "design_purpose": PURPOSES.index(value(spec, "purpose")),
            "battery_type": value(spec, "battery_chemistry"),
            "data_source": 0 if value(spec, "data_source") == "measured" else 9,
            "aero_shape": shape, "aero_coef": coefficient if shape == "custom" else fixed[shape]}


def read_jsonl(path):
    rows = []
    for line_no, line in enumerate(Path(path).read_text(encoding="utf-8-sig").splitlines(), 1):
        if line.strip():
            try:
                rows.append(json.loads(line, parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x))))
            except ValueError as exc:
                raise ValueError(f"{path}:{line_no}: {exc}") from exc
    return rows


def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def write_jsonl(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("".join(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n" for r in rows), encoding="utf-8")


def validate_cases(cases):
    errors, ids, groups = [], set(), {}
    check = validator(case_schema())
    for case in cases:
        cid = case.get("case_id", "<missing>")
        shape_errors = list(check.iter_errors(case))
        if shape_errors:
            errors.extend(f"{cid}: {e.message}" for e in shape_errors)
            continue
        if cid in ids:
            errors.append(f"duplicate case id: {cid}")
        ids.add(cid)
        if case["group_id"] in groups and groups[case["group_id"]] != case["split"]:
            errors.append(f"split leakage: {case['group_id']}")
        groups[case["group_id"]] = case["split"]
        context = case["context"]
        if context:
            errors.extend(f"{cid}/context: {e}" for e in validate_spec(context, snapshot=True))
        errors.extend(f"{cid}: {e}" for e in validate_spec(case["gold"], context))
    return errors


def score_case(case, prediction):
    gold = case["gold"]
    gf = gold["fields"]
    errors = ["missing prediction"] if prediction is None else validate_spec(prediction, case["context"])
    if prediction is not None and not errors:
        for key in ("task_id", "source_text", "operation", "revision"):
            if prediction[key] != gold[key]:
                errors.append(f"{key}: prediction belongs to a different task or revision")
    pf = prediction.get("fields", {}) if prediction and not errors else {}
    matched = [key for key in gf if key in pf and equal(pf[key]["value"], gf[key]["value"])]
    provenance = [key for key in matched if all(pf[key][k] == gf[key][k] for k in ("source", "confirmation"))]
    # Proposed defaults are allowed; extra user-stated/confirmed facts are not.
    unsupported_facts = [key for key, entry in pf.items() if key not in gf
                         and entry["confirmation"] != "pending"]
    sets = {}
    for name in ("missing_fields", "unsupported_constraints"):
        expected = set(gold[name])
        actual = set(prediction.get(name, [])) if prediction and not errors else set()
        sets[name] = {"tp": len(expected & actual), "expected": len(expected),
                      "predicted": len(actual), "exact": expected == actual and not errors}
    gc = {c["code"] for c in gold["conflicts"]}
    pc = {c["code"] for c in prediction.get("conflicts", [])} if prediction and not errors else set()
    decision_ok = bool(prediction and not errors and prediction["decision"] == gold["decision"])
    passed = (not errors and len(provenance) == len(gf) and not unsupported_facts
              and all(s["exact"] for s in sets.values()) and gc == pc and decision_ok)
    return {"case_id": case["case_id"], "split": case["split"], "level": case["level"],
            "tags": case["tags"], "valid": not errors, "errors": errors,
            "gold_fields": len(gf), "correct_fields": len(matched),
            "correct_provenance": len(provenance), "unsupported_facts": unsupported_facts,
            "wrong_or_missing_fields": [k for k in gf if k not in matched],
            "field_differences": {k: {"expected": gf[k]["value"],
                                      "predicted": pf.get(k, {}).get("value")}
                                  for k in gf if k not in matched},
            "provenance_mismatches": [k for k in matched if k not in provenance],
            "expected_decision": gold["decision"],
            "predicted_decision": prediction.get("decision") if prediction and not errors else None,
            "decision_correct": decision_ok, "conflicts_exact": gc == pc and not errors,
            "conflict_counts": {"tp": len(gc & pc), "expected": len(gc), "predicted": len(pc)},
            "sets": sets, "passed": passed}


def ratio(numerator, denominator):
    return round(numerator / denominator, 6) if denominator else None


def summarize(rows):
    n = len(rows)
    fields = sum(r["gold_fields"] for r in rows)
    result = {"cases": n, "valid_count": sum(r["valid"] for r in rows),
              "strict_pass_count": sum(r["passed"] for r in rows),
              "strict_pass_rate": ratio(sum(r["passed"] for r in rows), n),
              "field_correct": sum(r["correct_fields"] for r in rows), "field_total": fields,
              "field_accuracy": ratio(sum(r["correct_fields"] for r in rows), fields),
              "provenance_accuracy": ratio(sum(r["correct_provenance"] for r in rows), fields),
              "unsupported_fact_count": sum(len(r["unsupported_facts"]) for r in rows),
              "decision_accuracy": ratio(sum(r["decision_correct"] for r in rows), n),
              "conflict_exact_rate": ratio(sum(r["conflicts_exact"] for r in rows), n)}
    for name in ("missing_fields", "unsupported_constraints"):
        totals = {key: sum(r["sets"][name][key] for r in rows) for key in ("tp", "expected", "predicted")}
        result[name] = {**totals, "recall": ratio(totals["tp"], totals["expected"]),
                        "precision": ratio(totals["tp"], totals["predicted"])}
    totals = {key: sum(r["conflict_counts"][key] for r in rows) for key in ("tp", "expected", "predicted")}
    result["conflicts"] = {**totals, "recall": ratio(totals["tp"], totals["expected"]),
                           "precision": ratio(totals["tp"], totals["predicted"])}
    return result


def evaluate(cases, predictions):
    errors = validate_cases(cases)
    if errors:
        raise ValueError("Invalid benchmark:\n" + "\n".join(errors))
    by_id = {}
    case_ids = {c["case_id"] for c in cases}
    for row in predictions:
        cid = row.get("case_id")
        if cid not in case_ids or cid in by_id:
            raise ValueError(f"Unknown or duplicate prediction case_id: {cid}")
        by_id[cid] = row.get("prediction")
    rows = [score_case(c, by_id.get(c["case_id"])) for c in cases]
    report = {"schema_version": VERSION, "scope": "requirements_only_not_engineering_validation",
              "annotation_status": "synthetic_draft_not_expert_reviewed",
              "missing_predictions": len(cases) - len(by_id), "overall": summarize(rows)}
    for dimension in ("level", "split"):
        report["by_" + dimension] = {key: summarize([r for r in rows if r[dimension] == key])
                                      for key in sorted({r[dimension] for r in rows})}
    report["by_tag"] = {tag: summarize([r for r in rows if tag in r["tags"]])
                        for tag in sorted({t for r in rows for t in r["tags"]})}
    report["cases"] = rows
    return report


def legacy_current(context):
    if not context:
        return {}
    mappings = {"airframe": "copter_type", "mass_value_kg": "total_weight",
                "target_endurance_min": "hover_time", "altitude_asl_m": "altitude",
                "battery_chemistry": "battery_type", "distance_km": "flight_distance_km",
                "distance_kind": "flight_distance_kind", "flight_height_agl_m": "flight_height_m",
                "aero_shape": "aero_shape", "aero_coef": "aero_coef"}
    current = {old: value(context, new) for new, old in mappings.items() if new in context["fields"]}
    for key, old, values in (("purpose", "design_purpose", PURPOSES),
                             ("mass_basis", "weight_sign", MASS_BASES),
                             ("data_source", "data_source", ["measured"] + [None] * 8 + ["all"])):
        if key in context["fields"]:
            current[old] = values.index(value(context, key))
    return current


def legacy_baseline(cases, php):
    requests = [{"case_id": c["case_id"], "text": c["gold"]["source_text"],
                 "current": legacy_current(c["context"])} for c in cases]
    proc = subprocess.run([str(php), str(ROOT / "legacy_parser.php")],
                          input=json.dumps(requests, ensure_ascii=False), encoding="utf-8",
                          capture_output=True, timeout=60)
    if proc.returncode:
        raise ValueError(proc.stderr or proc.stdout)
    raw_rows = json.loads(proc.stdout)
    if len(raw_rows) != len(cases) or any(c["case_id"] != r["case_id"] for c, r in zip(cases, raw_rows)):
        raise ValueError("Legacy bridge returned mismatched case ids")
    predictions = []
    for case, raw in zip(cases, raw_rows):
        text, params, explicit = case["gold"]["source_text"], raw["params"], raw["explicit"]
        values = {}
        mapping = {
            "airframe": (params["copter_type"], "copter_type"),
            "mass_value_kg": (params["total_weight"], "weight"),
            "mass_basis": (MASS_BASES[params["weight_sign"]], "weight"),
            "target_endurance_min": (params["hover_time"], "hover_time"),
            "altitude_asl_m": (params["altitude"], "altitude"),
            "purpose": (PURPOSES[params["design_purpose"]], "purpose"),
            "battery_chemistry": (params["battery_type"], "battery_type"),
            "data_source": ("all" if params["data_source"] == 9 else "measured", "data_source"),
            "aero_shape": (str(params["aero_shape"]), "aero"),
        }
        if str(params["aero_shape"]) == "custom":
            mapping["aero_coef"] = (params["aero_coef"], "aero")
        for name, (val, flag) in mapping.items():
            stated = explicit.get(flag, False)
            values[name] = field(val, text if stated else "legacy default/profile", "user" if stated else "default",
                                 "stated" if stated else "pending")
            if not stated and case["context"] and explicit.get("keep_current"):
                old = case["context"]["fields"].get(name)
                if old and equal(old["value"], val):
                    values[name] = field(val, "previous revision", "history", old["confirmation"])
        if explicit.get("hover_time"):
            basis = "hover" if ("悬停" in text or "hover" in text.lower()) else "unspecified"
            values["endurance_basis"] = field(basis, text)
        elif case["context"] and explicit.get("keep_current") and "endurance_basis" in case["context"]["fields"]:
            old = case["context"]["fields"]["endurance_basis"]
            values["endurance_basis"] = field(old["value"], "previous revision", "history", old["confirmation"])
        for old, new in (("flight_distance_km", "distance_km"), ("flight_distance_kind", "distance_kind"),
                         ("flight_height_m", "flight_height_agl_m")):
            if old in params:
                inherited = bool(case["context"] and explicit.get("keep_current")
                                 and new in case["context"]["fields"] and equal(value(case["context"], new), params[old]))
                values[new] = field(params[old], "previous revision" if inherited else text,
                                    "history" if inherited else "user", "stated")
        spec = new_spec(case["gold"]["task_id"], text, values,
                        operation=case["gold"]["operation"], revision=case["gold"]["revision"])
        predictions.append({"case_id": case["case_id"], "prediction": spec,
                            "producer": "legacy_local_parser_plus_v1_policy_adapter"})
    return predictions, raw_rows


def write_summary(path, report):
    def percent(val):
        return "无分母" if val is None else f"{val:.2%}"
    overall = report["overall"]
    lines = ["# 需求规范评测运行报告", "",
             "对象：" + report["run"]["producer"], "",
             "本报告只衡量需求理解与规范适配。用例均为待专家审核的合成初稿；没有测试动力求解、价格完整性或仿真任务完成。", "",
             "本地解析器基线中的来源、口径及决策包含新增适配层的处理，不能当作原页面AI助手的独立成绩。test划分已用于本轮检查，不是正式盲测集。", "",
             "| 指标 | 结果 |", "|---|---|",
             f"| 用例数 | {overall['cases']} |",
             f"| 规范合法 | {overall['valid_count']} |",
             f"| 字段值准确率 | {percent(overall['field_accuracy'])}（{overall['field_correct']}/{overall['field_total']}） |",
             f"| 来源及确认状态准确率 | {percent(overall['provenance_accuracy'])} |",
             f"| 严格通过率 | {percent(overall['strict_pass_rate'])}（{overall['strict_pass_count']}/{overall['cases']}） |",
             f"| 决策准确率 | {percent(overall['decision_accuracy'])} |",
             f"| 缺失项召回率 | {percent(overall['missing_fields']['recall'])} |",
             f"| 未支持约束召回率 | {percent(overall['unsupported_constraints']['recall'])} |",
             f"| 冲突召回率 | {percent(overall['conflicts']['recall'])} |",
             f"| 无依据已知事实数 | {overall['unsupported_fact_count']} |", "",
             "| 层次 | 数量 | 字段值准确率 | 严格通过率 |", "|---|---|---|---|"]
    for level, stats in report["by_level"].items():
        lines.append(f"| {level} | {stats['cases']} | {percent(stats['field_accuracy'])} | {percent(stats['strict_pass_rate'])} |")
    lines += ["", "## 未通过用例", "", "| ID | 字段差异 | 来源/确认差异 | 决策（预期 → 输出） |", "|---|---|---|---|"]
    for row in report["cases"]:
        if not row["passed"]:
            differences = "; ".join(f"{k}: {v['expected']} → {v['predicted']}" for k, v in row["field_differences"].items())
            if row["errors"]:
                differences += "; " + "; ".join(row["errors"])
            lines.append(f"| {row['case_id']} | {differences or '值相同；另查缺失项、未支持约束、冲突或额外事实'} | {', '.join(row['provenance_mismatches']) or '-'} | {row['expected_decision']} → {row['predicted_decision']} |")
    lines += ["", "完整逐条结果见同目录JSON报告与predictions.jsonl。", "",
              "基准SHA256：`" + report["run"]["benchmark_sha256"] + "`", "",
              "运行时间（UTC）：" + report["run"]["created_at_utc"]]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("validate")
    check.add_argument("--cases", type=Path, default=ROOT / "benchmark.jsonl")
    run = sub.add_parser("evaluate")
    run.add_argument("--cases", type=Path, default=ROOT / "benchmark.jsonl")
    run.add_argument("--predictions", type=Path, required=True)
    run.add_argument("--output", type=Path, required=True)
    base = sub.add_parser("baseline")
    base.add_argument("--php", type=Path, required=True)
    base.add_argument("--cases", type=Path, default=ROOT / "benchmark.jsonl")
    base.add_argument("--output-dir", type=Path, required=True)
    export = sub.add_parser("export")
    export.add_argument("--spec", type=Path, required=True)
    export.add_argument("--context", type=Path)
    export.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "export":
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
        context = json.loads(args.context.read_text(encoding="utf-8")) if args.context else None
        write_json(args.output, export_legacy(spec, context))
        print("Validated selector input written; no calculation was executed.")
        return
    cases = read_jsonl(args.cases)
    errors = validate_cases(cases)
    if errors:
        raise SystemExit("\n".join(errors))
    if args.command == "validate":
        print(f"Validated {len(cases)} cases; schema, evidence, readiness, and split groups passed.")
        return
    if args.command == "baseline":
        predictions, raw = legacy_baseline(cases, args.php)
        write_jsonl(args.output_dir / "predictions.jsonl", predictions)
        write_json(args.output_dir / "raw_parser_outputs.json", raw)
        output = args.output_dir / "report.json"
    else:
        predictions = read_jsonl(args.predictions)
        output = args.output
    report = evaluate(cases, predictions)
    report["run"] = {
        "created_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "benchmark_sha256": hashlib.sha256(args.cases.read_bytes()).hexdigest(),
        "adapter_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "producer": "legacy_local_parser_plus_v1_policy_adapter" if args.command == "baseline" else "provided_predictions",
    }
    if args.command == "baseline":
        parser_path = ROOT.parent.parent / "php" / "SelectionV2AiParse.php"
        report["run"]["legacy_parser_sha256"] = hashlib.sha256(parser_path.read_bytes()).hexdigest()
        report["run"]["php_executable"] = str(args.php)
    write_json(output, report)
    write_summary(output.with_suffix(".md"), report)
    print(json.dumps(report["overall"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

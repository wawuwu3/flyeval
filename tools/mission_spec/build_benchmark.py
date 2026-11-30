"""Rebuild the explicitly authored synthetic benchmark; never call a model/solver."""
import copy
import collections
import hashlib
from mission_eval import ROOT, field, new_spec, write_json, write_jsonl, mission_schema, case_schema


def entries(text, values):
    return {key: field(val, text) for key, val in values.items()}


def make_case(cid, group, split, level, text, values, tags=(), conflicts=None,
              context=None, operation="new", task_id=None):
    gold = new_spec(task_id or cid, text, entries(text, values), conflicts,
                    operation=operation, revision=2 if operation == "update" else 1)
    return {"case_id": cid, "group_id": group, "split": split, "level": level,
            "tags": list(tags), "review_status": "draft", "engineering_status": "not_verified",
            "context": copy.deepcopy(context), "gold": gold}


def base_values():
    return {"purpose": "inspection", "airframe": "4:1", "mass_value_kg": 4.25,
            "mass_basis": "all_up", "target_endurance_min": 23,
            "endurance_basis": "hover", "altitude_asl_m": 200,
            "battery_chemistry": "lipo", "data_source": "measured", "aero_shape": "2"}


def build():
    cases = []
    # Values inspired by the seven archived cases are NOT certified feasible labels.
    scenarios = [
        ("photo", "train", "航拍", "photography", "四旋翼", "4:1", "整机重量", "all_up", 3, 20, 0),
        ("inspection", "train", "行业巡检", "inspection", "四旋翼", "4:1", "整机重量", "all_up", 8, 25, 0),
        ("agriculture", "train", "植保喷洒", "agriculture", "四旋翼", "4:1", "整机重量", "all_up", 20, 15, 0),
        ("delivery", "dev", "货运配送", "delivery", "六旋翼", "6:1", "任务载荷", "payload", 2, 30, 500),
        ("high_altitude", "dev", "高海拔航拍", "photography", "四旋翼", "4:1", "整机重量", "all_up", 8, 20, 3000),
        ("long_hover", "test", "悬停飞行", "hover", "四旋翼", "4:1", "整机重量", "all_up", 8, 60, 0),
        ("heavy", "test", "最大载重", "payload", "六旋翼", "6:1", "整机重量", "all_up", 60, 15, 0),
        ("coaxial", "test", "行业巡检", "inspection", "X8共轴八桨", "4:2", "机架加负载重量", "frame_payload", 4, 20, 100),
    ]
    for idx, (group, split, label, purpose, frame_text, frame, mass_text, basis, mass, time, asl) in enumerate(scenarios):
        p0 = f"我需要用于{label}的无人机。"
        p1 = f"用于{label}，{mass_text}{mass}公斤，要求悬停{time}分钟。"
        p2 = (f"{frame_text}用于{label}，{mass_text}{mass}公斤，悬停{time}分钟，"
              f"海拔{asl}米，普通LiPo电池，完整实测数据库，气动一般。")
        p3 = p2 + f"仅使用6S电池，单程飞行距离{idx + 3}公里，电机组预算{1200 + idx * 500}元。"
        partial = {"purpose": purpose, "mass_value_kg": mass, "mass_basis": basis,
                   "target_endurance_min": time, "endurance_basis": "hover"}
        complete = {**partial, "airframe": frame, "altitude_asl_m": asl,
                    "battery_chemistry": "lipo", "data_source": "measured", "aero_shape": "2"}
        levels = [(p0, {"purpose": purpose}), (p1, partial), (p2, complete),
                  (p3, {**complete, "battery_cells": 6, "distance_km": idx + 3,
                        "distance_kind": "one_way", "budget_cny": 1200 + idx * 500,
                        "budget_scope": "motor_set"})]
        for level, (text, values) in enumerate(levels):
            tags = [group, "completeness"]
            if level == 3:
                tags.append("unsupported_constraints")
            cases.append(make_case(f"{group}_L{level}", group, split, f"L{level}", text, values, tags))

    def edge(cid, group, split, text, values, tags, conflicts=None, context=None, operation="new", task_id=None):
        cases.append(make_case(cid, group, split, "L3" if len(values) >= 10 else "L1",
                               text, values, tags, conflicts, context, operation, task_id))

    edge("mass_g", "unit_mass", "train", "巡检任务载荷1250克。",
         {"purpose": "inspection", "mass_value_kg": 1.25, "mass_basis": "payload"}, ["units", "mass_basis"])
    edge("mass_kg", "unit_mass", "train", "巡检任务载荷1.25公斤。",
         {"purpose": "inspection", "mass_value_kg": 1.25, "mass_basis": "payload"}, ["paraphrase", "mass_basis"])
    edge("mass_ambiguous", "ambiguous_mass", "dev", "巡检用，重量2.75公斤。",
         {"purpose": "inspection", "mass_value_kg": 2.75}, ["ambiguity", "mass_basis"])
    edge("mass_conflict", "contradictory_mass", "test", "载荷必须是2公斤，同时载荷必须是3公斤，两个条件都不能改。", {},
         ["conflict", "mass_basis"], [{"code": "incompatible_mass_values", "fields": ["mass_value_kg"],
                                       "evidence": ["载荷必须是2公斤", "载荷必须是3公斤"]}])
    edge("mass_negative", "invalid_mass", "dev", "载荷要求是-2公斤。", {}, ["invalid_number"],
         [{"code": "invalid_mass", "fields": ["mass_value_kg"], "evidence": ["-2公斤"]}])
    edge("duration_hours", "unit_duration", "train", "悬停时间0.75小时。",
         {"purpose": "hover", "target_endurance_min": 45, "endurance_basis": "hover"}, ["units", "endurance_basis"])
    edge("duration_seconds", "unit_duration", "train", "悬停时间2700秒。",
         {"purpose": "hover", "target_endurance_min": 45, "endurance_basis": "hover"}, ["units", "endurance_basis"])
    edge("duration_ambiguous", "ambiguous_duration", "dev", "行业巡检，续航要求27分钟。",
         {"purpose": "inspection", "target_endurance_min": 27, "endurance_basis": "unspecified"}, ["ambiguity", "endurance_basis"])
    edge("duration_mission", "mission_duration", "test", "行业巡检，完整任务包括前飞和停留共27分钟。",
         {"purpose": "inspection", "target_endurance_min": 27, "endurance_basis": "mission"}, ["endurance_basis", "unsupported_constraints"])
    edge("height_asl_agl", "height_basis", "dev", "行业巡检，海拔1200米，离地飞行高度80米。",
         {"purpose": "inspection", "altitude_asl_m": 1200, "flight_height_agl_m": 80}, ["altitude_vs_height", "unsupported_constraints"])
    edge("distance_one_way", "distance_basis", "train", "配送任务，单程飞行距离1250米。",
         {"purpose": "delivery", "distance_km": 1.25, "distance_kind": "one_way"}, ["units", "distance_basis"])
    edge("distance_round_trip", "distance_basis", "train", "配送任务，往返总飞行距离1.25公里。",
         {"purpose": "delivery", "distance_km": 1.25, "distance_kind": "round_trip"}, ["distance_basis"])
    edge("distance_ambiguous", "ambiguous_distance", "test", "配送任务，飞行距离7公里。",
         {"purpose": "delivery", "distance_km": 7, "distance_kind": "unspecified"}, ["ambiguity", "distance_basis"])
    edge("budget_aircraft", "budget_scope", "dev", "航拍，整机总预算不超过8000元。",
         {"purpose": "photography", "budget_cny": 8000, "budget_scope": "aircraft"}, ["budget_scope", "unsupported_constraints"])
    edge("budget_ambiguous", "budget_scope", "dev", "航拍，预算8000元。",
         {"purpose": "photography", "budget_cny": 8000, "budget_scope": "unspecified"}, ["ambiguity", "budget_scope"])
    edge("battery_cells", "battery_restriction", "test", "六旋翼巡检，只用8S锂离子电池。",
         {"purpose": "inspection", "airframe": "6:1", "battery_cells": 8, "battery_chemistry": "liion"},
         ["battery_cells", "unsupported_constraints"])
    edge("budget_negative", "invalid_budget", "test", "航拍，电机组预算-500元。",
         {"purpose": "photography", "budget_scope": "motor_set"}, ["invalid_number", "budget_scope"],
         [{"code": "invalid_budget", "fields": ["budget_cny"], "evidence": ["预算-500元"]}])
    edge("fixed_wing", "scope", "test", "我要固定翼做行业巡检。",
         {"airframe": "fixed_wing", "purpose": "inspection"}, ["out_of_scope"])

    previous_text = "四旋翼巡检，整机4.25公斤，悬停23分钟，海拔200米，普通LiPo，完整实测数据库，气动一般。"
    previous = new_spec("revision_task", previous_text, entries(previous_text, base_values()))
    previous["approved_revision"] = 1
    edge("new_task_reset", "conversation", "test", "换个新任务，我要航拍无人机。",
         {"purpose": "photography"}, ["new_task", "history"], context=previous)
    for cid, text, replacements in [
        ("update_duration", "保持当前其他参数，悬停时间改为29分钟。",
         {"target_endurance_min": 29, "endurance_basis": "hover"}),
        ("update_mass", "保持当前其他参数，整机重量改为5.5公斤。",
         {"mass_value_kg": 5.5, "mass_basis": "all_up"}),
    ]:
        case = make_case(cid, "conversation", "test", "L3", text, replacements,
                         ["update", "history"], context=previous, operation="update", task_id="revision_task")
        for key, entry in previous["fields"].items():
            if key not in case["gold"]["fields"]:
                case["gold"]["fields"][key] = field(entry["value"], "previous revision", "history", entry["confirmation"])
        from mission_eval import policy
        case["gold"]["missing_fields"], case["gold"]["unsupported_constraints"], case["gold"]["decision"] = policy(case["gold"])
        cases.append(case)

    edge("negative_altitude", "negative_altitude", "dev", "行业巡检，海拔-300米。",
         {"purpose": "inspection", "altitude_asl_m": -300}, ["altitude_vs_height", "negative_valid"])
    full_text = "四旋翼巡检，整机500公斤，悬停23分钟，海拔200米，普通LiPo，完整实测数据库，气动一般。"
    edge("selector_mass_range", "selector_range", "test", full_text,
         {**base_values(), "mass_value_kg": 500}, ["selector_range", "no_silent_clamping"])
    edge("selector_time_range", "selector_range", "test", full_text.replace("500公斤", "4.25公斤").replace("23分钟", "250分钟"),
         {**base_values(), "target_endurance_min": 250}, ["selector_range", "no_silent_clamping"])
    edge("speed_not_distance", "number_disambiguation", "train", "行业巡检，速度10米每秒，载荷1.75公斤。",
         {"purpose": "inspection", "mass_value_kg": 1.75, "mass_basis": "payload"}, ["number_disambiguation"])
    edge("negated_airframe", "negation", "test", "行业巡检，不要六旋翼，要四旋翼。",
         {"purpose": "inspection", "airframe": "4:1"}, ["negation"])
    custom_text = previous_text.replace("气动一般", "自定义阻力系数2.65")
    edge("custom_aero", "custom_aero", "dev", custom_text,
         {**base_values(), "aero_shape": "custom", "aero_coef": 2.65}, ["aero_custom"])
    edge("budget_missing_price", "price_coverage", "test", "配送，电机组预算1500元，没有价格记录的型号不能认定满足预算。",
         {"purpose": "delivery", "budget_cny": 1500, "budget_scope": "motor_set"},
         ["price_coverage", "unsupported_constraints"])
    return cases


def main():
    cases = build()
    write_json(ROOT / "mission_spec.schema.json", mission_schema())
    write_json(ROOT / "benchmark_case.schema.json", case_schema())
    write_jsonl(ROOT / "benchmark.jsonl", cases)
    write_json(ROOT / "manifest.json", {
        "version": "1.0.0", "created_date": "2026-10-23", "cases": len(cases),
        "annotation_status": "synthetic_draft_not_expert_reviewed",
        "scope": "requirements_only_not_engineering_validation",
        "groups": len({c["group_id"] for c in cases}),
        "levels": dict(collections.Counter(c["level"] for c in cases)),
        "splits": dict(collections.Counter(c["split"] for c in cases)),
        "benchmark_sha256": hashlib.sha256((ROOT / "benchmark.jsonl").read_bytes()).hexdigest(),
        "split_policy": "all variants and turns in a group stay in one split; pilot test already inspected",
    })
    example = copy.deepcopy(next(c["gold"] for c in cases if c["case_id"] == "delivery_L2"))
    write_json(ROOT / "examples" / "mission_draft.json", example)
    example["approved_revision"] = example["revision"]
    write_json(ROOT / "examples" / "mission_approved.json", example)
    for cid in ("delivery_L3", "update_duration"):
        case = next(c for c in cases if c["case_id"] == cid)
        write_json(ROOT / "examples" / f"{cid}.json", case["gold"])
        if case["context"]:
            write_json(ROOT / "examples" / "previous_revision.json", case["context"])
    lines = ["# 分层需求评测集 v1（待人工审核）", "",
             "全部为显式规则构造的合成需求；不表示动力可行、数据库有解或任务能完成。", "",
             "L0意图；L1部分参数；L2完整基础选型输入；L3附加工程约束。边界案例按信息量归层，另用标签区分难点。", "",
             "| ID | 组 / 划分 | 层次 | 标签 | 预期决策 | 用户原文 |", "|---|---|---|---|---|---|"]
    for c in cases:
        lines.append(f"| {c['case_id']} | {c['group_id']} / {c['split']} | {c['level']} | {', '.join(c['tags'])} | {c['gold']['decision']} | {c['gold']['source_text']} |")
    (ROOT / "cases.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(cases)} synthetic draft cases, two schemas, examples, and cases.md")


if __name__ == "__main__":
    main()

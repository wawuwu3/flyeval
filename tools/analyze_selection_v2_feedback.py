#!/usr/bin/env python3
"""Analyze Selection V2.1 feedback logs and propose explainable profile deltas."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean
from typing import Any


LEVEL_VALUES = {
    "off": 0.0,
    "low": 0.25,
    "medium": 0.50,
    "high": 0.75,
    "priority": 1.0,
}

LEVEL_LABELS = {
    "off": "不参与",
    "low": "低",
    "medium": "中",
    "high": "高",
    "priority": "优先",
}

DIMENSION_KEYS = ["cost_effectiveness", "lightweight", "agility", "endurance", "payload", "safety"]

DESIGN_NAMES = {
    0: "hover",
    1: "payload",
    2: "stunt",
    3: "aerial_photo",
    4: "high_speed",
    5: "plant_protection",
    6: "cargo",
    7: "inspection",
    8: "reconnaissance",
}

DESIGN_LABELS_ZH = {
    0: "悬停/续航",
    1: "最大载重",
    2: "机动特技",
    3: "航拍摄影",
    4: "高速前飞",
    5: "植保作业",
    6: "货运运输",
    7: "行业巡检",
    8: "勘探侦查",
}

TAG_VECTOR = {
    "more_endurance": {"endurance": 1.0, "payload": -0.2},
    "more_payload": {"payload": 1.0, "safety": 0.2, "lightweight": -0.2},
    "more_safety": {"safety": 1.0, "payload": 0.2, "lightweight": -0.2},
    "more_lightweight": {"lightweight": 1.0, "endurance": 0.2, "payload": -0.2},
    "more_speed": {"agility": 1.0},
    "top1_unreasonable": {"safety": 0.5, "endurance": 0.2},
}

TAG_LABELS_ZH = {
    "top_results_ok": "结果有用",
    "more_endurance": "想要更长续航",
    "more_payload": "想要更大载重",
    "more_safety": "想要更保守",
    "more_lightweight": "想要更轻",
    "more_speed": "想要更快",
    "top1_unreasonable": "首选不合理",
    "too_few_results": "结果太少",
}


def load_events(path: Path) -> tuple[list[dict[str, Any]], int]:
    events: list[dict[str, Any]] = []
    invalid_count = 0
    if not path.exists():
        return events, invalid_count

    with path.open("r", encoding="utf-8", errors="replace") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                invalid_count += 1
                continue
            if isinstance(event, dict):
                events.append(event)
            else:
                invalid_count += 1
    return events, invalid_count


def is_smoke_event(event: dict[str, Any]) -> bool:
    session_id = str(event.get("session_id", ""))
    request_id = str(event.get("request_id", ""))
    return session_id.startswith("codex-smoke") or request_id.startswith("codex-smoke")


def event_time_key(event: dict[str, Any]) -> str:
    return str(event.get("time", ""))


def collapse_duplicate_requests(events: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    no_request: list[dict[str, Any]] = []
    for event in events:
        session_id = str(event.get("session_id", ""))
        request_id = str(event.get("request_id", ""))
        if request_id:
            grouped[session_id + "/" + request_id].append(event)
        else:
            no_request.append(event)

    collapsed = list(no_request)
    duplicate_count = 0
    for group in grouped.values():
        group = sorted(group, key=event_time_key)
        collapsed.append(group[-1])
        duplicate_count += max(0, len(group) - 1)

    collapsed.sort(key=event_time_key)
    return collapsed, duplicate_count


def to_float(value: Any, fallback: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


def to_int(value: Any, fallback: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback


def mission_bucket(mission: dict[str, Any]) -> dict[str, str]:
    design = to_int(mission.get("design_purpose"), 0)
    weight = to_float(mission.get("total_weight"), 0.0)
    hover = to_float(mission.get("hover_time"), 0.0)
    altitude = to_float(mission.get("altitude"), 0.0)
    copter = str(mission.get("copter_type", "unknown") or "unknown")

    if weight <= 5:
        weight_bucket = "light"
    elif weight <= 20:
        weight_bucket = "medium"
    elif weight <= 40:
        weight_bucket = "heavy"
    else:
        weight_bucket = "extreme"

    if hover < 20:
        hover_bucket = "short"
    elif hover < 40:
        hover_bucket = "normal"
    elif hover < 60:
        hover_bucket = "long"
    else:
        hover_bucket = "extreme"

    if altitude < 1000:
        altitude_bucket = "low"
    elif altitude < 2500:
        altitude_bucket = "medium"
    else:
        altitude_bucket = "high"

    return {
        "design": DESIGN_NAMES.get(design, "general"),
        "design_label": DESIGN_LABELS_ZH.get(design, "通用"),
        "weight": weight_bucket,
        "hover": hover_bucket,
        "altitude": altitude_bucket,
        "copter": copter,
    }


def bucket_key(dimensions: dict[str, str]) -> str:
    return "%s/%s/%s/%s/%s" % (
        dimensions["design"],
        dimensions["weight"],
        dimensions["hover"],
        dimensions["altitude"],
        dimensions["copter"],
    )


def level_values(event: dict[str, Any]) -> dict[str, float]:
    levels = ((event.get("preference") or {}).get("levels") or {})
    defaults = {"cost_effectiveness": "off", "endurance": levels.get("efficiency", "medium")}
    values: dict[str, float] = {}
    for key in DIMENSION_KEYS:
        values[key] = LEVEL_VALUES.get(str(levels.get(key, defaults.get(key, "medium"))), 0.5)
    return values


def values_to_levels(values: dict[str, float]) -> dict[str, str]:
    out: dict[str, str] = {}
    for key, value in values.items():
        if value <= 0.125:
            out[key] = "off"
        elif value <= 0.375:
            out[key] = "low"
        elif value <= 0.625:
            out[key] = "medium"
        elif value <= 0.875:
            out[key] = "high"
        else:
            out[key] = "priority"
    return out


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def adjusted_values_for_feedback(event: dict[str, Any]) -> dict[str, float]:
    values = level_values(event)
    feedback = event.get("feedback") or {}
    rating = str(feedback.get("rating", ""))
    tags = [str(tag) for tag in feedback.get("tags", []) or []]
    if rating != "not_suitable":
        return values

    for tag in tags:
        vector = TAG_VECTOR.get(tag, {})
        for key, delta in vector.items():
            values[key] = clamp(values.get(key, 0.5) + 0.25 * float(delta))
    return values


def tag_counter(events: list[dict[str, Any]]) -> Counter:
    counter: Counter = Counter()
    for event in events:
        feedback = event.get("feedback") or {}
        for tag in feedback.get("tags", []) or []:
            counter[str(tag)] += 1
    return counter


def average_dicts(dicts: list[dict[str, float]]) -> dict[str, float]:
    if not dicts:
        return {key: 0.0 for key in DIMENSION_KEYS}
    return {
        key: round(mean(item.get(key, 0.0) for item in dicts), 4)
        for key in DIMENSION_KEYS
    }


def analyze_buckets(events: list[dict[str, Any]], min_samples: int, profile_review_samples: int) -> list[dict[str, Any]]:
    buckets: dict[str, dict[str, Any]] = {}
    for event in events:
        dimensions = mission_bucket(event.get("mission") or {})
        key = bucket_key(dimensions)
        bucket = buckets.setdefault(key, {"bucket": key, "dimensions": dimensions, "events": []})
        bucket["events"].append(event)

    results: list[dict[str, Any]] = []
    for key, bucket in sorted(buckets.items()):
        bucket_events = bucket["events"]
        ratings = Counter(str((event.get("feedback") or {}).get("rating", "")) for event in bucket_events)
        tags = tag_counter(bucket_events)
        current_avg = average_dicts([level_values(event) for event in bucket_events])
        learned_avg = average_dicts([adjusted_values_for_feedback(event) for event in bucket_events])
        positive_count = ratings.get("useful", 0)
        negative_count = ratings.get("not_suitable", 0)
        sample_count = len(bucket_events)
        positive_ratio = positive_count / sample_count if sample_count else 0.0
        quality = 0.5 + 0.5 * positive_ratio
        confidence = min(0.35, sample_count / (sample_count + 30.0) * quality)
        status = "ready_for_dynamic_suggest" if sample_count >= min_samples else "insufficient_samples"
        if sample_count >= profile_review_samples:
            status = "ready_for_profile_review"

        delta_hint = {
            dim: round(learned_avg[dim] - current_avg[dim], 4)
            for dim in DIMENSION_KEYS
        }
        learned_levels = values_to_levels(learned_avg)

        results.append({
            "bucket": key,
            "dimensions": bucket["dimensions"],
            "sample_count": sample_count,
            "positive_count": positive_count,
            "negative_count": negative_count,
            "confidence": round(confidence, 4),
            "status": status,
            "tag_counts": dict(sorted(tags.items())),
            "avg_current_values": current_avg,
            "learned_values": learned_avg,
            "learned_levels": learned_levels,
            "profile_delta_hint": delta_hint,
        })
    return results


def write_suggestions(
    path: Path,
    events: list[dict[str, Any]],
    buckets: list[dict[str, Any]],
    source_log: Path,
    raw_count: int,
    excluded_smoke: int,
    invalid_count: int,
    duplicate_count: int,
    min_samples: int,
    profile_review_samples: int,
    site_root: Path,
) -> None:
    payload = {
        "version": "2.1-feedback-analysis",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source_log": display_path(source_log, site_root),
        "summary": {
            "raw_events": raw_count,
            "invalid_lines": invalid_count,
            "excluded_smoke_events": excluded_smoke,
            "duplicates_collapsed": duplicate_count,
            "analysis_events": len(events),
        },
        "thresholds": {
            "min_samples_for_dynamic_suggest": min_samples,
            "min_samples_for_profile_review": profile_review_samples,
            "confidence_max": 0.35,
        },
        "buckets": buckets,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def format_level_summary(levels: dict[str, str]) -> str:
    parts = []
    labels = {
        "endurance": "续航",
        "payload": "负载",
        "agility": "灵活度",
        "safety": "安全余量",
        "lightweight": "机身重量尺寸",
        "cost_effectiveness": "性价比",
    }
    for key in DIMENSION_KEYS:
        parts.append("%s=%s" % (labels[key], LEVEL_LABELS.get(levels.get(key, ""), levels.get(key, ""))))
    return "，".join(parts)


def format_top_tags(tags: dict[str, int]) -> str:
    if not tags:
        return ""
    parts = []
    for tag, count in sorted(tags.items(), key=lambda item: (-item[1], item[0]))[:3]:
        parts.append("%s:%d" % (TAG_LABELS_ZH.get(tag, tag), count))
    return "；".join(parts)


def write_report(
    path: Path,
    suggestions_path: Path,
    events: list[dict[str, Any]],
    buckets: list[dict[str, Any]],
    raw_count: int,
    excluded_smoke: int,
    invalid_count: int,
    duplicate_count: int,
    source_log: Path,
    site_root: Path,
) -> None:
    rating_counts = Counter(str((event.get("feedback") or {}).get("rating", "")) for event in events)
    tags = tag_counter(events)

    lines: list[str] = []
    lines.append("# Selection V2.1 阶段 13 反馈分析报告")
    lines.append("")
    lines.append("日期：2026-06-08")
    lines.append("")
    lines.append("## 1. 数据来源")
    lines.append("")
    lines.append("```text")
    lines.append(display_path(source_log, site_root))
    lines.append("```")
    lines.append("")
    lines.append("建议 JSON：")
    lines.append("")
    lines.append("```text")
    lines.append(display_path(suggestions_path, site_root))
    lines.append("```")
    lines.append("")
    lines.append("## 2. 总览")
    lines.append("")
    lines.append("| 指标 | 数值 |")
    lines.append("| --- | ---: |")
    lines.append("| 原始反馈行数 | %d |" % raw_count)
    lines.append("| JSON 解析失败行数 | %d |" % invalid_count)
    lines.append("| 过滤烟测记录 | %d |" % excluded_smoke)
    lines.append("| 折叠重复 request | %d |" % duplicate_count)
    lines.append("| 进入分析反馈数 | %d |" % len(events))
    lines.append("| 分桶数 | %d |" % len(buckets))
    lines.append("")
    lines.append("## 3. 反馈分布")
    lines.append("")
    lines.append("| rating | count |")
    lines.append("| --- | ---: |")
    for key, count in sorted(rating_counts.items()):
        lines.append("| `%s` | %d |" % (key, count))
    if not rating_counts:
        lines.append("| 无 | 0 |")
    lines.append("")
    lines.append("| tag | count |")
    lines.append("| --- | ---: |")
    for key, count in sorted(tags.items(), key=lambda item: (-item[1], item[0])):
        lines.append("| `%s` | %d |" % (TAG_LABELS_ZH.get(key, key), count))
    if not tags:
        lines.append("| 无 | 0 |")
    lines.append("")
    lines.append("## 4. Bucket 建议")
    lines.append("")
    if not buckets:
        lines.append("暂无可分析反馈。")
    else:
        lines.append("| bucket | 样本 | 正/负 | confidence | 状态 | 主要反馈 | learned levels |")
        lines.append("| --- | ---: | --- | ---: | --- | --- | --- |")
        for bucket in buckets:
            lines.append(
                "| `%s` | %d | %d/%d | %.4f | `%s` | %s | %s |"
                % (
                    bucket["bucket"],
                    bucket["sample_count"],
                    bucket["positive_count"],
                    bucket["negative_count"],
                    bucket["confidence"],
                    bucket["status"],
                    format_top_tags(bucket["tag_counts"]),
                    format_level_summary(bucket["learned_levels"]),
                )
            )
    lines.append("")
    lines.append("## 5. 结论")
    lines.append("")
    if not events:
        lines.append("- 当前没有真实反馈，不能生成 profile_delta 建议。")
    else:
        ready_dynamic = [bucket for bucket in buckets if bucket["status"] != "insufficient_samples"]
        if not ready_dynamic:
            lines.append("- 当前样本量仍不足，建议只把本报告作为链路验证，不要让反馈影响动态推荐。")
        else:
            lines.append("- 已有 bucket 达到动态推荐建议阈值，可在阶段 14 中灰度读取 suggestions JSON。")
        lines.append("- 本报告不会修改 `selection_profiles.json`。")
        lines.append("- 静态 profile 更新仍需人工评审并跑阶段 6/7 回归。")
    lines.append("")
    lines.append("## 6. 下一步")
    lines.append("")
    lines.append("进入阶段 14：反馈驱动 Smart Suggest。")
    lines.append("")
    lines.append("建议先实现只读接入：读取 `selection_v21_feedback_profile_suggestions.json`，样本不足时仍完全使用规则版 smart_suggest。")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def display_path(path: Path, site_root: Path) -> str:
    try:
        return "rflysim.com/" + str(path.resolve().relative_to(site_root.resolve())).replace("\\", "/")
    except ValueError:
        return str(path).replace("\\", "/")


def main() -> int:
    script_path = Path(__file__).resolve()
    site_root = script_path.parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", default=str(site_root / "logreport" / "selection_v2_feedback.log"))
    parser.add_argument("--md-out", default=str(site_root / "docs" / "selection_v21_feedback_profile_report.md"))
    parser.add_argument("--json-out", default=str(site_root / "docs" / "selection_v21_feedback_profile_suggestions.json"))
    parser.add_argument("--min-samples", type=int, default=10)
    parser.add_argument("--profile-review-samples", type=int, default=30)
    args = parser.parse_args()

    log_path = Path(args.log)
    md_path = Path(args.md_out)
    json_path = Path(args.json_out)

    raw_events, invalid_count = load_events(log_path)
    non_smoke = [event for event in raw_events if not is_smoke_event(event)]
    excluded_smoke = len(raw_events) - len(non_smoke)
    analysis_events, duplicate_count = collapse_duplicate_requests(non_smoke)
    buckets = analyze_buckets(analysis_events, args.min_samples, args.profile_review_samples)

    write_suggestions(
        json_path,
        analysis_events,
        buckets,
        log_path,
        len(raw_events),
        excluded_smoke,
        invalid_count,
        duplicate_count,
        args.min_samples,
        args.profile_review_samples,
        site_root,
    )
    write_report(md_path, json_path, analysis_events, buckets, len(raw_events), excluded_smoke, invalid_count, duplicate_count, log_path, site_root)

    print("Read %d raw feedback events" % len(raw_events))
    print("Analyzed %d feedback events" % len(analysis_events))
    print("Wrote %s" % md_path)
    print("Wrote %s" % json_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

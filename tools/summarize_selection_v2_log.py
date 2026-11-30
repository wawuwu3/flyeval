#!/usr/bin/env python3
"""Summarize Selection V2 runtime logs for gray release monitoring."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import mean


def load_events(path: Path) -> list[dict]:
    events: list[dict] = []
    if not path.exists():
        return events

    with path.open("r", encoding="utf-8", errors="replace") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict):
                events.append(event)
    return events


def percentile(values: list[float], ratio: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    index = int(round((len(values) - 1) * ratio))
    return values[index]


def write_csv(path: Path, events: list[dict]) -> None:
    statuses = Counter(str(event.get("status", "")) for event in events)
    sources = Counter(str(event.get("source", "")) for event in events)
    profiles = Counter(str(event.get("profile", "")) for event in events)
    pref_errors = Counter()
    for event in events:
        for error in event.get("preference_errors", []) or []:
            pref_errors[str(error)] += 1

    rows: list[dict[str, object]] = []
    for key, count in sorted(statuses.items()):
        rows.append({"metric_type": "status", "name": key, "count": count})
    for key, count in sorted(sources.items()):
        rows.append({"metric_type": "source", "name": key, "count": count})
    for key, count in sorted(profiles.items()):
        rows.append({"metric_type": "profile", "name": key, "count": count})
    for key, count in sorted(pref_errors.items()):
        rows.append({"metric_type": "preference_error", "name": key, "count": count})

    durations = [float(event.get("duration_ms", 0) or 0) for event in events]
    if durations:
        rows.extend([
            {"metric_type": "duration_ms", "name": "avg", "count": round(mean(durations), 2)},
            {"metric_type": "duration_ms", "name": "p95", "count": round(percentile(durations, 0.95), 2)},
            {"metric_type": "duration_ms", "name": "max", "count": round(max(durations), 2)},
        ])

    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["metric_type", "name", "count"])
        writer.writeheader()
        writer.writerows(rows)


def write_report(path: Path, events: list[dict], csv_path: Path, site_root: Path) -> None:
    statuses = Counter(str(event.get("status", "")) for event in events)
    sources = Counter(str(event.get("source", "")) for event in events)
    profiles = Counter(str(event.get("profile", "")) for event in events)
    durations = [float(event.get("duration_ms", 0) or 0) for event in events]
    risky = [
        event for event in events
        if str(event.get("status", "")) not in ("ok", "partial_warning")
        or event.get("preference_errors")
    ]

    lines: list[str] = []
    lines.append("# Selection V2 阶段 8 日志汇总")
    lines.append("")
    lines.append("日期：2026-06-05")
    lines.append("")
    lines.append("## 1. 数据来源")
    lines.append("")
    lines.append("```text")
    lines.append("rflysim.com/logreport/selection_v2.log")
    lines.append("```")
    lines.append("")
    lines.append("CSV 汇总：")
    lines.append("")
    lines.append("```text")
    try:
        display_csv = "rflysim.com/" + str(csv_path.resolve().relative_to(site_root.resolve())).replace("\\", "/")
    except ValueError:
        display_csv = str(csv_path).replace("\\", "/")
    lines.append(display_csv)
    lines.append("```")
    lines.append("")
    lines.append("## 2. 总览")
    lines.append("")
    lines.append("| 指标 | 数值 |")
    lines.append("| --- | ---: |")
    lines.append("| 日志事件数 | %d |" % len(events))
    lines.append("| 风险/异常事件数 | %d |" % len(risky))
    if durations:
        lines.append("| 平均耗时 ms | %.2f |" % mean(durations))
        lines.append("| P95 耗时 ms | %.2f |" % percentile(durations, 0.95))
        lines.append("| 最大耗时 ms | %.2f |" % max(durations))
    lines.append("")
    lines.append("## 3. 状态分布")
    lines.append("")
    lines.append("| status | count |")
    lines.append("| --- | ---: |")
    for key, count in sorted(statuses.items()):
        lines.append("| `%s` | %d |" % (key, count))
    lines.append("")
    lines.append("## 4. 来源和 Profile")
    lines.append("")
    lines.append("| source | count |")
    lines.append("| --- | ---: |")
    for key, count in sorted(sources.items()):
        lines.append("| `%s` | %d |" % (key, count))
    lines.append("")
    lines.append("| profile | count |")
    lines.append("| --- | ---: |")
    for key, count in sorted(profiles.items()):
        lines.append("| `%s` | %d |" % (key, count))
    lines.append("")
    lines.append("## 5. 需要关注的最近事件")
    lines.append("")
    if not risky:
        lines.append("暂无风险/异常事件。")
    else:
        lines.append("| time | status | source | profile | errors | key |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for event in risky[-10:]:
            lines.append(
                "| %s | `%s` | `%s` | `%s` | `%s` | `%s` |"
                % (
                    event.get("time", ""),
                    event.get("status", ""),
                    event.get("source", ""),
                    event.get("profile", ""),
                    ",".join(event.get("preference_errors", []) or []),
                    event.get("key", ""),
                )
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    script_path = Path(__file__).resolve()
    site_root = script_path.parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", default=str(site_root / "logreport" / "selection_v2.log"))
    parser.add_argument("--csv-out", default=str(site_root / "docs" / "selection_stage8_v2_log_summary.csv"))
    parser.add_argument("--md-out", default=str(site_root / "docs" / "selection_v2_stage8_log_summary.md"))
    args = parser.parse_args()

    log_path = Path(args.log)
    csv_path = Path(args.csv_out)
    md_path = Path(args.md_out)
    events = load_events(log_path)
    write_csv(csv_path, events)
    write_report(md_path, events, csv_path, site_root)
    print("Read %d events" % len(events))
    print("Wrote %s" % csv_path)
    print("Wrote %s" % md_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

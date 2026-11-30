"""Summarize the direct selection comparison from saved results."""
from statistics import mean

from direct import OUT
from run import MODELS, load


def main():
    protocol = load(OUT / "protocol.json")
    tasks = {c["group_id"]: c for c in protocol["tasks"]}
    results = load(OUT / "comparison.json")
    labels = {"FlyEval": "FlyEval", "gpt-6.2-sol": "GPT‑6.2 Sol 直接选型",
              "gpt-5.6-luna": "GPT‑5.6 Luna 直接选型", "deepseek-v4-flash": "DeepSeek V4 Flash 直接选型"}
    lines = [
        "# FlyEval 与三款大模型直接选型的对照",
        "",
        f"四个任务使用同一组已确认的任务参数和偏好。FlyEval 使用当前数据库和工程选型引擎。"
        f"三款大模型各从同一张数据库候选表的 {protocol['rows']:,} 行中直接选择一个动力组合，并填写电池容量和轴距。"
        "模型拿到的是目录字段和已录入的单电机价。FlyEval 可使用自己的曲线、价格估算和工程计算。"
        "所有输出用同一版 FlyEval 正向评估器和原始任务的重量口径、海拔及电池要求复算。",
        "",
        "严格达标要求实际估算悬停时间达到原目标、悬停油门和电流利用率均不超过 80%、推重比至少 1.2、"
        "无安全告警。固定整机重量的任务还检查动力与电池装机质量是否落在机架预留后的质量预算内。",
        "",
        "| 方法 | 有效选型 | 严格达标 | 油门超 80% | 平均悬停缺口 |",
        "|---|---:|---:|---:|---:|",
    ]
    for model in ("FlyEval", *MODELS):
        subset = [r for r in results if r["model"] == model]
        valid = [r for r in subset if "hover" in (r["validation"] or {})]
        deficits = [max(0, tasks[r["group"]]["gold"]["endurance_min"] - r["validation"]["hover"]) for r in valid]
        passes = sum(r["validation"]["pass_strict"] for r in valid)
        over = sum(r["validation"]["throttle"] > 80 for r in valid if r["validation"]["throttle"] is not None)
        value = f"{mean(deficits):.2f} min" if deficits else "—"
        lines.append(f"| {labels[model]} | {len(valid)}/{len(subset)} | {passes}/{len(subset)} | {over}/{len(valid)} | {value} |")
    lines += ["", "平均悬停缺口按有复算结果的任务计算。满足目标时计为 0。", "",
              "| 任务 | 方法 | 目标悬停 min | 复算悬停 min | 悬停油门 | 严格达标 |",
              "|---|---|---:|---:|---:|---|"]
    for group, case in tasks.items():
        for model in ("FlyEval", *MODELS):
            r = next(r for r in results if r["group"] == group and r["model"] == model)
            v = r["validation"] or {}
            target = case["gold"]["endurance_min"]
            hover = f"{v['hover']:.2f}" if "hover" in v else "—"
            throttle = f"{v['throttle']:.1f}%" if v.get("throttle") is not None else "—"
            status = ("是" if v["pass_strict"] else "否") if v else "接口无结果"
            lines.append(f"| {group} {case['scenario']} | {labels[model]} | {target:g} | {hover} | {throttle} | {status} |")
    lines += [
        "",
        "四个任务各取每种方法的首选，结论只反映本批任务。各模型使用已配置的接口参数。"
        "评估器与 FlyEval 共享工程假设。数据是模型复算结果。"
        "本实验只比较配置约束达标与悬停缺口，价格数据覆盖差异使得成本指标无法公平计分。",
        "",
        "原始响应、选型结果和复算请求见 comparison.json。同批题面的权重及附表说明见 protocol.json。",
    ]
    (OUT / "直接选型对照报告.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

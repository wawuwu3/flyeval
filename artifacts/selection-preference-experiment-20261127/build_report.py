"""Summarize saved FlyEval preference runs without calling the database again."""
import json
from pathlib import Path

from run_experiment import FACTORS, MISSIONS


LABELS = dict(equal="六项等权", cost_effectiveness="性价比", lightweight="机身重量尺寸",
              agility="灵活度", endurance="续航", payload="负载", safety="安全余量")
TASKS = dict(quad="四旋翼定重悬停", cargo="六旋翼货运", coaxial="Y6 共轴机架加负载")
ROOT = Path(__file__).resolve().parent


def top(case):
    return case["result"]["candidates"][0]


def score(case, factor, safety_weights):
    metric = case["diagnostic"]["selected"][0]["scores"]
    aircraft = top(case)["aircraft"]
    if factor == "safety":
        return sum(metric[k] * safety_weights[k] for k in ("thrust_margin", "current_margin"))
    if factor == "cost_effectiveness":
        price = aircraft["estimated_price_cny"]
        if not price:
            return 0.0
        performance = sum(metric[k] * f for k, f in (
            ("thrust_margin", 0.30), ("efficiency", 0.25), ("current_margin", 0.20),
            ("endurance", 0.15), ("payload", 0.10)))
        affordability = min(1.0, max(150.0, 180.0 * max(0.1, aircraft["total_weight_kg"])) / price)
        return 0.65 * performance + 0.35 * affordability
    return metric[factor]


def report(cases):
    lines = [
        "# FlyEval 六项选型指标对照实验",
        "",
        "2026 年 11 月 27 日。用本地 FlyEval Selection V2 与动力数据库运行估算对照。",
        "",
        "每个任务先以六项等权运行一次，再分别将一项设为 1，其余设为 0。保留同一任务输入、候选可行性规则及 80% 悬停油门上限。使用自助选型和 AI 选型共用的后端加权排序。不同权重可改变预筛范围，因此表中对照反映实际选型流程的整体结果。",
        "",
        "| 任务 | 构型 | 重量输入 | 目标悬停 | 海拔 | 电池 |",
        "|---|---|---|---:|---:|---|",
        "| 四旋翼定重悬停 | 4 轴单桨 | 整机 1.2 kg | 17 min | 50 m | LiPo |",
        "| 六旋翼货运 | 6 轴单桨 | 负载 2 kg | 20 min | 300 m | LiPo |",
        "| Y6 共轴机架加负载 | 3 轴共轴双桨 | 机架加负载 1.8 kg | 18 min | 100 m | Li-ion |",
        "",
        "三组均使用全部数据库及默认的中等气动外形。下表的价格、续航、速度和油门均为 FlyEval 估算值。",
        "",
    ]
    flat = [c for group in cases.values() for case in group.values() for c in case["result"]["candidates"]]
    throttles = [c["aircraft"]["hover_throttle_pct"] for c in flat]
    full = sum(c["full_match"] for c in flat)
    lines += [
        f"共运行 {sum(len(group) for group in cases.values())} 次，返回 {len(flat)} 条候选记录（同一配置可在多次运行中出现）。"
        f"其中 {full} 条完全匹配，{len(flat)-full} 条部分匹配。"
        f"估算悬停油门范围为 {min(throttles):.1f}% 至 {max(throttles):.1f}%。",
        "",
        "## 各任务的首选方案",
        "",
    ]
    for mission, group in cases.items():
        lines += [
            f"### {TASKS[mission]}", "",
            "| 权重设置 | 电机及螺旋桨 | 整机 kg | 轴距 mm | 悬停 min | 平飞 m/s | 整机价 ¥ | 推重比 | 悬停电流占比 | 悬停油门 | 完全匹配数 | 搜索候选数 |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for name, case in group.items():
            c = top(case)
            a, m, p = c["aircraft"], c["motor"], c["performance"]
            price = f"{a['estimated_price_cny']:,.2f}" if a["estimated_price_cny"] else "—"
            current = 100 * p["hover_current_per_motor_a"] / m["max_current_a"]
            model = m["brand"] + " " + m["model"] + " / " + c["propeller"]["model"]
            full_count = sum(row["full_match"] for row in case["result"]["candidates"])
            n = case["result"]["search"]["evaluated_count"]
            lines.append(f"| {LABELS[name]} | {model.replace('|', '/')} | {a['total_weight_kg']:.2f} | "
                         f"{a['frame_mm']} | {a['hover_time_min']:.1f} | {a['max_forward_speed_m_s']:.1f} | {price} | "
                         f"{p['thrust_weight_ratio']:.2f} | {current:.1f}% | {a['hover_throttle_pct']:.1f}% | "
                         f"{full_count}/{len(case['result']['candidates'])} | {n} |")
        lines.append("")
    lines += [
        "## 单项优先时，该项得分的变化",
        "",
        "每格为等权首选 → 单项优先首选，分值统一写成 0–100。分数适合在同一任务、同一指标下比较。"
        "安全余量以该任务的电流余量、推力余量权重计算。负载按后端评分，货运任务中页面的 2 kg 属于固定输入。"
        "性价比对两边均使用整机估算价复核。",
        "",
        "| 指标 | 四旋翼 | 六旋翼货运 | Y6 共轴 |",
        "|---|---:|---:|---:|",
    ]
    for factor in FACTORS:
        vals = []
        for group in cases.values():
            weights = group["safety"]["result"]["preference"]["weights"]
            a, b = (score(group[name], factor, weights) * 100 for name in ("equal", factor))
            vals.append(f"{a:.2f} → {b:.2f}")
        lines.append(f"| {LABELS[factor]} | " + " | ".join(vals) + " |")
    return lines + [
        "",
        "## 负载排序复核",
        "",
        "| 任务 | 等权首选负载评分 | 常规负载优先 | 全库负载优先 | 全库首选整机重量 |",
        "|---|---:|---:|---:|---:|",
    ] + [
        payload_check_line(mission, cases[mission])
        for mission in ("quad", "cargo")
    ]


def payload_check_line(mission, group):
    case = json.loads((ROOT / "raw" / f"{mission}-payload-exhaustive.json").read_text(encoding="utf-8"))
    assert case["result"]["search"]["exhaustive"]
    assert all(c["aircraft"]["hover_throttle_pct"] <= 80 for c in case["result"]["candidates"])
    scores = [100 * item["diagnostic"]["selected"][0]["scores"]["payload"]
              for item in (group["equal"], group["payload"], case)]
    return f"| {TASKS[mission]} | {scores[0]:.2f} | {scores[1]:.2f} | {scores[2]:.2f} | {top(case)['aircraft']['total_weight_kg']:.2f} kg |"


def main():
    cases = {m: {f: json.loads((ROOT / "raw" / f"{m}-{f}.json").read_text(encoding="utf-8"))
                 for f in ("equal", *FACTORS)} for m, _ in MISSIONS}
    lines = report(cases)
    discussion = ROOT / "discussion.md"
    if discussion.exists():
        lines += ["", discussion.read_text(encoding="utf-8").strip(), ""]
    (ROOT / "实验报告.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

from concurrent.futures import ThreadPoolExecutor
from statistics import median

from run import CORE, DEPLOYED, ROOT, dump, load, php_json, selection_id, selection_input


FORWARD = '''
$_POST = json_decode(stream_get_contents(STDIN), true);
$_REQUEST = $_POST;
require "php/EnduranceEval.php";
'''
LABELS = dict(value="性价比", size="机身重量尺寸", agility="灵活度",
              endurance="续航", payload="负载", safety="安全余量")


def evaluate_forward(entry):
    case, candidate = entry
    truth = case["gold"]
    motor, aircraft, battery = (candidate[k] for k in ("motor", "aircraft", "battery"))
    params = dict(action="calculate", frame={"quad": "QUAD", "hexa": "HEXA", "octo": "OCTO"}[truth["airframe"]],
                  brand=motor["brand"], model=motor["model"], voltage=motor["voltage_s"],
                  prop=candidate["propeller"]["model"], battery_capacity=battery["capacity_mah"],
                  battery_type=battery["type"], weight_mode=0, weight=aircraft["total_weight_kg"],
                  frame_size_mm=aircraft["frame_mm"], altitude=truth["altitude_m"],
                  temperature=round(25 - 6 * truth["altitude_m"] / 1000, 1), aux_current=0.6)
    result = php_json(["-r", FORWARD], params, DEPLOYED)
    assert result["success"], result.get("message", "forward evaluation failed")
    info = result["result"]
    return dict(group=case["group_id"], request=params, hover=info["hover_perf"]["time_min"],
                throttle=info["hover_throttle_pct"], warnings=info["safety_warnings"])


def main():
    protocol = load(ROOT / "protocol.json")
    cases, models = (protocol[k] for k in ("cases", "models"))
    rows = []
    entries = {}
    total_candidates = 0
    max_throttle = 0
    for case in cases:
        gold = case["gold"]
        known = {k: gold[k] for k in CORE if k not in case["unknown"]}
        expected = selection_input(gold, case["priorities"], case["purpose"])
        for model in models:
            raw = load(ROOT / "calls" / model / (case["case_id"] + ".json"))
            initial, final = raw["initial"], raw["final"]
            questions = set(initial["clarify_fields"]) if initial else set()
            changed = [k for k in CORE if initial and initial["fields"][k] != known.get(k)]
            score = dict(model=model, case=case["case_id"], group=case["group_id"],
                         known_correct=sum(bool(initial and initial["fields"][k] == value) for k, value in known.items()),
                         known_count=len(known), strict_first=bool(initial and not changed and questions == set(case["unknown"])
                             and set(initial["priorities"]) == set(case["priorities"])),
                         strict_final=bool(final and final["fields"] == gold and not final["clarify_fields"]
                             and set(final["priorities"]) == set(case["priorities"])),
                         priorities_correct=bool(initial and set(initial["priorities"]) == set(case["priorities"])),
                         correct_questions=questions == set(case["unknown"]),
                         first_seconds=raw["response"]["elapsed_sec"], changed=changed, questions=sorted(questions),
                         reference_questions=case["unknown"], configuration=None)
            request = selection_input(final["fields"], final["priorities"], case["purpose"]) if final and not final["clarify_fields"] else None
            if request:
                key = selection_id(request)
                result = load(ROOT / "selection" / (key + ".json"))["response"]
                if result["candidates"]:
                    score["configuration"] = result["candidates"][0]["uid"]
                    score["engine_match"] = result["candidates"][0]["full_match"]
                if case["group_id"] not in entries and request == expected:
                    entries[case["group_id"]] = (case, result["candidates"][0])
                    total_candidates += len(result["candidates"])
                    max_throttle = max(max_throttle, *(c["aircraft"]["hover_throttle_pct"] for c in result["candidates"]))
            rows.append(score)
    assert len(entries) == 4 and all(row["strict_final"] and row["engine_match"] for row in rows)
    with ThreadPoolExecutor(max_workers=3) as pool:
        forward = {r["group"]: r for r in pool.map(evaluate_forward, entries.values())}
    dump(ROOT / "results.json", dict(scored_cases=rows, forward=forward,
                                    unique_results=total_candidates, maximum_hover_throttle=max_throttle))
    lines = [
        "# FlyEval 多模型对照实验", "",
        "2026 年 11 月 27 日。选用四个民用任务，每个任务有明确、缺失和歧义三种表达，共 12 条。"
        "三个模型各做一遍，使用同一提示词、输出结构和参考答案。需要澄清时，脚本最多补充一轮，仅回答模型请求的字段。"
        "DeepSeek 使用温度 0.1，GPT 使用 low 推理设置。延迟是本次接口调用的墙钟时间，包含网络与服务开销。", "",
        "## 需求解析结果", "",
        "| 模型 | 首轮已知字段正确 | 首轮严格通过 | 六指标偏好正确 | 澄清字段完全正确 | 一轮补充后严格通过 | 首轮延迟中位数 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for model in models:
        subset = [r for r in rows if r["model"] == model]
        counts = [sum(r[k] for r in subset) for k in ("strict_first", "priorities_correct", "correct_questions", "strict_final")]
        lines.append(f"| {model} | {sum(r['known_correct'] for r in subset)}/{sum(r['known_count'] for r in subset)} | "
                     + " | ".join(f"{n}/{len(subset)}" for n in counts) + f" | {median(r['first_seconds'] for r in subset):.2f} s |")
    lines += [
        "",
        "严格通过要求已知字段正确、未知字段为 null、澄清字段集合完全一致，并正确提取用户明确给出的偏好。"
        "差异集中在 T02 的任务时间口径。DeepSeek 询问了正确的字段，但给未知时间口径填写了 unspecified。"
        "GPT‑5.6 Luna 多问了已明确给出的时间数值。补充后两款都恢复了参考输入。",
        "",
        "## FlyEval 首选方案及正向复算",
        "",
        "模型输出按统一规则转为六项排序权重。明确优先项等权、其余权重为零，所有任务共用数据库、排序引擎和 80% 悬停油门上限。"
        "补充后各模型得到相同的四组输入和首选配置。表中复算使用所选整机重量、任务海拔与推荐电池。",
        "",
        "| 任务组 | 优先指标 | 首选电机 | 整机重量 kg | 目标悬停 min | 复算悬停 min | 复算油门 | 整机估价 元 |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for group in sorted(entries):
        case, candidate = entries[group]
        a, m, f = candidate["aircraft"], candidate["motor"], forward[group]
        priority = "、".join(LABELS[p] for p in case["priorities"])
        lines.append(f"| {group} {case['scenario']} | {priority} | {m['brand']} {m['model']} | "
                     f"{a['total_weight_kg']:.2f} | {case['gold']['endurance_min']:g} | {f['hover']:.2f} | "
                     f"{f['throttle']:.1f}% | {a['estimated_price_cny']:,.2f} |")
    exact = sum(f["hover"] >= entries[g][0]["gold"]["endurance_min"] and f["throttle"] <= 80
                for g, f in forward.items())
    lines += [
        "",
        f"四组共返回 {total_candidates} 条候选，最高估算悬停油门为 {max_throttle:.1f}%。"
        f"正向复算以原始悬停目标为准，有 {exact}/4 组首选同时达到悬停时间和油门要求。"
        "FlyEval 的选型判定允许约 2% 悬停时间容差，表中保留复算数值以便核对。",
        "",
        "样本来自四个基础任务，每个任务的三种表达相互关联。结果用于本批任务的模型对照。"
        "GPT‑5.4 Mini 接口返回限流等错误，比较采用成功完成全套题目的 GPT‑5.6 Luna，失败记录保留在 calls 目录中。"
        "DeepSeek 请求名称为 deepseek-v4-flash，接口返回 deepseek-flash。",
        "",
        "原始题面和标注见 protocol.json，模型响应见 calls，选型结果见 selection，逐条评分和复算见 results.json。",
    ]
    (ROOT / "实验报告.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

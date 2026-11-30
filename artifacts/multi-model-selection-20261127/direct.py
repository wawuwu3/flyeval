"""Compare the FlyEval pipeline with direct language-model selection from its catalog."""
from concurrent.futures import ThreadPoolExecutor
import csv
import io
import json
from math import isfinite
from statistics import median

from report import FORWARD
from run import DEPLOYED, MODELS, ROOT, SITE, call, dump, load, php_json, selection_id, selection_input


OUT = ROOT / "direct"
FIELDS = ("MotorBrand", "MotorModel", "VoltageV", "PropModel", "PropDiaInch", "MotorKV",
          "MaxThrustKg", "MaxThrustEff", "MassMotPropESC", "MaxCurrent", "MaxSpeed",
          "truCoef", "tKgiAp2", "tKgiAp1", "tKgiAp0")
PROMPT = """你负责民用多旋翼无人机动力选型。用户给出已确认的结构、质量口径、重量、海拔、电池、最低悬停时间和排序偏好。
从附带的完整候选表中选一个 ID，并估算电池容量和建议轴距。电机、桨、电压和电调与 ID 绑定。输出纯 JSON：
{"candidate_id":1,"battery_capacity_mah":5000,"frame_mm":550,"battery_type":"lipo","reason":"..."}。
约束为悬停时间达到任务目标、悬停油门至多 80%、单电机电流利用率至多 80%、推重比至少 1.2。
以任务指定的重量口径配平。整机重量已包括所有零件。若给的是负载重量，则整机还要加上动力、电池和机架。可按机架占总重的16%初估。
允许估算，若存在无法满足的条件，在 reason 说明。表字段 unit_price_cny 是已收录的单电机价格，未知时留空。
列按 ID、品牌、型号、串数、桨型号、桨直径英寸、KV、单桨最大推力克、最大推力效率g/W、单套动力质量kg、最大电流A、最高转速rpm、
推力修正系数、电流拟合a、b、c、单位电机价格排列。参考电压4V/节，I=aT²+bT+c，T为单桨推力kg。
没有拟合系数时可依据最大电流估算。普通机架的机载辅助电流0.6A。LiPo名义3.7V/节、悬停计算3.6V/节、182.1Wh/kg。
Li-ion名义3.6V/节、悬停计算3.6V/节、230Wh/kg。两者可用容量比例85%。优先满足硬约束，再按给定偏好选择。
同一轮仅输出一组方案。"""


def catalog():
    path = OUT / "catalog.json"
    if path.exists():
        return load(path)
    bridge = SITE / "tools/design_benchmark_50/same_catalog_bridge.php"
    raw = php_json([str(bridge), "catalog"], {}, SITE)
    prices = {(r["brand"], r["model"]): r["price_cny"] for r in raw["motor_prices"]}
    prices.update({(r["brand"], r["model"]): r["price_cny"] for r in raw["manual_prices"]})
    rows = []
    for r in raw["rows"]:
        key = (r["MotorBrand"].strip().lower(), r["MotorModel"].strip().lower().replace("*", ""))
        rows.append({**r, "unit_price_cny": prices.get(key)})
    dump(path, rows)
    return rows


def compact(rows):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    for idx, row in enumerate(rows, 1):
        vals = []
        for key in (*FIELDS, "unit_price_cny"):
            val = row.get(key)
            if val is not None and key not in ("MotorBrand", "MotorModel", "PropModel"):
                val = format(float(val), ".6g")
            vals.append(val)
        writer.writerow((idx, *vals))
    return out.getvalue()


def choice_from_response(raw, size):
    try:
        c = json.loads(raw["content"])
        idx = c["candidate_id"]
        if isinstance(idx, str) and idx.isdigit():
            idx = int(idx)
        if type(idx) is not int or not 1 <= idx <= size:
            return None
        for k, upper in (("battery_capacity_mah", 1_000_000), ("frame_mm", 20_000)):
            v = float(c[k])
            if not isfinite(v) or not 0 < v <= upper:
                return None
            c[k] = v
        c["candidate_id"] = idx
        return c
    except (TypeError, ValueError, KeyError):
        return None


def validate_configuration(case, row, choice):
    gold = case["gold"]
    payload = dict(action="calculate", frame={"quad": "QUAD", "hexa": "HEXA", "octo": "OCTO"}[gold["airframe"]],
                   brand=row["MotorBrand"], model=row["MotorModel"], voltage=row["VoltageV"], prop=row["PropModel"],
                   battery_type=choice["battery_type"], battery_capacity=choice["battery_capacity_mah"],
                   frame_size_mm=choice["frame_mm"], weight_mode={"all_up": 0, "payload": 1, "frame_payload": 2}[gold["mass_basis"]],
                   weight=gold["mass_kg"], altitude=gold["altitude_m"], temperature=round(25 - 6 * gold["altitude_m"] / 1000, 1),
                   aux_current=0.6)
    if choice["battery_type"] != gold["battery"]:
        return dict(pass_strict=False, error="battery_type_mismatch")
    res = php_json(["-r", FORWARD], payload, DEPLOYED)
    if not res["success"]:
        return dict(pass_strict=False, error=res.get("message"), input=payload)
    r = res["result"]
    hover, throttle = r["hover_perf"]["time_min"], r["hover_throttle_pct"]
    budget_ok = gold["mass_basis"] != "all_up" or r["power_mass_kg"] <= 0.84 * gold["mass_kg"]
    return dict(hover=hover, throttle=throttle, current_usage=r["current_usage_pct"], thrust_ratio=r["thrust_ratio"],
                all_up=r["total_weight_kg"], budget_ok=budget_ok, warnings=r["safety_warnings"],
                pass_strict=bool(hover >= gold["endurance_min"] and throttle is not None and throttle <= 80
                                 and r["current_usage_pct"] <= 80 and r["thrust_ratio"] >= 1.2
                                 and not r["safety_warnings"] and budget_ok), input=payload)


def direct(case, model, rows, text):
    path = OUT / model / (case["group_id"] + ".json")
    if path.exists():
        current = load(path)
        if current["response"]["success"]:
            return current
    messages = [{"role": "system", "content": PROMPT},
                {"role": "user", "content": "任务参数\n" + json.dumps(case["gold"])
                 + "\n排序偏好\n" + json.dumps(case["priorities"]) + "\n完整候选表\n" + text}]
    try:
        raw = call(model, messages)
    except (TimeoutError, OSError) as exc:
        raw = dict(success=False, error=type(exc).__name__)
    choice = choice_from_response(raw, len(rows))
    verification = validate_configuration(case, rows[choice["candidate_id"] - 1], choice) if choice else None
    result = dict(group=case["group_id"], model=model, response=raw, choice=choice, validation=verification)
    dump(path, result)
    print(model, case["group_id"], raw.get("success"), (verification or {}).get("pass_strict"), flush=True)
    return result


def pipeline(case):
    request = selection_input(case["gold"], case["priorities"], case["purpose"])
    result = load(ROOT / "selection" / (selection_id(request) + ".json"))["response"]
    candidate = result["candidates"][0]
    motor, aircraft, battery = (candidate[k] for k in ("motor", "aircraft", "battery"))
    row = dict(MotorBrand=motor["brand"], MotorModel=motor["model"],
               VoltageV=motor["voltage_s"], PropModel=candidate["propeller"]["model"])
    choice = dict(battery_type=battery["type"], battery_capacity_mah=battery["capacity_mah"],
                  frame_mm=aircraft["frame_mm"])
    return dict(group=case["group_id"], model="FlyEval", choice=choice,
                validation=validate_configuration(case, row, choice), candidate=candidate)


def main():
    protocol = load(ROOT / "protocol.json")
    tasks = [case for case in protocol["cases"] if case["variant"] == "explicit"]
    rows = catalog()
    text = compact(rows)
    dump(OUT / "protocol.json", dict(prompt=PROMPT, tasks=tasks, models=MODELS, rows=len(rows)))
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs = [pool.submit(direct, case, model, rows, text) for case in tasks for model in MODELS]
        results = [job.result() for job in jobs]
    results += [pipeline(case) for case in tasks]
    dump(OUT / "comparison.json", results)
    for model in MODELS:
        subset = [r for r in results if r["model"] == model]
        times = [r["response"]["elapsed_sec"] for r in subset if r["choice"]]
        print(model, sum(bool(r["choice"]) for r in subset), sum(bool((r["validation"] or {}).get("pass_strict")) for r in subset),
              median(times) if times else None, flush=True)


if __name__ == "__main__":
    main()

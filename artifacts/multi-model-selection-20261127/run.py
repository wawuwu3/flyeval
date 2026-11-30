from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import tomllib
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
SITE = ROOT.parent.parent
DEPLOYED = Path("C:/wamp/www/rflysim.com")
PHP = "C:/wamp/bin/php/php5.5.12/php.exe"
MODELS = ("deepseek-v4-flash", "gpt-5.6-luna", "gpt-6.2-sol")
PREFERENCES = ("value", "size", "agility", "endurance", "payload", "safety")
GROUPS = {
    "T01": ("优先考虑续航和机身轻便。", ["endurance", "size"]),
    "T02": ("优先考虑性价比。", ["value"]),
    "T05": ("优先保留安全余量，重视载重能力。", ["safety", "payload"]),
    "T06": ("优先考虑机动灵活度。", ["agility"]),
}
RULES = """将民用多旋翼无人机任务文本转成 FlyEval 选型参数。只输出一个 JSON 对象，结构为
{"fields":{"airframe":null,"mass_kg":null,"mass_basis":null,"endurance_min":null,
"endurance_basis":null,"altitude_m":null,"battery":null},"clarify_fields":[],"priorities":[]}。
airframe 取 quad/hexa/octo。mass_basis 取 all_up/payload/frame_payload。
endurance_basis 取 hover/mission/unspecified。battery 取 lipo/lihv/liion/lfp。
数值单位为 kg、分钟、海拔米。离地高度不能当作海拔。保留明确数值。缺失或有歧义的字段设 null，并将其键加入 clarify_fields。
悬停时间和任务飞行时间需区分。只从明确表达的偏好选择 priorities，允许值为
value（性价比）、size（机身重量尺寸）、agility（灵活度）、endurance（续航）、payload（负载）、safety（安全余量）。
任务最低悬停时间和必需载荷属于约束。只有表示选择倾向的措辞才加入 priorities。
收到用户补充后，更新相应字段并保留之前确认的条件及偏好。"""
ENGINE = '''
$request = json_decode(stream_get_contents(STDIN), true);
require "php/selection_v2_engine.php";
echo json_encode(selection_v2_run($request["key"], json_encode($request["preference"]), true));
'''
CORE = ("airframe", "mass_kg", "mass_basis", "endurance_min", "endurance_basis", "altitude_m", "battery")
ENUM = dict(airframe=("quad", "hexa", "octo"), mass_basis=("all_up", "payload", "frame_payload"),
            endurance_basis=("hover", "mission", "unspecified"), battery=("lipo", "lihv", "liion", "lfp"))


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def php_json(args, payload, cwd):
    env = {**os.environ, "RFLYSIM_SELECTION_V2_DISABLE_LOG": "1"}
    proc = subprocess.run([PHP, "-d", "display_errors=0", *args], cwd=cwd, env=env,
                          input=json.dumps(payload, ensure_ascii=False), capture_output=True,
                          encoding="utf-8", errors="replace", timeout=200, check=True)
    return json.loads(proc.stdout)


@lru_cache
def gpt_config():
    config_dir = Path.home() / ".codex"
    config = tomllib.loads((config_dir / "config.toml").read_text(encoding="utf-8"))
    base = config["model_providers"]["custom"]["base_url"].rstrip("/")
    if urlparse(base).hostname != "sub2api.butterfly2sea.us":
        raise ValueError("Unexpected model host")
    if not base.endswith("/v1"):
        base += "/v1"
    return base, load(config_dir / "auth.json")["OPENAI_API_KEY"]


def call(model, messages):
    started = time.perf_counter()
    if model.startswith("deepseek"):
        bridge = SITE / "tools/design_benchmark_50/same_catalog_bridge.php"
        return php_json([str(bridge), "model"], {"messages": messages}, SITE)
    base, key = gpt_config()
    body = dict(model=model, input=messages, reasoning={"effort": "low"},
                max_output_tokens=1200, text={"format": {"type": "json_object"}}, store=False)
    request = Request(base + "/responses", data=json.dumps(body).encode(), method="POST",
                      headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=45) as resp:
            data = json.load(resp)
        content = "".join(item.get("text", "") for entry in data.get("output", [])
                          for item in entry.get("content", []) if item.get("type") == "output_text")
        return dict(success=bool(content), model_requested=model, model_returned=data.get("model"),
                    response_id=data.get("id"), usage=data.get("usage"), content=content,
                    finish_reason=data.get("status"), elapsed_sec=round(time.perf_counter()-started, 3))
    except HTTPError as error:
        return dict(success=False, model_requested=model, http_status=error.code)


def parse(response):
    try:
        data = json.loads(response.get("content") or "")
        fields = data["fields"]
        questions = data["clarify_fields"]
        preferences = data["priorities"]
        if set(fields) != set(CORE) or not isinstance(questions, list) or not isinstance(preferences, list):
            return None
        if any(q not in CORE for q in questions) or any(p not in PREFERENCES for p in preferences):
            return None
        for field, value in fields.items():
            if value is None:
                continue
            if field in ENUM and value not in ENUM[field]:
                return None
            if field not in ENUM and (type(value) not in (int, float) or not (-1500 <= value <= 10000)):
                return None
        return data
    except (ValueError, KeyError, TypeError):
        return None


def case_run(model, case):
    path = ROOT / "calls" / model / (case["case_id"] + ".json")
    if path.exists():
        previous = load(path)
        if previous["initial"] is not None and (previous["followup"] is None or previous["followup"]["success"]):
            return
    messages = [{"role": "system", "content": RULES}, {"role": "user", "content": case["text"]}]
    raw = call(model, messages)
    initial = parse(raw)
    final = initial
    reply = None
    followup = None
    if initial and (initial["clarify_fields"] or None in initial["fields"].values()):
        requested = set(initial["clarify_fields"]) | {k for k, v in initial["fields"].items() if v is None}
        reply = "补充确认。" + "。".join(dict.fromkeys(case["respondent_answers"][k] for k in CORE if k in requested)) + "。"
        followup = call(model, messages + [{"role": "assistant", "content": raw["content"]},
                                          {"role": "user", "content": reply}])
        final = parse(followup)
    dump(path, dict(initial=initial, final=final, response=raw, clarification_reply=reply, followup=followup))
    print(model, case["case_id"], "parsed" if initial else {k: v for k, v in raw.items() if k != "content"}, flush=True)


def preference_json(levels):
    keys = dict(zip(PREFERENCES, ("cost_effectiveness", "lightweight", "agility", "endurance", "payload", "safety")))
    return dict(version="1.0", source="user", ranking="weighted",
                weights={key: 1.0 if choice in levels or not levels else 0.0
                         for choice, key in keys.items()})


def selection_input(fields, priorities, purpose):
    if any(fields[k] is None for k in CORE) or fields["endurance_basis"] != "hover":
        return None
    frame = {"quad": "4:1", "hexa": "6:1", "octo": "8:1"}[fields["airframe"]]
    basis = ENUM["mass_basis"].index(fields["mass_basis"])
    battery = ENUM["battery"].index(fields["battery"])
    key = ",".join(map(str, (frame, basis, float(fields["mass_kg"]), float(fields["endurance_min"]),
                             float(fields["altitude_m"]), purpose, battery, 9)))
    return dict(key=key, preference=preference_json(priorities))


def selection_id(request):
    return hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()[:20]


def run_selection(request):
    path = ROOT / "selection" / (selection_id(request) + ".json")
    if path.exists():
        return
    result = php_json(["-r", ENGINE], request, DEPLOYED)
    assert all(0 < c["aircraft"]["hover_throttle_pct"] <= 80 for c in result["candidates"])
    dump(path, dict(request=request, response=result))


def main():
    source = load(SITE / "artifacts/requirements-to-configuration-20261116/cases.json")
    cases = []
    for case in source:
        if case["group_id"] in GROUPS:
            sentence, preference = GROUPS[case["group_id"]]
            cases.append({**case, "text": case["text"] + sentence, "priorities": preference})
    dump(ROOT / "protocol.json", dict(models=MODELS, system=RULES, cases=cases,
         source_hashes={name: hashlib.sha256((DEPLOYED / name).read_bytes()).hexdigest()
                        for name in ("php/selection_v2_engine.php", "php/hover_throttle.php",
                                     "php/config/selection_v2_defaults.json", "php/config/selection_profiles.json")}))
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs = [pool.submit(case_run, m, c) for c in cases for m in MODELS]
        for job in jobs:
            job.result()
    requests = {}
    for case in cases:
        expected = selection_input(case["gold"], case["priorities"], case["purpose"])
        requests[selection_id(expected)] = expected
        for model in MODELS:
            parsed = load(ROOT / "calls" / model / (case["case_id"] + ".json"))["final"]
            if parsed and not parsed["clarify_fields"]:
                request = selection_input(parsed["fields"], parsed["priorities"], case["purpose"])
                if request:
                    requests[selection_id(request)] = request
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(run_selection, requests.values()))
    print(f"Selection complete: {len(requests)} distinct inputs", flush=True)


if __name__ == "__main__":
    main()

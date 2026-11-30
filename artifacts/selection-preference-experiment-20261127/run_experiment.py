"""Run the FlyEval Selection V2 preference comparison against a configured local database."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess


FACTORS = ("cost_effectiveness", "lightweight", "agility", "endurance", "payload", "safety")
MISSIONS = (
    ("quad", "4:1,0,1.2,17,50,0,0,9"),
    ("cargo", "6:1,1,2,20,300,6,0,9"),
    ("coaxial", "3:2,2,1.8,18,100,0,2,9"),
)
PHP = '''
$request = json_decode(stream_get_contents(STDIN), true);
require "php/selection_v2_engine.php";
echo json_encode(selection_v2_run($request["key"], json_encode($request["preference"]), true));
'''


def run_case(php, site, output, mission, key, factor, exhaustive=False):
    suffix = "-exhaustive" if exhaustive else ""
    path = output / f"{mission}-{factor}{suffix}.json"
    weights = {name: (1 if factor == "equal" or factor == name else 0) for name in FACTORS}
    request = dict(key=key, preference=dict(version="1.0", source="user", weights=weights, ranking="weighted"))
    env = {**os.environ, "RFLYSIM_SELECTION_V2_DISABLE_LOG": "1", "RFLYSIM_SELECTION_V2_TIMING": "1"}
    env["RFLYSIM_SELECTION_V2_EXHAUSTIVE"] = "1" if exhaustive else "0"
    proc = subprocess.run(
        [str(php), "-d", "display_errors=0", "-r", PHP],
        input=json.dumps(request), cwd=site, env=env, capture_output=True,
        encoding="utf-8", errors="replace", timeout=210, check=True,
    )
    result = json.loads(proc.stdout)
    diagnostic = [json.loads(line) for line in proc.stderr.splitlines() if line.startswith('{"candidate_limit"')]
    if result["success"]:
        assert diagnostic, "Missing ranking diagnostic"
        assert all(0 < c["aircraft"]["hover_throttle_pct"] <= 80 for c in result["candidates"])
        assert [c["uid"] for c in result["candidates"]] == [c["uid"] for c in diagnostic[-1]["selected"]]
    data = dict(mission=mission, factor=factor, request=request, result=result,
                diagnostic=diagnostic[-1] if diagnostic else None)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{mission} {factor}{suffix}: {len(result['candidates'])} candidates", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--php", type=Path, required=True)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--check-payload", action="store_true",
                        help="Run exhaustive payload checks for the quad and cargo tasks")
    args = parser.parse_args()
    output = Path(__file__).resolve().parent / "raw"
    output.mkdir(exist_ok=True)
    if args.check_payload:
        cases = [(mission, key, "payload", True) for mission, key in MISSIONS[:2]]
    else:
        cases = [(mission, key, factor, False)
                 for factor in ("equal", *FACTORS) for mission, key in MISSIONS]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        tasks = [pool.submit(run_case, args.php, args.site, output, *case) for case in cases]
        for task in tasks:
            task.result()


if __name__ == "__main__":
    main()

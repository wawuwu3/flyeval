"""Download public manufacturer catalogues/search results with saved evidence."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import re
import time
import urllib.parse

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "output" / "uav-motor-benchmark-20261023"
RAW = OUT / "sources"
RAW.mkdir(parents=True, exist_ok=True)
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; UAV configuration research)"}


def fetch(url, name=None):
    name = name or hashlib.sha256(url.encode()).hexdigest()[:16]
    path = RAW / (name + ".txt")
    meta_path = RAW / (name + ".json")
    if path.exists() and meta_path.exists():
        return json.loads(meta_path.read_text(encoding="utf-8"))
    started = time.time()
    try:
        response = requests.get(url, headers=HEADERS, timeout=35)
        response.raise_for_status()
        body = response.content.decode("utf-8", errors="replace")
        path.write_text(body, encoding="utf-8")
        meta = {"url": url, "final_url": response.url, "status": response.status_code,
                "bytes": len(response.content), "saved_path": str(path),
                "sha256": hashlib.sha256(response.content).hexdigest(), "fetched_at_utc":
                time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seconds": round(time.time() - started, 2)}
    except Exception as exc:
        meta = {"url": url, "error": str(exc), "seconds": round(time.time() - started, 2)}
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def clean(html):
    soup = BeautifulSoup(html or "", "html.parser")
    for element in soup(["script", "style", "noscript"]):
        element.decompose()
    return re.sub(r"[ \t\r\f\v]+", " ", soup.get_text("\n", strip=True))


def search(query, idx):
    url = "https://www.bing.com/search?" + urllib.parse.urlencode({"q": query, "count": 10, "setlang": "en"})
    meta = fetch(url, f"search_{idx:02d}")
    if "error" in meta:
        return meta
    soup = BeautifulSoup(Path(meta["saved_path"]).read_text(encoding="utf-8"), "html.parser")
    results = []
    for item in soup.select("li.b_algo"):
        anchor = item.select_one("h2 a")
        if anchor:
            results.append({"title": anchor.get_text(" ", strip=True), "url": anchor.get("href"),
                            "snippet": item.get_text(" ", strip=True)})
    return {"query": query, "results": results, "source": meta}


def main():
    urls = {
        "holybro_products": "https://holybro.com/products.json?limit=250",
        "betafpv_products": "https://betafpv.com/products.json?limit=250",
        "flywoo_products": "https://flywoo.net/products.json?limit=250",
        "hglrc_products": "https://www.hglrc.com/products.json?limit=250",
        "sub250_products": "https://sub250.com/products.json?limit=250",
        "foxtech_products": "https://www.foxtechfpv.com/products.json?limit=250",
        "geprc_products": "https://geprc.com/wp-json/wc/store/v1/products?per_page=100",
        "axisflying_products": "https://www.axisflying.com/products.json?limit=250",
    }
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(fetch, url, name): name for name, url in urls.items()}
        for future in concurrent.futures.as_completed(futures):
            result = future.result()
            print(json.dumps({"name": futures[future], **{k: v for k, v in result.items() if k in ("bytes", "status", "error")}}), flush=True)
    queries = [
        "Holybro X500 X650 S500 motor weight flight time kit",
        "Foxtech multicopter drone motor U8 U10 takeoff weight flight time",
        "Tarot 650 680 690 960 motor kit takeoff weight flight time",
        "multirotor research drone platform T-Motor MN4014 U8 motor weight",
        "drone kit propulsion motor mapping inspection agriculture flight time",
        "site.geprc.com drone specifications motor weight flight time",
        "site:shop.iflight.com drone specifications motor flight time weight",
        "site:ardupilot.org copter motor reference frame specifications",
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda pair: search(pair[1], pair[0]), enumerate(queries, 1)))
    (OUT / "search_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    for result in results:
        print(json.dumps({"query": result.get("query"), "results": result.get("results", [])[:4]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()

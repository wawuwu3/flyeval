"""Estimate missing ESC/propeller prices and map selection catalog names.

Existing sale prices are never overwritten. Run without --apply to inspect the
report, then run with --apply after the accompanying schema migration.
"""

import argparse
import csv
import hashlib
import json
import math
import re
import statistics
import subprocess
from datetime import datetime
from pathlib import Path


MYSQL = Path(r"C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe")
DB = "bdm258386620_db"
ROOT = Path(__file__).resolve().parents[1]
OFFICIAL = ROOT.parent / "output" / "official-component-prices-20261109" / "xoar-matched-prices.csv"


def query(sql):
    output = subprocess.check_output(
        [str(MYSQL), "-uroot", "--default-character-set=utf8", "-B", "--raw", "-N", "-D", DB, "-e", sql]
    ).decode("utf-8")
    return [line.split("\t") for line in output.splitlines()]


def number(value):
    try:
        value = float(value)
        return value if math.isfinite(value) and value > 0 else None
    except (TypeError, ValueError):
        return None


def sql_string(value):
    return "'" + str(value).replace("\\", "\\\\").replace("'", "''") + "'"


def norm(value):
    value = value.upper().replace("DAULSKY", "DUALSKY").replace("GEMFAN MULTIROTOR", "GEMFAN")
    return re.sub(r"[^A-Z0-9.]", "", value)


def material(value):
    value = value.lower()
    if any(word in value for word in ("fold", "klapp")):
        return "folding"
    if any(word in value for word in ("carbon", " cf", "-cf", "bw", "carbonfibre")) or re.search(r"\dCF\b", value, re.I):
        return "carbon"
    if any(word in value for word in ("wood", "beech", "fiala", "xoar", "zinger")):
        return "wood"
    if any(word in value for word in ("abs", "nylon", "plastic", "gemfan", "dys", "hk")):
        return "plastic"
    return "other"


def esc_family(value):
    match = re.search(r"\b(FLAME|AIR|PCU|XC|XRotor|Platinum|Simonk|BLHeli|JIVE|KOBY)\b", value, re.I)
    return match.group(1).upper() if match else ""


def robust_neighbors(target, samples, kind):
    if kind == "esc":
        current = target["size"] or 30.0
        cells = target["cells"] or 6.0
        brand = target["brand"].lower()
        same = [r for r in samples if r["brand"].lower() == brand]
        same_family = [r for r in same if target.get("family") and r["family"] == target["family"]]
        pool = same_family if len(same_family) >= 2 else same if len(same) >= 3 else samples
        ranked = []
        for row in pool:
            row_current = row["size"] or 30.0
            row_cells = row["cells"] or 6.0
            distance = abs(math.log(current / row_current)) * 2.0 + abs(cells - row_cells) * 0.13
            adjusted = row["price"] * (current / row_current) ** 0.65 * (cells / row_cells) ** 0.22
            ranked.append((distance, adjusted))
        ranked.sort(key=lambda pair: pair[0])
        values = [price for _, price in ranked[:min(11, len(ranked))]]
        estimate = statistics.median(values) * (0.75 if brand == "common" else 1.0)
        method = "brand_family_neighbors" if len(same_family) >= 2 else "brand_neighbors" if len(same) >= 3 else "cross_brand_neighbors"
        return max(15.0, min(5000.0, estimate)), method

    diameter = target["size"] or 10.0
    pitch = target["pitch"] or diameter * 0.4
    blades = target["blades"] or 2.0
    category = target["material"]
    same_brand = [r for r in samples if r["brand"].lower() == target["brand"].lower()]
    same_category = [r for r in same_brand if r["material"] == category]
    pool = same_category if len(same_category) >= 3 else same_brand if len(same_brand) >= 3 else [r for r in samples if r["material"] == category]
    if len(pool) < 3:
        pool = samples
    ranked = []
    for row in pool:
        row_diameter = row["size"] or 10.0
        row_pitch = row["pitch"] or row_diameter * 0.4
        row_blades = row["blades"] or 2.0
        distance = abs(math.log(diameter / row_diameter)) * 2.5 + abs(math.log(pitch / row_pitch)) * 0.3
        distance += abs(blades - row_blades) * 0.25
        adjusted = row["price"] * (diameter / row_diameter) ** 1.55 * (blades / row_blades) ** 0.55
        ranked.append((distance, adjusted))
    ranked.sort(key=lambda pair: pair[0])
    estimate = statistics.median(price for _, price in ranked[:min(11, len(ranked))])
    method = "brand_material_neighbors" if len(same_category) >= 3 else "brand_neighbors" if len(same_brand) >= 3 else "material_neighbors"
    return max(2.0, min(10000.0, estimate)), method


def prop_pitch(model):
    match = re.search(r"\d+(?:\.\d+)?\s*[xX*]\s*(\d+(?:\.\d+)?)", model)
    if match:
        return number(match.group(1))
    match = re.search(r"\b(\d{4})\b", model)
    return int(match.group(1)[2:]) / 10.0 if match else None


def official_prices():
    result = {}
    if OFFICIAL.is_file():
        with OFFICIAL.open(encoding="utf-8-sig", newline="") as source:
            for row in csv.DictReader(source):
                if row["match_status"] == "exact_series_size_blades" and number(row["official_price"]):
                    key = (row["db_brand"], row["db_type"])
                    result[key] = (float(row["official_price"]), row["source_url"])
    return result


def load_components():
    esc = []
    for brand, model, current, cells, price in query("SELECT brand,type,maxI,maxVoS,price FROM esc"):
        esc.append(dict(brand=brand, model=model, size=number(current), cells=number(cells),
                        family=esc_family(model),
                        price=number(price), kind="esc"))
    props = []
    for brand, model, diameter, pitch, blades, price in query(
        "SELECT brand,type,diameter,pitch,number,price FROM propeller"
    ):
        props.append(dict(brand=brand, model=model, raw_diameter=diameter, raw_pitch=pitch,
                          raw_blades=blades, size=number(diameter), pitch=number(pitch),
                          blades=number(blades), material=material(brand + " " + model),
                          price=number(price), kind="propeller"))
    return esc, props


def complete_prices(rows, official):
    samples = [r for r in rows if r["price"]]
    if rows[0]["kind"] == "propeller":
        for row in rows:
            quote = official.get((row["brand"], row["model"]))
            if quote and not row["price"]:
                samples.append(dict(row, price=quote[0]))
    for row in rows:
        row["source_url"] = ""
        if row["price"]:
            row["resolved_price"] = row["price"]
            row["price_kind"] = "observed"
            row["method"] = "database_price"
            continue
        quote = official.get((row["brand"], row["model"])) if row["kind"] == "propeller" else None
        if quote:
            row["resolved_price"], row["source_url"] = quote
            row["price_kind"], row["method"] = "official", "official_xoar_sku"
            continue
        row["resolved_price"], row["method"] = robust_neighbors(row, samples, row["kind"])
        row["price_kind"] = "predicted"
    return rows, samples


def selection_catalog(esc, props, esc_samples, prop_samples):
    esc_index = {}
    prop_index = {}
    for row, index in [(r, esc_index) for r in esc] + [(r, prop_index) for r in props]:
        index.setdefault(norm(row["brand"] + row["model"]), []).append(row)

    output = []
    for (model,) in query("SELECT RecESC FROM remodel_uavprop10k_test GROUP BY BINARY RecESC"):
        matches = esc_index.get(norm(model), [])
        if matches:
            row = sorted(matches, key=lambda item: (item["price_kind"] != "observed", item["resolved_price"]))[0]
            output.append(dict(kind="esc", model=model, price=row["resolved_price"],
                               price_kind=row["price_kind"], method="catalog_exact_" + row["method"], source_url=row["source_url"]))
            continue
        match = re.search(r"(\d+(?:\.\d+)?)\s*A\b", model, re.I)
        current = number(match.group(1)) if match else None
        cells = None
        if model.lower().startswith("daulsky"):
            brand = "Dualsky"
        elif model.lower().startswith("hobbywing"):
            brand = "Hobbywing"
        elif model.lower().startswith("t-motor"):
            brand = "T-MOTOR"
        elif model.lower().startswith("emax"):
            brand = "EMAX"
        else:
            brand = "Unknown"
        if not current:
            match = re.search(r"\bPCU\s*(\d{2,3})(?:A|HV|\b)", model, re.I)
            if not match:
                match = re.search(r"XC(\d{2})(?:\d{2})?BA", model, re.I)
            if not match:
                match = re.search(r"(?:E\d+|XC)[- ]?(\d{2,3})", model, re.I)
            current = number(match.group(1)) if match else 30.0
        price, method = robust_neighbors(dict(brand=brand, size=current, cells=cells,
                                              family=esc_family(model)), esc_samples, "esc")
        output.append(dict(kind="esc", model=model, price=price, price_kind="predicted",
                           method="catalog_" + method, source_url=""))

    for model, diameter in query("SELECT PropModel,MAX(PropDiaInch) FROM remodel_uavprop10k_test GROUP BY BINARY PropModel"):
        matches = prop_index.get(norm(model), [])
        if matches:
            row = sorted(matches, key=lambda item: (item["price_kind"] != "observed", item["resolved_price"]))[0]
            output.append(dict(kind="propeller", model=model, price=row["resolved_price"],
                               price_kind=row["price_kind"], method="catalog_exact_" + row["method"], source_url=row["source_url"]))
            continue
        brand = model.split()[0] if " " in model else "Unknown"
        if brand.upper() == "GF":
            brand = "GemFan Multirotor"
        if brand.upper() == "HQ":
            brand = "HQ Prop"
        blades = 3 if re.search(r"3[- ]?blade|3pcs|x3\b", model, re.I) else 2
        target = dict(brand=brand, size=number(diameter) if number(diameter) and number(diameter) <= 60 else None,
                      pitch=prop_pitch(model), blades=blades,
                      material=material(model))
        price, method = robust_neighbors(target, prop_samples, "propeller")
        output.append(dict(kind="propeller", model=model, price=price, price_kind="predicted",
                           method="catalog_" + method, source_url=""))
    return output


def apply(rows, catalog, catalog_only=False):
    statements = ["START TRANSACTION;"]
    for table, items in (() if catalog_only else (("esc", rows[0]), ("propeller", rows[1]))):
        for row in items:
            if row["price"]:
                continue
            where = "BINARY brand=" + sql_string(row["brand"]) + " AND BINARY type=" + sql_string(row["model"])
            if table == "propeller":
                where += " AND BINARY diameter=" + sql_string(row["raw_diameter"])
                where += " AND BINARY pitch=" + sql_string(row["raw_pitch"])
                where += " AND BINARY number=" + sql_string(row["raw_blades"])
            statements.append("UPDATE " + table + " SET predicted_price_cny=" + str(round(row["resolved_price"], 2))
                              + ",price_prediction_method=" + sql_string(row["method"])
                              + ",price_prediction_source_url=" + sql_string(row["source_url"])
                              + " WHERE " + where + " AND (price IS NULL OR price='');")
    for row in catalog:
        digest = hashlib.sha1((row["kind"] + "\0" + row["model"]).encode("utf-8")).hexdigest()
        values = ",".join(sql_string(value) for value in
                          (row["kind"], digest, row["model"], "%.2f" % row["price"],
                           row["price_kind"], row["method"], row["source_url"]))
        statements.append("REPLACE INTO selection_component_price "
                          "(component_kind,model_hash,model_key,unit_price_cny,price_kind,method,source_url,checked_at) "
                          "VALUES (" + values + ",NOW());")
    statements.append("COMMIT;")
    result = subprocess.run([str(MYSQL), "-uroot", "--default-character-set=utf8", "-D", DB],
                            input="\n".join(statements).encode("utf-8"), capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", errors="replace"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--catalog-only", action="store_true")
    args = parser.parse_args()
    esc, props = load_components()
    official = official_prices()
    esc, esc_samples = complete_prices(esc, {})
    props, prop_samples = complete_prices(props, official)
    catalog = selection_catalog(esc, props, esc_samples, prop_samples)
    report = dict(generated_at=datetime.now().isoformat(timespec="seconds"),
                  esc_missing=sum(not r["price"] for r in esc),
                  propeller_missing=sum(not r["price"] for r in props),
                  propeller_official=sum(r["price_kind"] == "official" for r in props),
                  catalog_esc=sum(r["kind"] == "esc" for r in catalog),
                  catalog_propeller=sum(r["kind"] == "propeller" for r in catalog),
                  catalog_predicted=sum(r["price_kind"] == "predicted" for r in catalog),
                  applied=args.apply)
    if args.apply:
        apply((esc, props), catalog, args.catalog_only)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

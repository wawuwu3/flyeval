#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
normalize_to_csv.py —— 把中间 JSON 规范化为统一的标准 CSV。

两条提取路径（直接解析 / 读图转录）都先产出"中间 JSON"，再由本脚本统一：
  - 列名对齐（中英文别名 → 规范列）
  - 单位归一（kgf→gf、kg→g、mN·m→N·m、W 保持）
  - 缺失派生量补算（电功率=电压×电流；效率=推力gf/电功率）
  - 按标准列顺序输出 CSV

中间 JSON 格式（两种都支持）：
  A) 带公共元数据 + 数据点列表：
     {
       "meta": {"brand":"T-MOTOR","motor_model":"MN5008 KV170",
                "prop_model":"P16*5.4","config":"6S","source_url":"...",
                "data_source_type":"image_table"},
       "rows": [ {"throttle":"40%","rpm":3429,"thrust":803,"thrust_unit":"g",
                  "torque":0.15,"voltage":23.46,"current":3.22,"power":76}, ... ]
     }
  B) 纯列表（每行自带元数据字段亦可）：
     [ {"brand":"...","motor_model":"...","throttle":"1600us","rpm":4316,
        "thrust":1.9446,"thrust_unit":"kgf", ...}, ... ]

用法：
  python normalize_to_csv.py input.json -o output.csv
  python normalize_to_csv.py a.json b.json -o merged.csv   # 可合并多份
"""
import sys
import re
import json
import csv
import argparse

# 强制 UTF-8 输出，避免 Windows GBK 控制台对中文/符号报 UnicodeEncodeError
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# 标准列顺序（与 references/csv_schema.md 一致）
CANON_COLS = [
    "brand", "motor_model", "prop_model", "config", "source_url", "data_source_type",
    "throttle_raw", "throttle_pct", "throttle_us",
    "rpm", "thrust_gf", "torque_Nm", "voltage_V", "current_A",
    "elec_power_W", "mech_power_W", "efficiency_gf_per_W",
    "motor_esc_eff_pct", "temperature_C", "notes",
]

# 各规范列的别名（全部小写匹配；去除空格/单位括号后比较）
ALIASES = {
    "brand": ["brand", "品牌", "厂商", "manufacturer"],
    "motor_model": ["motor_model", "motor", "型号", "电机型号", "电机", "model"],
    "prop_model": ["prop_model", "prop", "propeller", "桨", "螺旋桨", "桨型"],
    "config": ["config", "配置", "电压配置", "cells", "电池", "s数"],
    "source_url": ["source_url", "url", "来源", "链接"],
    "data_source_type": ["data_source_type", "来源类型", "source_type"],
    "throttle_raw": ["throttle_raw", "throttle", "油门", "throttle(us)", "throttleus", "油门量"],
    "throttle_pct": ["throttle_pct", "油门百分比", "throttlepercent", "油门%"],
    "throttle_us": ["throttle_us", "油门us", "throttleμs", "pwm"],
    "rpm": ["rpm", "转速", "rotationspeed", "rotation_speed", "speed", "转速rpm"],
    "thrust_gf": ["thrust_gf", "thrust", "推力", "拉力", "thrustgf", "拉力g", "推力g"],
    "torque_nm": ["torque_nm", "torque", "扭矩", "力矩", "torquenm"],
    "voltage_v": ["voltage_v", "voltage", "电压", "volt", "电压v"],
    "current_a": ["current_a", "current", "电流", "amp", "电流a"],
    "elec_power_w": ["elec_power_w", "electricalpower", "电功率", "power", "功率", "电功率w", "输入功率"],
    "mech_power_w": ["mech_power_w", "mechanicalpower", "机械功率", "轴功率", "输出功率"],
    "efficiency_gf_per_w": ["efficiency_gf_per_w", "efficiency", "效率", "propulsionefficiency",
                            "propefficiency", "eff", "效率gw", "g/w", "gf/w"],
    "motor_esc_eff_pct": ["motor_esc_eff_pct", "motorescefficiency", "电机esc效率", "电机效率"],
    "temperature_c": ["temperature_c", "temp", "温度", "电机温度", "temperature"],
    "notes": ["notes", "备注", "note", "说明"],
}

# 别名反查表：规范化后的别名 -> 规范列名（小写）
def _norm_key(k):
    """归一化列名：转小写、去空格/下划线/单位括号内容。"""
    k = str(k).strip().lower()
    k = re.sub(r"[\(（].*?[\)）]", "", k)      # 去掉括号及其中单位
    k = re.sub(r"[\s_\-·⋅*/]", "", k)           # 去掉分隔符
    return k

ALIAS_LOOKUP = {}
for canon, al in ALIASES.items():
    for a in al:
        ALIAS_LOOKUP[_norm_key(a)] = canon


def to_float(v):
    """尽力把带单位/百分号的值转成 float，失败返回 None。"""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", "")
    m = re.search(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", s)
    return float(m.group()) if m else None


def canon_map(rec):
    """把一条原始记录的键映射到规范键（值原样保留）。"""
    out = {}
    for k, v in rec.items():
        canon = ALIAS_LOOKUP.get(_norm_key(k))
        if canon:
            # torque_nm/voltage_v 等小写规范键 -> 还原成 CANON_COLS 里的大小写
            out[canon] = v
    return out


# 小写规范键 -> CANON_COLS 实际列名
CANON_CASE = {c.lower(): c for c in CANON_COLS}


def normalize_row(raw, meta):
    """规范化单行：单位归一 + 派生补算，返回标准列 dict。"""
    r = dict(meta)          # 先铺公共元数据
    r.update(canon_map(raw))  # 行内字段覆盖

    row = {c: "" for c in CANON_COLS}
    for lk, v in r.items():
        col = CANON_CASE.get(lk)
        if col:
            row[col] = v

    # ---- 油门拆分：raw 里若是 "40%" 或 "1600us" 自动归位 ----
    raw_thr = str(row.get("throttle_raw", "")).strip()
    if raw_thr:
        if "%" in raw_thr and not row.get("throttle_pct"):
            row["throttle_pct"] = to_float(raw_thr)
        if re.search(r"us|μs|µs", raw_thr.lower()) and not row.get("throttle_us"):
            row["throttle_us"] = to_float(raw_thr)

    # ---- 推力单位归一到 gf（克力）----
    thrust_unit = str(raw.get("thrust_unit", raw.get("推力单位", ""))).lower()
    tv = to_float(row.get("thrust_gf"))
    if tv is not None:
        if "kg" in thrust_unit:      # kgf / kg -> gf
            tv *= 1000.0
        row["thrust_gf"] = round(tv, 3)

    # ---- 扭矩单位归一到 N·m ----
    tq_unit = str(raw.get("torque_unit", raw.get("扭矩单位", ""))).lower()
    qv = to_float(row.get("torque_Nm"))
    if qv is not None:
        if "mn" in tq_unit or "毫" in tq_unit:  # mN·m -> N·m
            qv /= 1000.0
        row["torque_Nm"] = qv

    # ---- 数值列统一转 float（便于后续计算/入库）----
    for col in ["rpm", "voltage_V", "current_A", "elec_power_W", "mech_power_W",
                "efficiency_gf_per_W", "motor_esc_eff_pct", "temperature_C",
                "throttle_pct", "throttle_us"]:
        fv = to_float(row.get(col))
        if fv is not None:
            row[col] = fv

    # ---- 派生补算 ----
    V, A = to_float(row.get("voltage_V")), to_float(row.get("current_A"))
    if not row.get("elec_power_W") and V is not None and A is not None:
        row["elec_power_W"] = round(V * A, 3)
    P = to_float(row.get("elec_power_W"))
    T = to_float(row.get("thrust_gf"))
    if not row.get("efficiency_gf_per_W") and P and T is not None and P > 0:
        row["efficiency_gf_per_W"] = round(T / P, 3)

    return row


def load_records(path):
    """读入中间 JSON，返回 (meta, rows)。兼容 A/B 两种格式。"""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "rows" in data:
        return data.get("meta", {}), data["rows"]
    if isinstance(data, list):
        return {}, data
    raise ValueError(f"{path}: 无法识别的 JSON 结构")


def main():
    ap = argparse.ArgumentParser(description="中间 JSON -> 标准 CSV")
    ap.add_argument("inputs", nargs="+", help="一个或多个中间 JSON")
    ap.add_argument("-o", "--out", default="output.csv", help="输出 CSV")
    args = ap.parse_args()

    all_rows = []
    for path in args.inputs:
        meta, rows = load_records(path)
        meta_c = {ALIAS_LOOKUP.get(_norm_key(k), _norm_key(k)): v for k, v in meta.items()}
        for raw in rows:
            all_rows.append(normalize_row(raw, meta_c))

    with open(args.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=CANON_COLS)
        w.writeheader()
        w.writerows(all_rows)

    print(f"[✓] 规范化完成：{len(all_rows)} 行 -> {args.out}")
    # 简单质检提示
    miss = [c for c in ["rpm", "thrust_gf", "voltage_V", "current_A"]
            if all(not r.get(c) for r in all_rows)]
    if miss:
        print(f"[!] 注意：以下关键列整列为空，请检查转录/映射: {miss}")


if __name__ == "__main__":
    main()

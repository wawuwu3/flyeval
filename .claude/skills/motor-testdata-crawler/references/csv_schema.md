# 标准 CSV 输出字段定义

所有来源（JSON / HTML 表格 / 图片转录）最终都归一到下列标准列。
`normalize_to_csv.py` 会做列名对齐、单位归一与派生补算，因此**转录时不必严格用这些列名**，
用中文或原文列名也能被别名识别；但单位需按下方约定标注或换算。

## 标准列（CANON_COLS）

| 列名 | 含义 | 单位 | 说明 |
|---|---|---|---|
| `brand` | 品牌 | — | 如 T-MOTOR / Hobbywing |
| `motor_model` | 电机型号 | — | 如 MN5008 KV170 |
| `prop_model` | 螺旋桨型号 | — | 如 P16*5.4 |
| `config` | 电压配置 | — | 如 6S / 24V |
| `source_url` | 数据来源 URL | — | 产品页链接 |
| `data_source_type` | 数据形态 | — | `html_table` / `embedded_json` / `image_table` / `image_chart` |
| `throttle_raw` | 油门原始值 | — | 原样保留，如 `40%`、`1600us` |
| `throttle_pct` | 油门百分比 | % | 数值 |
| `throttle_us` | 油门 PWM | µs | 数值 |
| `rpm` | 转速 | rpm | |
| `thrust_gf` | 推力 | **gf（克力）** | kgf/kg 会自动×1000 |
| `torque_Nm` | 扭矩 | N·m | mN·m 会自动÷1000 |
| `voltage_V` | 电压 | V | |
| `current_A` | 电流 | A | |
| `elec_power_W` | 电功率 | W | 缺失时按 V×A 补算 |
| `mech_power_W` | 机械功率 | W | 有则填 |
| `efficiency_gf_per_W` | 系统效率 | gf/W | 缺失时按 thrust_gf/elec_power 补算 |
| `motor_esc_eff_pct` | 电机&ESC 效率 | % | 有则填 |
| `temperature_C` | 电机温度 | °C | 有则填 |
| `notes` | 备注 | — | 如"图表读数，精度±5%" |

## 中间 JSON 格式（读图转录时写这个）

推荐**格式 A**：公共元数据放 `meta`，逐个数据点放 `rows`。

```json
{
  "meta": {
    "brand": "T-MOTOR",
    "motor_model": "MN5008 KV170",
    "prop_model": "P16*5.4",
    "config": "6S",
    "source_url": "https://uav-cn.tmotor.com/....",
    "data_source_type": "image_table"
  },
  "rows": [
    {"throttle": "40%", "rpm": 3429, "thrust": 803, "thrust_unit": "g",
     "torque": 0.15, "voltage": 23.46, "current": 3.22, "power": 76,
     "efficiency": 10.63, "temp": 58},
    {"throttle": "50%", "rpm": 4303, "thrust": 1259, "thrust_unit": "g",
     "torque": 0.24, "voltage": 23.36, "current": 5.93, "power": 138}
  ]
}
```

要点：
- `thrust_unit` / `torque_unit` 用来告诉脚本单位（`g`/`kgf`/`mNm` 等），脚本据此换算。
- 列名可用中文（推力/转速/电流…）或英文，别名表会识别。
- 一个电机+桨组合一个 JSON 文件；多组合可分文件，最后 `normalize_to_csv.py a.json b.json -o all.csv` 合并。

## 转录精度约定（重要）

- **数据表图片**：逐格照抄，保留原始有效位数，不要四舍五入、不要脑补。看不清的单元格填 `null` 并在 `notes` 说明。
- **曲线图片**：只能按坐标轴刻度估读，属于低精度。必须在 `meta.data_source_type` 用 `image_chart`，并在 `notes` 注明"曲线估读，精度有限"。能拿到数据表就不要用曲线。
- 一律**先转录、后规范化**，不要在读图时自己算效率/功率，交给脚本补算以保证口径一致。

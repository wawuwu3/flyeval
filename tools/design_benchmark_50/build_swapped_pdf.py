"""Build the paired propeller/battery substitution report from frozen results."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)


SITE = Path(__file__).resolve().parents[2]
ROOT = SITE.parent
INPUT = SITE / "artifacts/design-benchmark-50/swapped_eval/report.json"
OUTPUT = ROOT / "output/pdf/flyeval_llm_prop_battery_swapped_50.pdf"
FONT = "C:/Windows/Fonts/simhei.ttf"

pdfmetrics.registerFont(TTFont("SimHei", FONT))
S = getSampleStyleSheet()
S.add(ParagraphStyle(name="CNTitle", fontName="SimHei", fontSize=18, leading=26,
                     textColor=colors.HexColor("#172734"), spaceAfter=9))
S.add(ParagraphStyle(name="CNH1", fontName="SimHei", fontSize=12.5, leading=19,
                     textColor=colors.HexColor("#153E4A"), spaceBefore=15, spaceAfter=7))
S.add(ParagraphStyle(name="CNH2", fontName="SimHei", fontSize=9.7, leading=15,
                     textColor=colors.HexColor("#174F5B"), spaceBefore=9, spaceAfter=5))
S.add(ParagraphStyle(name="CNBody", fontName="SimHei", fontSize=8.5, leading=14,
                     textColor=colors.HexColor("#24313B"), spaceAfter=6))
S.add(ParagraphStyle(name="CNSmall", fontName="SimHei", fontSize=7.3, leading=11.3,
                     textColor=colors.HexColor("#24313B")))
S.add(ParagraphStyle(name="CNCell", fontName="SimHei", fontSize=7.1, leading=10.5,
                     textColor=colors.HexColor("#24313B")))
S.add(ParagraphStyle(name="CNHeadCell", fontName="SimHei", fontSize=7.2, leading=11,
                     textColor=colors.white))
S.add(ParagraphStyle(name="CNMuted", fontName="SimHei", fontSize=7.7, leading=12,
                     textColor=colors.HexColor("#5A6871")))


def p(value, style="CNCell"):
    import html
    return Paragraph(html.escape(str(value if value is not None else "未提供")), S[style])


def fmt(value, digits=1):
    return "-" if value is None else ("%.*f" % (digits, value))


def battery(kind, cells, capacity):
    if not kind or cells is None or capacity is None:
        return "未解析"
    return "%s / %sS / %s mAh" % (str(kind).upper(), cells, capacity)


STATUS = {
    "exact_motor_prop_voltage_combo": "已评估",
    "swapped_prop_not_tested_with_motor": "无该电机-替换桨测试组合",
    "swapped_battery_voltage_not_tested_with_motor_prop": "无该电机-桨-电压测试组合",
    "motor_not_in_local_catalog": "电机不在本地数据库",
    "no_structured_design": "大模型输出无法解析为配置",
    "invalid_frame": "机架尺寸无效",
    "ambiguous_catalog_match": "数据库匹配不唯一",
}


def styled_table(rows, widths, header=True, pads=5):
    t = Table(rows, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), pads),
        ("RIGHTPADDING", (0, 0), (-1, -1), pads),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, -1), (-1, -1), 0.5, colors.HexColor("#D6DEE2")),
    ]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#174F5B")),
                  ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F6")])]
    else:
        style += [("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, colors.HexColor("#F6F8F8")])]
    t.setStyle(TableStyle(style))
    return t


def case_block(row, width):
    llm = row["llm_original_design"] or {}
    fly = row["flyeval_design"]
    sub = row["substitution"]
    fm = row["flyeval_metrics"]
    lm = row["llm_swapped_metrics"] or {}
    fly_b = battery(sub["battery_type"], sub["battery_cells"], sub["battery_capacity_mah"])
    llm_b = battery(llm.get("battery_type"), llm.get("voltage_s"),
                    llm.get("battery_capacity_mah"))
    fly_motor = "%s %s" % (fly["motor"]["brand"], fly["motor"]["model"])
    llm_motor = "%s %s" % (llm.get("motor_brand", ""), llm.get("motor_model", "")) if llm else "未解析"
    eval_text = ("悬停 %s min；推重比 %s；安全警告 %s" %
                 (fmt(lm.get("hover_time_min")), fmt(lm.get("thrust_ratio"), 2),
                  len(lm.get("warnings") or []))) if lm.get("evaluated") else STATUS.get(row["llm_match_status"], "未评估")
    data = [
        [p("项目", "CNHeadCell"), p("FlyEval 首选", "CNHeadCell"),
         p("大模型原始输出", "CNHeadCell"), p("替换后大模型方案", "CNHeadCell")],
        [p("电机"), p(fly_motor), p(llm_motor), p(llm_motor)],
        [p("螺旋桨"), p(sub["propeller_model"]), p(llm.get("propeller_model", "未解析")), p(sub["propeller_model"])],
        [p("电池"), p(fly_b), p(llm_b), p(fly_b)],
        [p("电调 / 机架"), p("%s / %s mm" % (fly["esc"]["model"], fly["aircraft"]["frame_mm"])),
         p("%s / %s mm" % (llm.get("esc_model", "未解析"), llm.get("frame_mm", "未解析"))),
         p("%s / %s mm" % (row["llm_esc_kept"] or "未解析", row["llm_frame_mm_kept"] or "未解析"))],
        [p("正向评估"), p("悬停 %s min；推重比 %s；安全警告 %s" %
                          (fmt(fm["hover_time_min"]), fmt(fm["thrust_ratio"], 2), len(fm["warnings"]))),
         p("未进行同款替换评估"), p(eval_text)],
    ]
    title = "%s  %s | %s | %s kg | 目标悬停 %s min" % (
        row["case_id"], row["scenario"], {"4:1": "四旋翼", "6:1": "六旋翼", "8:1": "八旋翼"}[row["task"]["airframe"]],
        fmt(row["task"]["allup_weight_kg"]), fmt(row["task"]["target_hover_min"]))
    return KeepTogether([Paragraph(title, S["CNH2"]),
                         styled_table(data, [67, (width-67)/3, (width-67)/3, (width-67)/3]),
                         Spacer(1, 5)])


def footer(canvas, doc):
    canvas.saveState()
    w, _ = A4
    canvas.setStrokeColor(colors.HexColor("#CFD9DD"))
    canvas.line(18*mm, 15*mm, w-18*mm, 15*mm)
    canvas.setFont("SimHei", 7)
    canvas.setFillColor(colors.HexColor("#62727A"))
    canvas.drawString(18*mm, 11*mm, "FlyEval 多旋翼性能评估 | 50 组任务的替换复算")
    canvas.drawRightString(w-18*mm, 11*mm, str(doc.page))
    canvas.restoreState()


def main():
    data = json.loads(INPUT.read_text(encoding="utf-8"))
    rows = data["cases"]
    assert len(rows) == 50 and len({r["case_id"] for r in rows}) == 50
    summary = data["summary"]
    assert sum(bool((r["llm_swapped_metrics"] or {}).get("evaluated")) for r in rows) == summary["llm_swapped_evaluated"]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(OUTPUT), pagesize=A4, rightMargin=18*mm,
                            leftMargin=18*mm, topMargin=19*mm, bottomMargin=20*mm,
                            title="FlyEval 与大模型选型的同桨同电池复算", author="FlyEval benchmark")
    width = A4[0] - 36*mm
    story = [Paragraph("FlyEval 与大模型选型：同桨同电池复算", S["CNTitle"]),
             Paragraph("50 个设计任务 | 多旋翼性能评估 | 2026-11-03", S["CNMuted"]), Spacer(1, 9),
             Paragraph("实验定义", S["CNH1"]),
             Paragraph("对每个任务，将大模型直接生成方案中的螺旋桨替换为该任务 FlyEval 首选方案的型号；电池统一为 FlyEval 的类型、串数和容量。大模型的电机、所写电调及机架尺寸保留。两组方案使用相同的旋翼数、含全部部件的起飞总重、海拔、25°C、0.6 A 辅助电流和一般气动外形，通过现有 EnduranceEval.php 的 calculate 接口复算。", S["CNBody"]),
             Paragraph("这里的“同款电池”指模型可输入的类型、串数、容量相同；数据没有电池品牌、具体型号、实测重量和放电倍率输入，不能解释为商业 SKU 相同。电调仅展示原始配置，接口不接收电调参数，也不验证电调或装机兼容性。总重固定，因此换电池后未重算实际整机质量。", S["CNBody"]),
             Paragraph("结果概览", S["CNH1"])]
    overview = [
        [p("指标", "CNHeadCell"), p("FlyEval 首选", "CNHeadCell"), p("替换后大模型", "CNHeadCell")],
        [p("任务数"), p("50"), p("50")],
        [p("接口可评估"), p(str(summary["flyeval_evaluated"])), p(str(summary["llm_swapped_evaluated"]))],
        [p("预测悬停达到任务目标"), p(str(summary["flyeval_hover_target_met"])), p(str(summary["llm_swapped_hover_target_met"]) + "（仅 4 个可评估案例）")],
        [p("达到目标且无安全警告"), p(str(summary["flyeval_strict_predicted_pass"])), p(str(summary["llm_swapped_strict_predicted_pass"]) + "（仅 4 个可评估案例）")],
    ]
    story += [styled_table(overview, [width*.49, width*.235, width*.275]), Spacer(1, 9)]
    counts = Counter(r["llm_match_status"] for r in rows)
    reasons = "；".join("%s %s 组" % (STATUS.get(k, k), v) for k, v in counts.items() if k != "exact_motor_prop_voltage_combo")
    story += [Paragraph("其余 46 组不可评估的原因：" + reasons + "。缺少匹配数据不等于实体飞行失败。", S["CNBody"]),
              Paragraph("4 组可直接配对比较", S["CNH1"])]
    paired = [p("案例", "CNHeadCell"), p("任务目标", "CNHeadCell"), p("FlyEval 悬停", "CNHeadCell"), p("替换后大模型悬停", "CNHeadCell"), p("判读", "CNHeadCell")]
    paired_rows = [paired]
    for r in rows:
        lm = r["llm_swapped_metrics"] or {}
        if not lm.get("evaluated"):
            continue
        fm = r["flyeval_metrics"]
        paired_rows.append([p(r["case_id"]), p(fmt(r["task"]["target_hover_min"]) + " min"),
                            p(fmt(fm["hover_time_min"]) + " min"),
                            p(fmt(lm["hover_time_min"]) + " min"),
                            p("两者达标" if fm["hover_target_met"] and lm["hover_target_met"] else
                              "FlyEval 达标" if fm["hover_target_met"] else "两者未达标")])
    story += [styled_table(paired_rows, [width*.14, width*.16, width*.2, width*.24, width*.26]),
              Paragraph("多旋翼评估细项（仅 4 组可评估案例）", S["CNH2"])]
    detail_rows = [[p("案例 / 方案", "CNHeadCell"), p("悬停电流 A", "CNHeadCell"),
                    p("悬停油门 %", "CNHeadCell"), p("正常续航 min", "CNHeadCell"),
                    p("载荷余量 kg", "CNHeadCell"), p("安全警告", "CNHeadCell")]]
    for r in rows:
        lm = r["llm_swapped_metrics"] or {}
        if not lm.get("evaluated"):
            continue
        for label, m in (("FlyEval", r["flyeval_metrics"]), ("大模型替换后", lm)):
            detail_rows.append([p(r["case_id"] + " " + label), p(fmt(m["hover_current_a"], 2)),
                                p(fmt(m["hover_throttle_pct"])), p(fmt(m["normal_time_min"])),
                                p(fmt(m["remaining_load_kg"], 2)), p(str(len(m["warnings"])))])
    story += [styled_table(detail_rows, [width*.26, width*.145, width*.145,
                                        width*.16, width*.17, width*.12]),
              Spacer(1, 8),
              Paragraph("在这 4 组中，FlyEval 预测达标 3 组，替换后大模型方案预测达标 2 组。该子集由数据库可评估性决定，样本很小，不能把 3/4 与 2/4 外推为总体优劣。DB50-013 两个不同电机型号得到相同悬停数值；DB50-040 两侧电机型号仅大小写不同，因此相同数值不提供独立优势证据。", S["CNBody"]),
              Paragraph("判读边界", S["CNH1"]),
              Paragraph("这是一项基于本地数据库和软件模型的复算，不是台架或飞行验证。接口按电机品牌、型号、螺旋桨和串数检索已有组合；缺少组合时不能为保留的大模型电机推断性能。电调兼容性、桨与机架的物理间隙、连接器和真实电池质量仍须单独审核。DB50-013 的大模型电调名称标注 12S，替换电池为 13S，尤其需要核验电调额定电压。", S["CNBody"]),
              Paragraph("逐案配置与结果", S["CNH1"]),
              Paragraph("下表保留原始大模型配置，并列出 FlyEval 首选和替换后方案。正向评估的“安全警告”来自该接口，不代表完整工程安全审查。", S["CNBody"])]
    current_domain = None
    for r in rows:
        if r["domain"] != current_domain:
            current_domain = r["domain"]
            story.append(Paragraph(current_domain, S["CNH1"]))
        story.append(case_block(r, width))
    story += [Paragraph("数据与复现", S["CNH1"]),
              Paragraph("任务：tools/design_benchmark_50/cases.csv。冻结的大模型与 FlyEval 输出：artifacts/design-benchmark-50/。替换复算明细和接口完整返回：artifacts/design-benchmark-50/swapped_eval/report.json。运行程序：tools/design_benchmark_50/evaluate_swapped.py。", S["CNBody"]),
              Paragraph("SHA-256（任务）: " + data["provenance"]["cases_sha256"], S["CNMuted"]),
              Paragraph("SHA-256（评估接口）: " + data["provenance"]["forward_code_sha256"], S["CNMuted"]),
              Paragraph("SHA-256（替换脚本）: " + data["provenance"]["evaluation_script_sha256"], S["CNMuted"])]
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(OUTPUT)


if __name__ == "__main__":
    main()

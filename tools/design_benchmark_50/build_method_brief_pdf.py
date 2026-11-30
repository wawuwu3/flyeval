"""Create a short Chinese presentation brief on methods transferable to FlyEval."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
    Spacer, Table, TableStyle,
)


ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "output/pdf/flyeval_related_methods_presentation.pdf"
pdfmetrics.registerFont(TTFont("SimHei", "C:/Windows/Fonts/simhei.ttf"))

INK = colors.HexColor("#182A33")
TEAL = colors.HexColor("#11636B")
MUTED = colors.HexColor("#566872")
PALE = colors.HexColor("#EAF3F3")
LINE = colors.HexColor("#CDDADD")
WHITE = colors.white

ST = {
    "title": ParagraphStyle("title", fontName="SimHei", fontSize=24, leading=34,
                            textColor=INK, spaceAfter=10),
    "deck": ParagraphStyle("deck", fontName="SimHei", fontSize=11, leading=18,
                           textColor=MUTED, spaceAfter=13),
    "section": ParagraphStyle("section", fontName="SimHei", fontSize=12.5, leading=19,
                              textColor=TEAL, spaceBefore=8, spaceAfter=7),
    "body": ParagraphStyle("body", fontName="SimHei", fontSize=10, leading=17,
                           textColor=INK, spaceAfter=8),
    "small": ParagraphStyle("small", fontName="SimHei", fontSize=9, leading=15,
                            textColor=INK, spaceAfter=6),
    "note": ParagraphStyle("note", fontName="SimHei", fontSize=9, leading=15,
                           textColor=MUTED, spaceAfter=6),
    "head": ParagraphStyle("head", fontName="SimHei", fontSize=10, leading=16,
                           textColor=WHITE),
}


def para(text, style="body"):
    return Paragraph(text, ST[style])


def bullet(text, style="body"):
    return para("- " + text, style)


def heading(title, subtitle):
    return [para(title, "title"), para(subtitle, "deck"),
            HRFlowable(width="100%", thickness=1, color=LINE), Spacer(1, 10)]


def columns(left_title, left_items, right_title, right_items, width):
    left = [para(left_title, "section")] + [bullet(item, "small") for item in left_items]
    right = [para(right_title, "section")] + [bullet(item, "small") for item in right_items]
    table = Table([[left, right]], colWidths=[width / 2, width / 2], hAlign="LEFT")
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#F3F7F7")),
        ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#F8FAFA")),
        ("LINEBEFORE", (1, 0), (1, 0), 0.7, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return table


def callout(label, text, width):
    box = Table([[para(label, "section"), para(text, "body")]],
                colWidths=[96, width - 96])
    box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PALE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return box


def footer(canvas, doc):
    canvas.saveState()
    w, _ = landscape(A4)
    canvas.setStrokeColor(LINE)
    canvas.line(21 * mm, 15 * mm, w - 21 * mm, 15 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont("SimHei", 8)
    canvas.drawString(21 * mm, 11 * mm, "FlyEval 研究方法借鉴 | 汇报提纲 | 2026-11-04")
    canvas.drawRightString(w - 21 * mm, 11 * mm, str(doc.page))
    canvas.restoreState()


def source(doi):
    return para("论文来源：<link href='https://doi.org/" + doi +
                "' color='#11636B'>https://doi.org/" + doi + "</link>", "note")


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    page_w, _ = landscape(A4)
    width = page_w - 42 * mm
    doc = SimpleDocTemplate(str(OUT), pagesize=landscape(A4),
                            leftMargin=21 * mm, rightMargin=21 * mm,
                            topMargin=19 * mm, bottomMargin=21 * mm,
                            title="FlyEval 相关论文方法借鉴与研究方案",
                            author="FlyEval research brief")
    story = []

    story += heading("01 研究定位：从动力计算到可信推荐", "以原 FlyEval 解析式选型论文为起点")
    story.append(columns(
        "原论文已经解决", [
            "输入旋翼数、重量、目标悬停时间和高度，确定动力需求。",
            "分别建立桨、电机、电调、电池模型，将联合优化拆成子问题。",
            "求得目标部件参数后，检索产品数据库；算法已用于 FlyEval 在线工具。",
        ], "本文需要回答", [
            "自然语言任务含糊时，关键重量、时间和预算口径怎样得到确认？",
            "性能记录或报价缺失时，怎样区分可评估、模型估计和不可评估？",
            "满足约束的多个方案之间，怎样解释续航、余量与价格的取舍？",
        ], width))
    story += [Spacer(1, 15), callout("研究主线", "任务澄清 → 数据库可核验检索 → 工程约束 → 多目标推荐 → 风险说明。", width),
              Spacer(1, 14), source("10.1109/TMECH.2019.2890901"), PageBreak()]

    story += heading("02 InstructRec：指令拆解与两阶段推荐", "借鉴点：把用户语言变成可计算需求，再检验相近候选的重排")
    story.append(columns(
        "原论文的具体机制", [
            "将推荐指令拆为偏好 P、当前意图 I 和任务形式 T；区分隐式偏好、显式偏好、模糊与明确意图。",
            "设计 39 个指令模板，构造约 25.2 万条指令，用推荐任务数据适配语言模型。",
            "先用匹配模块召回候选，再重排；额外测试由强匹配器找出的“困难候选”，而非只用随机负例。",
        ], "FlyEval 的具体改造", [
            "P：续航优先、成本优先、安全余量优先；I：本次巡检、航拍或载重任务；T：生成 Top-K 或比较指定方案。",
            "模型输出结构化任务：字段值、单位、原文证据、来源、是否待确认；未确认的硬条件不得默认成事实。",
            "FlyEval 先检索满足构型和电压条件的动力组合；从续航接近但价格或余量不同的候选中测试重排质量。",
        ], width))
    story += [Spacer(1, 13), callout("汇报例子", "“六旋翼巡检，带 5 kg，飞 30 分钟，尽量便宜”需要先明确 5 kg 的重量口径及 30 分钟的时间口径。", width),
              Spacer(1, 14), source("10.1145/3708882"), PageBreak()]

    story += heading("03 iEvaLM：多轮澄清应如何评价", "借鉴点：评价最终选型结果，而不只评价一次性参数抽取")
    story.append(columns(
        "原论文的具体机制", [
            "指出静态评价只看是否命中唯一标准物品，会低估主动澄清的作用。",
            "用真实数据中的目标物品构造模拟用户画像；用户可回答问题、反馈推荐，或在达到目标/轮数上限时结束。",
            "设置固定属性问答与自由对话两种交互；最多 5 轮，并用真人交互检验模拟评价的可靠性。",
        ], "FlyEval 的具体改造", [
            "专家先写出完整任务真值，再给系统一段故意省略重量或时间口径的初始描述。",
            "系统可提问，也可推荐；记录每轮“需求文本 → 确认参数 → 候选变化”的传播链。",
            "比较直接选型与澄清后选型：约束遗漏率、最终达标率、提问次数、决策时间及专家接受率。",
        ], width))
    story += [Spacer(1, 13), callout("评价重点", "如果系统问清“30 分钟是悬停还是完整航线”，应衡量这次提问是否改变最终配置及其工程可接受性。", width),
              Spacer(1, 14), source("10.18653/v1/2023.emnlp-main.621"), PageBreak()]

    story += heading("04 PMORS：多目标取舍与对照实验", "借鉴点：让不同目标的冲突可见，并用固定权重做消融比较")
    story.append(columns(
        "原论文的具体机制", [
            "同时优化排序效果和短视频负反馈；近期负反馈惩罚较大，按遗忘曲线随时间减弱。",
            "为两个损失计算梯度，用 Pareto 求解器寻找共同下降方向，动态确定训练权重。",
            "与多组固定权重、其他排序模型比较；观察一个目标改善时另一个目标是否受损。",
        ], "FlyEval 的具体改造", [
            "先执行悬停时间、推力、电流、电压等硬约束，再比较可行候选的续航余量、安全余量和已知电机组价格。",
            "对离散产品组合可先计算非支配集，再按已确认偏好选择 Top-K；与原 V2 和固定权重排序使用同一候选集。",
            "用价格—续航余量、价格—安全余量散点图及专家选择评价取舍。缺价单列，不能视为 0 元。",
        ], width))
    story += [Spacer(1, 13), callout("迁移边界", "原论文的梯度求解器针对可训练排序模型；离散候选的 Pareto 筛选并非复现该求解器。遗忘曲线需要真实反馈日志。", width),
              Spacer(1, 14), source("10.1145/3627673.3680080"), PageBreak()]

    story += heading("05 RLMRec：语义画像与数据对齐", "借鉴点：用语言补充结构化属性；原训练方法暂不作为主线")
    story.append(columns(
        "原论文的具体机制", [
            "先根据商品标题、属性、评论生成商品画像，再根据用户接触过的商品生成用户画像。",
            "把画像编码成语义向量，与基于用户—商品交互学到的向量做对比学习或重建对齐。",
            "目标是利用文本信息缓解交互数据的噪声，并提升推荐表示质量。",
        ], "FlyEval 可借鉴的部分", [
            "给任务生成“高海拔、长时间、成本敏感”等画像，给候选生成“重载适用、价格已知、余量不足”等画像。",
            "画像必须由已有数据和计算结果生成，用于检索辅助与推荐解释；不能让模型凭空生成性能数值。",
            "待积累足够真实工程师选择与反馈日志后，才有条件研究语义画像和选择行为的表示对齐。",
        ], width))
    story += [Spacer(1, 13), callout("当前决策", "将“语义画像”保留为辅助解释；不把协同过滤或对比学习写作当前已实现贡献。", width),
              Spacer(1, 14), source("10.1145/3589334.3645458"), PageBreak()]

    story += heading("06 整合方案：每篇论文贡献哪一步", "四种方法各解决不同问题；以可核验工程推荐为统一目标")
    flow = [
        ("1 任务输入", "自然语言描述；保存原文和任务版本"),
        ("2 需求确认", "InstructRec：拆分硬约束与偏好；iEvaLM：对关键歧义提问"),
        ("3 候选召回", "FlyEval：按构型、电压、动力组合数据检索可评估方案"),
        ("4 可行性检查", "计算悬停、推力及电流；区分实测支持、模型估计、数据缺失"),
        ("5 多目标重排", "PMORS 启发：比较续航余量、安全余量与已知电机组价格"),
        ("6 输出解释", "Top-K 配置、数据与报价来源、未验证风险；语义画像只辅助表达"),
    ]
    table = Table([[para(a, "section"), para(b, "body")] for a, b in flow],
                  colWidths=[150, width - 150], hAlign="LEFT")
    table.setStyle(TableStyle([
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [WHITE, colors.HexColor("#F3F7F7")]),
        ("LINEBELOW", (0, -1), (-1, -1), 0.7, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story += [table, Spacer(1, 12),
              callout("论文主张", "研究需求歧义、数据覆盖与多目标权衡如何共同影响多旋翼动力推荐的可核验性和工程可接受性。", width),
              PageBreak()]

    story += heading("07 实验设计与结论边界", "每一个借鉴点，都配一个可以被否证的对照实验")
    tests = [
        ("需求拆解 / 澄清", "一次性解析 vs. 多轮确认 vs. 专家给定真值", "字段错误、约束遗漏、最终达标、轮数"),
        ("候选检索", "纯大模型直出 vs. 给大模型相同候选库 vs. FlyEval", "库内可核验率、专家接受率"),
        ("多目标排序", "原 V2 vs. 固定权重 vs. 新排序；同候选集", "成本、余量、Top-K 多样性"),
        ("工程验证", "软件预测 vs. 台架 / 飞行测量", "误差、计算可行却实测不达标比例"),
    ]
    hdr = [para("环节", "head"), para("对照", "head"), para("评价指标", "head")]
    t = Table([hdr] + [[para(a, "small"), para(b, "small"), para(c, "small")]
                       for a, b, c in tests], colWidths=[135, 330, width - 465],
              repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, colors.HexColor("#F3F7F7")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story += [t, Spacer(1, 15),
              callout("当前证据", "已有 50 条跨领域合成设计任务与 60 条合成需求用例，但尚需专家审核；软件预测不能替代台架或实飞验证。", width),
              Spacer(1, 12),
              para("价格目前主要是电机组报价，不等于整机成本；缺少测试组合不等于物理失败；目前没有足够用户日志支持 RLMRec 式对齐或 PMORS 式遗忘建模。", "note")]

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(OUT)


if __name__ == "__main__":
    main()

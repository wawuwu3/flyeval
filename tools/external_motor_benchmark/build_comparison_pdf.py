"""Build a printable report with motor prices and flight parameters together."""
from pathlib import Path
import hashlib
import json
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from unified_report import data as unified_data, detail as unified_detail

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / 'output/uav-motor-db-matched-20261023/agent'
OUT = ROOT / 'output/pdf'
TARGET = OUT / '无人机选型_价格完整参数与网上使用情况_20261027.pdf'
NAVY = colors.HexColor('#17324D')
BLUE = colors.HexColor('#246597')
GREEN = colors.HexColor('#EAF5EE')
PALE = colors.HexColor('#EDF2F7')
LINE = colors.HexColor('#D8E1EB')
MUTED = colors.HexColor('#53667B')
LABELS = {'original': '原机配置', 'balanced': 'Agent 均衡', 'endurance': 'Agent 续航优先', 'value': 'Agent 性价比 / 最低电机价'}
PROFILES = ['balanced', 'endurance', 'value']
PAGE_W, PAGE_H = landscape(A4)
WIDTH = PAGE_W - 64

pdfmetrics.registerFont(TTFont('Chinese', 'C:/Windows/Fonts/simhei.ttf'))
pdfmetrics.registerFontFamily('Chinese', normal='Chinese', bold='Chinese', italic='Chinese', boldItalic='Chinese')
styles = {
    'title': ParagraphStyle('TitleCN', fontName='Chinese', fontSize=24, leading=31, textColor=NAVY, spaceAfter=10),
    'h1': ParagraphStyle('H1CN', fontName='Chinese', fontSize=18, leading=24, textColor=NAVY, spaceAfter=6),
    'h2': ParagraphStyle('H2CN', fontName='Chinese', fontSize=12, leading=17, textColor=NAVY, spaceBefore=8, spaceAfter=5),
    'body': ParagraphStyle('BodyCN', fontName='Chinese', fontSize=9.4, leading=14, textColor=NAVY, wordWrap='CJK', spaceAfter=5),
    'small': ParagraphStyle('SmallCN', fontName='Chinese', fontSize=8.2, leading=11.8, textColor=MUTED, wordWrap='CJK', spaceAfter=4),
    'cell': ParagraphStyle('CellCN', fontName='Chinese', fontSize=8.6, leading=11.2, textColor=NAVY, wordWrap='CJK'),
    'head': ParagraphStyle('HeadCN', fontName='Chinese', fontSize=8.9, leading=12, textColor=colors.white, wordWrap='CJK'),
    'money': ParagraphStyle('MoneyCN', fontName='Chinese', fontSize=10.6, leading=13.4, textColor=BLUE, wordWrap='CJK'),
    'source': ParagraphStyle('SourceCN', fontName='Chinese', fontSize=7.6, leading=10.5, textColor=MUTED, wordWrap='CJK', spaceAfter=2),
}

def load(name):
    return json.loads((DATA / name).read_text(encoding='utf8'))

def para(value, style='body', raw=False):
    value=re.sub(r'¥([0-9,.]+)',r'\1 元',str(value))
    return Paragraph(value if raw else escape(value).replace('\n', '<br/>'), styles[style])

def num(value, digits=1):
    if value is None:
        return '未公开 / 无法计算'
    return f'{float(value):,.{digits}f}'

def money(value):
    return '待核价' if value is None else f'{float(value):,.2f} 元'

def model(m):
    label = f"{m['brand']} {m['model']}"
    if 'KV' not in label.upper():
        label += f" KV{m['kv']}"
    return label

def span(items, key, digits=1):
    values = [r['metrics'][key] for r in items if r['metrics'].get('success') and r['metrics'].get(key) is not None]
    if not values:
        return '无法计算'
    lo, hi = min(values), max(values)
    return num(lo, digits) if lo == hi else f'{num(lo, digits)} - {num(hi, digits)}'

def table(rows, widths, header=True, money_rows=()):
    converted = []
    for i, row in enumerate(rows):
        converted.append([para(x, 'head' if i == 0 and header else 'money' if i in money_rows and j > 0 else 'cell') for j, x in enumerate(row)])
    t = Table(converted, colWidths=widths, repeatRows=1 if header else 0, hAlign='LEFT')
    commands = [('VALIGN', (0,0), (-1,-1), 'TOP'), ('LEFTPADDING',(0,0),(-1,-1),7),
                ('RIGHTPADDING',(0,0),(-1,-1),7), ('TOPPADDING',(0,0),(-1,-1),3.4),
                ('BOTTOMPADDING',(0,0),(-1,-1),3.4), ('LINEBELOW',(0,0),(-1,-1),.35,LINE)]
    if header:
        commands += [('BACKGROUND',(0,0),(-1,0),NAVY), ('TOPPADDING',(0,0),(-1,0),7), ('BOTTOMPADDING',(0,0),(-1,0),7)]
    for i in range(1 if header else 0, len(rows)):
        if i % 2:
            commands.append(('BACKGROUND',(0,i),(-1,i),colors.HexColor('#F5F7FA')))
    if len(widths) == 5:
        commands.append(('BACKGROUND',(-1,1),(-1,-1),GREEN))
    if money_rows:
        for i in money_rows:
            commands.append(('BACKGROUND',(0,i),(-1,i),colors.HexColor('#E8F0FA')))
    t.setStyle(TableStyle(commands))
    return t

def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.line(32, 27, PAGE_W-32, 27)
    canvas.setFont('Chinese', 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(32, 15, '无人机选型对比 | 2026-10-27 整理 | 价格/预测沿用2026-10-23，价格仅含电机组')
    canvas.drawRightString(PAGE_W-32, 15, str(doc.page))
    canvas.restoreState()

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    comp, forward, price = load('comparison.json'), load('forward-comparison.json'), load('price-comparison.json')
    by_forward = {r['case_id']: r for r in forward['rows']}
    by_price = {r['case_id']: r for r in price['rows']}
    story = [para('无人机电机选型对比', 'title'),
             para('价格、完整参数与网上使用情况', 'h1'),
             para('原机配置与 Agent 的均衡、续航优先、性价比方案并排比较。2026-10-27整理及检索，选型、价格与预测数据沿用2026-10-23。每个案例两页参数对照，随后逐型号列出网上使用线索。')]
    story.append(para('阅读口径', 'h2'))
    for text in [
        '价格为电机单价 × 电机数量，仅含电机组；不含电调、桨、电池、机架、运费与税费，也不是原机历史购买实付。外币按 2026-10-22 参考汇率统一折算，缺价保留为“待核价”。',
        '飞行参数统一来自项目正向评估模型。原机参数可匹配 2 条，4 条仅能使用库内替代桨估算，1 条原配置无法预测。45 个不同输入均未匹配到详细实测曲线点，结果不能视为实飞测量。',
        '性价比方案已按最低电机组价格重新选型：满足任务约束后，从库内已核价候选中选择电机组总价最低者。并列允许与其他方案相同；不代表整套动力成本最低。',
    ]:
        story.append(para(text, 'small'))
    story.append(para('七个案例总览：同一格内同时列出价格与预测悬停时间', 'h2'))
    overview = [['案例 / 任务', LABELS['original'], LABELS['balanced'], LABELS['endurance'], 'Agent 性价比 / 最低电机价']]
    audit = []
    for row in comp['rows']:
        cid = row['case_id']; f = by_forward[cid]; p = by_price[cid]; t = row['condition']
        marker = '替代桨范围' if f['original_mode'] == 'substitute_prop_range' else '按原声明参数' if f['original_mode'] == 'source_parameters' else '原配置不可算'
        cells = [f"{cid} | {t['axes']} 旋翼\n{t['weight_kg']}kg / {t['time_min']}min", f"{money(p['original']['set_price_cny'])}\n{span(f['original'],'hover_time_min')} min\n{marker}"]
        for profile in PROFILES:
            q = next(x for x in p['agent'] if x['profile'] == profile)
            a = next(x for x in f['agent'] if x['profile'] == profile)
            cells.append(f"{money(q['set_price_cny'])}\n{num(a['metrics']['hover_time_min'])} min")
        overview.append(cells)
    story.append(table(overview, [WIDTH*.19]+[WIDTH*.2025]*4))
    story += [Spacer(1,8), para('覆盖 7 条有来源任务、21 套推荐方案。本轮固定首次 AI 解析得到的任务参数，实际重跑 21 次选型请求；原机品牌与型号命中 0/7，三路候选池合计命中 2/7。该指标衡量型号复现，不等于飞行正确率。', 'small')]
    for case_index, row in enumerate(comp['rows'], 1):
        cid = row['case_id']; f = by_forward[cid]; p = by_price[cid]; t = row['condition']; sp = f['source_spec']
        selected = {x['profile']: x['candidate'] for x in row['selected']}
        fa = {x['profile']: x for x in f['agent']}
        pa = {x['profile']: x for x in p['agent']}
        story += [PageBreak(), para(f"{case_index:02d}  {cid} | {row['aircraft']}", 'h1'),
                  para(f"统一任务：{t['axes']} 旋翼；含电池起飞重量 {t['weight_kg']}kg；悬停目标 {t['time_min']}min；{'Li-ion' if t['battery_type']==2 else 'LiPo'}。原航时来源：{row['source_tier']}。", 'small')]
        n = t['axes'] * t['props_per_axis']
        def metric(key, digits=1):
            return [span(f['original'],key,digits)] + [num(fa[k]['metrics'].get(key),digits) for k in PROFILES]
        def originals(value):
            return value if value is not None else '未公开'
        original_bat = f"{sp['cells']}S / {sp['capacity']:,}mAh" if sp['capacity'] else f"{sp['cells']}S / 2×40Ah\n接法与总容量待确认"
        original_price = p['original']
        price_line = [money(original_price['set_price_cny'])]+[money(pa[k]['set_price_cny'])for k in PROFILES]
        unit_line = [money(original_price.get('unit_price_cny'))]+[money(pa[k].get('unit_price_cny'))for k in PROFILES]
        delta_line = ['基准价']+[('无法比较' if pa[k]['delta_vs_original_cny'] is None else f"{pa[k]['delta_vs_original_cny']:+,.2f} 元 ({pa[k]['delta_vs_original_pct']:+.2f}%)")for k in PROFILES]
        rows = [
            ['指标 / 单位', LABELS['original'], LABELS['balanced'], LABELS['endurance'], 'Agent 性价比 / 最低电机价'],
            ['电机型号 / 数量', f"{model(row['reference'])}\n{n} 只"]+[f"{model(selected[k]['motor'])}\n{n} 只"for k in PROFILES],
            ['电机组参考价 / 元']+price_line,
            ['单只参考价 / 元']+unit_line,
            ['电机组较原机价差']+delta_line,
            ['电池配置', original_bat]+[f"{selected[k]['battery']['cells']}S / {selected[k]['battery']['capacity_mah']:,}mAh\n{selected[k]['battery']['type'].upper()}"for k in PROFILES],
            ['螺旋桨', sp['prop']]+[selected[k]['propeller']['model']for k in PROFILES],
            ['机架尺寸 / mm', str(sp['frame']) if sp['frame']else '未公开']+[str(selected[k]['aircraft']['frame_mm'])for k in PROFILES],
            ['起飞重量 / kg', num(t['weight_kg'],2)]+[num(selected[k]['aircraft']['total_weight_kg'],2)for k in PROFILES],
            ['选型器悬停 / min', '不适用']+[num(selected[k]['aircraft']['hover_time_min'])for k in PROFILES],
            ['正向预测悬停 / min']+metric('hover_time_min'),
            ['普通飞行预测 / min']+metric('normal_time_min'),
            ['悬停总电流 / A']+metric('current_a',2),
            ['悬停电功率 / W']+metric('hover_electrical_power_w'),
            ['推重比']+metric('thrust_ratio',2),
            ['悬停油门 / %']+metric('hover_throttle_pct'),
            ['最大前飞速度 / m/s']+metric('max_speed_ms'),
            ['估算航程 / km']+metric('estimated_range_km',2),
            ['电池质量 / kg']+metric('battery_mass_kg',2),
        ]
        complete=unified_detail(cid,return_rows=True)
        # The same complete matrix powers HTML and PDF; two pages retain legible A4 type.
        rows=[rows[0]]+complete[:20]
        story.append(table(rows, [122]+[(WIDTH-122)/4]*4, money_rows=(2,)))
        notes = [f"原配置预测口径：{sp['note']}"]
        warnings = [(LABELS[k], fa[k]['metrics'].get('safety_warnings',[]))for k in PROFILES]
        warnings = [(label,ws)for label,ws in warnings if ws]
        if warnings:
            notes.append('正向复算安全提示：'+'；'.join(label+'：'+'；'.join(ws)for label,ws in warnings))
        differences = [f"{LABELS[k]}选型时库内价 {money(pa[k]['selection_time_set_price_cny'])}，统一汇率估值 {money(pa[k]['set_price_cny'])}"for k in PROFILES if pa[k].get('selection_time_set_price_cny')is not None and abs(pa[k]['selection_time_set_price_cny']-pa[k]['set_price_cny'])>.01]
        if differences:
            notes.append('报价换算差异：'+'；'.join(differences)+'。')
        notes.append('比较说明：各方案使用各自电池、桨和机架；替代桨范围中各指标分别取最小/最大值，并非同一组合。未公开的电池质量按模型估算。')
        story += [Spacer(1,5)]+[para(text,'small')for text in notes]
        story += [PageBreak(),para(f"{cid} | 补充电机、电池与载荷规格",'h1'),para('同一套原机与三个推荐方案；本页金额与上一页使用同一报价版本。','small')]
        supplement=[rows[0],complete[1]]+complete[20:]
        story.append(table(supplement,[122]+[(WIDTH-122)/4]*4,money_rows=(1,)))
        story.append(para('各方案报价来源','h2'))
        for label,q in [('原机',p['original'])]+[(LABELS[k],pa[k])for k in PROFILES]:
            if q['known']:
                url=q['source_url']
                story.append(para(f"<b>{escape(label)}</b> | {escape(money(q['set_price_cny']))} | {escape(q['source_name'])} | {escape(q['checked_at'])}<br/><a href=\"{escape(url)}\" color=\"#246597\">{escape(url)}</a>",'small',raw=True))
            else:story.append(para(label+'：待核价。'+q.get('reason',''),'small'))
        audit.append(dict(case_id=cid, rows=len(complete), prices=price_line, forward_hover=metric('hover_time_min')))

    usage=load('usage-20261027/usage-evidence.json')
    story += [PageBreak(),para('AI 推荐电机的网上使用情况','h1'),para(f"检索日期：2026-10-27。21套推荐涉及{usage['summary']['unique_recommended_motors']}种电机，其中{usage['summary']['motors_with_public_evidence']}种找到公开使用线索，{usage['summary']['motors_without_use_evidence']}种未找到可核对原文；完整AI配置同条件实飞验证为0套。",'body')]
    story.append(para('匹配说明：品牌型号相同只是使用线索；下列每条均注明KV、电压、桨、电池、重量或构型差异。商品页和台架参数不作为实飞证明。社区搜索末次U12查询返回限流，已停止该接口；无证据不等于无人使用。','small'))
    usages=[['推荐电机','公开记录状态']]+[[model(u['motor']),u['finding']]for u in usage['motors']]
    story.append(table(usages,[WIDTH*.43,WIDTH*.57]))
    for u in usage['motors']:
        if not u['evidence']:continue
        story += [PageBreak(),para(model(u['motor']),'h1'),para(u['finding'],'h2')]
        affected=[r['case_id']+' '+LABELS[s['profile']]for r in unified_data()['rows']for s in r['schemes']if s.get('usage')and s['usage']['motor_key']==u['motor_key']]
        story.append(para('对应AI推荐：'+'；'.join(affected),'small'))
        for i,e in enumerate(u['evidence'],1):
            story.append(para(f"{i}. {e['title']} | {e['date']}",'h2'))
            story.append(para(e['summary'],'body'))
            story.append(para('公开配置：'+e['configuration'],'body'))
            story.append(para('与AI方案的差异：'+e['difference'],'body'))
            story.append(para('原文摘录：'+e['quote'],'small'))
            story.append(para(f"<a href=\"{escape(e['url'])}\" color=\"#246597\">{escape(e['url'])}</a>",'small',raw=True))
    story += [PageBreak(),para('未找到可核对使用原文的推荐电机','h1'),para('以下6种型号本轮未取得可靠装机或实飞原文。记录的是本轮检索结果，不表示市场上无人使用。','body')]
    for u in usage['motors']:
        if u['evidence']:continue
        story.append(para(model(u['motor']),'h2'))
        story.append(para(u['search_note'],'small'))

    story += [PageBreak(), para('数据口径与来源', 'h1'), para('预测与价格的解释', 'h2')]
    for text in [
        '所有正向评估统一海拔 0m、气温 25℃、气动系数 2.4、附加机载电流 0.6A，电池电压下垂、内阻和可用比例按项目默认。悬停电功率为模型输出的电池端电压乘悬停总电流。',
        '“选型器悬停”来自推荐结果，“正向预测悬停”来自 EnduranceEval.php 复算；普通飞行时长、最大速度与航程也属于模型估计。公开故障片段或普通飞行航时未当作悬停实测标准答案。',
        '4 条原机记录的螺旋桨不在库中，其性能范围只对应同电机、同 KV、同电压和容量下的库内替代桨。DBM-073 按相同声明参数匹配，原桨品牌及电机代际未独立确认。DBM-116 原文 12S、库内 13S，且电池总容量口径不明，原配置不输出预测。',
        '价格数据保留原报价日期，原机历史实付未知。MN4004 官网 899 元为 2 只装，已按单只 449.50 元拆分；MN4004/MN5006 等基础标签与官网 Antigravity 系列名差异需在采购时核对。外币估值与选型时保存的库内人民币价可能不同，相关案例已注明。',
        '品牌与型号相同即可判定型号命中，KV 不参与命中判定；实际性能预测使用具体 KV、电压、桨和电池。98 条主记录中仅 7 条具备此次任务所需条件，其余 91 条未参加选型。',
    ]:
        story.append(para(text,'small'))
    story.append(para('任务条件来源', 'h2'))
    for row in comp['rows']:
        url = row['condition']['source_url']
        story.append(para(f"<b>{row['case_id']}</b> | {escape(row['aircraft'])}<br/><a href=\"{escape(url)}\" color=\"#246597\">{escape(url)}</a>", 'small', raw=True))
    story += [PageBreak(), para('电机报价来源', 'h1'), para('同一商品仅列一次；包装数量和报价记录日期按保存的数据展示，链接可直接点击。', 'small')]
    unique = {}
    for row in price['rows']:
        for q in [row['original']]+row['agent']:
            if q['known']:
                key = (q['source_url'],q['amount'],q['currency'],q['pack_count'])
                unique.setdefault(key,dict(quote=q,models=set()))['models'].add(model(q['motor']))
    source_cells = []
    for i, entry in enumerate(unique.values(),1):
        q = entry['quote']; url = q['source_url']
        title = ' / '.join(sorted(entry['models']))
        text = f"<b>{i:02d}. {escape(title)}</b> | {escape(str(q['amount']))} {escape(q['currency'])} / {q['pack_count']}只装<br/>{escape(q['source_name'])} | 报价记录：{escape(q['checked_at'])}<br/><a href=\"{escape(url)}\" color=\"#246597\">{escape(url)}</a>"
        source_cells.append(para(text,'source',raw=True))
    source_rows = [source_cells[i:i+2]+(['']if len(source_cells[i:i+2])==1 else[])for i in range(0,len(source_cells),2)]
    sources_table = Table(source_rows,colWidths=[WIDTH/2]*2,hAlign='LEFT')
    sources_table.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),12),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,0),(-1,-1),.35,LINE)]))
    story.append(sources_table)
    story += [Spacer(1,8),para('数据存档：原 HTML 为 output/uav-motor-db-matched-20261023/agent-comparison.html；选型、正向预测与价格分别见同目录 agent/comparison.json、agent/forward-comparison.json、agent/price-comparison.json。本 PDF 直接合并这些数据，没有新增选型或补造缺失数值。','small')]
    doc = SimpleDocTemplate(str(TARGET), pagesize=landscape(A4), rightMargin=32,leftMargin=32,topMargin=27,bottomMargin=38,
                            title='无人机电机选型：价格与飞行参数对比',author='无人机智能选型项目',pageCompression=1)
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    manifest = dict(pdf=str(TARGET), source_sha256={name:hashlib.sha256((DATA/name).read_bytes()).hexdigest()for name in ['comparison.json','forward-comparison.json','price-comparison.json']},cases=audit,quote_sources=len(unique))
    (OUT/'comparison-pdf-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    print(TARGET)

if __name__ == '__main__':
    main()

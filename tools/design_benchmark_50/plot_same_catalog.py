"""Export report-ready comparison figures from the audited experiment results."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

ROOT = Path(__file__).resolve().parents[2] / 'artifacts/same-model-same-catalog-20261105'
OUT = ROOT / 'figures'
BLUE, ORANGE, INK, GRID = '#2467A6', '#D97723', '#263442', '#E4E9EF'
COLORS = [BLUE, ORANGE]
ARMS = ['flyeval', 'llm_catalog']
LABELS = ['FlyEval 选型', '大模型同库直接选型']


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def clean(ax, max_value, unit):
    ax.set_xlim(0, max_value)
    ax.set_axisbelow(True)
    ax.xaxis.grid(True, color=GRID, linewidth=.8)
    ax.yaxis.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(axis='both', length=0, labelcolor=INK, pad=9)
    ax.set_xlabel(unit, color=INK, fontsize=10.5, labelpad=9)


def grouped(ax, labels, a, b, n=50):
    y = np.arange(len(labels))
    h = .28
    for k, vals in enumerate([a, b]):
        yy = y + (-h / 1.8 if k == 0 else h / 1.8)
        ax.barh(yy, vals, height=h, color=COLORS[k], zorder=3)
        for pos, val in zip(yy, vals):
            if val == 0:
                ax.plot(0, pos, marker='o', color=COLORS[k], markersize=4, clip_on=False, zorder=4)
            ax.text(val + (.9 if n == 50 else .07), pos, f'{val}/{n}', va='center', ha='left', fontsize=11, color=INK)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.margins(y=.24)
    clean(ax, 56 if n == 50 else 5.5, f'任务数（每组 {n} 条）')
    ax.set_xticks([0, 10, 20, 30, 40, 50] if n == 50 else range(6))


def singles(ax, values, unit, max_value, formatter):
    for i, value in enumerate(values):
        ax.barh(i, value, height=.42, color=COLORS[i], zorder=3)
        ax.text(value + max_value*.025, i, formatter(value), va='center', fontsize=11, color=INK)
    ax.set_yticks([0, 1], LABELS)
    ax.invert_yaxis()
    ax.set_ylim(1.65, -.65)
    clean(ax, max_value, unit)


def export(fig, name):
    for ext in ['png', 'pdf', 'svg']:
        fig.savefig(OUT / f'{name}.{ext}', dpi=240, facecolor='white', bbox_inches='tight', pad_inches=.16)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report, audit = read(ROOT / 'report.json'), read(ROOT / 'audit.json')
    assert report['n'] == 50 and audit['status'] == 'passed'
    plt.rcParams.update({'font.family':'sans-serif', 'font.sans-serif':['Microsoft YaHei', 'SimHei', 'DejaVu Sans'],
                         'axes.unicode_minus':False, 'font.size':11, 'text.color':INK,
                         'pdf.fonttype':42, 'ps.fonttype':42, 'svg.fonttype':'none'})
    a, b = [report['arms'][arm] for arm in ARMS]
    ma, mb = [audit['prediction_margin_diagnostics'][arm] for arm in ARMS]
    fig, axes = plt.subplots(2, 2, figsize=(13.8, 9.8))
    fig.subplots_adjust(left=.14, right=.96, top=.79, bottom=.22, wspace=.84, hspace=.65)
    fig.text(.055, .948, '同一模型、同一数据库的选型对比', fontsize=23, weight='bold')
    fig.text(.055, .904, 'deepseek-v4-flash  ·  2,235 条目录记录  ·  相同需求与后验评估器  ·  每任务首选配置',
             fontsize=11, color='#566574')
    fig.legend(handles=[Patch(facecolor=COLORS[i], label=LABELS[i]) for i in range(2)],
               loc='upper left', bbox_to_anchor=(.048, .879), ncol=2, frameon=False, fontsize=12,
               handlelength=1.2, columnspacing=2)
    grouped(axes[0,0], ['可计算配置', '预测续航达到目标', '预测严格达标'],
            [a[k] for k in ['calculated','hover_target_met','strict_pass']],
            [b[k] for k in ['calculated','hover_target_met','strict_pass']])
    axes[0,0].set_title('a  配置与任务达标（越高越好）', loc='left', fontsize=13, weight='bold', pad=18)
    singles(axes[0,1], [a['safety_warning_cases'],b['safety_warning_cases']],
            '有安全告警的任务数（共 50 条）', 50, lambda v:f'{v}/50（{v*2}%）')
    axes[0,1].set_title('b  安全告警（越低越好）', loc='left', fontsize=13, weight='bold', pad=18)
    grouped(axes[1,0], ['界面时长：1 位小数', '更高精度：2 位小数', '另要求 ≥5% 续航余量'],
            [a['strict_pass'], ma['strict_at_two_decimal_time'],ma['strict_with_5pct_predicted_time_buffer']],
            [b['strict_pass'], mb['strict_at_two_decimal_time'],mb['strict_with_5pct_predicted_time_buffer']])
    axes[1,0].set_title('c  严格达标口径敏感性', loc='left', fontsize=13, weight='bold', pad=18)
    singles(axes[1,1], [a['median_selection_sec'],b['median_selection_sec']],
            '选型步骤耗时中位数（秒）', 87, lambda v:f'{v:.2f} 秒')
    axes[1,1].set_xticks([0,20,40,60,80])
    axes[1,1].set_title('d  选型耗时（越低越好）', loc='left', fontsize=13, weight='bold', pad=18)
    fig.text(.055,.106,'严格达标＝电池类型一致、复算成功、悬停时长达到目标且无安全告警。', fontsize=10.2)
    fig.text(.055,.075,'50 条合成任务；共享解析成功 49 条，失败 1 条计入两组失败。耗时不含共享解析与后验复算。', fontsize=10.2)
    fig.text(.055,.044,'仅为软件模型预测，非台架或实飞结果；5% 为预测余量阈值，不代表可靠性保证。', fontsize=10.2, color='#566574')
    export(fig, 'same_model_comparison')

    records=[read(p) for p in sorted((ROOT/'records').glob('*.json'))]
    domains=list(dict.fromkeys(r['domain'] for r in records))
    counts=[]
    for arm in ARMS:
        counts.append([sum(bool(r[arm].get('evaluation',{}).get('strict_pass')) for r in records if r['domain']==d) for d in domains])
    fig, ax=plt.subplots(figsize=(10.8,8.6))
    fig.subplots_adjust(left=.23,right=.92,top=.79,bottom=.14)
    fig.text(.055,.945,'10 个应用领域的严格预测达标数',fontsize=21,weight='bold')
    fig.text(.055,.898,'同一模型、同一目录与评估器；每领域 5 条合成任务；采用预设界面时长口径',fontsize=10.5,color='#566574')
    fig.legend(handles=[Patch(facecolor=COLORS[i],label=LABELS[i]) for i in range(2)],
               loc='upper left',bbox_to_anchor=(.048,.873),ncol=2,frameon=False,fontsize=11)
    grouped(ax,domains,*counts,n=5)
    ax.margins(y=.045)
    fig.text(.055,.055,'各领域样本量仅 5 条，不能据此推断该领域真实工程任务的普遍成功率。',fontsize=10.5,color='#566574')
    export(fig,'domain_comparison')
    chart_data={'report':{k:report[k] for k in ['n','parser_valid','arms','paired']},
                'margin_diagnostics':audit['prediction_margin_diagnostics'],
                'domains':domains,'domain_counts':dict(zip(ARMS,counts))}
    (OUT/'chart_data.json').write_text(json.dumps(chart_data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'figures':str(OUT),'domain_counts':chart_data['domain_counts']},ensure_ascii=False))


if __name__=='__main__':
    main()

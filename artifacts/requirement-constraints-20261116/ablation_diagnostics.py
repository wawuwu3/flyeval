"""Offline case diagnostics; preserves the frozen primary scores."""
from pathlib import Path
import importlib.util
import json

HERE=Path(__file__).resolve().parent
SITE=HERE.parent.parent
PARENT=HERE if (HERE/'benchmark.jsonl').exists() else SITE/'artifacts/requirement-constraints-20261116'


def read(p):return json.loads(p.read_text(encoding='utf-8'))


def main():
    original=read(PARENT/'results.json');data=read(PARENT/'ablation/results.json')
    tasks={c['case_id']:c for c in [json.loads(s) for s in (PARENT/'benchmark.jsonl').read_text(encoding='utf-8').splitlines()]}
    old={r['case_id']:r for r in original['structured_gated']['cases']}
    new={r['case_id']:r for r in data['full']['gated']['cases']}
    repeat={'both_pass':sum(old[k]['passed'] and new[k]['passed'] for k in old),
            'old_only_pass':sum(old[k]['passed'] and not new[k]['passed'] for k in old),
            'new_only_pass':sum(new[k]['passed'] and not old[k]['passed'] for k in old)}
    cases=[]
    for arm in ['no_semantics','no_units','no_policy']:
        for row in data[arm]['gated']['cases']:
            if row['differences'] or not row['valid']:
                raw=read(PARENT/'ablation/calls'/row['case_id']/(arm+'_raw_prediction.json'))
                cases.append({'arm':arm,'case_id':row['case_id'],'valid':row['valid'],
                    'text':tasks[row['case_id']]['text'],'differences':row['differences'],
                    'raw_fields':raw.get('fields') if isinstance(raw,dict) else None,
                    'raw_conflicts':raw.get('conflict_fields') if isinstance(raw,dict) else None})
    diagnosis={'full_repeat_overlap':repeat,'case_diagnostics':cases,
        'primary_scoring':'unchanged; an invalid output is rejected as a whole',
        'interpretation':'supplementary case analysis; not an independent confirmation experiment'}
    (PARENT/'ablation/消融错误分析.json').write_text(json.dumps(diagnosis,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    lines=['# 消融错误分析与论文结果写法','',
        '## 同样的总分，不同的任务结果','',
        f"完整方法两轮均为64/80，但两轮都通过的只有{repeat['both_pass']}条；仅上轮通过{repeat['old_only_pass']}条，仅本轮通过{repeat['new_only_pass']}条。说明总分相同不代表逐条输出稳定。",'',
        '## 单位换算错误','']
    for c in cases:
        if c['arm']=='no_units':
            lines += [c['case_id']+'：'+c['text'],'',
                '字段差异：`'+json.dumps(c['differences'],ensure_ascii=False)+'`。','',
                '该错误使目标悬停时间放大60倍。去掉单位细则的总通过数略高，同时发生了新的数值错误，说明应联合报告数值准确性与不必要澄清。','']
    lines+=['## 冲突字段的协议问题','',
        '去掉缺失与冲突处理细则后，两条冲突任务将mass_kg输出为数组：[1.35, 2.35]与[3.07, 4.07]。模型保留了矛盾信息并标记冲突，但公共协议要求该字段为单个数值，冲突通过conflict_fields表达。通用校验因此拒绝整条输出。','',
        '冻结评分器对无效对象的全部字段按未获得计分。因此表中的字段准确率下降包含协议不兼容的影响，不能解释为所有相关字段都被模型理解错误。','',
        '## 可用于论文的结果段落','',
        '在相同任务集、模型和校验器条件下，完整方法的严格通过数为64/80。分别移除语义口径、单位换算及缺失与冲突处理细则后，通过数为63/80、65/80和60/80。三组配对差异的任务组聚类bootstrap区间均包含零。案例分析发现，移除单位换算细则引入了将1440秒解释为1440分钟的错误；移除缺失与冲突细则则产生两条与标量字段协议不兼容的数组输出。各版本仍普遍存在对可选离地高度的不必要澄清。结果表明，应结合数值、协议与交互指标分析规则作用，并在更多独立任务和重复采样上验证。','',
        '同轮完整方法在通用校验前后均为64/80，因此本轮未观察到该校验器对严格通过数的增益。']
    (PARENT/'ablation/消融错误分析与论文写法.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    report=PARENT/'ablation/消融实验报告.md'
    text=report.read_text(encoding='utf-8')
    marker='## 补充错误分析'
    if marker not in text:
        text+='\n'+marker+'\n\n完整提示两轮总分均为64/80，但有22条任务的通过状态发生变化。去掉单位细则出现1440秒被填为1440分钟的错误；去掉缺失/冲突细则产生两条数组型冲突字段，违反标量协议，因此评分器拒绝整条输出。字段准确率下降包含这一协议拒绝效应。\n\n详细原文、输出和论文结果段落见[消融错误分析与论文写法](消融错误分析与论文写法.md)。\n'
        report.write_text(text,encoding='utf-8')
    print(json.dumps(diagnosis,ensure_ascii=False))


if __name__=='__main__':main()

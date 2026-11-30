"""Package reproducible experiment files without configuration credentials."""
import hashlib, json, re, shutil, subprocess, sys, zipfile
from pathlib import Path
import experiment as e
from report import DELIVERY

def main():
    assert e.read(e.OUT/'completion.json')['outcome_files']==60
    raw=DELIVERY/'原始记录';code=DELIVERY/'复现代码'
    shutil.copytree(e.OUT,raw,dirs_exist_ok=True);code.mkdir(exist_ok=True)
    for name in ['experiment.py','report.py','replay.py','package.py']:
        shutil.copy2(e.HERE/name,code/name)
    # Verify the exported copy, rather than assuming copying preserved a replayable layout.
    proc=subprocess.run([sys.executable,'-X','utf8',str(code/'replay.py'),str(raw)],capture_output=True,text=True,encoding='utf-8')
    assert proc.returncode==0,proc.stderr
    print(proc.stdout.strip())
    (DELIVERY/'复现说明.md').write_text('''# 实验材料说明

实验汇报.pdf 和 实验汇报.md 为相同内容的固定版与可编辑版。三张PNG图可直接插入PPT。

## 表格

- 全部240条配置与复评.csv：60条需求×4条路径，含真值、解析参数、电机/桨/电调/电池/机架、复评时间和失败原因。
- 正确输入Top12候选复评.csv：20个任务的240条候选及前向结果。
- 分组汇总.csv、分类型结果.csv、选型机制结果.csv 与统计汇总.json：聚合统计和配对区间。

## 原始记录

cases.json、prompt.json、manifest.json 在新模型调用前冻结；catalog_start/end.json 为本次目录快照。
calls/ 保存实际模型请求、回复及重试；parses/ 保存两个解析器的首次与澄清过程。
selection/、forward/ 保存去重请求及实际响应；references/ 保存20个正确输入的Top12；outcomes/ 保存60份四组结果。
completion.json 与 replay_verification.json 记录完成状态和离线一致性。

## 离线复核（Python 3，无须模型密钥、PHP或数据库）

在本目录打开终端，运行：

    python 复现代码/replay.py 原始记录

成功输出 OFFLINE REPLAY MATCH: 60 cases, 240 outcomes。该程序禁止所有外部访问；从保存的解析记录重新经过选型请求映射和性能判定，核对与原240条结果一致。
report.py 保留统计、bootstrap、图表与PDF生成源码；在原项目工作区运行可重建报告（需要numpy、matplotlib、reportlab、Pillow及Windows微软雅黑字体）。

## 解释范围

大模型为实际返回的deepseek-flash；各路径固定相同数据库及选型器。
“大模型解析”不是“大模型直接生成整机配置”。澄清由冻结的脚本用户回答，不是真实用户或专家实测。
性能为FlyEval前向模型预测；候选复核对比属于同一软件评估器下的一致性诊断。
主指标和控制条件见manifest.json；联合正确率、成本尺寸案例为事后解释，不改变主指标。
本包不含模型密钥、数据库口令或生产配置文件。
''',encoding='utf-8')
    files=[p for p in DELIVERY.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='SHA256SUMS.json']
    # Check likely credential literals without printing file content.
    suspicious=[]
    for p in files:
        if p.suffix not in ('.json','.py','.md','.csv','.php'):continue
        t=p.read_text(encoding='utf-8-sig',errors='replace')
        if re.search(r'\bsk-[A-Za-z0-9_-]{20,}|Bearer\s+[A-Za-z0-9_-]{20,}',t):suspicious.append(str(p.relative_to(DELIVERY)))
    assert not suspicious,'Possible credentials in exported files: '+repr(suspicious)
    hashes={str(p.relative_to(DELIVERY)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
    e.save(DELIVERY/'SHA256SUMS.json',hashes)
    target=DELIVERY.parent/'需求到选型端到端实验_图表汇报与原始记录_20261116.zip'
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for p in files+[DELIVERY/'SHA256SUMS.json']:z.write(p,DELIVERY.name+'/'+str(p.relative_to(DELIVERY)))
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        for name,h in hashes.items():assert hashlib.sha256(z.read(DELIVERY.name+'/'+name)).hexdigest()==h
    print(json.dumps({'files':len(hashes),'zip_bytes':target.stat().st_size,'zip':str(target),'credential_scan':'pass'},ensure_ascii=False))

if __name__=='__main__':main()

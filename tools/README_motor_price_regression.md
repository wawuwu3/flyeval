# 电机参数价格回归

运行入口：`train_motor_price_regression.py`。本工具训练真实报价的回归模型，为缺价电机输出独立预测价，不修改 MySQL 电机售价或动力参数。预测文件可以作为后续前端“预测参考价”的数据源。

## 运行

在仓库根目录用 Python 3.12 运行（将 `python` 替换为本机 Python 路径即可）：

```powershell
python -m pip install -r rflysim.com/tools/requirements-motor-price-regression.txt
$env:OMP_NUM_THREADS = '2'
python rflysim.com/tools/train_motor_price_regression.py --input output/motor-price-crawler-20261023/motor-all-after.json --output output/motor-price-regression-new
```

MySQL 已启动时，可以读取实时电机表：

```powershell
python rflysim.com/tools/train_motor_price_regression.py --database --output output/motor-price-regression-live
```

`--output` 必须是一个不存在的新目录，避免覆盖之前的实验。数据库连接沿用价格采集工具的 `RFLYSIM_DB_*` 环境变量。固定 `--seed 42`，样本快照、分组、依赖版本和标签均保存在输出中。

## 过程与原理

1. 只选择通过已有严格核实策略的正人民币报价，排除待核实和跨代次参考价格。训练名单保存为 `training-labels.json`，排除名单保存为 `excluded-labels.json`。
2. 按品牌与完整型号分组，去掉 KV 描述；同型号 KV 变体不得跨训练、测试分组。按行数最接近 80% / 20% 划分，切分选择不使用价格和误差。
3. 在 80% 训练集内部做 5 折分组交叉验证，对比岭回归、随机森林、极端随机树和直方图梯度提升，共 7 组配置，以人民币 MAE 最小者胜出。填补缺失、标准化和独热编码都在各训练折内拟合。
4. 用保留的 20% 测试集给出 MAE、RMSE、R²、MAPE 和误差比例，保存评估模型；之后固定模型结构，用全部核实数据重训生成最终缺价预测。

输入包括品牌、重量、尺寸、功率或电流上限、KV、内阻、空载电流/电压、磁极数等。`Immax` 必须根据 `sign` 的 A/W 单位拆开。磁路规模、铜和磁钢用量、加工尺寸与功率等参数和价格存在统计关联；品牌描述不同报价体系。这些是统计预测依据，不是唯一决定价格的物理定律，亦非成本因果模型。

为减少高价样本的尺度影响，训练目标为 `z = log(1 + price_cny)`。本次选中的 Extra Trees 使用 400 棵随机回归树，对参数空间作不同切分，聚合各树的对数价格预测，再通过 `expm1` 还原价格：

```text
price_prediction = exp(mean(tree_1(x), ..., tree_400(x))) - 1
```

品牌/参数缺失、非正数及极值都保留可追踪处理。品牌未见、品牌样本少于 10 条、参数越界或缺失较多的预测标记较高风险；这些标记不是经过校准的概率置信度。参考区间使用训练分组 OOF 对数残差的经验分位数，不保证新品牌的覆盖率。

## 读取模型

```python
import sys
import json
import joblib

sys.path.insert(0, 'rflysim.com/tools')
from train_motor_price_regression import features

model = joblib.load('output/motor-price-regression-20261102/model-production.joblib')
with open('output/motor-price-regression-20261102/training-snapshot.json', encoding='utf-8') as handle:
    motors = json.load(handle)
price_cny = model.predict(features(motors[:3]))
```

持久化模型需使用兼容的 Python / scikit-learn 版本；版本记录在 `metrics.json`。评估时使用 `model-evaluation.joblib`；`model-production.joblib` 已用全部核实数据拟合，不再拥有独立于它的那 20% 测试集。

## 与真实价格区分

预测记录字段为 `predicted_price_cny`、`price_kind=predicted`、`is_verified=false`，并保留区间及风险标记。已有真实价格、暂无售价/已下架状态与性价比方案规则不受影响。196 条已有待核报价既不作为标签，也不覆盖为预测值，单独列出供核查。

2026-11-02 实验使用 2026-10-27 审计快照：914 条核实标签，训练 731 条，测试 183 条，缺价预测 4344 条。报告与可搜索结果在 `output/motor-price-regression-20261102`。测试集的平均误差不能直接当成未知品牌预测的误差保证。

## 预测图表

`predictions.html` 同时显示独立测试集真实报价/预测价散点图、当前筛选的预测价格分布，以及逐台电机预测价/经验参考区间图。圆点表示一般风险预测，三角形表示较高风险预测。搜索、风险筛选、价格排序与翻页联动更新分布、逐台图及明细表；散点图始终显示独立测试样本，并支持线性/对数坐标。

已有结果无需重新训练，可单独重新生成图表页面：

```powershell
python rflysim.com/tools/render_motor_price_charts.py --run output/motor-price-regression-20261102
```

页面直接嵌入原预测记录和测试记录，无外部脚本或网络依赖。模板位于 `tools/templates/motor_price_predictions.html`。更新图表不会改变数据库、模型、预测金额或测试指标。

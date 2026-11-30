"""Train, evaluate and export motor price estimates without changing sale prices.

Example:
  python tools/train_motor_price_regression.py --input ../output/motor-price-crawler-20261023/motor-all-after.json --output ../output/motor-price-regression
Use --database instead of --input for a fresh, read-only MySQL snapshot.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone, timedelta
import hashlib
import json
import math
from pathlib import Path
import platform

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, cross_val_predict, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from motor_price_crawler import Database, canonical, money
from run_strict_motor_price_task import strict_verified_price

NUMERIC = ["KV", "resistance", "IO", "UO", "weight", "poles", "length", "OutDiameter",
           "max_current_a", "max_power_w", "minV", "maxV", "volume_mm3"]
CATEGORICAL = ["brand", "limit_unit"]
FEATURES = NUMERIC + CATEGORICAL
SEED = 42


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")


def positive_number(value):
    try:
        number = float(value)
        return number if math.isfinite(number) and number > 0 else np.nan
    except (ValueError, TypeError):
        return np.nan


def features(rows):
    """Allowlist only physical parameters and brand; no price/source/ID/model text."""
    result = []
    for row in rows:
        item = {key: positive_number(row.get(key)) for key in NUMERIC}
        unit = str(row.get("sign") or "").strip().upper()
        item.update(brand=str(row.get("brand") or "UNKNOWN").strip(), limit_unit=unit or "UNKNOWN",
                    max_current_a=positive_number(row.get("Immax")) if unit == "A" else np.nan,
                    max_power_w=positive_number(row.get("Immax")) if unit == "W" else np.nan)
        item["volume_mm3"] = math.pi / 4 * item["OutDiameter"] ** 2 * item["length"]
        result.append(item)
    return pd.DataFrame(result, columns=FEATURES)


def model_group(row):
    # Only remove KV. Generation, winding and gearbox remain distinct.
    return str(row.get("brand") or "").strip().casefold() + "|" + canonical(row.get("type") or "")


def split_groups(groups, seed=SEED):
    """Choose the closest 80:20 row ratio WITHOUT consulting prices or scores."""
    groups = np.asarray(groups)
    target = math.ceil(len(groups) * .2)
    splits = GroupShuffleSplit(n_splits=256, test_size=.2, random_state=seed)
    train, test = min(splits.split(np.zeros(len(groups)), groups=groups),
                      key=lambda pair: abs(len(pair[1]) - target))
    assert not set(groups[train]) & set(groups[test])
    return train, test


def pipeline(estimator):
    numeric = Pipeline([("missing", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)),
                        ("scale", StandardScaler())])
    prep = ColumnTransformer([("numeric", numeric, NUMERIC),
                              ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL)])
    return Pipeline([("parameters", prep), ("regression", TransformedTargetRegressor(
        regressor=estimator, func=np.log1p, inverse_func=np.expm1))])


def candidates(seed):
    return {
        "ridge_log_alpha10": pipeline(Ridge(alpha=10)),
        "ridge_log_alpha100": pipeline(Ridge(alpha=100)),
        "random_forest_log_leaf1": pipeline(RandomForestRegressor(n_estimators=300, min_samples_leaf=1, max_features=.8, random_state=seed, n_jobs=2)),
        "random_forest_log_leaf3": pipeline(RandomForestRegressor(n_estimators=300, min_samples_leaf=3, max_features=.8, random_state=seed, n_jobs=2)),
        "extra_trees_log_leaf1": pipeline(ExtraTreesRegressor(n_estimators=400, min_samples_leaf=1, max_features=1., random_state=seed, n_jobs=2)),
        "extra_trees_log_leaf2": pipeline(ExtraTreesRegressor(n_estimators=400, min_samples_leaf=2, max_features=1., random_state=seed, n_jobs=2)),
        "hist_gradient_boosting_log": pipeline(HistGradientBoostingRegressor(max_iter=250, max_leaf_nodes=15, l2_regularization=5, random_state=seed)),
    }


def metrics(actual, predicted):
    actual, predicted = np.asarray(actual), np.maximum(0, np.asarray(predicted))
    relative = np.abs(actual - predicted) / actual
    return dict(n=len(actual), mae_cny=float(mean_absolute_error(actual, predicted)),
                rmse_cny=float(np.sqrt(mean_squared_error(actual, predicted))),
                r2=float(r2_score(actual, predicted)) if len(actual) > 1 else None,
                mape_pct=float(relative.mean() * 100), median_ape_pct=float(np.median(relative) * 100),
                within_20_pct=float(np.mean(relative <= .2) * 100),
                within_30_pct=float(np.mean(relative <= .3) * 100))


def evaluate_brands(rows, actual, predicted):
    result = []
    for brand in sorted({r["brand"] for r in rows}):
        idx = [i for i, row in enumerate(rows) if row["brand"] == brand]
        result.append(dict(brand=brand, **metrics(np.asarray(actual)[idx], np.asarray(predicted)[idx])))
    return result


def create_figure(root, actual, predicted):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), constrained_layout=True)
    lo, hi = min(min(actual), min(predicted)), max(max(actual), max(predicted))
    axes[0].scatter(actual, predicted, s=22, alpha=.65, color="#187a9a")
    axes[0].plot([lo, hi], [lo, hi], "--", color="#d66b3a")
    axes[0].set(xscale="log", yscale="log", xlabel="Verified price (CNY)", ylabel="Predicted price (CNY)", title="Untouched 20% test set")
    axes[1].hist((predicted / actual - 1) * 100, bins=30, color="#187a9a", edgecolor="white")
    axes[1].axvline(0, color="#d66b3a", linestyle="--")
    axes[1].set(xlabel="Signed relative error (%)", ylabel="Motor rows", title="Test prediction errors")
    fig.savefig(root / "test-evaluation.png", dpi=170)
    plt.close(fig)


def create_reports(root, result, estimates):
    m, b = result["test_metrics"], result["baseline_test_metrics"]
    lines = ["# 电机价格回归预测报告", "", f"生成时间：{result['generated_at']}", "",
             f"输入：`{result['input']}`；SHA256：`{result['input_sha256']}`。",
             f"总计 {result['total_rows']} 条；有原始正价格 {result['raw_priced_rows']} 条，其中 {result['excluded_priced_rows']} 条待核报价未用于训练。",
             f"已核实样本 {result['verified_rows']} 条，{result['model_groups']} 个品牌/完整型号组。",
             f"训练 {result['train_rows']} 条（{result['train_rows']/result['verified_rows']:.2%}），测试 {result['test_rows']} 条（{result['test_rows']/result['verified_rows']:.2%}）。固定随机种子 {result['seed']}。", "",
             "## 算法与防泄漏", "",
             "输入为品牌、KV、电阻、空载电流/电压、重量、磁极数、尺寸及限制参数。Immax 按 sign 分为 A 电流和 W 功率，避免混用单位；零值/无效数值作缺失处理。minV/maxV 保留数据库原始数值语义，未擅自转换为伏特。",
             "预处理仅在训练折内拟合：中位数补缺、缺失标记、数值标准化和品牌独热编码。价格取 log(1+价格)，回归后用 expm1 还原人民币。价格、来源、编号、型号文本不作为输入。",
             "按品牌+完整型号分组，忽略 KV；同型号不同 KV 不跨训练/测试集。256 个固定随机分组切分中仅按样本数量选择最接近 80/20 的一个，不查看价格或模型分数。",
             f"在 80% 训练集内部做 {result['cv_folds']} 折 GroupKFold，按平均人民币 MAE 选择模型：**{result['selected_model']}**。20% 测试集只用于最后评估。", "",
             "| 模型 | 训练集交叉验证 MAE（元） |", "|---|---:|"]
    lines += [f"| {q['model']} | {q['cv_mae_cny']:.2f} ± {q['cv_mae_std_cny']:.2f} |" for q in result["comparison"]]
    lines += ["", "## 独立测试结果", "", "| 指标 | 结果 |", "|---|---:|",
              f"| MAE：平均绝对误差 | {m['mae_cny']:.2f} 元 |", f"| RMSE：均方根误差 | {m['rmse_cny']:.2f} 元 |",
              f"| R² | {m['r2']:.4f} |", f"| MAPE：平均相对误差 | {m['mape_pct']:.2f}% |",
              f"| 相对误差中位数 | {m['median_ape_pct']:.2f}% |", f"| 误差不超过 20% | {m['within_20_pct']:.2f}% |",
              f"| 误差不超过 30% | {m['within_30_pct']:.2f}% |", f"| 训练集价格中位数基线 MAE | {b['mae_cny']:.2f} 元 |", "",
              "![独立测试集评估](test-evaluation.png)", "", "## 缺价电机预测", "",
              f"已为 **{len(estimates)} 条**原始缺价电机生成独立预测记录。模型评估完成后，选定结构用全部核实样本重训，再生成这些预测；测试指标属于保留的 80% 训练模型，不属于重训模型。",
              "`missing-price-predictions.json` 提供预测价、参考区间、品牌训练样本量、缺失比例和分布外风险。`predictions.html` 可按品牌/型号搜索。",
              f"训练集分组 OOF 对数绝对残差的 90% 分位数为 {result['interval_log_radius']:.4f}；参考区间由该残差尺度生成，属于经验误差范围，不具有逐品牌或新品牌的 90% 覆盖保证。",
              f"该区间在独立测试集上的实际覆盖率为 {result['interval_test_coverage_pct']:.2f}%；区间宽度没有使用测试集调整。",
              f"{result['unknown_brand_predictions']} 条来自训练数据未覆盖的品牌；{result['risk_counts'].get('high', 0)} 条标记较高风险。未知品牌或超出训练参数范围时，误差可能显著高于测试集。",
              "已核实数据品牌分布不均且来自不同日期、货币和商家，预测的是现有报价数据的人民币价格水平，不是实时成交价、库存或下架判断。",
              "预测价使用 `predicted_price_cny` 独立字段，标记 `price_kind=predicted`、`is_verified=false`。原数据库售价及参数未写入，真实价格覆盖率不因此增加；原性价比选型的真实售价要求继续有效。", "",
              "## 产物", "", "- `model-evaluation.joblib`：仅 80% 训练集拟合的评估模型。",
              "- `model-production.joblib`：全部核实样本重训的预测模型；加载时需本工具目录和相同依赖版本。",
              "- `split-manifest.json`：完整训练/测试编号与型号组；`test-predictions.json`：逐样本测试误差。",
              "- `metrics.json`、`training-snapshot.json`、`feature-importance.json`：指标、原始快照与独立测试集参数扰动重要性。", ""]
    (root / "训练与预测报告.md").write_text("\n".join(lines), encoding="utf-8")
    from render_motor_price_charts import render_price_charts
    render_price_charts(root, result, estimates)


def run(args):
    root = Path(args.output).resolve()
    # Each training run is reviewable and immutable; avoid overwriting older results.
    root.mkdir(parents=True, exist_ok=False)
    if args.database:
        _, rows = Database().rows()
        source = "read-only MySQL motor snapshot"
    else:
        source = str(Path(args.input).resolve())
        rows = json.loads(Path(args.input).read_text(encoding="utf-8-sig"))
    if len({r['num'] for r in rows}) != len(rows):
        raise ValueError("Duplicate motor IDs")
    write_json(root / "training-snapshot.json", rows)
    snapshot_sha = hashlib.sha256((root / "training-snapshot.json").read_bytes()).hexdigest()
    verified = [r for r in rows if strict_verified_price(r)]
    excluded = [dict(motor_num=r["num"], brand=r["brand"], model=r["type"], price_cny=r["price_cny"])
                for r in rows if money(r.get("price_cny")) and not strict_verified_price(r)]
    write_json(root / "excluded-labels.json", excluded)
    write_json(root / "training-labels.json", [
        {key: r.get(key) for key in ["num", "brand", "type", "price_cny", "price_source_name",
                                    "price_source_url", "price_checked_at", "price_match_status"]}
        for r in verified])
    if len(verified) < 30:
        raise ValueError("Need at least 30 verified price rows")
    X = features(verified)
    y = np.asarray([float(r["price_cny"]) for r in verified])
    groups = np.asarray([model_group(r) for r in verified])
    train, test = split_groups(groups, args.seed)
    X_train, y_train = X.iloc[train], y[train]
    train_groups = groups[train]
    cv_folds = min(5, len(set(train_groups)))
    cv = GroupKFold(n_splits=cv_folds)
    models = candidates(args.seed)
    comparison = []
    for name, estimator in models.items():
        scores = cross_validate(estimator, X_train, y_train, groups=train_groups, cv=cv,
                                scoring="neg_mean_absolute_error", n_jobs=1, error_score="raise")
        mae = -scores["test_score"]
        comparison.append(dict(model=name, cv_mae_cny=float(mae.mean()), cv_mae_std_cny=float(mae.std()),
                               fold_mae_cny=mae.tolist()))
        print(json.dumps(comparison[-1]), flush=True)
    comparison.sort(key=lambda q: q["cv_mae_cny"])
    name = comparison[0]["model"]
    evaluation = clone(models[name]).fit(X_train, y_train)
    predicted = np.maximum(0, evaluation.predict(X.iloc[test]))
    baseline = DummyRegressor(strategy="median").fit(X_train, y_train).predict(X.iloc[test])
    # OOF residual scale uses ONLY the 80% training partition, never held-out labels.
    oof = np.maximum(0, cross_val_predict(clone(models[name]), X_train, y_train,
                                       groups=train_groups, cv=cv, n_jobs=1))
    radius = float(np.quantile(np.abs(np.log1p(y_train) - np.log1p(oof)), .9))
    interval_low = np.maximum(0, np.expm1(np.log1p(predicted) - radius))
    interval_high = np.expm1(np.log1p(predicted) + radius)
    test_rows = [verified[i] for i in test]
    importance = permutation_importance(evaluation, X.iloc[test], y[test], scoring="neg_mean_absolute_error",
                                       n_repeats=5, random_state=args.seed, n_jobs=1)
    write_json(root / "feature-importance.json", sorted([
        dict(feature=col, mae_increase_cny=float(avg), std_cny=float(std))
        for col, avg, std in zip(FEATURES, importance.importances_mean, importance.importances_std)
    ], key=lambda r: r["mae_increase_cny"], reverse=True))
    joblib.dump(evaluation, root / "model-evaluation.joblib", compress=3)
    production = clone(models[name]).fit(X, y)
    joblib.dump(production, root / "model-production.joblib", compress=3)
    missing = [r for r in rows if not money(r.get("price_cny"))]
    X_missing = features(missing)
    estimates = []
    counts = Counter(r["brand"] for r in verified)
    ranges = {col: (X[col].min(), X[col].max()) for col in NUMERIC}
    values = np.maximum(.01, production.predict(X_missing)) if missing else []
    for i, (row, value) in enumerate(zip(missing, values)):
        feature = X_missing.iloc[i]
        # Completeness uses original fields, not mutually exclusive A/W/volume derivatives.
        originals = ["KV", "resistance", "IO", "UO", "weight", "poles", "length", "OutDiameter", "minV", "maxV"]
        missing_fraction = float(feature[originals].isna().mean())
        outside = [col for col in NUMERIC if pd.notna(feature[col]) and pd.notna(ranges[col][0])
                   and not ranges[col][0] <= feature[col] <= ranges[col][1]]
        flags = []
        if counts[row["brand"]] == 0: flags.append("unknown_brand")
        elif counts[row["brand"]] < 10: flags.append("few_brand_samples")
        if outside: flags.append("outside_parameter_range")
        if missing_fraction > .5: flags.append("sparse_parameters")
        estimates.append(dict(motor_num=row["num"], brand=row["brand"], model=row["type"], KV=row.get("KV"),
                              predicted_price_cny=round(float(value), 2),
                              reference_lower_cny=round(max(.01, float(np.expm1(np.log1p(value) - radius))), 2),
                              reference_upper_cny=round(float(np.expm1(np.log1p(value) + radius)), 2),
                              price_kind="predicted", is_verified=False, currency="CNY", model_name=name,
                              brand_training_rows=counts[row["brand"]], parameter_missing_fraction=missing_fraction,
                              out_of_range_features=outside, risk_flags=flags, risk_level="high" if flags else "standard"))
    result = dict(generated_at=datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds"),
                  input=source, input_sha256=snapshot_sha, python=platform.python_version(), sklearn=sklearn.__version__,
                  total_rows=len(rows), raw_priced_rows=sum(bool(money(r.get("price_cny"))) for r in rows),
                  verified_rows=len(verified), excluded_priced_rows=len(excluded), model_groups=len(set(groups)),
                  train_rows=len(train), test_rows=len(test), train_groups=len(set(groups[train])),
                  test_groups=len(set(groups[test])), overlapping_groups=0, seed=args.seed, cv_folds=cv_folds,
                  selection_metric="training-only grouped cross-validation MAE (CNY)", selected_model=name,
                  comparison=comparison, test_metrics=metrics(y[test], predicted), baseline_test_metrics=metrics(y[test], baseline),
                  test_metrics_by_brand=evaluate_brands(test_rows, y[test], predicted),
                  interval_log_radius=radius, interval_test_coverage_pct=float(np.mean((y[test] >= interval_low) & (y[test] <= interval_high)) * 100),
                  prediction_count=len(estimates), unknown_brand_predictions=sum("unknown_brand" in r["risk_flags"] for r in estimates),
                  risk_counts=dict(Counter(r["risk_level"] for r in estimates)), features=FEATURES,
                  numeric_feature_missing_fraction={col: float(X[col].isna().mean()) for col in NUMERIC},
                  verified_brand_counts=dict(counts), database_mutated=False,
                  production_fit_rows=len(verified), test_metrics_apply_to="model-evaluation.joblib only")
    manifest = {part: [dict(motor_num=verified[i]["num"], group=groups[i]) for i in ids]
                for part, ids in (("train", train), ("test", test))}
    write_json(root / "split-manifest.json", manifest)
    write_json(root / "test-predictions.json", [dict(motor_num=row["num"], brand=row["brand"], model=row["type"],
               actual_price_cny=float(actual), predicted_price_cny=round(float(pred), 2),
               absolute_error_cny=round(abs(float(actual - pred)), 2), relative_error_pct=round(abs(float(actual - pred)) / actual * 100, 2))
               for row, actual, pred in zip(test_rows, y[test], predicted)])
    write_json(root / "missing-price-predictions.json", estimates)
    write_json(root / "metrics.json", result)
    create_figure(root, y[test], predicted)
    create_reports(root, result, estimates)
    print(json.dumps({k: result[k] for k in ["verified_rows", "train_rows", "test_rows", "selected_model", "test_metrics", "prediction_count"]}, ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", help="Motor table JSON snapshot")
    source.add_argument("--database", action="store_true", help="Read a fresh MySQL snapshot")
    parser.add_argument("--output", required=True, help="New directory for this experiment")
    parser.add_argument("--seed", type=int, default=SEED)
    run(parser.parse_args())


if __name__ == "__main__":
    main()

"""Predict display-only prices for selection models absent from the motor catalog."""
import argparse
from collections import Counter
from datetime import datetime, timezone, timedelta
import hashlib
import json
import math
from pathlib import Path

import joblib
import numpy as np

from motor_price_crawler import Database
from train_motor_price_regression import features


def key(brand, model):
    return brand.strip().lower(), model.replace('*', '').strip().lower()


def run(args):
    db = Database()
    catalog_lines = db.query(
        # MaxCurrent is varchar; without +0 MAX() compares text ('9.8' > '16.2').
        'SELECT MotorBrand,MotorModel,MIN(MotorKV),MAX(MaxCurrent+0) '
        'FROM remodel_uavprop10k_test GROUP BY MotorBrand,MotorModel '
        'ORDER BY MotorBrand,MotorModel'
    )
    catalog = [line.split('\t') for line in catalog_lines]
    motor_keys = {key(*line.split('\t')) for line in db.query('SELECT DISTINCT brand,`type` FROM motor')}
    absent = [row for row in catalog if key(row[0], row[1]) not in motor_keys]

    run_dir = Path(args.run)
    metrics = json.loads((run_dir / 'metrics.json').read_text(encoding='utf-8'))
    model_path = run_dir / 'model-production.joblib'
    model = joblib.load(model_path)
    inputs = [dict(brand=brand, type=model_name, KV=kv, Immax=amps, sign='A')
              for brand, model_name, kv, amps in absent]
    values = np.maximum(.01, model.predict(features(inputs)))
    radius = float(metrics['interval_log_radius'])
    counts = Counter(metrics['verified_brand_counts'])
    predictions = []
    for (brand, model_name, kv, amps), value in zip(absent, values):
        predictions.append(dict(
            brand=brand, model=model_name, motor_kv=float(kv),
            max_test_current_a=float(amps),
            unit_price_cny=round(float(value), 2),
            reference_lower_cny=round(max(.01, math.expm1(math.log1p(value) - radius)), 2),
            reference_upper_cny=round(math.expm1(math.log1p(value) + radius), 2),
            risk_level='high',
            risk_flags=['catalog_model_absent', 'sparse_parameters', 'tested_current_proxy'],
            brand_training_rows=int(counts[brand]), model_name=metrics['selected_model'],
            price_kind='predicted', is_verified=False,
        ))
    payload = dict(
        generated_at=datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds'),
        model_run=run_dir.name,
        model_sha256=hashlib.sha256(model_path.read_bytes()).hexdigest(),
        source_table='remodel_uavprop10k_test',
        source_sha256=hashlib.sha256('\n'.join(catalog_lines).encode('utf-8')).hexdigest(),
        feature_scope='brand, motor KV, and maximum tested current; other motor specifications missing',
        predictions=predictions,
    )
    Path(args.output).write_text(json.dumps(payload, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(json.dumps(dict(predictions=len(predictions), output=args.output)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    parser.add_argument('--output', required=True)
    run(parser.parse_args())

"""Import explicit prediction records into a separate table; never update motor."""
import argparse
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import hashlib
import json
from pathlib import Path

from motor_price_crawler import Database, PRICE_COLS, dump, money, price_write_lock


SCHEMA = """CREATE TABLE IF NOT EXISTS motor_price_prediction (
 motor_num INT UNSIGNED NOT NULL PRIMARY KEY,
 brand VARCHAR(120) NOT NULL, model VARCHAR(255) NOT NULL,
 predicted_price_cny DECIMAL(12,2) NOT NULL,
 reference_lower_cny DECIMAL(12,2) NOT NULL, reference_upper_cny DECIMAL(12,2) NOT NULL,
 risk_level VARCHAR(16) NOT NULL, risk_flags TEXT NOT NULL,
 brand_training_rows INT UNSIGNED NOT NULL, parameter_missing_fraction DECIMAL(5,4) NOT NULL,
 out_of_range_features TEXT NOT NULL, model_name VARCHAR(120) NOT NULL,
 model_run VARCHAR(100) NOT NULL, model_generated_at DATETIME NOT NULL,
 artifact_sha256 CHAR(64) NOT NULL, imported_at DATETIME NOT NULL,
 KEY brand_model (brand, model(160))
) ENGINE=InnoDB DEFAULT CHARSET=utf8;"""


def sql(value):
    return 'NULL' if value is None else "'" + str(value).replace('\\', '\\\\').replace("'", "''") + "'"


def prediction_rows(db):
    cols = [r.split('\t')[0] for r in db.query('SHOW COLUMNS FROM motor_price_prediction;')]
    return [dict(zip(cols, [None if v == 'NULL' else v for v in r.split('\t')]))
            for r in db.query('SELECT * FROM motor_price_prediction ORDER BY motor_num;')]


def run(args):
    source = Path(args.predictions).resolve()
    entries = json.loads(source.read_text(encoding='utf-8'))
    training = {r['num']: r for r in json.loads((source.parent / 'training-snapshot.json').read_text(encoding='utf-8'))}
    metrics = json.loads((source.parent / 'metrics.json').read_text(encoding='utf-8'))
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if len({r['motor_num'] for r in entries}) != len(entries):
        raise ValueError('Duplicate motor IDs')
    for q in entries:
        assert q['price_kind'] == 'predicted' and q['is_verified'] is False and q['currency'] == 'CNY'
        assert money(q['predicted_price_cny']) and Decimal(str(q['reference_lower_cny'])) <= Decimal(str(q['predicted_price_cny'])) <= Decimal(str(q['reference_upper_cny']))
        assert q['risk_level'] in ('high', 'standard')
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    db = Database()
    with price_write_lock():
        cols, before = db.rows()
        index = {r['num']: r for r in before}
        dump(output / 'motor-all-before.json', before)
        pending, skipped = [], []
        for q in entries:
            r = index.get(q['motor_num'])
            if not r or money(r.get('price_cny')):
                skipped.append(dict(motor_num=q['motor_num'], reason='missing record or real price now present'))
                continue
            origin = training[q['motor_num']]
            if any(r[c] != origin[c] for c in cols if c not in PRICE_COLS):
                skipped.append(dict(motor_num=q['motor_num'], reason='motor parameters changed since prediction'))
                continue
            assert r['brand'] == q['brand'] and r['type'] == q['model']
            pending.append(q)
        dump(output / 'planned-predictions.json', pending)
        dump(output / 'skipped.json', skipped)
        if not args.apply:
            print(json.dumps(dict(planned=len(pending), skipped=len(skipped), applied=False)))
            return
        # This migration only adds a separate prediction table.
        db.query(SCHEMA)
        previous = prediction_rows(db)
        dump(output / 'prediction-table-before.json', previous)
        old = {r['motor_num']: r for r in previous}
        stamp = datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
        generated = datetime.fromisoformat(metrics['generated_at']).strftime('%Y-%m-%d %H:%M:%S')
        statements = ['SET time_zone="+08:00";', 'LOCK TABLES motor READ, motor_price_prediction WRITE;']
        applied = []
        for q in pending:
            if q['motor_num'] in old:
                skipped.append(dict(motor_num=q['motor_num'], reason='prediction already exists; preserved'))
                continue
            r = index[q['motor_num']]
            values = [q['motor_num'], q['brand'], q['model'], q['predicted_price_cny'],
                      q['reference_lower_cny'], q['reference_upper_cny'], q['risk_level'],
                      json.dumps(q['risk_flags'], ensure_ascii=False), q['brand_training_rows'],
                      q['parameter_missing_fraction'], json.dumps(q['out_of_range_features']), q['model_name'],
                      source.parent.name, generated, digest, stamp]
            guard = ' AND '.join('`' + c + '` <=> ' + sql(r[c]) for c in cols)
            statements += ['INSERT INTO motor_price_prediction SELECT ' + ','.join(sql(v) for v in values)
                           + ' FROM motor WHERE ' + guard + ';', 'SELECT ROW_COUNT();']
            applied.append(q)
        statements.append('UNLOCK TABLES;')
        text = '\n'.join(statements)
        (output / 'apply.sql').write_text(text, encoding='utf-8')
        rollback = 'USE `' + db.name + '`;\nDELETE FROM motor_price_prediction WHERE artifact_sha256=' + sql(digest) + ' AND imported_at=' + sql(stamp) + ';\n'
        (output / 'rollback-predictions.sql').write_text(rollback, encoding='utf-8')
        result = db.query(text)
        assert len(result) == len(applied) and all(r == '1' for r in result), 'Import guard rejected rows; inspect apply.sql'
        after = prediction_rows(db)
        readback = {r['motor_num']: r for r in after}
        for q in applied:
            r = readback[q['motor_num']]
            assert Decimal(r['predicted_price_cny']) == Decimal(str(q['predicted_price_cny']))
            assert Decimal(r['reference_lower_cny']) == Decimal(str(q['reference_lower_cny']))
            assert Decimal(r['reference_upper_cny']) == Decimal(str(q['reference_upper_cny']))
            assert r['brand'] == q['brand'] and r['model'] == q['model'] and r['artifact_sha256'] == digest
            assert json.loads(r['risk_flags']) == q['risk_flags'] and r['risk_level'] == q['risk_level']
        _, motor_after = db.rows()
        assert before == motor_after, 'Motor table changed during import; compare snapshots'
        dump(output / 'prediction-table-readback.json', after)
        dump(output / 'motor-all-after.json', motor_after)
        dump(output / 'skipped.json', skipped)
        summary = dict(imported_at=stamp, imported=len(applied), total_predictions=len(after), skipped=len(skipped),
                       motor_rows=len(before), motor_table_unchanged=True, real_priced_rows=sum(bool(money(r['price_cny'])) for r in before),
                       model_run=source.parent.name, artifact_sha256=digest)
        dump(output / 'import-summary.json', summary)
        print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--predictions', required=True)
    p.add_argument('--output', required=True)
    p.add_argument('--apply', action='store_true')
    run(p.parse_args())

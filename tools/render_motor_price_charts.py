"""Regenerate the self-contained chart viewer from an existing regression run."""
import argparse
import json
from pathlib import Path


def render_price_charts(root, metrics, estimates):
    root = Path(root)
    tests_path = root / 'test-predictions.json'
    tests = json.loads(tests_path.read_text(encoding='utf-8')) if tests_path.exists() else []
    columns = ['motor_num', 'brand', 'model', 'predicted_price_cny', 'reference_lower_cny',
               'reference_upper_cny', 'brand_training_rows', 'risk_flags', 'risk_level']
    payload = dict(predictions=[[row[k] for k in columns] for row in estimates], tests=tests,
                   metrics={k: metrics[k] for k in ['selected_model', 'train_rows', 'test_rows',
                                                   'generated_at', 'test_metrics']})
    # Escape data once before embedding; catalog strings can never close the script.
    encoded = json.dumps(payload, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    encoded = encoded.replace('&', '\\u0026').replace('<', '\\u003c').replace('>', '\\u003e')
    template = Path(__file__).with_name('templates') / 'motor_price_predictions.html'
    page = template.read_text(encoding='utf-8').replace('__PREDICTION_PAYLOAD__', encoded)
    (root / 'predictions.html').write_text(page, encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True, help='Existing regression output directory')
    args = parser.parse_args()
    run = Path(args.run)
    render_price_charts(run, json.loads((run / 'metrics.json').read_text(encoding='utf-8')),
                        json.loads((run / 'missing-price-predictions.json').read_text(encoding='utf-8')))
    print('Updated chart viewer:', run / 'predictions.html')

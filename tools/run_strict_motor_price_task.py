"""Run automation 70 with its complete-model policy, preserving shared imports.

Usage: python run_strict_motor_price_task.py crawler|tmotor|dealers|audit [args]
The shared catalog can contain separately approved reference prices. This task
counts only its independently audited prices; it never deletes those records.
"""
import importlib
import sys
import motor_price_crawler as crawler


def strict_verified_price(row):
    return (bool(crawler.money(row.get('price_cny')))
            and '代次差异' not in (row.get('price_source_name') or '')
            and not crawler.price_review_reason(row))


def main():
    targets = {'crawler': 'motor_price_crawler', 'tmotor': 'tmotor_focus',
               'dealers': 'crawl_additional_motor_dealers', 'audit': 'audit_motor_price_crawl'}
    if len(sys.argv) < 2 or sys.argv[1] not in targets:
        raise SystemExit(__doc__)
    target = targets[sys.argv[1]]
    sys.argv = [target + '.py'] + sys.argv[2:]
    # Importers receive this task's policy without editing shared approval logic.
    crawler.verified_price = strict_verified_price
    importlib.import_module(target).main()


if __name__ == '__main__':
    main()

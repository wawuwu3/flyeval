"""Discover motor quotes with the documented DeepSeek Search/Fetch JSON APIs.

Search results and fetched Markdown are review evidence, never database prices.
"""
from __future__ import annotations

import argparse
from contextlib import closing
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import sqlite3
import time
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

from motor_price_crawler import Database, canonical, dump, money, now

ROOT = Path(__file__).resolve().parents[2] / 'output/motor-price-crawler-20261023'
API_ROOT = 'https://api.deepseek.com/v1/tools/'


class SearchError(RuntimeError):
    pass


def api_key(key_file=None):
    value = os.getenv('DEEPSEEK_API_KEY', '').strip()
    if not value and key_file:
        text = Path(key_file).read_text(encoding='utf-8-sig').strip()
        match = re.search(r'^\s*DEEPSEEK_API_KEY\s*=\s*(.*?)\s*$', text, re.M)
        value = match[1].strip().strip('\"\'') if match else text
    if not value and os.name == 'nt':
        # Read this explicitly named environment variable only, without logging it.
        import winreg
        locations = [(winreg.HKEY_CURRENT_USER, 'Environment'),
                     (winreg.HKEY_LOCAL_MACHINE, r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment')]
        for hive, path in locations:
            try:
                with winreg.OpenKey(hive, path) as key:
                    value = str(winreg.QueryValueEx(key, 'DEEPSEEK_API_KEY')[0]).strip()
            except OSError:
                continue
            if value:
                break
    if not value or '\n' in value or '\r' in value:
        raise SearchError('未配置有效的 DEEPSEEK_API_KEY；可先用 --plan-only 生成查询队列。')
    return value


def public_url(url):
    p = urlparse(url)
    if p.scheme not in ('http', 'https') or not p.hostname or p.username or p.password:
        return False
    host = p.hostname.lower()
    if host == 'localhost' or host.endswith(('.localhost', '.local')):
        return False
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        return True


class DeepSeekSearch:
    def __init__(self, key, output, session=None):
        self.session = session or requests.Session()
        self.headers = {'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'}
        self.output = Path(output) / 'evidence'
        self.output.mkdir(parents=True, exist_ok=True)

    def post(self, endpoint, payload):
        if endpoint not in ('search', 'fetch'):
            raise ValueError('Unsupported endpoint')
        for attempt in range(3):
            try:
                response = self.session.post(API_ROOT + endpoint, headers=self.headers,
                                             json=payload, timeout=(10, 60), allow_redirects=False)
            except requests.RequestException:
                if attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                raise SearchError('DeepSeek 网络请求失败；未写入数据库。') from None
            if response.status_code == 200:
                try:
                    result = response.json()
                except ValueError:
                    raise SearchError('DeepSeek 返回的内容不是有效 JSON。') from None
                if not isinstance(result, dict):
                    raise SearchError('DeepSeek 返回的 JSON 结构不正确。')
                body = response.content
                digest = hashlib.sha256(body).hexdigest()
                filename = self.output / (endpoint + '-' + digest + '.json')
                if not filename.exists():
                    filename.write_bytes(body)
                dump(filename.with_suffix('.meta.json'), dict(
                    endpoint=API_ROOT + endpoint, request=payload,
                    retrieved_at=now(), sha256=digest))
                return result, str(filename)
            status = response.status_code
            if (status in (408, 429) or 500 <= status <= 599) and attempt < 2:
                time.sleep(2 ** attempt)
                continue
            messages = {401: 'DeepSeek API Key 无效或没有接口权限。',
                        402: 'DeepSeek 余额不足，停止调用。',
                        403: 'DeepSeek 拒绝此次请求，未绕过限制。',
                        404: 'DeepSeek 未能获取该页面的有效正文。',
                        429: 'DeepSeek 接口限流，已停止本批调用。'}
            # Do not print response bodies or request headers containing secrets.
            raise SearchError(messages.get(status, f'DeepSeek 请求失败，HTTP {status}。'))

    def search(self, query, count=10):
        if not query.strip() or len(query) > 128 or not 1 <= count <= 50:
            raise ValueError('query 必须为 1–128 字符，count 必须为 1–50')
        data, file = self.post('search', dict(query=query, count=count, need_content=True))
        if not isinstance(data.get('results'), list):
            raise SearchError('Search 响应缺少 results 数组。')
        return data['results'], file

    def fetch(self, url):
        if not public_url(url) or len(url) > 8192:
            raise ValueError('Invalid Fetch URL')
        data, file = self.post('fetch', dict(url=url))
        if not isinstance(data.get('content'), str) or not data['content'].strip():
            raise SearchError('Fetch 未返回可用正文。')
        return data, file


def model_name(value):
    value = re.sub(r'\bKV\s*[:=]?\s*\d+(?:\.\d+)?|(?<![A-Z0-9])\d+(?:\.\d+)?\s*KV\b',
                   ' ', value, flags=re.I)
    return re.sub(r'\s+', ' ', value.replace('*', ' ')).strip()


def make_plan(rows, brand):
    models = {}
    for row in rows:
        if row['brand'] != brand or money(row['price_cny']):
            continue
        model = model_name(row['type'])
        key = canonical(model)
        item = models.setdefault(key, dict(brand=brand, model=model, motor_nums=[]))
        item['motor_nums'].append(row['num'])
    result = []
    for item in models.values():
        query = f'{brand} "{item["model"]}" 电机 价格 site:taobao.com OR site:tmall.com'
        if len(query) > 128:
            query = f'{brand} "{item["model"]}" 电机 价格'
        if len(query) <= 128:
            result.append(dict(item, query=query))
    return result


def fetch_permission(url, root, session, robots_cache):
    """Do not use a different fetch provider to bypass an existing domain pause."""
    host = urlparse(url).hostname or ''
    if not public_url(url):
        return False, 'invalid_url'
    if host.endswith('.taobao.com') or host.endswith('.tmall.com') or host in ('taobao.com', 'tmall.com'):
        return False, '淘宝/天猫商品需浏览器核实和截图；不通过 Fetch 绕过登录'
    for state in Path(root).rglob('crawl-state.sqlite3'):
        with closing(sqlite3.connect(f'{state.resolve().as_uri()}?mode=ro', uri=True)) as connection:
            if connection.execute('SELECT 1 FROM hosts WHERE host=? AND until_time>?', (host, time.time())).fetchone():
                return False, 'existing_host_cooldown'
    if host not in robots_cache:
        p = urlparse(url)
        robot_url = p._replace(path='/robots.txt', params='', query='', fragment='').geturl()
        try:
            response = session.get(robot_url, timeout=(8, 18))
            if response.status_code not in (200, 404):
                return False, f'robots_http_{response.status_code}'
            robot = RobotFileParser()
            robot.parse(['User-agent: *', 'Allow: /'] if response.status_code == 404 else response.text.splitlines())
            robots_cache[host] = robot
        except requests.RequestException:
            return False, 'robots_unavailable'
    return robots_cache[host].can_fetch('MotorPriceResearch', url), 'robots_policy'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--brand', default='T-MOTOR')
    parser.add_argument('--output', type=Path, default=ROOT / 'deepseek-search')
    parser.add_argument('--key-file', type=Path)
    parser.add_argument('--plan-only', action='store_true')
    parser.add_argument('--max-models', type=int, default=3)
    parser.add_argument('--count', type=int, default=10)
    parser.add_argument('--fetch-limit', type=int, default=0)
    args = parser.parse_args()
    if args.max_models < 1 or not 1 <= args.count <= 50 or args.fetch_limit < 0:
        parser.error('max-models >= 1; count 1..50; fetch-limit >= 0')
    args.output.mkdir(parents=True, exist_ok=True)
    plan = make_plan(Database().rows()[1], args.brand)
    dump(args.output / 'query-plan.json', dict(checked_at=now(), brand=args.brand,
         unpriced_model_count=len(plan), unpriced_rows=sum(len(p['motor_nums']) for p in plan), queries=plan))
    if args.plan_only:
        print(json.dumps(dict(mode='plan_only', models=len(plan), rows=sum(len(p['motor_nums'])for p in plan)), ensure_ascii=False))
        return
    try:
        client = DeepSeekSearch(api_key(args.key_file), args.output)
    except SearchError as error:
        dump(args.output / 'status.json', dict(checked_at=now(), status='needs_api_key', message=str(error), database_updates=0))
        parser.exit(2, str(error) + '\n')
    history_file = args.output / 'search-history.json'
    history = json.loads(history_file.read_text(encoding='utf-8')) if history_file.exists() else []
    completed = {p['query'] for p in history if p.get('status') == 'done'}
    fetched = 0
    robots_cache = {}
    searches = 0
    for item in plan:
        if item['query'] in completed:
            continue
        if searches >= args.max_models:
            break
        try:
            results, evidence = client.search(item['query'], args.count)
            record = dict(item, status='done', retrieved_at=now(), evidence=evidence, results=results, fetched=[])
            history.append(record)
            dump(history_file, history)
            # Fetch remains optional. Neither Markdown nor search summaries write prices.
            for result in results:
                if fetched >= args.fetch_limit:
                    break
                url = result.get('url', '')
                permitted, reason = fetch_permission(url, ROOT, client.session, robots_cache)
                if not permitted:
                    record['fetched'].append(dict(url=url, skipped=reason))
                    continue
                fetched += 1
                try:
                    page, file = client.fetch(url)
                    record['fetched'].append(dict(url=url, title=page.get('title', ''), evidence=file))
                except SearchError as error:
                    record['fetched'].append(dict(url=url, error=str(error)))
                    if '余额不足' in str(error) or 'API Key' in str(error):
                        raise
                time.sleep(1)
            dump(history_file, history)
            searches += 1
            print(json.dumps(dict(model=item['model'], results=len(results), database_updates=0), ensure_ascii=False), flush=True)
            time.sleep(1)
        except SearchError as error:
            dump(history_file, history)
            dump(args.output / 'status.json', dict(checked_at=now(), status='stopped', message=str(error), database_updates=0))
            parser.exit(2, str(error) + '\n')
    dump(args.output / 'status.json', dict(checked_at=now(), status='batch_finished', searches=searches,
         fetch_requests=fetched, database_updates=0, next_step='核对商品型号、当前单只价格与币种，取得网页或截图证据后再走现有备份写库流程'))


if __name__ == '__main__':
    main()

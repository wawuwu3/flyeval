"""Check API contracts, credential handling and exact motor search planning."""
import json
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch

from deepseek_motor_search import DeepSeekSearch, SearchError, make_plan, public_url, fetch_permission


def response(code=200, body=None):
    result = Mock(status_code=code)
    result.json.return_value = body if body is not None else {'results': []}
    result.content = json.dumps(result.json.return_value).encode()
    return result


class SearchTests(unittest.TestCase):
    def test_search_contract_and_evidence_exclude_credential(self):
        with tempfile.TemporaryDirectory() as folder:
            session = Mock()
            session.post.return_value = response(body={'results': [{'title': 'MT2216', 'url': 'https://example.com/motor'}]})
            client = DeepSeekSearch('test-secret-token', folder, session)
            results, evidence = client.search('T-MOTOR "MT2216" 价格', count=5)
            args, kwargs = session.post.call_args
            self.assertEqual(args[0], 'https://api.deepseek.com/v1/tools/search')
            self.assertEqual(kwargs['json'], {'query': 'T-MOTOR "MT2216" 价格', 'count': 5, 'need_content': True})
            self.assertEqual(kwargs['headers']['Authorization'], 'Bearer test-secret-token')
            self.assertFalse(kwargs['allow_redirects'])
            self.assertEqual(results[0]['title'], 'MT2216')
            self.assertTrue(Path(evidence).exists())
            for file in Path(folder).rglob('*.json'):
                self.assertNotIn('test-secret-token', file.read_text())

    def test_fetch_contract(self):
        with tempfile.TemporaryDirectory() as folder:
            session = Mock()
            session.post.return_value = response(body={'title': 'MT2216', 'content': '# MT2216\nPrice 20 USD'})
            page, _ = DeepSeekSearch('test', folder, session).fetch('https://example.com/motor')
            self.assertEqual(session.post.call_args.args[0], 'https://api.deepseek.com/v1/tools/fetch')
            self.assertEqual(session.post.call_args.kwargs['json'], {'url': 'https://example.com/motor'})
            self.assertIn('20 USD', page['content'])

    def test_authentication_failure_is_not_retried(self):
        with tempfile.TemporaryDirectory() as folder:
            session = Mock()
            session.post.return_value = response(401)
            with self.assertRaises(SearchError) as error:
                DeepSeekSearch('test-secret-token', folder, session).search('motor')
            self.assertEqual(session.post.call_count, 1)
            self.assertNotIn('test-secret-token', str(error.exception))

    @patch('deepseek_motor_search.time.sleep')
    def test_transient_rate_limit_has_bounded_retries(self, sleep):
        with tempfile.TemporaryDirectory() as folder:
            session = Mock()
            session.post.side_effect = [response(429), response(503), response()]
            self.assertEqual(DeepSeekSearch('test', folder, session).search('motor')[0], [])
            self.assertEqual(session.post.call_count, 3)
            self.assertEqual(sleep.call_count, 2)

    def test_input_validation_before_network(self):
        with tempfile.TemporaryDirectory() as folder:
            session = Mock()
            client = DeepSeekSearch('test', folder, session)
            for query, count in [('', 5), ('a' * 129, 5), ('motor', 51)]:
                with self.assertRaises(ValueError):
                    client.search(query, count)
            for url in ['file:///motor', 'https://user:password@example.com/', 'http://127.0.0.1/', 'http://localhost/']:
                with self.assertRaises(ValueError):
                    client.fetch(url)
            session.post.assert_not_called()
            self.assertTrue(public_url('https://item.taobao.com/item.htm?id=123'))

    def test_query_plan_ignores_kv_but_preserves_version_and_winding(self):
        rows = [dict(num=str(i), brand='T-MOTOR', type=model, price_cny=None)
                for i, model in enumerate(['MT2216 KV800', '*MT2216 KV900', 'MT2216 V2.0 KV900', 'MT2216/12 KV900'])]
        rows += [dict(num='9', brand='T-MOTOR', type='MT2814 KV900', price_cny='100')]
        plan = make_plan(rows, 'T-MOTOR')
        self.assertEqual(len(plan), 3)
        self.assertEqual(plan[0]['motor_nums'], ['0', '1'])
        self.assertEqual([p['model'] for p in plan], ['MT2216', 'MT2216 V2.0', 'MT2216/12'])
        self.assertIn('site:taobao.com OR site:tmall.com', plan[0]['query'])

    def test_fetch_cannot_bypass_known_domain_pause_or_taobao_login(self):
        with tempfile.TemporaryDirectory() as folder:
            state = Path(folder) / 'crawl-state.sqlite3'
            with closing(sqlite3.connect(state)) as connection:
                connection.execute('CREATE TABLE hosts(host TEXT, until_time REAL, reason TEXT)')
                connection.execute('INSERT INTO hosts VALUES(?,?,?)', ('example.com', 9999999999, '403'))
                connection.commit()
            session = Mock()
            allowed, reason = fetch_permission('https://example.com/motor', folder, session, {})
            self.assertFalse(allowed)
            self.assertEqual(reason, 'existing_host_cooldown')
            self.assertFalse(fetch_permission('https://item.taobao.com/item.htm?id=123', folder, session, {})[0])
            session.get.assert_not_called()


if __name__ == '__main__':
    unittest.main()

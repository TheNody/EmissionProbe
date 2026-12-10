import json
import math
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
from functools import partial
from http.server import ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from mvp.calculation import calculate, ValidationError
from mvp.export import xlsx
from mvp.server import Handler
from mvp.storage import Store

DEMO = json.loads((Path(__file__).parents[1] / 'mvp/demo.json').read_text(encoding='utf-8'))


class CalculationTests(unittest.TestCase):
    def test_independent_volume_reference(self):
        r = calculate({**DEMO, 'speeds': [10], 'tips': [4], 'pg': 0, 'dp': 0, 'tg': 20, 'tm': 20})
        # Independent SI area * speed * 60000; literal reference to 10 decimals.
        self.assertAlmostEqual(r['selected']['flow'], 7.5398223686155035, places=10)

    def test_demo_reference(self):
        r = calculate(DEMO)
        self.assertEqual(r['average_speed'], 10)
        self.assertEqual(r['selected']['diameter'], 6)
        self.assertAlmostEqual(r['standard_deviation'], 2)
        self.assertAlmostEqual(r['equivalent_diameter'], .8)
        self.assertAlmostEqual(r['length_ratio'], 7.5)

    def test_ideal_maximum(self):
        r = calculate(DEMO)
        r2 = calculate({**DEMO, 'tips': [r['ideal_max_diameter']]})
        self.assertAlmostEqual(r2['selected']['flow'], 20, places=9)

    def test_rectangular_reference(self):
        r = calculate({**DEMO, 'shape': 'rectangular', 'a': .8, 'b': .6})
        self.assertAlmostEqual(r['equivalent_diameter'], .6857142857142857)
        self.assertAlmostEqual(r['area'], .48)
        self.assertAlmostEqual(r['gas_flow_m3_h'], 17280)

    def test_internal_manual_selection(self):
        r = calculate({**DEMO, 'mode': 'internal', 'selected_tip': 4})
        self.assertEqual(r['selected']['diameter'], 4)

    def test_internal_over_limit_warning(self):
        r = calculate({**DEMO, 'mode': 'internal', 'selected_tip': 8})
        self.assertFalse(r['selected']['suitable'])
        self.assertTrue(r['warnings'])

    def test_no_suitable_tip(self):
        r = calculate({**DEMO, 'tips': [20, 25]})
        self.assertIsNone(r['selected'])
        self.assertTrue(r['warnings'])

    def test_empty_speeds(self):
        with self.assertRaises(ValidationError): calculate({**DEMO, 'speeds': []})

    def test_empty_tips(self):
        with self.assertRaises(ValidationError): calculate({**DEMO, 'tips': []})

    def test_nonfinite_inputs(self):
        for value in [float('nan'), float('inf'), -float('inf'), True, {}, None]:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError): calculate({**DEMO, 'patm': value})

    def test_invalid_geometry(self):
        for value in [0, -1]:
            with self.assertRaises(ValidationError): calculate({**DEMO, 'diameter': value})

    def test_nonpositive_absolute_pressure(self):
        with self.assertRaises(ValidationError): calculate({**DEMO, 'patm': 50000, 'pg': -50000})
        with self.assertRaises(ValidationError): calculate({**DEMO, 'patm': 50000, 'dp': 50000})

    def test_invalid_temperature(self):
        with self.assertRaises(ValidationError): calculate({**DEMO, 'tg': -273.15})

    def test_unknown_selected_tip(self):
        with self.assertRaises(ValidationError): calculate({**DEMO, 'mode': 'internal', 'selected_tip': 7})

    def test_deduplicate_and_sort_tips(self):
        r = calculate({**DEMO, 'tips': [8, 6, 4, 6]})
        self.assertEqual([x['diameter'] for x in r['candidates']], [4, 6, 8])

    def test_short_section_warning(self):
        r = calculate({**DEMO, 'length': 1})
        self.assertTrue(r['warnings'])

    def test_below_standard_velocity_warning(self):
        r = calculate({**DEMO, 'speeds': [2, 3]})
        self.assertTrue(any('4 м/с' in w for w in r['warnings']))


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'history.sqlite3'
        self.store = Store(self.path)

    def tearDown(self): self.tmp.cleanup()

    def test_restart_preserves_snapshot(self):
        record = self.store.save(calculate(DEMO))
        reopened = Store(self.path)
        self.assertEqual(reopened.get(record['id']), record)

    def test_delete_one_preserves_other(self):
        a = self.store.save(calculate(DEMO)); b = self.store.save(calculate(DEMO))
        self.assertTrue(self.store.delete(a['id']))
        self.assertIsNone(self.store.get(a['id']))
        self.assertEqual(self.store.get(b['id']), b)

    def test_query_is_parameterized(self):
        self.assertIsNone(self.store.get("' OR 1=1 --"))

    def test_xlsx_contains_exact_inputs_and_numbers(self):
        r = self.store.save(calculate(DEMO))
        with ZipFile(BytesIO(xlsx(r))) as z:
            for path in z.namelist(): ET.fromstring(z.read(path))
            xml = z.read('xl/worksheets/sheet1.xml').decode()
            self.assertIn(r['id'], xml)
            self.assertIn(str(r['selected']['flow']), xml)
            self.assertIn('101325.0', xml)
            self.assertIn('dry-ideal-gas-v1', xml)

    def test_xlsx_title_cannot_become_formula(self):
        r = self.store.save(calculate({**DEMO, 'title': '=1+2 & <text>'}))
        with ZipFile(BytesIO(xlsx(r))) as z:
            xml = z.read('xl/worksheets/sheet1.xml').decode()
            self.assertNotIn('<f>', xml)
            self.assertIn('=1+2 &amp; &lt;text&gt;', xml)


class APITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.store = Store(Path(cls.tmp.name) / 'api.sqlite3')
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, store=cls.store))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True); cls.thread.start()
        cls.base = f'http://127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join(); cls.tmp.cleanup()

    def request(self, path, data=None, method=None, headers=None):
        return urllib.request.urlopen(urllib.request.Request(self.base+path,
            data=json.dumps(data).encode() if data is not None else None,
            headers=headers or {'Content-Type': 'application/json'}, method=method), timeout=5)

    def test_health(self):
        self.assertEqual(json.load(self.request('/health'))['status'], 'ok')

    def test_full_workflow(self):
        record = json.load(self.request('/api/calculations', DEMO))
        self.assertEqual(json.load(self.request('/api/calculations/'+record['id'])), record)
        response = self.request('/api/calculations/'+record['id']+'/export.xlsx')
        self.assertIn('spreadsheetml', response.headers['Content-Type'])
        self.assertTrue(response.read().startswith(b'PK'))
        self.assertTrue(json.load(self.request('/api/calculations/'+record['id'], method='DELETE'))['deleted'])

    def test_invalid_input_returns_422(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx: self.request('/api/preview', {**DEMO, 'speeds': []})
        self.assertEqual(ctx.exception.code, 422)
        self.assertEqual(json.load(ctx.exception)['field'], 'speeds')

    def test_missing_record(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx: self.request('/api/calculations/'+'0'*32)
        self.assertEqual(ctx.exception.code, 404)

    def test_cross_origin_mutation_denied(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.request('/api/calculations', DEMO, headers={'Content-Type':'application/json','Origin':'https://example.com'})
        self.assertEqual(ctx.exception.code, 403)

    def test_static_path_traversal_denied(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx: self.request('/../mvp/server.py')
        self.assertEqual(ctx.exception.code, 404)


if __name__ == '__main__': unittest.main()

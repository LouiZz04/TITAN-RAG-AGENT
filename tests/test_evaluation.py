import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('bench',Path('scripts/evaluer_agent.py'))
bench=importlib.util.module_from_spec(spec); spec.loader.exec_module(bench)

class EvaluationTest(unittest.TestCase):
    def test_schedule(self):
        rows=bench.schedule([{'id':f'T{i:02d}'} for i in range(1,16)])
        self.assertEqual(len(rows),225)
        self.assertEqual(len({tuple(r.values()) for r in rows}),225)
    def test_no_test_leak(self):
        prompt=bench.prompt_for({'enonce':'Écrire f','tests':'SECRET_TEST','solution':'SECRET_SOLUTION'})
        self.assertNotIn('SECRET',prompt)
    def test_code_parse(self):
        self.assertEqual(bench.final_code('{"code":"def f(): pass"}'),'def f(): pass')
        self.assertEqual(bench.final_code('not JSON'),'')

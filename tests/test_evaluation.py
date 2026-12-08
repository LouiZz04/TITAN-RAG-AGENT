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
    def test_generated_tests_cannot_unlock_evaluation(self):
        tasks = [
            {'id': f'T{i:02d}', 'tests': 'assert True', 'verifie_par': 'review-fixture',
             'redaction_personnelle_tests': True}
            for i in range(1, 16)
        ]
        bench.validate_task_prerequisites(tasks)
        for personal in (False, None):
            with self.subTest(personal=personal):
                tasks[-1]['redaction_personnelle_tests'] = personal
                with self.assertRaises(ValueError):
                    bench.validate_task_prerequisites(tasks)

    def test_missing_peer_review_blocks_evaluation(self):
        tasks=[{'id':f'T{i:02d}','tests':'assert True','verifie_par':None,
                'redaction_personnelle_tests':True} for i in range(1,16)]
        with self.assertRaises(ValueError):
            bench.validate_task_prerequisites(tasks)

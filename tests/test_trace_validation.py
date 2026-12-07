import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
spec=importlib.util.spec_from_file_location('tracecheck',Path('scripts/inspecter_trajectoire.py'))
checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)

class TraceValidationTest(unittest.TestCase):
    def inspect(self,rows):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'trace.jsonl'
            path.write_text(''.join(json.dumps(r)+'\n' for r in rows))
            return checker.inspect_trace(path)

    def test_failed_real_attempt_not_success(self):
        result=checker.inspect_trace('resultats/hassan/tentative-ollama.jsonl')
        self.assertFalse(result['all_checks_passed'])
        self.assertFalse(result['checks']['completed'])
        self.assertIsNone(result['human_validation'])

    def test_tool_smoke_not_agent_demo(self):
        result=checker.inspect_trace('resultats/hassan/trajectoire-outils-reels.jsonl')
        self.assertFalse(result['all_checks_passed'])

    def test_fabricated_citation_rejected(self):
        rows=[{'event':'start','model':'TEST_FIXTURE_NOT_LLM'},
              {'event':'final','status':'completed','final':json.dumps({'reponse':'Réponse [invented#0]','symboles':[],'code':''})}]
        result=self.inspect(rows)
        self.assertTrue(result['checks']['final_json'])
        self.assertFalse(result['checks']['citations_supplied'])
        self.assertFalse(result['all_checks_passed'])

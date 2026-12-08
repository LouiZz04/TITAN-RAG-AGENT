import json
from pathlib import Path
import tempfile
import unittest
from verifdoc.agent import ajouter_citation_structuree, run_agent
from verifdoc.search import load_search
from verifdoc.tools import ToolRouter


class ScriptedClient:
    """Unit-test fixture only. Never reported as a real model run."""
    model = 'TEST_FIXTURE_NOT_LLM'
    def __init__(self, responses):
        self.responses = iter(responses)
        self.received = []
    def chat(self, messages, tools):
        self.received.append(list(messages))
        return next(self.responses)


def call(name, arguments):
    return {'role': 'assistant', 'content': '', 'tool_calls': [{'function': {'name': name, 'arguments': arguments}}]}


class AgentTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'trace.jsonl'
        self.backend, _ = load_search('config/recherche-mohammad.json')
        self.router = ToolRouter(self.backend, None)

    def test_real_search_adapter(self):
        answer = self.router.call('recherche_documentaire', {'query': 'maximum_flow capacity', 'k': 2})
        self.assertTrue(answer['ok'], answer)
        self.assertTrue(all('score' in p for p in answer['result']['passages']))

    def test_roundtrip(self):
        client = ScriptedClient([call('signature', {'symbole': 'networkx.algorithms.flow.maximum_flow'}),
                                 {'role': 'assistant', 'content': json.dumps({'reponse': 'Réponse de test', 'symboles': [], 'code': ''})}])
        result = run_agent('test', self.router, client, self.path)
        self.assertEqual(result['status'], 'completed')
        self.assertEqual(client.received[1][-1]['role'], 'tool')
        records = [json.loads(s) for s in self.path.read_text().splitlines()]
        self.assertEqual([r['event'] for r in records], ['start', 'assistant', 'tool', 'assistant', 'final'])
        with self.assertRaises(FileExistsError):
            run_agent('test', self.router, client, self.path)

    def test_step_limit(self):
        client = ScriptedClient([call('invented', {})] * 2)
        result = run_agent('test', self.router, client, self.path, max_steps=2)
        self.assertEqual(result['status'], 'step_limit')
        self.assertEqual(result['appels'], 2)

    def test_call_limit(self):
        message = call('invented', {})
        message['tool_calls'] *= 5
        result = run_agent('test', self.router, ScriptedClient([message]), self.path, max_calls=2)
        self.assertEqual(result['status'], 'tool_limit')
        self.assertEqual(result['appels'], 2)

    def test_invalid_args_and_message(self):
        client = ScriptedClient([call('signature', '{malformed}'), {'role': 'invalid'}])
        result = run_agent('test', self.router, client, self.path)
        self.assertEqual(result['status'], 'error')
        self.assertIn('Arguments manquants', self.path.read_text())

    def test_final_correction_is_bounded(self):
        client = ScriptedClient([{'role': 'assistant', 'content': 'not JSON'}] * 2)
        result = run_agent('test', self.router, client, self.path, max_steps=2)
        self.assertEqual(result['status'], 'invalid_final')
        self.assertEqual(len(client.received), 2)

    def test_unknown_citation_rejected(self):
        content = json.dumps({'reponse': 'Texte [invented#0]', 'symboles': [], 'code': ''})
        client = ScriptedClient([{'role': 'assistant', 'content': content}])
        result = run_agent('test', self.router, client, self.path, max_steps=1)
        self.assertEqual(result['status'], 'invalid_final')

    def test_final_correction_succeeds(self):
        content = json.dumps({'reponse': 'Texte', 'symboles': [], 'code': ''})
        client = ScriptedClient([{'role': 'assistant', 'content': 'not JSON'}, {'role': 'assistant', 'content': content}])
        result = run_agent('test', self.router, client, self.path, max_steps=2)
        self.assertEqual(result['status'], 'completed')

    def test_missing_citation_feedback_explains_failure(self):
        content = json.dumps({'reponse': 'Texte sans citation', 'symboles': [], 'code': ''})
        corrected = json.dumps({'reponse': 'Texte [known#0]', 'symboles': [], 'code': ''})
        client = ScriptedClient([{'role': 'assistant', 'content': content}, {'role': 'assistant', 'content': corrected}])
        result = run_agent('test', self.router, client, self.path, max_steps=2, allowed_citations=['known#0'])
        self.assertEqual(result['status'], 'completed')
        feedback = client.received[1][-1]['content']
        self.assertIn('citation exacte', feedback)
        self.assertIn('[known#0]', feedback)
        self.assertIn('DOIT', feedback)

    def test_last_turn_returns_structured_citation_from_real_search(self):
        class FinalizingClient(ScriptedClient):
            def finalize(self, messages, citation_labels=()):
                tool_result = json.loads(messages[-2]['content'])
                first = tool_result['result']['passages'][0]
                if first['id'] not in citation_labels or len(first['texte']) > 650:
                    raise ValueError('Passage absent du schéma ou trop long')
                return {'role': 'assistant', 'content': json.dumps({
                    'reponse': 'Texte vérifié', 'symboles': [], 'code': '', 'source': first['id'],
                })}

        client = FinalizingClient([call('recherche_documentaire', {'query': 'maximum_flow', 'k': 2})])
        result = run_agent('test', self.router, client, self.path, max_steps=2, structured_citations=True)
        self.assertEqual(result['status'], 'completed')
        self.assertEqual(result['appels'], 1)
        self.assertEqual(result['etapes'], 2)
        self.assertIn(' [networkx.', json.loads(result['final'])['reponse'])
        self.assertNotIn('source', json.loads(result['final']))

    def test_unknown_structured_source_is_rejected(self):
        content = json.dumps({'reponse': 'Texte', 'symboles': [], 'code': '', 'source': 'S2'})
        with self.assertRaisesRegex(ValueError, 'Étiquette de source inconnue'):
            ajouter_citation_structuree(content, {'S1'})

import unittest
from verifdoc.tools import ToolRouter, signature, lister_membres
from verifdoc.search import load_search


class ToolsTest(unittest.TestCase):
    def setUp(self):
        search, _ = load_search('config/recherche-baseline.json')
        self.router = ToolRouter(search, None)

    def test_signature_and_members(self):
        self.assertIn('capacity', signature('networkx.algorithms.flow.maximum_flow')['signature'])
        self.assertIn('networkx.algorithms.flow.maximum_flow', lister_membres('networkx.algorithms.flow')['membres'])

    def test_refusals(self):
        for symbol in ['os.system', 'networkx.algorithms.flowing.foo',
                       'networkx.algorithms.flow.__dict__', 'networkx.algorithms.flow.ford_fulkerson']:
            with self.subTest(symbol=symbol):
                self.assertFalse(self.router.call('signature', {'symbole': symbol})['ok'])
        for args in [{'query': 'flow', 'k': True}, {'query': 'flow', 'k': 11}, {'query': ' '},
                     {'query': 'flow', 'extra': 1}]:
            self.assertFalse(self.router.call('recherche_documentaire', args)['ok'])
        self.assertFalse(self.router.call('invented', {})['ok'])

    def test_search_contract(self):
        result = self.router.call('recherche_documentaire', {'query': 'maximum_flow', 'k': 3})
        self.assertTrue(result['ok'])
        self.assertEqual(len(result['result']['passages']), 3)
        self.assertTrue(result['result']['passages'][0]['id'].endswith('#0'))

    def test_search_out_of_scope(self):
        self.router.search.search = lambda q, k: [{'id': 'bad', 'symbole': 'os.system', 'texte': 'bad'}]
        self.assertFalse(self.router.call('recherche_documentaire', {'query': 'flow'})['ok'])

    def test_published_schemas_match(self):
        import json
        from pathlib import Path
        from verifdoc.tools import TOOLS
        self.assertEqual(json.loads(Path('config/outils.json').read_text()), TOOLS)

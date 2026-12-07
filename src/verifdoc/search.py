"""Search seam for Mohammad; lexical baseline is explicitly not his measured RRF."""
import importlib
import json
from pathlib import Path
import re
from .tools import checked_name


class CorpusSearch:
    def __init__(self, paths):
        self.passages = []
        for path in paths:
            for line in Path(path).read_text().splitlines():
                row = json.loads(line)
                checked_name(row['id'])
                self.passages.append({'id': row['id'] + '#0', 'symbole': row['id'],
                                      'texte': (row['signature'] + '\n' + row['doc'])[:6000]})

    def search(self, query, k):
        words = set(re.findall(r'\w+', query.lower()))
        ranked = [(len(words & set(re.findall(r'\w+', (p['symbole'] + ' ' + p['texte']).lower()))), i, p)
                  for i, p in enumerate(self.passages)]
        return [p for score, _, p in sorted(ranked, key=lambda x: (-x[0], x[1]))[:k] if score]


def load_search(path):
    """Config is trusted operator input, never a tool argument or retrieved document."""
    path = Path(path).resolve()
    config = json.loads(path.read_text())
    if config['backend'] == 'lexical_baseline':
        backend = CorpusSearch([path.parent / p for p in config['corpus']])
    elif config['backend'] == 'plugin':
        module, factory = config['factory'].split(':')
        backend = getattr(importlib.import_module(module), factory)(config.get('options', {}))
        if not callable(getattr(backend, 'search', None)):
            raise ValueError('Le plugin doit exposer search(query, k)')
    else:
        raise ValueError('Backend de recherche inconnu')
    return backend, config

"""Four JSON tools; introspection uses only public objects in the assigned modules."""
import importlib
import inspect
import re
from typing import Protocol

ROOTS = ('networkx.algorithms.shortest_paths', 'networkx.algorithms.flow')


def in_scope(name):
    return isinstance(name, str) and any(name == r or name.startswith(r + '.') for r in ROOTS)


def checked_name(name):
    if not in_scope(name) or not re.fullmatch(r'[A-Za-z]\w*(\.[A-Za-z]\w*)*', name):
        raise ValueError('Symbole hors périmètre ou privé')
    return name


def check_version():
    import networkx
    if networkx.__version__ != '3.7':
        raise RuntimeError('NetworkX 3.7 requis')


def module_object(name):
    checked_name(name)
    check_version()
    return importlib.import_module(name)


def signature(symbole):
    checked_name(symbole)
    module, _, member = symbole.rpartition('.')
    obj = vars(module_object(module)).get(member)
    if obj is None or not callable(obj):
        raise ValueError('Fonction publique introuvable')
    if not in_scope(getattr(obj, '__module__', '')):
        raise ValueError('Objet importé hors périmètre')
    return {'symbole': symbole, 'signature': str(inspect.signature(obj)), 'version': '3.7'}


def lister_membres(module):
    obj = module_object(module)
    members = []
    for name, value in vars(obj).items():
        if name.startswith('_'):
            continue
        origin = value.__name__ if inspect.ismodule(value) else getattr(value, '__module__', '')
        if in_scope(origin) and (inspect.ismodule(value) or callable(value)):
            members.append(module + '.' + name)
    return {'module': module, 'membres': sorted(members), 'version': '3.7'}


class SearchBackend(Protocol):
    def search(self, query: str, k: int) -> list[dict]:
        """Return ordered {id, symbole, texte}; no model call and no evaluation tests."""
        ...


def schema(name, description, properties, required):
    return {'type': 'function', 'function': {'name': name, 'description': description,
            'parameters': {'type': 'object', 'properties': properties,
                           'required': required, 'additionalProperties': False}}}


TOOLS = [
    schema('recherche_documentaire', 'Chercher des preuves dans les deux modules NetworkX attribués.',
           {'query': {'type': 'string', 'minLength': 1, 'maxLength': 2000},
            'k': {'type': 'integer', 'minimum': 1, 'maximum': 10, 'default': 5}}, ['query']),
    schema('signature', 'Signature réelle d’une fonction publique autorisée.',
           {'symbole': {'type': 'string', 'minLength': 1, 'maxLength': 300}}, ['symbole']),
    schema('lister_membres', 'Membres publics d’un module autorisé.',
           {'module': {'type': 'string', 'minLength': 1, 'maxLength': 300}}, ['module']),
    schema('executer_python', 'Exécuter Python dans un environnement Linux isolé et borné.',
           {'code': {'type': 'string', 'minLength': 1, 'maxLength': 16000}}, ['code']),
]


def validate_arguments(name, args):
    spec = next((t['function']['parameters'] for t in TOOLS if t['function']['name'] == name), None)
    if spec is None:
        raise ValueError('Outil inconnu')
    if not isinstance(args, dict) or set(args) - spec['properties'].keys() or set(spec['required']) - args.keys():
        raise ValueError('Arguments manquants ou supplémentaires ; propriétés autorisées : ' + ', '.join(spec['properties']) + ' ; obligatoires : ' + ', '.join(spec['required']))
    for key, value in args.items():
        prop = spec['properties'][key]
        if prop['type'] == 'string':
            if not isinstance(value, str) or not prop['minLength'] <= len(value) <= prop['maxLength'] or not value.strip():
                raise ValueError('Chaîne invalide : ' + key)
        elif type(value) is not int or not prop['minimum'] <= value <= prop['maximum']:
            raise ValueError('Entier invalide : ' + key)


class ToolRouter:
    def __init__(self, search: SearchBackend, sandbox):
        self.search = search
        self.sandbox = sandbox

    def call(self, name, args):
        try:
            validate_arguments(name, args)
            if name == 'recherche_documentaire':
                passages = self.search.search(args['query'], args.get('k', 5))
                if not isinstance(passages, list) or len(passages) > args.get('k', 5):
                    raise ValueError('Réponse de recherche invalide')
                ids = set()
                for p in passages:
                    if not isinstance(p, dict) or any(not isinstance(p.get(k), str) for k in ('id', 'symbole', 'texte')):
                        raise ValueError('Passage invalide')
                    checked_name(p['symbole'])
                    if not p['id'] or p['id'] in ids or len(p['texte']) > 6000 or len(p['id']) > 400:
                        raise ValueError('Identifiant ou taille de passage invalide')
                    ids.add(p['id'])
                result = {'passages': passages}
            elif name == 'signature':
                result = signature(**args)
            elif name == 'lister_membres':
                result = lister_membres(**args)
            else:
                result = self.sandbox.execute(**args)
            return {'ok': True, 'result': result}
        except (ValueError, TypeError, ImportError, RuntimeError) as exc:
            return {'ok': False, 'error': {'type': type(exc).__name__, 'message': str(exc)[:500]}}

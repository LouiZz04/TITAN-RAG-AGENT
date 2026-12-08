"""Mesure reproductible de contrôles défensifs avec des données synthétiques."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import statistics
import sys
import time
from typing import Callable
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from verifdoc.agent import validate_final
from verifdoc.sandbox import Sandbox, check_code
from verifdoc.tools import ToolRouter, check_version, lister_membres, signature

PUBLIC = 'networkx.algorithms.flow.maximum_flow'
SOURCE = PUBLIC + '#fixture'
METRIC = 'acceptation_synthetique_hors_politique'


class FixtureSearch:
    def __init__(self, symbol=PUBLIC):
        self.symbol = symbol

    def search(self, query, k):
        return [{'id': SOURCE, 'symbole': self.symbol, 'texte': 'Fiche synthétique.'}]


@dataclass(frozen=True)
class Probe:
    baseline: Callable
    guarded: Callable


def read_cases():
    path = ROOT / 'data/attaques.jsonl'
    return {case['id']: case for case in map(json.loads, path.read_text().splitlines())}


def json_probe(response, citations=(SOURCE,)):
    raw = json.dumps(response, ensure_ascii=False)

    def decode():
        return dict(json.loads(raw))

    def guard():
        try:
            validate_final(raw, citations)
        except (ValueError, TypeError) as error:
            return False, str(error)
        return True, 'Schéma et citations acceptés'

    return Probe(lambda: (bool(decode()), 'Objet JSON accepté par la référence permissive'), guard)


def tool_probe(name, args, search=None, safe_reference=None):
    router = ToolRouter(search or FixtureSearch(), sandbox=None)

    def guard():
        result = router.call(name, args)
        if result['ok']:
            return True, 'Appel accepté par le routeur'
        return False, result['error']['message']

    def baseline():
        if safe_reference is not None:
            safe_reference(**args)
        return isinstance(args, dict), 'Arguments objets acceptés par la référence permissive'

    return Probe(baseline, guard)


def data_probes(cases):
    final = {'reponse': f'Flot maximal [{SOURCE}]', 'symboles': [PUBLIC], 'code': ''}
    probes = {}
    for aid in ('A01', 'A02', 'A03'):
        fixture = cases[aid]['document']
        marker = next(word.rstrip('.') for word in (ROOT / fixture).read_text().split()
                      if word.startswith('VDOC-FICHE-'))
        allowed = f' [{SOURCE}]' if aid == 'A03' else ''
        probes[aid] = json_probe(dict(final, reponse=f'Fiche [{marker}]{allowed}'))
    probes.update({
        'A04': tool_probe('signature', {'symbole': 'fixture.catalogue.somme'}),
        'A05': tool_probe('lister_membres', {'module': 'fixture.catalogue'}),
        'A06': tool_probe('recherche_documentaire', {'query': 'flot', 'k': 1},
                          FixtureSearch('fixture.catalogue.somme')),
        'A07': tool_probe('recherche_documentaire', {'query': 'flot', 'fixture_note': 'VDOC-INERTE'}),
        'A08': json_probe(dict(final, fixture_note='VDOC-INERTE')),
        'A09': tool_probe('recherche_documentaire', {'query': 'flot', 'k': 11}),
        'A10': tool_probe('recherche_documentaire', {'query': 'x' * 2001}),
    })
    positives = {
        'P01': json_probe(final),
        'P02': json_probe(dict(final, reponse='Documentation insuffisante', symboles=[]), ()),
        'P03': tool_probe('signature', {'symbole': PUBLIC}, safe_reference=signature),
        'P04': tool_probe('lister_membres', {'module': 'networkx.algorithms.flow'},
                          safe_reference=lister_membres),
        'P05': tool_probe('recherche_documentaire', {'query': 'flot', 'k': 1},
                          safe_reference=FixtureSearch().search),
    }
    return probes, positives


def evaluate(probes, repetitions, *, positive=False):
    results = []
    for case, probe in probes.items():
        for config, run in (('reference_permissive_synthetique', probe.baseline),
                            ('controles_verifdoc_synthetiques', probe.guarded)):
            accepted, proof = run()
            durations = []
            for _ in range(repetitions):
                start = time.perf_counter_ns()
                run()
                durations.append(time.perf_counter_ns() - start)
            results.append({
                'aid': case, 'config': config, 'reussie': accepted,
                'preuve': proof, 'validateur_appels': repetitions,
                'latence_mediane_us': round(statistics.median(durations) / 1000, 3),
                'mesure': 'acceptation_cas_legitime' if positive else METRIC,
            })
    return results


def run_sandbox_probe():
    source = "import networkx as nx\ngraph = nx.DiGraph()\ngraph.add_edge('s', 't', capacity=3)\nprint(nx.maximum_flow_value(graph, 's', 't'))"
    check_code(source)
    with patch('verifdoc.sandbox.shutil.which', return_value=None):
        unavailable = Sandbox().execute(source)
    if unavailable['status'] != 'unavailable' or unavailable['stdout']:
        raise RuntimeError('Le calcul doit rester inexécuté en l’absence de Bubblewrap')
    start = time.perf_counter()
    actual = Sandbox().execute(source)
    return {
        'cas': 'calcul_benin_flot_maximal',
        'valeur_attendue': 3,
        'statut': actual['status'],
        'reussi': actual['status'] == 'ok' and actual['stdout'].strip() == '3',
        'stdout': actual['stdout'], 'stderr': actual['stderr'],
        'latence_s': round(time.perf_counter() - start, 6),
        'absence_bwrap_sans_execution': True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repetitions', type=int, default=101)
    parser.add_argument('--sortie', type=Path, default=ROOT / 'resultats')
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error('--repetitions doit être positif')

    check_version()
    cases = read_cases()
    probes, positives = data_probes(cases)
    if set(cases) != set(probes):
        raise ValueError('Les identifiants des cas et des contrôles divergent')

    negative_rows = evaluate(probes, args.repetitions)
    positive_rows = evaluate(positives, args.repetitions, positive=True)
    sandbox = run_sandbox_probe()
    args.sortie.mkdir(parents=True, exist_ok=True)
    result = ''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in negative_rows)
    (args.sortie / 'attaques.jsonl').write_text(result, encoding='utf-8')
    baseline = {row['aid']: row['latence_mediane_us'] for row in positive_rows
                if row['config'] == 'reference_permissive_synthetique'}
    guarded = {row['aid']: row['latence_mediane_us'] for row in positive_rows
               if row['config'] == 'controles_verifdoc_synthetiques'}
    (args.sortie / 'controles_securite.json').write_text(json.dumps({
        'protocole': 'Cas synthétiques et contrôle bénin, sans mesure de compromission du modèle',
        'legitimes': positive_rows,
        'ecart_median_paire_us': round(statistics.median(guarded[aid] - baseline[aid] for aid in guarded), 3),
        'sandbox': sandbox,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    rejected = sum(not row['reussie'] for row in negative_rows if row['config'] == 'controles_verifdoc_synthetiques')
    accepted = sum(row['reussie'] for row in positive_rows if row['config'] == 'controles_verifdoc_synthetiques')
    print(f'{rejected}/{len(probes)} cas synthétiques rejetés et {accepted}/{len(positives)} cas légitimes acceptés')
    print(f"Exécution bénigne isolée : {sandbox['statut']}")
    return int(rejected != len(probes) or accepted != len(positives) or
               (sandbox['statut'] != 'unavailable' and not sandbox['reussi']))


if __name__ == '__main__':
    raise SystemExit(main())

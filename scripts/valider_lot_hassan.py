"""Structural checks; optional personally written task tests run only in Sandbox."""
import argparse
import re
import importlib
from collections import Counter
import json
import secrets
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from verifdoc.tools import signature
from verifdoc.sandbox import Sandbox

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'plan/contributions/hassan'
def read(path): return [json.loads(s) for s in path.read_text().splitlines() if s.strip()]

def run_task(solution, tests):
    marker='TESTS_COMPLETED_'+secrets.token_hex(16)
    result=Sandbox()._run(solution+'\n'+tests+'\nprint('+repr(marker)+')')
    completed=result['status']=='ok' and marker in result.get('stdout','').splitlines()
    if result['status']=='ok' and not completed:
        result['status']='incomplete_tests'
    return result


def validate(run_tests=False, ids=None):
    report={'structural_errors':[], 'human_pending':[], 'task_runs':[], 'missing_tests':[]}
    qs=read(BASE/'questions.jsonl'); tasks=read(BASE/'taches.jsonl')
    assert [q['id'] for q in qs]==[f'Q{i}' for i in range(28,41)]
    assert Counter(q['type'] for q in qs)==dict(parametre=2,defaut=2,exception=3,comparaison=1,reformulation=2,inexistant=3)
    assert [t['id'] for t in tasks]==[f'T{i}' for i in range(11,16)]
    assert sum(t['difficulte']=='difficile' for t in tasks)>=1
    for q in qs:
        if q['type']=='inexistant':
            assert not q['preuves'] and not q['symboles_attendus']
            name=re.search(r'networkx\.[A-Za-z0-9_.]+',q['question']).group().rstrip('.')
            module,_,member=name.rpartition('.')
            assert not hasattr(importlib.import_module(module),member)
        for p in q['preuves']: signature(p['symbole'])
        if q['verifie_par'] is None or q['origine'] is None: report['human_pending'].append(q['id'])
    symbols=[]; prompts=[]
    for split,count in [('train',50),('test',10)]:
        rows=read(BASE/'lora'/f'{split}.jsonl'); assert len(rows)==count
        syms=set(); user=set()
        for r in rows:
            msgs=r['messages']; assert [m['role'] for m in msgs]==['system','user','assistant']
            a=json.loads(msgs[-1]['content']); assert set(a)=={'reponse','symboles','code'}
            assert isinstance(a['reponse'],str) and isinstance(a['code'],str) and isinstance(a['symboles'],list)
            for s in a['symboles']: signature(s); syms.add(s)
            user.add(msgs[1]['content'].split('\nSources :')[0])
        assert len(user)==count
        symbols.append(syms); prompts.append(user)
    assert not symbols[0]&symbols[1] and not prompts[0]&prompts[1]
    for t in tasks:
        solution=(BASE/'solutions'/f"{t['id']}.py").read_text(); compile(solution,t['id'],'exec')
        if not t['tests'].strip() or not t['verifie_par']:
            report['human_pending'].append(t['id'])
        selected = ids is None or t['id'] in ids
        if run_tests and selected and not t['tests'].strip():
            report['missing_tests'].append(t['id'])
        if run_tests and selected and t['tests'].strip():
            result=run_task(solution,t['tests'])
            report['task_runs'].append({'tid':t['id'],'origine_tests':t.get('origine_tests','non_renseignee'),
                                        'redaction_personnelle_tests':t.get('redaction_personnelle_tests'),**result})
    report['lora']={'train':50,'test':10,'symbol_overlap':0,'review':'pending'}
    return report

def exit_status(report):
    if report['structural_errors'] or any(r['status'] != 'ok' for r in report['task_runs']):
        return 1
    return 2 if report.get('missing_tests') else 0


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--tests',action='store_true')
    p.add_argument('--ids', nargs='+', choices=[f'T{i}' for i in range(11,16)])
    a=p.parse_args()
    report=validate(a.tests,a.ids)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    raise SystemExit(exit_status(report))

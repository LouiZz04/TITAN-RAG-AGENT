"""Structural checks; optional personally written task tests run only in Sandbox."""
import argparse
import re
import importlib
from collections import Counter
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from verifdoc.tools import signature
from verifdoc.sandbox import Sandbox

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'plan/contributions/hassan'
def read(path): return [json.loads(s) for s in path.read_text().splitlines() if s.strip()]

def validate(run_tests=False):
    report={'structural_errors':[], 'human_pending':[], 'task_runs':[]}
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
        if run_tests and t['tests'].strip():
            result=Sandbox()._run(solution+'\n'+t['tests'])
            report['task_runs'].append({'tid':t['id'],**result})
    report['lora']={'train':50,'test':10,'symbol_overlap':0,'review':'pending'}
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--tests',action='store_true'); a=p.parse_args()
    print(json.dumps(validate(a.tests),ensure_ascii=False,indent=2))

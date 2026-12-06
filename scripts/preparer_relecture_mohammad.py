"""Automated preparatory evidence only; never edits human validation fields."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from verifdoc.sandbox import Sandbox
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluer import norm

def main():
    corpus={r['id']:r for p in (ROOT/'donnees/corpus').glob('networkx*.jsonl') for s in p.read_text().splitlines() if (r:=json.loads(s))}
    base=ROOT/'plan/contributions/mohammad'
    report={'human_review':False,'questions':[],'tasks':[]}
    for line in (base/'questions.jsonl').read_text().splitlines():
        q=json.loads(line); checks=[]
        for proof in q['preuves']:
            row=corpus[proof['symbole']]
            checks.append(norm(proof.get('contient','')) in norm(row['doc']+' '+(row['signature'] or '')))
        report['questions'].append({'id':q['id'],'proof_substrings':checks,'verifie_par':q['verifie_par']})
    for line in (base/'taches.jsonl').read_text().splitlines():
        t=json.loads(line)
        result=Sandbox()._run((base/'solutions'/f"{t['id']}.py").read_text()+'\n'+t['tests']+'\nprint("checks_finished")')
        report['tasks'].append({'id':t['id'],'result':result})
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__': main()

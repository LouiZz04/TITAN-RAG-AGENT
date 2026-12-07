"""Read-only technical audit; no human review or dataset promotion."""
import collections
import difflib
import importlib
import json
from pathlib import Path
import re
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from verifdoc.tools import signature,check_version
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'plan/contributions/hassan'

def rows(path): return [json.loads(s) for s in path.read_text().splitlines() if s.strip()]
def norm(text): return ' '.join(text.casefold().split())
def question(row): return norm(row['messages'][1]['content'].split('\nSources :')[0])

def audit():
    check_version()
    corpus={r['id']:r for p in (ROOT/'donnees/corpus').glob('networkx*.jsonl') for r in rows(p)}
    qs=rows(BASE/'questions.jsonl'); errors=[]; evidence=[]
    for q in qs:
        checks=[]
        for pr in q['preuves']:
            r=corpus[pr['symbole']]
            checks.append(norm(pr['contient']) in norm(r['doc']+' '+(r['signature'] or '')))
            signature(pr['symbole'])
        if q['type']=='inexistant':
            name=re.search(r'networkx\.[A-Za-z0-9_.]+',q['question']).group().rstrip('.')
            module,_,member=name.rpartition('.')
            checks.append(not hasattr(importlib.import_module(module),member))
        if not checks or not all(checks): errors.append('preuve '+q['id'])
        evidence.append({'qid':q['id'],'checks':checks,'human_validation':q['verifie_par']})
    datasets={}
    for owner in ('hassan','mohammad'):
        for split in ('train','test'):
            datasets[(owner,split)]=rows(ROOT/f'plan/contributions/{owner}/lora/{split}.jsonl')
    colin_ref='origin/colin/verifdoc-v0.1'
    for split in ('train','test'):
        text=subprocess.check_output(['git','show',f'{colin_ref}:plan/contributions/colin/lora/{split}.jsonl'],cwd=ROOT,text=True)
        datasets[('colin',split)]=[json.loads(s) for s in text.splitlines()]
    own={split:datasets['hassan',split] for split in ('train','test')}
    own_checks={}
    for split,records in own.items():
        signatures=0
        for record in records:
            msgs=record['messages'];answer=json.loads(msgs[-1]['content'])
            if [m['role'] for m in msgs]!=['system','user','assistant'] or set(answer)!={'reponse','symboles','code'}:
                errors.append('format LoRA '+split);continue
            for sym in answer['symboles']:
                actual=signature(sym)['signature']
                if actual not in answer['reponse'] or sym not in msgs[1]['content']:
                    errors.append('signature LoRA '+sym)
                else:signatures+=1
            citations=re.findall(r'\[([^\[\]]+)\]',answer['reponse'])
            if not citations or any('['+c+']' not in msgs[1]['content'] for c in citations):
                errors.append('citation LoRA '+split)
        texts=[question(r) for r in records]
        own_checks[split]={'count':len(records),'duplicate_user_prompts':len(texts)-len(set(texts)),
                           'verified_live_signatures':signatures}
    own_overlap=sorted({question(r) for r in own['train']}&{question(r) for r in own['test']})
    cross=[];near=[]
    train=[(o,i+1,r) for (o,s),rs in datasets.items() if s=='train' for i,r in enumerate(rs)]
    test=[(o,i+1,r) for (o,s),rs in datasets.items() if s=='test' for i,r in enumerate(rs)]
    for a,ai,x in train:
        sx=set(json.loads(x['messages'][-1]['content'])['symboles'])
        for b,bi,y in test:
            sy=set(json.loads(y['messages'][-1]['content'])['symboles'])
            item={'train_owner':a,'train_line':ai,'test_owner':b,'test_line':bi}
            if question(x)==question(y):cross.append(item)
            elif sx & sy:
                ratio=difflib.SequenceMatcher(None,question(x),question(y)).ratio()
                if ratio>=0.80:near.append({**item,'similarity':round(ratio,3),'shared_symbols':sorted(sx&sy),
                                          'train_question':question(x),'test_question':question(y)})
    # This is NOT a quota approval: generated proposals are kept outside the final dataset.
    return {'errors':errors,'questions':evidence,'question_categories':dict(collections.Counter(q['type'] for q in qs)),
            'quota':{'ai_proposals_hassan':sum(q.get('provenance_proposition')=='ia' for q in qs),
                     'group_limit_if_40_questions':10,'human_allocation':'pending','promoted_to_final_dataset':False},
            'lora':{'hassan':own_checks,'own_train_test_exact_overlap':len(own_overlap),
                    'group_train_test_exact_overlap':cross,'group_near_matches_to_review':near,
                    'colin_ref':subprocess.check_output(['git','rev-parse',colin_ref],cwd=ROOT,text=True).strip(),
                    'semantic_review':'pending; lexical checks do not prove semantic disjointness'}}

if __name__=='__main__':
    result=audit();print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(1 if result['errors'] else 0)

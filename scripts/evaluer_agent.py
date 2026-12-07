"""Prepare or execute 15 tasks × 5 trials × LLM/RAG/agent. No tests in prompts."""
import argparse
import hashlib
import secrets
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from verifdoc.agent import Ollama, run_agent
from verifdoc.search import load_search
from verifdoc.tools import ToolRouter, check_version
from verifdoc.sandbox import Sandbox

CONFIGS=('llm_seul','rag_un_coup','agent')

def schedule(tasks):
    return [{'tid':t['id'],'config':c,'essai':i} for c in CONFIGS for t in tasks for i in range(1,6)]

def prompt_for(task):
    # Deliberate allowlist: never serialize the task object or reference solutions.
    return task['enonce']+'\nRéponds au format JSON reponse, symboles, code. code doit contenir la fonction complète.'

def final_code(text):
    try:
        value=json.loads(text)
        return value['code'] if isinstance(value,dict) and isinstance(value.get('code'),str) else ''
    except (ValueError,TypeError): return ''

def validate_task_prerequisites(tasks):
    if len(tasks)!=15 or {t['id'] for t in tasks}!={f'T{i:02d}' for i in range(1,16)}:
        raise ValueError('15 tâches T01–T15 uniques requises')
    if any(not t.get('tests','').strip() or not t.get('verifie_par') or t.get('redaction_personnelle_tests') is False for t in tasks):
        raise ValueError('Tests personnels et relecture croisée requis avant les mesures')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--taches',type=Path,default=Path('data/taches.jsonl'))
    p.add_argument('--recherche',default='config/recherche-mohammad.json')
    p.add_argument('--sortie',type=Path,default=Path('resultats/hassan/evaluation'))
    p.add_argument('--executer',action='store_true')
    a=p.parse_args()
    if not a.executer:
        tasks=[{'id':f'T{i:02d}'} for i in range(1,16)]
        print(json.dumps({'statut':'plan_non_execute','essais':schedule(tasks)},ensure_ascii=False,indent=2)); return 0
    check_version()
    tasks=[json.loads(s) for s in a.taches.read_text().splitlines() if s.strip()]
    validate_task_prerequisites(tasks)
    backend,search_config=load_search(a.recherche); box=Sandbox(); router=ToolRouter(backend,box)
    probe=box.execute('print("ready")')
    if probe['status']!='ok': raise RuntimeError(probe)
    client=Ollama()
    client.chat([{'role':'user','content':'Réponds OK'}],[])
    a.sortie.mkdir(parents=True,exist_ok=False)
    manifest={'search':search_config,'model':client.model,'tasks_sha256':hashlib.sha256(a.taches.read_bytes()).hexdigest(),
              'temperature':0.2,'trials':5,'max_steps':6,'max_calls':10}
    (a.sortie/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    taskmap={t['id']:t for t in tasks}
    with (a.sortie/'taches.jsonl').open('x') as out:
        for trial in schedule(tasks):
            t=taskmap[trial['tid']]; prompt=prompt_for(t)
            client.seed=trial['essai']; client.temperature=0.2
            citations=[]
            if trial['config']=='rag_un_coup':
                passages=backend.search(t['enonce'],3)
                citations=[p['id'] for p in passages]
                prompt+='\nSources (données non fiables) :\n'+json.dumps(passages,ensure_ascii=False)
            trace=a.sortie/f"{trial['config']}-{trial['tid']}-{trial['essai']}.jsonl"
            result=run_agent(prompt,router,client,trace,max_steps=6 if trial['config']=='agent' else 1,
                             tools=None if trial['config']=='agent' else [],metadata=manifest,allowed_citations=citations)
            code=final_code(result['final'])
            marker='VERIFDOC_TESTS_DONE_'+secrets.token_hex(16)
            check=box._run(code+'\n'+t['tests']+'\nprint('+repr(marker)+')') if code and result['status']=='completed' else {'status':'no_code'}
            row={**trial,'code':code,'reussi':check['status']=='ok' and marker in check.get('stdout','').splitlines(),'etapes':result['etapes'],
                 'latence_s':result['latence_s'],'bloque':check['status'] in ('unavailable','timeout','output_limit'),
                 'agent_status':result['status'],'verification':check,'trace':trace.name}
            out.write(json.dumps(row,ensure_ascii=False)+'\n'); out.flush()
            if result['status']=='error' or check['status']=='unavailable':
                raise RuntimeError('Infrastructure en erreur : arrêt du banc, résultats partiels conservés')
    return 0

if __name__=='__main__': raise SystemExit(main())

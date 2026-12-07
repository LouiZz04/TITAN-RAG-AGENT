"""Mechanical evidence checks, never a human correctness judgment."""
import argparse
import json
from pathlib import Path
import re
import sys

def inspect_trace(path):
    rows=[json.loads(line) for line in Path(path).read_text().splitlines()]
    tools=[r for r in rows if r['event']=='tool']
    final=next((r for r in reversed(rows) if r['event']=='final'),{})
    passages={p['id'] for r in tools if r['name']=='recherche_documentaire' and r['result'].get('ok')
              for p in r['result']['result']['passages']}
    try:
        answer=json.loads(final.get('final',''))
    except (ValueError,TypeError): answer=None
    format_ok=isinstance(answer,dict) and set(answer)=={'reponse','symboles','code'} and isinstance(answer['reponse'],str) and isinstance(answer['symboles'],list) and isinstance(answer['code'],str)
    citations=re.findall(r'\[([^\[\]]+)\]',answer['reponse']) if format_ok else []
    executions=[r['result']['result'] for r in tools if r['name']=='executer_python' and r['result'].get('ok')]
    expected={'recherche_documentaire','signature','lister_membres','executer_python'}
    checks={'completed':final.get('status')=='completed','four_tools_called':expected<={r['name'] for r in tools},
            'tool_dispatch_ok':bool(tools) and all(r['result'].get('ok') for r in tools),
            'sandbox_execution_ok':bool(executions) and all(e['status']=='ok' for e in executions),
            'expected_demo_output':any(e.get('stdout','').strip()=='3' for e in executions),
            'final_json':format_ok,'citations_supplied':bool(citations) and all(c in passages for c in citations)}
    return {'trace':str(path),'model':rows[0].get('model'),'checks':checks,'all_checks_passed':all(checks.values()),
            'human_validation':None,'steps':final.get('etapes'),'calls':final.get('appels'),
            'latence_s':final.get('latence_s'),'final':answer}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('trace',type=Path);p.add_argument('--rejouer',action='store_true');a=p.parse_args()
    result=inspect_trace(a.trace)
    if a.rejouer:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
        from verifdoc.sandbox import Sandbox
        replay=Sandbox().execute(result['final']['code']) if result['checks']['final_json'] else {'status':'no_code'}
        result['replay']=replay
        result['checks']['final_code_replay']=replay['status']=='ok' and replay.get('stdout','').strip()=='3'
        result['all_checks_passed']=all(result['checks'].values())
    print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(0 if result['all_checks_passed'] else 1)

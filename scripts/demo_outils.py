"""Real four-tool smoke run, explicitly without any language model."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from verifdoc.search import load_search
from verifdoc.tools import ToolRouter
from verifdoc.sandbox import Sandbox

def main():
    p=argparse.ArgumentParser(); p.add_argument('--trace',type=Path,required=True); a=p.parse_args()
    search,config=load_search('config/recherche-mohammad.json'); router=ToolRouter(search,Sandbox())
    calls=[('recherche_documentaire',{'query':'maximum_flow capacity','k':1}),
           ('signature',{'symbole':'networkx.algorithms.flow.maximum_flow'}),
           ('lister_membres',{'module':'networkx.algorithms.flow'}),
           ('executer_python',{'code':'import networkx as nx\ng=nx.DiGraph()\ng.add_edge("s","t",capacity=3)\nprint(nx.maximum_flow_value(g,"s","t"))'})]
    success=True
    with a.trace.open('x') as out:
        out.write(json.dumps({'event':'start','mode':'real_tools_without_llm','config':config})+'\n')
        for name,args in calls:
            result=router.call(name,args)
            success=success and result['ok'] and (name!='executer_python' or result['result']['status']=='ok')
            out.write(json.dumps({'event':'tool','name':name,'arguments':args,'result':result},ensure_ascii=False)+'\n')
        out.write(json.dumps({'event':'technical_summary','all_tools_succeeded':success,'model_response':None})+'\n')
    print('Four tools succeeded:',success)
    return 0 if success else 1

if __name__=='__main__': raise SystemExit(main())

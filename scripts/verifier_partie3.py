"""Benign runtime questions and mutation checks; AI evidence, not human acceptance."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from verifdoc.sandbox import Sandbox
BASE=Path(__file__).resolve().parents[1]/'plan/contributions/hassan'

QUESTIONS={
'Q28': 'G=nx.path_graph(5)\nassert dict(nx.single_source_shortest_path_length(G,0,cutoff=3))=={0:0,1:1,2:2,3:3}',
'Q29': 'G=nx.DiGraph()\nG.add_edge("s","t",debit=4)\nassert nx.minimum_cut(G,"s","t",capacity="debit")[0]==4',
'Q30': 'G=nx.DiGraph()\nG.add_edge("s","t",weight=99)\nG.add_edge("s","a",weight=1)\nG.add_edge("a","t",weight=1)\nassert nx.shortest_path_length(G,"s","t")==1\nassert nx.shortest_path_length(G,"s","t",weight="weight")==2',
'Q31': 'G=nx.DiGraph()\nG.add_node("s",demand=-1)\nG.add_node("t",demand=1)\nG.add_edge("s","a",capacity=1,weight=1)\nG.add_edge("a","t",capacity=1,weight=1)\nf=nx.min_cost_flow(G)\nassert f["s"]["a"]==f["a"]["t"]==1',
'Q32': 'G=nx.Graph()\nG.add_nodes_from([0,1])\ntry:\n nx.dijkstra_path(G,0,1)\nexcept nx.NetworkXNoPath: pass\nelse: raise AssertionError("exception attendue")',
'Q33': 'G=nx.DiGraph()\nG.add_node("s",demand=-1)\nG.add_node("t",demand=2)\nG.add_edge("s","t",capacity=3)\ntry:\n nx.min_cost_flow(G)\nexcept nx.NetworkXUnfeasible: pass\nelse: raise AssertionError("exception attendue")',
'Q34': 'try:\n nx.average_shortest_path_length(nx.Graph())\nexcept nx.NetworkXPointlessConcept: pass\nelse: raise AssertionError("exception attendue")',
'Q35': 'G=nx.DiGraph()\nG.add_edge("s","t",capacity=3)\nv,(S,T)=nx.minimum_cut(G,"s","t")\nassert v==nx.minimum_cut_value(G,"s","t")==3\nassert "s" in S and "t" in T',
'Q36': 'G=nx.path_graph(5)\nassert nx.multi_source_dijkstra_path_length(G,{0,4})=={0:0,4:0,1:1,3:1,2:2}',
'Q37': 'G=nx.path_graph(3)\npred,dist=nx.floyd_warshall_predecessor_and_distance(G)\nassert nx.reconstruct_path(0,2,pred)==[0,1,2]',
}
MUTATIONS={
'T11':[('limite ignoree','cutoff=limite','cutoff=None'),('exception supprimee','raise ValueError("limite négative")','return {}')],
'T12':[('mauvais attribut','weight="cout"','weight="weight"'),('inaccessible vaut zero','return None','return 0')],
'T13':[('mauvais attribut','capacity="debit"','capacity="capacity"'),('valeur fausse','return valeur, S, T','return valeur + 1, S, T')],
'T14':[('un seul depot','depots = set(depots)','depots = set(list(depots)[:1])'),('mauvais attribut','weight="temps"','weight="weight"')],
'T15':[('cout constant','return nx.cost_of_flow(G, flot, weight="cout"), flot','return 0, flot'),('mutation du graphe','return nx.cost_of_flow(G, flot, weight="cout"), flot','G.nodes[next(iter(G))]["demande"] = 999\n    return nx.cost_of_flow(G, flot, weight="cout"), flot')],
}

def main():
    report={'human_validation':None,'questions':[],'mutations':[]}
    box=Sandbox()
    for qid,code in QUESTIONS.items():
        result=box._run('import networkx as nx\n'+code+'\nprint("probe_finished")')
        report['questions'].append({'qid':qid,**result,'passed':result['status']=='ok' and result['stdout'].strip()=='probe_finished'})
    tasks={r['id']:r for s in (BASE/'taches.jsonl').read_text().splitlines() if (r:=json.loads(s))}
    for tid,mutations in MUTATIONS.items():
        source=(BASE/'solutions'/f'{tid}.py').read_text()
        for name,old,new in mutations:
            if old not in source: raise ValueError('Mutation devenue inapplicable : '+tid+' '+name)
            mutated=source.replace(old,new)
            compile(mutated,'<mutation>','exec')
            result=box._run(mutated+'\n'+tasks[tid]['tests'])
            report['mutations'].append({'tid':tid,'mutation':name,'killed':result['status']=='execution_error',**result})
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0 if all(r['passed'] for r in report['questions']) and all(r['killed'] for r in report['mutations']) else 1

if __name__=='__main__': raise SystemExit(main())

"""Executable examples, NOT Hassan's personal acceptance tests."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from verifdoc.sandbox import Sandbox
samples={
'T11':'G=nx.path_graph(4)\nprint(distances_limitees(G,0,2))',
'T12':'G=nx.DiGraph()\nG.add_edge("s","t",cout=9)\nG.add_edge("s","a",cout=2)\nG.add_edge("a","t",cout=3)\nprint(cout_itineraire(G,"s","t"))',
'T13':'G=nx.DiGraph()\nG.add_edge("s","a",debit=2)\nG.add_edge("a","t",debit=2)\nG.add_edge("s","b",debit=3)\nG.add_edge("b","t",debit=3)\nprint(coupe_reseau(G,"s","t"))',
'T14':'G=nx.DiGraph()\nG.add_edge("A","C",temps=8)\nG.add_edge("B","C",temps=2)\nprint(distances_depots(G,["A","B"]))',
'T15':'G=nx.DiGraph()\nG.add_node("s",demande=-3)\nG.add_node("t",demande=3)\nG.add_edge("s","a",capacite=2,cout=1)\nG.add_edge("a","t",capacite=2,cout=1)\nG.add_edge("s","t",capacite=2,cout=5)\nprint(transport_minimal(G))'}
if __name__=='__main__':
    rows=[]
    for tid,code in samples.items():
        source=Path('plan/contributions/hassan/solutions',tid+'.py').read_text()
        rows.append({'tid':tid,'kind':'exploration_not_personal_tests','example':code,'result':Sandbox().execute(source+'\n'+code)})
    print(json.dumps(rows,ensure_ascii=False,indent=2))

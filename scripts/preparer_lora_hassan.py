"""Deterministic corpus-derived drafts; no human review claimed."""
import inspect
import importlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'plan/contributions/hassan/lora'
HELDOUT={'all_shortest_paths','single_source_all_shortest_paths','all_pairs_all_shortest_paths',
         'average_shortest_path_length','multi_source_dijkstra','negative_edge_cycle',
         'find_negative_cycle','johnson','astar_path','min_cost_flow'}

def main():
    import networkx
    assert networkx.__version__=='3.7'
    records=[]
    for path in sorted((ROOT/'donnees/corpus').glob('networkx*.jsonl')):
        for line in path.read_text().splitlines():
            row=json.loads(line)
            module,_,name=row['id'].rpartition('.')
            if module not in ('networkx.algorithms.flow','networkx.algorithms.shortest_paths'):
                continue
            obj=getattr(importlib.import_module(module),name)
            if not callable(obj): continue
            records.append((row,obj,name))
    groups={'train':[r for r in records if r[2] not in HELDOUT][:50],
            'test':[r for r in records if r[2] in HELDOUT]}
    assert len(groups['train'])==50 and len(groups['test'])==10
    for split, rows in groups.items():
        output=[]
        for row,obj,name in rows:
            symbol=row['id']; signature=str(inspect.signature(obj)); citation=symbol+'#0'
            answer={'reponse':f'La signature de {name} est {signature}. [{citation}]','symboles':[symbol],'code':''}
            output.append({'messages':[
                {'role':'system','content':'Réponds uniquement en JSON avec reponse, symboles et code. Cite les sources ; code est vide si aucun programme n’est demandé.'},
                {'role':'user','content':f'Quelle est la signature publique complète de {symbol} dans NetworkX 3.7 ?\nSources : [{citation}] {symbol}{signature}\n{row["doc"].splitlines()[0]}'},
                {'role':'assistant','content':json.dumps(answer,ensure_ascii=False)}]})
        (BASE/(split+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in output))
    print('50 train / 10 test, symboles disjoints ; brouillons de format/signature, relecture humaine requise.')

if __name__=='__main__': main()

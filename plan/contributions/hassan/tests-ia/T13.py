# Généré par IA : vérification technique, rédaction personnelle de Hassan encore requise.
import networkx as nx

def verifier_coupe(G, s, t, attendu):
    valeur, S, T = coupe_reseau(G, s, t)
    S, T = set(S), set(T)
    assert valeur == attendu
    assert s in S and t in T
    assert not S & T
    assert S | T == set(G)
    capacite = sum(d['debit'] for u, v, d in G.edges(data=True) if u in S and v in T)
    assert capacite == valeur

G = nx.DiGraph()
G.add_edge('s', 'a', debit=2)
G.add_edge('a', 't', debit=2)
G.add_edge('s', 'b', debit=3)
G.add_edge('b', 't', debit=3)
G.add_edge('t', 's', debit=100)  # Ne pas compter les arcs T vers S.
G.add_node('isole')
verifier_coupe(G, 's', 't', 5)
H = nx.DiGraph()
H.add_nodes_from(['s', 't', 'isole'])
verifier_coupe(H, 's', 't', 0)
H.add_edge('s', 't', debit=0)
verifier_coupe(H, 's', 't', 0)
H['s']['t']['debit'] = 7
verifier_coupe(H, 's', 't', 7)

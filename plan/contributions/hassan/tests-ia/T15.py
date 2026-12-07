# Généré par IA : vérification technique, rédaction personnelle de Hassan encore requise.
import networkx as nx

def verifier_transport(G, attendu):
    avant = G.copy()
    resultat = transport_minimal(G)
    assert resultat is not None
    cout, flot = resultat
    assert cout == attendu
    assert set(flot) == set(G)
    for u in G:
        assert set(flot[u]) == set(G.successors(u))
    for u, v, d in G.edges(data=True):
        assert 0 <= flot[u][v] <= d.get('capacite', float('inf'))
    for n, d in G.nodes(data=True):
        entrant = sum(flot[u][n] for u in G.predecessors(n))
        sortant = sum(flot[n].values())
        assert entrant - sortant == d['demande']
    assert sum(flot[u][v] * d['cout'] for u, v, d in G.edges(data=True)) == cout
    assert dict(G.nodes(data=True)) == dict(avant.nodes(data=True))
    assert dict(((u, v), d) for u, v, d in G.edges(data=True)) == dict(((u, v), d) for u, v, d in avant.edges(data=True))

G = nx.DiGraph()
G.add_nodes_from([('s', {'demande': -3}), ('a', {'demande': 0}), ('t', {'demande': 3})])
G.add_edge('s', 'a', capacite=2, cout=1)
G.add_edge('a', 't', capacite=2, cout=1)
G.add_edge('s', 't', capacite=2, cout=5)
verifier_transport(G, 9)
H = G.copy()
H.nodes['t']['demande'] = 4
assert transport_minimal(H) is None
H = G.copy()
H['s']['t']['capacite'] = 0
assert transport_minimal(H) is None
H = nx.DiGraph()
H.add_nodes_from([('s', {'demande': -1}), ('t', {'demande': 1})])
assert transport_minimal(H) is None
H.add_edge('s', 't', capacite=1, cout=-2)
verifier_transport(H, -2)
# Deux flots optimaux distincts : contrôler leurs propriétés, pas un dictionnaire unique.
H = nx.DiGraph()
H.add_nodes_from((n, {'demande': d}) for n, d in [('s', -1), ('a', 0), ('b', 0), ('t', 1)])
for u, v in [('s', 'a'), ('a', 't'), ('s', 'b'), ('b', 't')]:
    H.add_edge(u, v, capacite=1, cout=1)
verifier_transport(H, 2)
H = nx.DiGraph()
H.add_node('seul', demande=0)
verifier_transport(H, 0)
# Contrat précisé : une capacité absente est infinie.
H = nx.DiGraph()
H.add_nodes_from([('x', {'demande': 0}), ('y', {'demande': 0})])
H.add_edge('x', 'y', cout=-1)
H.add_edge('y', 'x', cout=0)
try:
    transport_minimal(H)
except nx.NetworkXUnbounded:
    pass
else:
    raise AssertionError('Un cycle négatif de capacité infinie doit lever NetworkXUnbounded')

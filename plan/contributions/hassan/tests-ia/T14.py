# Généré par IA : vérification technique, rédaction personnelle de Hassan encore requise.
import networkx as nx
G = nx.DiGraph()
G.add_edge('A', 'C', temps=8, weight=1)
G.add_edge('B', 'C', temps=2, weight=100)
G.add_node('Z')
assert distances_depots(G, ['A', 'B']) == {'A': 0, 'B': 0, 'C': 2}
assert distances_depots(G, ['A']) == {'A': 0, 'C': 8}
assert distances_depots(G, ['C']) == {'C': 0}
G.add_edge('C', 'D')
G.add_edge('D', 'E', temps=0)
assert distances_depots(G, ['A', 'B']) == {'A': 0, 'B': 0, 'C': 2, 'D': 3, 'E': 3}
assert distances_depots(G, ['A', 'A', 'B']) == distances_depots(G, ['A', 'B'])
assert distances_depots(G, iter(['A', 'B'])) == {'A': 0, 'B': 0, 'C': 2, 'D': 3, 'E': 3}
try:
    distances_depots(G, [])
except ValueError:
    pass
else:
    raise AssertionError('Des dépôts vides doivent lever ValueError')

# Généré par IA : vérification technique, rédaction personnelle de Hassan encore requise.
import networkx as nx
G = nx.path_graph(4)
G.add_node(9)
assert distances_limitees(G, 0, 2) == {0: 0, 1: 1, 2: 2}
assert distances_limitees(G, 0, 0) == {0: 0}
assert distances_limitees(G, 0, 10) == {0: 0, 1: 1, 2: 2, 3: 3}
assert distances_limitees(G, 9, 3) == {9: 0}
H = nx.DiGraph([(0, 1), (1, 2), (0, 2), (2, 0)])
assert distances_limitees(H, 0, 1) == {0: 0, 1: 1, 2: 1}
assert distances_limitees(H, 1, 1) == {1: 0, 2: 1}
solo = nx.Graph()
solo.add_node('seul')
assert distances_limitees(solo, 'seul', 0) == {'seul': 0}
try:
    distances_limitees(G, 0, -1)
except ValueError:
    pass
else:
    raise AssertionError('Une limite négative doit lever ValueError')

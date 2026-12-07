# Généré par IA : vérification technique, rédaction personnelle de Hassan encore requise.
import networkx as nx
G = nx.DiGraph()
G.add_edge('s', 't', cout=9, weight=1)
G.add_edge('s', 'a', cout=2, weight=20)
G.add_edge('a', 't', cout=3, weight=30)
G.add_node('z')
assert cout_itineraire(G, 's', 't') == 5
assert cout_itineraire(G, 's', 's') == 0
assert cout_itineraire(G, 's', 'z') is None
assert cout_itineraire(G, 't', 's') is None
H = nx.DiGraph()
H.add_edge('s', 'a')
H.add_edge('a', 't', cout=0)
H.add_edge('s', 't', cout=4)
assert cout_itineraire(H, 's', 't') == 1
assert cout_itineraire(H, 'a', 't') == 0
H.add_edge('s', 'b', cout=1)
H.add_edge('b', 't', cout=0)
assert cout_itineraire(H, 's', 't') == 1  # Deux chemins optimaux acceptés.

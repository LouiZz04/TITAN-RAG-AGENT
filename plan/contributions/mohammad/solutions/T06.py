import networkx as nx
from networkx.algorithms.shortest_paths import bellman_ford_path


def chemin_bellman_ford(graphe, depart, arrivee):
    try:
        return bellman_ford_path(graphe, depart, arrivee, weight="poids")
    except nx.NetworkXNoPath:
        return None

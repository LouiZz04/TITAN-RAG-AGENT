import networkx as nx
from networkx.algorithms.shortest_paths import find_negative_cycle


def verifier_cycle_negatif(graphe, depart):
    try:
        cycle = find_negative_cycle(graphe, depart, weight="poids")
        return True, cycle
    except nx.NetworkXError:
        return False, []

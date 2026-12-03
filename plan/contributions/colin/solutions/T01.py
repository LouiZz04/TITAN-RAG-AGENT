from networkx.algorithms.shortest_paths import dijkstra_path_length


def distance_routiere(graphe, depart, arrivee):
    return dijkstra_path_length(graphe, depart, arrivee, weight="cout")

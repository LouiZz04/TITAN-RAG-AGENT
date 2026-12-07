import networkx as nx
def distances_depots(G, depots):
    depots = set(depots)
    if not depots:
        raise ValueError("aucun dépôt")
    return nx.multi_source_dijkstra_path_length(G, depots, weight="temps")

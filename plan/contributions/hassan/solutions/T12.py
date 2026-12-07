import networkx as nx
def cout_itineraire(G, source, cible):
    try:
        return nx.dijkstra_path_length(G, source, cible, weight="cout")
    except nx.NetworkXNoPath:
        return None

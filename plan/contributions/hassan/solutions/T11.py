import networkx as nx
def distances_limitees(G, source, limite):
    if limite < 0:
        raise ValueError("limite négative")
    return dict(nx.single_source_shortest_path_length(G, source, cutoff=limite))

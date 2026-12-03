from networkx.algorithms.shortest_paths import single_source_dijkstra_path_length


def distances_accessibles(graphe, depart, budget):
    return single_source_dijkstra_path_length(
        graphe, depart, cutoff=budget, weight="cout"
    )

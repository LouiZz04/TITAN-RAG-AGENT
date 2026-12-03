from networkx import NetworkXNoPath, NodeNotFound
from networkx.algorithms.shortest_paths import (
    all_shortest_paths,
    dijkstra_path_length,
)


def itineraires_optimaux(graphe, depart, arrivee):
    for terminal in (depart, arrivee):
        if terminal not in graphe:
            raise NodeNotFound(f"Nœud absent du graphe : {terminal!r}")
    try:
        cout = dijkstra_path_length(graphe, depart, arrivee, weight="cout")
    except NetworkXNoPath:
        return None, []
    chemins = sorted(all_shortest_paths(graphe, depart, arrivee, weight="cout"))
    return cout, chemins

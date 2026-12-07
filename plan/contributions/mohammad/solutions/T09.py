import networkx as nx
from networkx.algorithms.shortest_paths import multi_source_dijkstra


def meilleur_entrepot(graphe, entrepots, client):
    sources = list(entrepots)
    if not sources:
        raise ValueError("La liste des entrepôts ne peut pas être vide.")
    try:
        cout, chemin = multi_source_dijkstra(graphe, sources, target=client, weight="temps")
        return cout, chemin
    except nx.NetworkXNoPath:
        return None, []

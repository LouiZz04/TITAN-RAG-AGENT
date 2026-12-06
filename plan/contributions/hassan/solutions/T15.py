import networkx as nx
def transport_minimal(G):
    try:
        flot = nx.min_cost_flow(G, demand="demande", capacity="capacite", weight="cout")
    except nx.NetworkXUnfeasible:
        return None
    return nx.cost_of_flow(G, flot, weight="cout"), flot

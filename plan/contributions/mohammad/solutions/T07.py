import networkx as nx
from networkx.algorithms.flow import maximum_flow_value


def debit_maximal_reseau(graphe, source, puits):
    try:
        return maximum_flow_value(graphe, source, puits, capacity="debit")
    except nx.NetworkXUnbounded:
        return None

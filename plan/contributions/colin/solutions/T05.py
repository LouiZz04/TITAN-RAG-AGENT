from networkx import NetworkXUnfeasible
from networkx.algorithms.flow import cost_of_flow, min_cost_flow


def expedition_minimale(graphe):
    try:
        flot = min_cost_flow(
            graphe, demand="bilan", capacity="limite", weight="cout"
        )
    except NetworkXUnfeasible:
        return None
    return cost_of_flow(graphe, flot, weight="cout"), flot

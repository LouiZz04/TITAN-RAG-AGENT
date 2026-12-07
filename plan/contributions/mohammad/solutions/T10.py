from networkx.algorithms.flow import cost_of_flow, max_flow_min_cost


def flux_max_cout_min(graphe, source, puits):
    flux = max_flow_min_cost(graphe, source, puits, capacity="capacite", weight="cout")
    debit_sortant = sum(flux[source].values())
    debit_entrant = sum(flux[u].get(source, 0) for u in flux)
    debit_total = debit_sortant - debit_entrant
    cout_total = cost_of_flow(graphe, flux, weight="cout")
    return debit_total, cout_total

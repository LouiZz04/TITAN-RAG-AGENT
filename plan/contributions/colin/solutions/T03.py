from networkx.algorithms.flow import minimum_cut_value


def capacite_minimale_coupure(graphe, source, puits):
    return minimum_cut_value(graphe, source, puits, capacity="limite")

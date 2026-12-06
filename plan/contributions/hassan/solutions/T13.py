import networkx as nx
def coupe_reseau(G, source, puits):
    valeur, (S, T) = nx.minimum_cut(G, source, puits, capacity="debit")
    return valeur, S, T

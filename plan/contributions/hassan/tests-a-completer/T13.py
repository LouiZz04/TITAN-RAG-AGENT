# Squelette assisté par IA ; assertions à écrire personnellement par Hassan.
# La solution est chargée par le validateur avant ce fichier.
import networkx as nx

G = nx.DiGraph()
# A_COMPLETER : deux routes s→a→t et s→b→t ; attribut debit.
valeur, S, T = coupe_reseau(G, source="s", puits="t")
# A_COMPLETER : valeur attendue, appartenance de s/t, disjonction et union.
# A_COMPLETER : recalculer la capacité des arcs allant de S vers T.
# A_COMPLETER : graphe déconnecté et capacité nulle.

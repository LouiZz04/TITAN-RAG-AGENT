"""Adapter for Mohammad's MoteurRecherche, preserving ranking and passage IDs."""
from .recherche import MoteurRecherche, analyser_config


class MohammadSearch:
    def __init__(self, options):
        self.method, splitting = analyser_config(options.get('config', 'bm25_fenetre'))
        self.engine = MoteurRecherche.charger(decoupage=splitting, avec_e5=self.method in ('e5', 'rrf'),
                                             taille_fenetre=options.get('taille_fenetre', 180),
                                             recouvrement=options.get('recouvrement', 40))

    def search(self, query, k):
        return self.engine.rechercher(query, methode=self.method, k=k)


def create(options):
    return MohammadSearch(options)

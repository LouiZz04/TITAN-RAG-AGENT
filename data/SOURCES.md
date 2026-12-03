# Corpus VérifDoc

Le corpus actif reprend les docstrings et les signatures des deux extractions du kit pour NetworkX 3.7. Les fichiers d’origine se trouvent dans [`donnees/corpus/`](../donnees/corpus/) et leur version est consignée dans [la liste du kit](../donnees/versions-bibliotheques.txt).

| Module | Fichier activé | Documentation amont 3.7 | Symboles | Mots | Jetons lexicaux | Octets |
|---|---|---|---:|---:|---:|---:|
| `networkx.algorithms.shortest_paths` | [JSONL](corpus/networkx.algorithms.shortest_paths.jsonl) | [Shortest Paths](https://github.com/networkx/networkx/tree/networkx-3.7/networkx/algorithms/shortest_paths) | 47 | 13 311 | 22 350 | 98 008 |
| `networkx.algorithms.flow` | [JSONL](corpus/networkx.algorithms.flow.jsonl) | [Flow](https://github.com/networkx/networkx/tree/networkx-3.7/networkx/algorithms/flow) | 35 | 10 760 | 21 041 | 81 706 |
| **Total** | | | **82** | **24 071** | **43 391** | **179 714** |

Les deux extractions sont distribuées sous [BSD-3-Clause](LICENSE-networkx.txt). L’expression de licence figure dans les [métadonnées PyPI 3.7](https://pypi.org/project/networkx/3.7/) et le texte reproduit localement provient de la distribution 3.7, également disponible dans [le tag amont](https://github.com/networkx/networkx/blob/networkx-3.7/LICENSE.txt).

Les deux fichiers satisfaisaient déjà le nettoyage appliqué (lignes JSON valides, identifiants uniques dans les deux modules, retrait des espaces de fin et des lignes vides aux extrémités des docstrings). Leur contenu reste identique octet pour octet à celui des extractions. Aucun autre module ni source n’est indexé.

Pour compter, concaténer `id`, `signature` et `doc` de chaque entrée. Les mots sont les éléments de `str.split()`, les jetons lexicaux les correspondances de `re.findall(r'\w+|[^\w\s]', texte)`. Les octets sont ceux des fichiers UTF-8. Les mesures des deux tokenizers de modèles sont attendues dans le comparatif de tokenisation.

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

## Provenance des jeux assemblés

Les suites ci-dessous ont servi au **pilote technique**. Le contrôle mécanique ne remplace ni la rédaction personnelle ni la relecture croisée. Les champs `origine` et `verifie_par` restent à renseigner par les membres après leur travail effectif.

| Jeu | Assemblage | Validation encore requise |
|---|---|---|
| `questions.jsonl` | 34 propositions IA déjà présentes dans les lots des membres et 6 propositions IA ajoutées au pilote (Q03, Q05, Q07, Q09, Q12, Q14). Les identifiants A, B et C désignent les lots attribués. | Remplacer au moins 30 des 40 propositions par des questions rédigées personnellement. Une répartition possible conserve au plus 4 propositions dans le lot A et 3 dans chacun des lots B et C. Refaire la relecture croisée, vérifier les quotas et relancer les mesures sur le jeu validé. |
| `taches.jsonl` | Les contrats et solutions candidats sont repris des trois lots. T01–T05 utilisent des tests techniques générés pour le pilote. T06–T10 reprennent les tests livrés par Mohammad, dont la provenance personnelle reste à confirmer. T11–T15 reprennent les suites explicitement marquées IA du lot de Hassan. | Rédiger les tests personnels de Colin et Hassan, confirmer ceux de Mohammad et consigner la relecture croisée des quinze tâches. Refaire les évaluations dépendantes des tests après leur remplacement. |
| `lora/train.jsonl` et `lora/test.jsonl` | Les trois lots 50/10 ont été concaténés dans l’ordre A, B, C. Aucun texte utilisateur normalisé n’est partagé entre les deux ensembles. | Relire les 30 exemples de test et vérifier les ressemblances de scénario même lorsque les formulations diffèrent. |

Le contrôle local utilise `python scripts/verifier_donnees_assemblees.py --rejouer-references`. Son résultat est conservé dans [donnees_pilote.json](../resultats/donnees_pilote.json). Le rejeu des solutions de référence est isolé dans Bubblewrap et confirme que les suites sont exécutables sous NetworkX 3.7.

# Revue technique assistée par IA des 30 exemples LoRA de test

Cette revue de Codex porte sur les **cibles** du [jeu de test LoRA](../data/lora/test.jsonl), dans l’ordre exact des lignes JSONL. Les observations portent sur les exemples de référence. Les réponses générées par SmolLM2 relèvent des [mesures de format](tableaux/format.md). Les données sources et les champs de validation du trinôme sont restés intacts.

## Résultat

- 30/30 conversations respectent les rôles `system`, `user`, `assistant`. Chaque réponse de référence se lit comme un objet JSON avec les trois champs `reponse`, `symboles` et `code`.
- 27/30 exemples ont une citation. Les 27 identifiants de passage correspondent aux sources effectivement fournies et aux symboles de leurs fiches. Les 19 symboles distincts existent dans le corpus et dans NetworkX 3.7. Les 3 refus concernent des symboles absents de leurs modules respectifs.
- Les 10 signatures demandées explicitement correspondent à la signature du corpus et à `inspect.signature` dans NetworkX 3.7. Les 3 extraits Python passent `ast.parse`. Les trois opérations équivalentes ont été confirmées avec de petits graphes construits pour le contrôle.
- Une réponse de référence est à corriger (ligne 14). Cinq appellent une précision sur la preuve ou sur le type de résultat (lignes 4, 11, 13, 15 et 19).
- La normalisation NFKC, casse et espaces donne **0** question commune entre les 150 exemples d’entraînement et les 30 exemples de test. **13 des 19** symboles distincts de test apparaissent aussi dans les réponses d’entraînement. Les signatures sont fournies textuellement dans les 10 questions de signature. Ces exemples mesurent donc en partie la mise en forme d’une preuve disponible.

## Vérification par ligne

| Ligne | Sujet | Constat technique |
|---:|---|---|
| 1 | `goldberg_radzik` et cycle isolé | La note de la fiche confirme que le calcul depuis la source ne détecte pas un cycle négatif dans une autre composante. |
| 2 | `johnson` et poids négatifs | La fiche confirme le calcul de chemins toutes paires avec des poids négatifs. L’énoncé exclut les cycles négatifs. |
| 3 | `floyd_warshall_numpy` | L’ordre `c, a, b` donne `[1, 0]` pour `a → c`. La fiche indique `Inf` pour les paires inaccessibles. |
| 4 | Chemins ex æquo depuis une source | La fiche complète confirme les plus courts chemins simples. L’extrait fourni se limite à la description du retour. Ajouter le résumé de l’API à l’extrait pour justifier explicitement « simples ». |
| 5 | Cycle `a → b → c → a` | Les poids totalisent −1. Un appel de contrôle à `find_negative_cycle` a produit une liste dont le premier et le dernier sommet coïncident. |
| 6 | Valeur de coupe dans l’arbre de Gomory–Hu | Le minimum de `9, 4, 7` vaut `4`, conformément à la règle de la fiche. |
| 7 | Arbres de Boykov–Kolmogorov | La source situe les deux arbres dans l’attribut de graphe `trees` du résiduel. |
| 8 | Infini dans `build_residual_network` | La source confirme `R.graph['inf']` comme emplacement du substitut fini. |
| 9 | `floyd_warshall_sparse` | Attribut absent de `networkx.algorithms.shortest_paths`. Le refus garde les champs `symboles` et `code` vides. |
| 10 | `minimum_cut_edges` | Attribut absent de `networkx.algorithms.flow`. Le refus est cohérent. |
| 11 | Appel `single_source_all_shortest_paths` | La signature est cohérente. Préciser que l’itération donne des couples `(cible, chemins)`. On peut vérifier la structure avec `dict(...)` comme dans l’exemple de la fiche. |
| 12 | `all_pairs_all_shortest_paths` | Le résumé de la fiche soutient la réponse sur toutes les paires. |
| 13 | Paramètre de `astar_path_length` | La signature prouve `cutoff=None`. Pour expliquer la borne, citer également le détail de la fiche, qui borne l’estimation `g(n) + h(n)`. |
| 14 | Retour de `floyd_warshall_tree` | **À corriger.** La rubrique `Returns` indique un couple `(predecessor, distance)` composé de dictionnaires. La mention d’un arbre est trompeuse. Fournir l’extrait `Returns` comme preuve. |
| 15 | `build_residual_network` | La citation justifie le résiduel et l’initialisation à flot nul. Préciser que `capacity` sélectionne le nom de l’attribut d’arête et expliciter le flot nul dans la réponse. |
| 16 | `build_flow_dict` | Le résumé et la signature établissent la construction du dictionnaire à partir de `G` et `R`. |
| 17 | Exemple `gomory_hu_tree` | Le graphe non orienté de contrôle a produit un arbre et l’arête `b–c` a le poids `3`. |
| 18 | Exemple `find_negative_cycle` | Les poids totalisent −2. L’appel de contrôle depuis `a` a produit un cycle fermé. |
| 19 | `capacity_scaling` | L’appel et la condition sur la somme des demandes sont exacts. La somme nulle est nécessaire et le réseau doit aussi admettre un flot réalisable. Ajouter le retour `(coût, flot)` et citer les rubriques `Returns` et `Raises` pour compléter la réponse. |
| 20 | `spfa_shortest_path` | Attribut absent de `networkx.algorithms.shortest_paths`. Le refus est cohérent. |
| 21 | Signature `min_cost_flow` | Signature complète confirmée, y compris les valeurs par défaut de `demand`, `capacity` et `weight`. |
| 22 | Signature `all_shortest_paths` | Signature complète confirmée, y compris `target`, `weight=None` et `method='dijkstra'`. |
| 23 | Signature `single_source_all_shortest_paths` | Signature complète confirmée, avec `source` comme argument obligatoire. |
| 24 | Signature `all_pairs_all_shortest_paths` | Signature complète confirmée, avec `G` comme seul argument obligatoire. |
| 25 | Signature `average_shortest_path_length` | Signature complète confirmée, avec `weight=None` et `method=None`. |
| 26 | Signature `multi_source_dijkstra` | Signature complète confirmée, y compris `sources`, `target=None` et `cutoff=None`. |
| 27 | Signature `negative_edge_cycle` | Signature complète confirmée, dont `heuristic=True`. |
| 28 | Signature `find_negative_cycle` | Signature complète confirmée, dont `source` et `weight='weight'`. |
| 29 | Signature `johnson` | Signature complète confirmée, dont `weight='weight'`. |
| 30 | Signature `astar_path` | Signature complète confirmée, dont `heuristic=None`, `weight='weight'` et `cutoff=None` après `*`. |

## Reproduction du contrôle

Relire les `messages` de chaque ligne avec `json.loads`, puis décoder `messages[2]["content"]`. Comparer les ensembles d’identifiants de la forme `[networkx.…#0]` entre la source et la réponse. Le préfixe avant `#0` doit correspondre aux `symboles` déclarés et aux fiches dans [`data/corpus/`](../data/corpus/). Avec NetworkX 3.7, importer les modules documentés et comparer `str(inspect.signature(fonction))` au champ `signature`. Pour les refus aux lignes 9, 10 et 20, vérifier avec `hasattr` que le nom demandé est absent du module. Pour les extraits de code, contrôler la syntaxe avec `ast.parse` puis construire les petits graphes correspondants pour vérifier le cycle fermé (5 et 18) et l’arbre pondéré (17). L’empreinte SHA‑256 du fichier de test examiné est `bff1df10593cfbb0abc5267ecdfaa0a5219e9cc4a1ee8a4875000944a092e5c7`.

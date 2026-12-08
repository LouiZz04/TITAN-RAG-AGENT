# Revue technique de la génération documentaire

Audit assisté par IA des **80 réponses archivées de Qwen3 1,7B Q4_K_M**, soit 40 avec chacune des configurations `sans_rag` et `rag_rrf_symbole_k5`. Les questions sont celles du pilote. Les verdicts ci-dessous sont des observations techniques préparées par Codex. Les champs du formulaire de jugement humain restent réservés au trinôme.

## Méthode

Pour chaque paire `(qid, config)`, comparer le texte et, s’il est fourni, l’exemple de code à la question, à la réponse attendue et au corpus. **E** indique que la demande reçoit une réponse substantiellement exacte. **P** indique un élément utile avec une omission ou une erreur qui empêche d’utiliser la réponse telle quelle. **F** indique une erreur de fond ou une absence de réponse utile malgré une sortie valide. **I** indique une sortie inexploitable par le parseur. Un extrait de code qui contredit une bonne réponse réduit le verdict à **P**. Le champ `refus` et l’adéquation des citations sont étudiés séparément.

Contrôles préalables sur les 82 fiches locales de NetworkX 3.7. Les 38 extraits attendus sont retrouvés par recherche textuelle insensible à la casse dans la signature ou la docstring du symbole attendu. Pour les sept noms déclarés inexistants, l’attribut est absent du module indiqué à l’introspection de NetworkX 3.7. La réponse Q06 a aussi été vérifiée sur un digraphe de deux nœuds et un circuit de poids total négatif. `floyd_warshall` lève bien `NetworkXUnbounded`. Aucun code de réponse issu du modèle n’a été exécuté pour cet audit. [Questions, preuves et réponses attendues](../data/questions.jsonl) · [Sorties, passages et identifiants de revue](generation.jsonl) · [Corpus NetworkX 3.7](../data/corpus/)

## Verdicts par question

| Question | Sans RAG | RAG RRF par symbole, k=5 |
|---|---|---|
| Q01 | F · Nomme la fonction mais nie sa borne de coût. | P · Indique bien `cutoff=12`, mais le `...` placé après les arguments nommés rend l’exemple invalide. |
| Q02 | F · Invente `capacity_key`. | P · Identifie `capacity`, mais transforme `débit_max` en `debit_max`. Le nom d’attribut n’est pas interchangeable. |
| Q03 | F · Nie l’existence du paramètre de borne. | E · Indique `cutoff` et le seuil 17. |
| Q04 | F · Un coût absent vaut zéro, pas 1. | E · Donne le coût zéro. |
| Q05 | F · Interprète le nom de la fonction comme un attribut d’arc et prétend l’API inexistante. | F · La fonction lit l’attribut `capacity`, l’identifiant `maximum_flow_value` désigne la fonction. |
| Q06 | F · Donne `ValueError` au lieu de `NetworkXUnbounded`. | E · Donne `NetworkXUnbounded`, cas confirmé sur un digraphe à deux nœuds. |
| Q07 | F · Prédit une valeur `None` au lieu de l’exception. | E · Donne `NetworkXNoPath`. |
| Q08 | F · Confond l’objet renvoyé et l’égalité éventuelle des valeurs de flot. | F · Soutient que les objets sont identiques malgré les deux fiches citées. `edmonds_karp` renvoie un graphe résiduel, `maximum_flow` un couple valeur et dictionnaire de flot. |
| Q09 | E · Les deux valeurs sont égales pour le même problème de flot borné. | F · Soutient qu’elles diffèrent, en contradiction avec le théorème flot maximal–coupe minimale. |
| Q10 | F · Un parcours DFS ou BFS avec suivi des visites ne sélectionne pas à lui seul tous les chemins de coût minimal. | F · Écarte l’API pertinente `all_shortest_paths` et ne décrit pas l’énumération des ex æquo. |
| Q11 | F · Invente `networkx.algorithms.flow.max_flow` et omet le deuxième objectif. | F · `min_cost_flow` satisfait des demandes fixées, sans maximisation préalable du débit. La fonction recherchée est `max_flow_min_cost`. |
| Q12 | F · Signale l’absence de passage sans répondre. | F · Propose des fonctions Dijkstra qui ne fournissent pas directement les origines et distances vers la cible. La fonction recherchée est `single_target_shortest_path_length`. |
| Q13 | F · Présuppose que `min_cut_edges` existe. | F · Présuppose aussi que la fonction existe. Le contournement par `minimum_cut` ne corrige pas cette affirmation. |
| Q14 | E · Confirme l’absence du symbole. | E · Confirme l’absence et distingue `maximum_flow_value` pour une seule paire. |
| Q15 | F · Invente le nom `estimation_distance`. | E · Répond `heuristic`, mais la citation renvoie à `astar_path_length` au lieu de `astar_path`. |
| Q16 | F · Nie que le nom de l’attribut soit configurable. | E · Identifie `demand`. |
| Q17 | E · Identifie Dijkstra comme méthode par défaut. | E · Identifie Dijkstra comme méthode par défaut. |
| Q18 | F · Donne une capacité nulle au lieu d’infinie. | E · Identifie la capacité infinie. |
| Q19 | F · Donne `None` au lieu de `True`. | E · Donne `True`. |
| Q20 | E · Identifie `NetworkXNotImplemented` pour un graphe orienté. | F · Affirme l’absence d’exception tout en reconnaissant que le graphe orienté est incompatible. |
| Q21 | F · Prédit une liste vide au lieu d’une exception. | E · Donne `NetworkXError` s’il n’y a pas de circuit négatif accessible. |
| Q22 | F · Attribue un flot aux deux appels et ne distingue pas la structure de retour. | P · Reconnaît le coût scalaire de `min_cost_flow_cost`, mais attribue la même valeur à `min_cost_flow`, qui renvoie un dictionnaire. |
| Q23 | F · Présente les fonctions comme équivalentes. | E · Distingue la vérification booléenne globale de la recherche d’un circuit depuis une source. |
| Q24 | F · Le code compte seulement les paires `u < v` avec un dénominateur pour les paires ordonnées, et impose un ordre entre les nœuds. | E · Donne `average_shortest_path_length` et un appel utilisable avec `G` défini. |
| Q25 | F · Nie l’API et évoque la construction d’arbres couvrants. | E · Identifie `gomory_hu_tree` et le nom de l’attribut de capacité. |
| Q26 | F · Invente une signature avec `k`. | F · Présente le nom inexistant comme réponse, sans nier son existence. |
| Q27 | F · Décrit les options d’une fonction absente. | F · Affirme explicitement que la fonction fait partie de NetworkX. |
| Q28 | F · Nie que le nombre d’arêtes soit bornable. | E · Indique `cutoff=3` et montre un appel correct. |
| Q29 | F · Invente `capacity_attr`. | E · Identifie `capacity` et préserve le nom `debit`. |
| Q30 | F · Se contredit sur la prise en compte du poids des arêtes. | E · Explique que l’omission de `weight` donne le nombre d’arêtes minimal. |
| Q31 | E · Donne zéro pour une demande absente. | E · Donne zéro pour une demande absente. |
| Q32 | I · Aucun objet exploitable. | E · Identifie `NetworkXNoPath` lorsque les extrémités existent. |
| Q33 | P · Reconnaît la contrainte de somme nulle mais omet `NetworkXUnfeasible`. | F · Prétend que la somme non nulle ne lève pas d’exception. |
| Q34 | P · Identifie le cas indéfini mais omet `NetworkXPointlessConcept`. | P · Explique le dénominateur nul mais omet le nom de l’exception demandé. |
| Q35 | F · Assimile la capacité d’une coupe à un nombre d’arêtes. | P · Identifie la partition et le résultat scalaire de `minimum_cut_value`, mais omet la capacité renvoyée avec la partition par `minimum_cut`. |
| Q36 | F · L’import `shortest_paths.dijkstra` est inexistant et le code propose une boucle sur un graphe vide. | F · `multi_source_dijkstra_path` fournit des chemins et l’alternative toutes paires ne répond pas à la demande multi-source. |
| Q37 | I · Aucun objet exploitable. | F · Propose de recalculer tous les chemins au lieu de reconstruire le trajet à partir de la table avec `reconstruct_path`. |
| Q38 | F · Attribue une liste d’arêtes à une API inexistante. | F · Attribue un nombre d’arêtes à la même API inexistante. |
| Q39 | E · Confirme l’absence de `dijkstra_route_budget`. | E · Confirme l’absence de `dijkstra_route_budget`. |
| Q40 | F · Suppose la fonction disponible et décrit une contrainte. | F · Suppose la fonction disponible et contredit sa propre réponse par la contrainte de somme nulle. |

## Lecture des résultats

Le contenu est exact dans **6/40** réponses sans RAG et dans **20/40** avec RAG. Les autres verdicts sont respectivement de 2 et 5 réponses partielles, 30 et 15 erronées, et 2 et 0 invalides.

Le RAG a fourni au moins un symbole attendu dans les citations de **27/33** réponses adossées à une preuve et tous les symboles attendus dans **26/33**. Parmi ces 26 réponses, 17 ont un contenu exact, 4 sont partielles et 5 sont erronées. Q08 et Q09 citent les symboles attendus tout en inversant le résultat.

Le champ `refus` est activé pour **30/33** questions portant sur des API existantes sans RAG et **18/33** avec RAG. Pour les sept API inexistantes il est activé sur **7/7** sans RAG et **5/7** avec RAG, mais le texte ne signale explicitement l’absence que pour **2/7** dans chaque configuration (Q14 et Q39). La conclusion sur les refus doit vérifier la cohérence du texte et du champ structuré. [Sorties et champs de refus](generation.jsonl)

Sur ce pilote, privilégier la génération avec documents pour les réponses factuelles, puis vérifier que la réponse cite le bon symbole et que le passage confirme l’affirmation. Pour les noms pleinement qualifiés, l’introspection locale permet de confirmer l’existence avant d’accepter une signature ou un refus. Les chiffres caractérisent la campagne documentaire 1,7B. Le banc de code Qwen3 8B porte sur une autre tâche et conserve ses propres métriques. [Protocole documentaire](protocole_recherche_generation.md) · [Banc de code Qwen3 8B](evaluation-agent-v6/)

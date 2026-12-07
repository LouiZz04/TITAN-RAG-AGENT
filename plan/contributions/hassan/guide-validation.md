# Lot de Hassan — brouillons du 6 décembre 2026

Aucune validation humaine n’est déclarée. `auteur: C` désigne le lot attribué, pas une affirmation de rédaction humaine. Questions et solutions proposées avec l’aide de Codex. `origine` et `verifie_par` restent null. Mise à jour du 7 décembre : les tests IA de `tests-ia/` sont intégrés aux tâches comme références techniques. Les squelettes personnels de `tests-a-completer/` restent à compléter par Hassan, puis Colin réalise la relecture croisée. Les champs `origine_tests: ia_non_relue` et `redaction_personnelle_tests: false` ne doivent changer qu’après rédaction effective et examen de la provenance. Ne pas assembler ces brouillons dans les données finales avant cette étape.

## Questions

Q28–Q40 respectent la répartition 2 paramètres, 2 défauts, 3 exceptions, 1 comparaison, 2 reformulations et 3 inexistants. Relire chaque réponse dans les fiches du corpus, choisir un extrait probant si utile et vérifier les noms inventés par introspection. La limite IA est collective : au maximum 10 questions sur 40. Une reformulation superficielle ne change pas la provenance. Conserver les propositions non retenues hors du jeu final et rédiger personnellement les questions nécessaires. Ne remplir `origine: ia_relue` qu’après relecture effective ; ne mettre `humain` que pour une question réellement rédigée par un membre.

## Tests à écrire personnellement

Précisions à apporter aux questions, notées à la demande de Hassan après prise de connaissance des propositions (sans validation humaine) :

- **Q32** : préciser que la source et la cible existent toutes les deux dans le graphe ; le cas étudié est l'absence de chemin entre ces deux sommets.
- **Q37** : préciser que `predecessors` est la table renvoyée par `floyd_warshall_predecessor_and_distance`, et non une table quelconque de prédécesseurs.
- La validation humaine et la répartition du quota collectif des questions d'origine IA restent en attente. Aucun champ `origine` ou `verifie_par` n'est modifié.

Écrire les assertions dans le champ `tests` de chaque ligne de `taches.jsonl`, avec les imports et la construction du graphe. Le script de validation les exécutera dans le sandbox avec la solution séparée. Ne jamais transmettre tests et solutions au modèle évalué.

| Tâche | Cas à construire et propriété attendue |
|---|---|
| T11 | Chaîne de quatre nœuds : à limite 2, garder les distances 0, 1, 2 et exclure le dernier sommet. Limite 0 : source seule. Ajouter un sommet isolé. Limite négative : ValueError. |
| T12 | Comparer un arc direct de coût 9 à deux arcs de coûts 2 et 3 : résultat 5. Tester un attribut absent qui vaut 1, source égale à cible (0), et cible existante inaccessible (None). |
| T13 | Construire deux routes indépendantes de capacités 2 et 3 : coupe de valeur 5. Vérifier source dans S, puits dans T, S et T disjoints, leur union égale aux sommets et la somme des capacités de S vers T égale à la valeur. Ne pas imposer une partition unique. Tester aussi des sommets déconnectés (valeur 0). |
| T14 | Deux dépôts, dont le second est plus proche d’un client : prendre le minimum réel. Les dépôts ont distance 0. Un sommet inaccessible est absent. Vérifier un attribut absent (1) et des dépôts vides (ValueError). |
| T15, difficile | Offre -3 et demande +3 ; route bon marché de capacité 2 et coût unitaire 2, route chère de capacité 2 et coût unitaire 5 : coût total 9. Vérifier conservation du flot, capacités et coût recalculé. Ajouter somme des demandes non nulle et capacité insuffisante (None). Tester un cycle négatif de capacité infinie (NetworkXUnbounded). Comparer G avant/après pour vérifier l’absence de mutation. |

Pour chaque test, modifier temporairement une copie de la solution (mauvais attribut, valeur constante, mauvaise gestion d’exception) : le test doit échouer. Un test passant seulement sur la bonne solution ne prouve pas sa capacité à détecter une erreur.

## LoRA

50 exemples d’entraînement et 10 de test produits à partir des signatures réelles de NetworkX 3.7, avec symboles disjoints entre les deux fichiers de Hassan. Ce lot cible le format et l’introspection ; il ne constitue pas un jeu diversifié de génération de programmes. Les exemples sont des propositions non relues. Relire au moins les dix exemples de test et consigner identifiant de ligne, correction et date. Avant assemblage, vérifier également les scénarios contre les lots de Colin et Mohammad : l’absence de doublons exacts n’exclut pas les paraphrases ni les fuites sémantiques.

## Échéances

Le dépôt de données du vendredi 4 est passé ; aucune date de commit n’est antidatée. Interfaces/isolation : mardi 8. Intégration de la configuration de recherche retenue : jeudi 10 avant 18 h. BM25 de Mohammad est branché ; le choix final E5/RRF reste à mesurer et confirmer. Le banc de 225 essais correspond à 15 tâches × 5 essais × 3 configurations et attend des tâches validées et un serveur local opérationnel.

## Écriture dans des fichiers Python séparés

Les fichiers `tests-a-completer/T11.py` à `T15.py` contiennent uniquement des squelettes assistés par IA, sans assertions personnelles. Compléter les graphes, appels et assertions, puis retirer chaque commentaire `A_COMPLETER` lorsqu'il a été traité. Ne pas recopier la solution et ne pas définir des fonctions de test sans les appeler : le validateur exécute un script Python ordinaire, pas pytest.

L'importeur vérifie la syntaxe, la présence d'au moins une assertion et l'absence de marqueurs incomplets. Ces contrôles ne prouvent ni la qualité des tests ni leur origine humaine. Il ne lance pas le code et ne modifie que `tests`. Les validations et le statut restent inchangés.

Pour une tâche terminée :

```bash
.venv/bin/python scripts/integrer_tests_hassan.py --ids T11
.venv/bin/python scripts/integrer_tests_hassan.py --ids T11 --appliquer
.venv/bin/python scripts/valider_lot_hassan.py --tests --ids T11
```

La première commande affiche les identifiants dont les tests changeraient sans écrire le JSONL. La deuxième sauvegarde le fichier précédent dans `.cache/sauvegardes-tests/`, puis sérialise le contenu du fichier Python dans `tests`, avec les retours à la ligne et guillemets correctement échappés. Une erreur de préparation n'applique aucune modification. Une nouvelle application peut remplacer les tests précédents, dont une sauvegarde est conservée.

Pour les cinq tâches, omettre `--ids`. Après correction d'un fichier Python, refaire l'aperçu, l'import et l'exécution : le validateur lit le JSONL, pas les squelettes.

Le validateur utilise désormais les codes de sortie suivants : 0 = contrôles demandés réussis, 1 = échec d'un contrôle ou d'une exécution, 2 = au moins un test demandé n'est pas encore écrit. Un code 0 ne représente jamais une validation humaine. Inspecter `task_runs` pour stdout/stderr et `human_pending` pour les relectures encore nécessaires.

Le contrat proposé de T15 a été clarifié le 7 décembre : une capacité présente est un entier non négatif ; une capacité absente vaut l’infini. Le test du cycle négatif non borné est donc cohérent. Cette précision technique reste soumise à votre relecture.

## Depuis VS Code

Ouvrir le dépôt comme dossier de travail. Garder actif l'onglet `tests-a-completer/T11.py` (ou T12–T15), enregistrer avec Ctrl+S, puis utiliser **Terminal → Exécuter la tâche…** :

1. `Hassan : 1 - Aperçu des tests du fichier actif` vérifie la syntaxe et les marqueurs, puis affiche les changements prévus sans écrire.
2. `Hassan : 2 - Importer les tests du fichier actif` modifie seulement le champ `tests`, avec sauvegarde.
3. `Hassan : 3 - Exécuter les tests importés du fichier actif` utilise le sandbox ; il lit le JSONL et non le contenu non enregistré de l'éditeur.
4. `Hassan : 4 - Vérifier les cinq tâches importées` exécute l'ensemble après import de chacun des cinq fichiers.

Les tâches ne sont pas exécutées automatiquement à l'ouverture. Garder l'onglet T11–T15 actif pour les trois premières commandes. Un échec de Bubblewrap indique une isolation indisponible : ne pas remplacer le sandbox par une exécution directe. La pertinence des assertions doit être examinée séparément de ces contrôles syntaxiques et d'exécution. Aucun résultat automatique ne renseigne `verifie_par`.

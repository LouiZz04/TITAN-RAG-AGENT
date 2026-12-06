# Lot de Hassan — brouillons du 6 décembre 2026

Aucune validation humaine n’est déclarée. `auteur: C` désigne le lot attribué, pas une affirmation de rédaction humaine. Questions et solutions proposées avec l’aide de Codex. `origine` et `verifie_par` restent null. Les tests de tâches sont volontairement vides : Hassan doit les écrire personnellement, puis Colin réalise la relecture croisée. Ne pas assembler ces brouillons dans les données finales avant cette étape.

## Questions

Q28–Q40 respectent la répartition 2 paramètres, 2 défauts, 3 exceptions, 1 comparaison, 2 reformulations et 3 inexistants. Relire chaque réponse dans les fiches du corpus, choisir un extrait probant si utile et vérifier les noms inventés par introspection. La limite IA est collective : au maximum 10 questions sur 40. Une reformulation superficielle ne change pas la provenance. Conserver les propositions non retenues hors du jeu final et rédiger personnellement les questions nécessaires. Ne remplir `origine: ia_relue` qu’après relecture effective ; ne mettre `humain` que pour une question réellement rédigée par un membre.

## Tests à écrire personnellement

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

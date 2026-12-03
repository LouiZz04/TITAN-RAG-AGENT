# Contributions au lot v0.1

Périmètre commun à tous les fichiers, NetworkX **3.7**, exclusivement `networkx.algorithms.shortest_paths` et `networkx.algorithms.flow`. Les constructions usuelles `Graph` et `DiGraph` servent à préparer les exemples.

| Auteur | Questions | Paramètre | Défaut | Exception | Comparaison | Reformulation | Inexistant | Tâches | Dont difficiles | LoRA entraînement/test | Relecteur |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---|
| A · Colin GHANEM | Q01–Q14 | 3 | 2 | 2 | 2 | 3 | 2 | T01–T05 | 2 | 50/10 | B |
| B · Mohammad SWAYDAN | Q15–Q27 | 2 | 3 | 2 | 2 | 2 | 2 | T06–T10 | 2 | 50/10 | C |
| C · Hassan HUSSEIN DIT SAFADI | Q28–Q40 | 2 | 2 | 3 | 1 | 2 | 3 | T11–T15 | 1 | 50/10 | A |
| **Total** | **40** | **7** | **7** | **7** | **5** | **7** | **7** | **15** | **5** | **150/30** | |
| **Minimum du kit** | **40** | **6** | **6** | **6** | **5** | **6** | **6** | **15** | **5** | **150/30** | |

## Fichiers à remettre le vendredi 4 décembre

Chaque membre commite sur sa branche avec l’identité déclarée dans `verifdoc.json` et transmet le hash pour la relecture. Utiliser un dossier par membre dans `plan/contributions/` (`colin`, `mohammad`, `hassan`). Les formats complets sont illustrés dans [les exemples du kit](../exemples/).

- `questions.jsonl` reprend `id`, `question`, `type`, `preuves`, `reponse_attendue`, `symboles_attendus`, `auteur`, `verifie_par` et `origine`. Les questions sont en français. Chaque preuve porte un `symbole` qualifié et peut avoir un extrait `contient`. Une reformulation omet le nom de la fonction dans la question. Un cas inexistant a `preuves: []` et `symboles_attendus: []` et motive le refus. Utiliser `humain` pour une question rédigée par l’auteur et `ia_relue` après relecture humaine d’une proposition d’IA. À 40 questions, dix au maximum peuvent être d’origine IA.
- `taches.jsonl` reprend `id`, `enonce`, `tests`, `symboles_utiles`, `difficulte`, `auteur`, `verifie_par`. L’auteur écrit les `assert` et précise le contrat, notamment les retours, les exceptions et les cas limites. Fournir `solutions/Txx.py` pour chaque tâche. Une tâche difficile combine deux fonctions ou traite un cas limite. Garder les tests et la solution cachés au modèle.
- `lora/train.jsonl` et `lora/test.jsonl` contiennent chacun un objet `messages` par ligne avec les rôles `system`, `user`, `assistant`. La réponse `assistant.content` est une chaîne JSON dont les trois clés sont `reponse` (chaîne), `symboles` (liste) et `code` (chaîne). Citer les sources fournies sous la forme `[id#0]` si chaque fiche symbole est utilisée comme passage unique. Réserver au test des scénarios distincts dès la rédaction, y compris entre lots des membres. Chacun relit et consigne la relecture de ses dix exemples de test.
- Mohammad livre aussi `resultats/tokenisation.csv` et l’explication associée. Identifier les deux tokenizers et versions, mesurer tokens par mot et par caractère sur la documentation anglaise, les questions françaises et le code Python, commenter trois segmentations et rapporter le coût d’un prompt RAG à cinq passages à la fenêtre de contexte.

## Relecture et assemblage le samedi 5 décembre avant 18 h

Le champ `verifie_par` reste vide tant que le relecteur indiqué dans le tableau n’a pas contrôlé la réponse et sa preuve ou relu et exécuté les tests de l’auteur sur la solution de référence avec NetworkX 3.7. Le relecteur consigne le nombre d’annotations retouchées et les raisons. Pour le code reçu, utiliser un environnement isolé sans secrets ni réseau.

Après relecture, assembler par ordre d’identifiant dans `data/questions.jsonl` et `data/taches.jsonl`, et regrouper les lots LoRA dans `data/lora/train.jsonl` et `data/lora/test.jsonl`. Vérifier les quotas, les ID uniques, les symboles et extraits, puis comparer les messages complets et les textes utilisateur sans le bloc de sources entre les deux ensembles. La vérification humaine couvre aussi les paraphrases du même scénario. Intégrer le comparatif de Mohammad, lancer `python verifier_depot.py .` et transmettre à Colin les commits et les écarts avant sa relecture de publication.

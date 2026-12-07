# Préparation de relecture de Mohammad par Hassan

Statut : contrôle préparatoire automatique/IA, aucune validation humaine. Ne pas modifier `verifie_par` avant la relecture effective par Hassan.

Fichiers : `../mohammad/questions.jsonl`, `taches.jsonl`, `solutions/`, `lora/`.

- Q15–Q27 : retrouver chaque preuve dans le corpus ; vérifier les réponses, les conditions des exceptions et l’absence des deux fonctions inventées. Q19 cite une signature : vérifier que les passages du moteur incluent bien la signature, pas seulement la docstring.
- Q24 : la moyenne exige un graphe connecté (fortement connecté pour un graphe orienté). Examiner si la réponse doit préciser ces conditions.
- T06 : vérifier chemin pondéré avec une arête négative, inaccessible, et que les chemins optimaux multiples ne sont pas rejetés à tort.
- T07 : préciser que l’absence d’une capacité sur une seule arête ne rend pas nécessairement le flot non borné : il faut un chemin source-puits de capacité infinie.
- T08 : les tests actuels ne vérifient ni l’existence des arêtes du cycle ni la somme strictement négative des poids. Ajouter personnellement ces propriétés. Tester aussi un cycle négatif dans une composante inaccessible depuis la source.
- T09 : couvrir un client qui est lui-même un dépôt, un attribut temps absent et des ex aequo ; accepter tout chemin optimal.
- T10 : recalculer les coûts à la main. Ajouter un cas où une véritable concurrence entre routes impose un choix de coût ; vérifier les arcs entrants dans la source si autorisés par le contrat.
- LoRA : vérifier réponses et signatures, puis rechercher des paraphrases communes entre train et test et entre membres. Le validateur existant ne vérifie que l’égalité exacte des conversations.

La déclaration IA de Mohammad indique des brouillons assistés : ne pas considérer `origine: null` comme `humain`. Résoudre le quota collectif avec le trinôme sans effacer la provenance.

Table à compléter par Hassan pour chaque Q15–Q27 et T06–T10 : identifiant, preuve consultée, contrôle exécuté, correction proposée, décision, date. L’exécution de tests automatiques ne remplace pas cette décision.

Contrôle technique du 7 décembre : les cinq solutions passent dans le sandbox ; le validateur original de Mohammad, exécuté via `scripts/valider_mohammad_isole.py`, signale zéro point à corriger selon ses contrôles. Résultats : `resultats/hassan/partie3/mohammad-relecture.json` et `validateur-mohammad.txt`. Cela ne clôt aucun des points de relecture humaine ci-dessus.

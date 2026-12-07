# Livraison technique partie 3 — Hassan — 7 décembre 2026

Branche `hassan/agent-sandbox`, identité Git Hassan HUSSEIN DIT SAFADI. Aucun push, aucune fusion vers main, aucun des 225 essais exécuté. Ce document décrit une livraison technique à relire, pas une validation académique ni un tag v0.3 collectif.

## Livrables

- `questions.jsonl` : 13 propositions Q28–Q40, catégories conformes ; preuves retrouvées dans le corpus NetworkX 3.7, signatures et noms inexistants vérifiés. Q32 précise la présence des deux sommets ; Q37 précise l’origine de la table des prédécesseurs. Les 13 propositions sont explicitement IA et restent hors des données finales. `origine` et `verifie_par` restent null.
- `taches.jsonl`, `solutions/`, `tests-ia/` : cinq tâches dont T15 difficile, solutions vérifiées par exécution, cinq suites IA intégrées. T15 autorise explicitement une capacité absente, donc infinie. Aucune correction des solutions de référence n’a été nécessaire. Les squelettes `tests-a-completer/` restent disponibles pour la rédaction personnelle obligatoire. Les marqueurs IA et absence de rédaction personnelle restent explicites.
- `lora/train.jsonl`, `lora/test.jsonl` : 50/10 exemples, 60 signatures vérifiées, aucun doublon de question normalisée dans chaque lot, aucun chevauchement exact train/test local ou inter-membres dans les lots inspectés. La référence Git de Colin est enregistrée dans l’audit. Aucune proximité lexicale au seuil choisi avec symbole commun ; cela ne prouve pas l’absence de doublons sémantiques. Lot orienté signatures, relecture encore requise.
- `relecture-mohammad.md` : points précis et procédure de relecture préparés ; contributions originales préservées. Son validateur et ses cinq solutions passent dans le sandbox. Aucune relecture humaine attribuée à Hassan.
- Quatre outils JSON, introspection limitée aux modules attribués, recherche BM25 de Mohammad branchée sans modifier son moteur. Configuration opérationnelle 180 mots/40 de recouvrement, pas un optimum mesuré. E5/RRF non vérifiés : numpy, torch, sentence_transformers et poids E5 nécessaires.
- Agent Qwen3 local : six étapes et dix appels maximum par défaut, résultats et historique bornés, réponse JSON et citations contrôlées. Ollama 0.40.21 et qwen3:1.7b Q4_K_M disponibles ; requête réelle supplémentaire `OK` enregistrée. Serveur temporaire arrêté après vérification.

## Contrôles effectivement réussis

Preuves sous `resultats/hassan/partie3/` :

| Contrôle | Résultat et fichier |
|---|---|
| Suite technique | 45 réussites, 0 échec, 0 erreur, 0 ignoré ; `controles-livraison/controles.json` |
| T11–T15 avec suites IA | 5/5 dans Bubblewrap ; `taches-validation-finale.json` |
| Probes des réponses Q28–Q37 | 10/10 ; `questions-et-mutations.json` |
| Sensibilité des tests | 10 solutions volontairement fautives sur 10 détectées ; même fichier |
| Preuves Q28–Q40 et LoRA | aucune erreur ; `donnees-audit.json` |
| Validateur original de Mohammad isolé | zéro point signalé ; `validateur-mohammad.txt` |
| Démonstration Qwen3 historique réelle | 3 étapes, 4 appels, réponse finale, code rejoué affichant 3 ; `demo-reverification.json` |
| Disponibilité actuelle Qwen3 | réponse réelle OK ; `qwen3-probe.json`, `modele.txt`, `dependances.json` |

Le sandbox a subi des contrôles bénins sur fichiers hôtes et environnement, montages en lecture seule, répertoire temporaire isolé (16 Mio), réseau, processus, CPU (2 s), mémoire virtuelle (256 Mio), durée (4 s), sortie cumulée (16 Kio), fichiers (1 Mio), descripteurs (32) et limites dures. Les probes contournent le filtre AST pour tester l’environnement lui-même. L’absence de sandbox provoque un refus, jamais un repli non isolé. Ces tests ne prouvent pas l’absence de toute vulnérabilité système.

Le validateur reconnaît désormais un témoin de fin pour ne pas confondre arrêt anticipé et réussite. Le banc refuse les tâches explicitement marquées sans rédaction personnelle même si une relecture était renseignée. Les tests de ces garde-fous n’exécutent aucun essai expérimental.

## Commandes de reproduction

Depuis la racine, Linux non-root avec Bubblewrap et espaces de noms autorisés. Utiliser des destinations neuves pour préserver les preuves.

```bash
.venv/bin/python scripts/auditer_donnees_hassan.py
.venv/bin/python scripts/valider_lot_hassan.py --tests
.venv/bin/python scripts/verifier_partie3.py
.venv/bin/python scripts/valider_mohammad_isole.py
.venv/bin/python scripts/verifier_securite.py --sortie /tmp/controles-partie3-nouveaux
.venv/bin/python verifier_depot.py . --sortie /tmp/verification-depot-nouvelle.md
```

Ces validateurs ont été exécutés. `compileall`, `git diff --check` et `evaluer.py demo` ont aussi été exécutés ; ce dernier utilise les données synthétiques du kit et n’est pas une mesure de l’agent. Le rapport global `verification-depot.md` indique encore les livrables collectifs manquants : jeux assemblés, journal, contributions, déclaration globale, rapport et métriques. Son code de sortie zéro ne signifie pas conformité globale.

Démonstration : démarrer dans un premier terminal :

```bash
.venv/bin/python scripts/ollama_local.py serve
```

Dans un second terminal :

```bash
PYTHONPATH=src .venv/bin/python -m verifdoc.agent --question-file config/demo-agent.txt --recherche config/recherche-mohammad.json --max-steps 6 --trace /tmp/demo-partie3-nouvelle.jsonl
.venv/bin/python scripts/inspecter_trajectoire.py /tmp/demo-partie3-nouvelle.jsonl --rejouer
```

La trajectoire réelle conservée est `resultats/hassan/demo-qwen3-essai4.jsonl` (97,5347 s lors de cet essai). Il s’agit d’une démonstration guidée dont le programme est fourni dans la consigne, pas d’une preuve de génération autonome ni d’une mesure comparative. Les trois tentatives antérieures sont conservées. Une nouvelle exécution peut différer ; examiner sa propre trace.

## Commits et suite humaine

Commits préservés : `58a4bfd` interfaces, `89469ee` isolation, `5ef0d44` intégration de Mohammad ; `a5a7b47` intégration modèle et `d6c251f` preuves de démonstration. Nouveaux commits : `2c9bdd4` données/tests IA et `5806300` audits et garde-fous. Le commit contenant ce document regroupe la livraison et les preuves.

Restent obligatoirement à Hassan et au trinôme :

1. Répartir le quota collectif maximal de 10 questions IA sur 40. Ces 13 propositions ne peuvent pas toutes entrer dans le jeu final. Même si Hassan obtenait tout le quota, au moins trois devraient être remplacées par une rédaction réellement personnelle ; davantage si les autres membres utilisent le quota. Ne pas simplement paraphraser puis changer la provenance.
2. Écrire personnellement les tests T11–T15 dans les squelettes, les importer avec `scripts/integrer_tests_hassan.py` (aperçu puis `--appliquer`) et les rejouer. Examiner ensuite explicitement les champs de provenance : l’importeur ne les valide pas automatiquement. Voir `guide-validation.md`.
3. Relire réponses, tâches et LoRA, effectuer la relecture de Mohammad, puis obtenir celle de Colin pour le lot de Hassan. Consigner les décisions réelles avant de remplir les validations.
4. Confirmer la configuration de recherche retenue avec Mohammad ; assembler les données validées avant les mesures. Les 225 essais et la campagne comparative d’injection restent non exécutés conformément à la consigne.

La branche est destinée à être poussée comme travail technique en attente de relecture, une fois autorisée. Elle ne constitue pas encore une livraison académique entièrement validée.

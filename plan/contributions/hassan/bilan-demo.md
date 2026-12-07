> État actualisé au 7 décembre : voir [livraison partie 3](livraison-partie3.md). Ce bilan conserve les essais historiques du 6 décembre.

# Démonstration réelle — 6 décembre 2026

Le blocage Ollama est levé sur cette machine. Runtime officiel 0.40.21 installé localement, modèle `qwen3:1.7b`, quantification Q4_K_M confirmée, inférence CPU. Les poids restent dans `.cache/`, hors Git. Le serveur temporaire est arrêté après vérification ; le relancer avec `scripts/ollama_local.py serve` pour reproduire.

## Résultat obtenu

`resultats/hassan/demo-qwen3-essai4.jsonl` contient la trajectoire complète du modèle réel :

1. Recherche BM25 de Mohammad, signature réelle, listage des membres et exécution Python, demandés par le modèle et traités par les vrais outils. Le programme affiche `3` dans Bubblewrap.
2. Première réponse finale libre : refusée pour format non JSON.
3. Correction générée par Qwen3 sous schéma JSON : réponse, symboles et code, avec la citation exacte `[networkx.algorithms.flow.maximum_flow#4]`.

Durée observée : **97,5347 s**, **3 étapes**, **4 appels d’outils**. Le rejeu séparé du code final affiche `3` et réussit. Les huit contrôles mécaniques de `demo-qwen3-essai4-validation.json` sont vrais ; `human_validation` reste null. Les paramètres, métriques par réponse, modèle/digest et empreintes des fichiers se trouvent dans les traces et `demo-provenance-essai4.json`. Le code correspond au commit `a5a7b47`.

La requête fournit explicitement les arguments et le petit programme : c’est une démonstration guidée de l’intégration réelle, pas une preuve de résolution autonome des tâches T11–T15. Le modèle a également renvoyé une liste de symboles plus longue que nécessaire. Les contrôles de citation garantissent l’existence de l’identifiant parmi les passages reçus, pas l’exactitude sémantique de toute réponse future.

## Échecs conservés et corrections

| Essai | Observation réelle | Conséquence |
|---|---|---|
| 1 | Quatre outils fonctionnent, flot 3 renvoyé dans un tuple ; réponse finale hors JSON et citation mal formée. | Ajout de validation JSON/citations et correction bornée par le modèle. |
| 2 | Argument `symbol` au lieu de `symbole`, et appel maximum_flow sans source/puits. Le modèle signale finalement l’échec en JSON. | Erreurs d’arguments plus explicites ; démonstration guidée séparée de l’évaluation de programmation. |
| 3 | Les quatre outils réussissent et Python affiche 3, mais le modèle omet la citation jusqu’à la limite de six étapes. | Statut invalid_final ; message de correction modifié pour nommer l’erreur précise et rendre la citation explicitement obligatoire. |
| 4 | Quatre outils réussissent, JSON corrigé à l’étape 3 avec citation réelle ; code final rejoué avec succès. | Démonstration technique obtenue. |

Ces essais utilisent des versions successives du prompt et du contrôle de sortie. Ne pas calculer un pass@1 ou un taux comparatif à partir de ces quatre essais de débogage.

## Vérifications finales

36 tests réussis, zéro échec et zéro test ignoré dans `resultats/hassan/controles-demo-finaux/controles.json`. Ils couvrent les tests précédents d’isolation, la boucle bornée, les corrections de format et la validation de trajectoire. Les refus d’arguments restent stricts ; aucun alias silencieux n’a été ajouté pour accepter `symbol`.

La validation structurelle de Q28–Q40, T11–T15 et du LoRA 50/10 a été relancée. Les 13 questions et cinq tâches restent en attente humaine, et aucun test personnel de tâche n’a été exécuté : les champs `tests` sont encore vides. Les scripts d’évaluation ont été adaptés pour transmettre à la validation finale les identifiants des passages du mode RAG.

## Reproduction

Terminal 1 :

```bash
.venv/bin/python scripts/ollama_local.py serve
```

Terminal 2 :

```bash
PYTHONPATH=src .venv/bin/python -m verifdoc.agent --question-file config/demo-agent.txt --max-steps 6 --trace /tmp/demo-verifdoc-nouvelle.jsonl
.venv/bin/python scripts/inspecter_trajectoire.py /tmp/demo-verifdoc-nouvelle.jsonl --rejouer
.venv/bin/python scripts/verifier_securite.py --sortie /tmp/verifdoc-controles-nouveaux
```

L’installation sur une autre machine est détaillée dans `demo-locale.md`. Les fichiers de sortie doivent être nouveaux. Les timings et réponses peuvent varier ; conserver chaque nouvelle trace. Arrêter le serveur avec Ctrl+C dans le premier terminal.

## Reste à la charge du trinôme

Hassan écrit ses tests, réalise ses relectures et conserve la provenance des propositions IA. Colin relit le lot de Hassan. Les 225 essais, les jugements humains et la campagne ASR ne sont pas exécutés ni revendiqués. E5/RRF demandent encore leurs dépendances et la configuration mesurée retenue par Mohammad. Aucun push ni merge vers main n’a été effectué.

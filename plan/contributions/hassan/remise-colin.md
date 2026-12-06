# Remise préparée pour Colin — groupe 4 — 6 décembre 2026

Mise à jour : le blocage Ollama mentionné dans le bilan initial ci-dessous est levé. Le commit `a5a7b47` ajoute le runtime local et les contrôles de réponse finale ; la trajectoire réelle réussie est `resultats/hassan/demo-qwen3-essai4.jsonl` (3 étapes, 4 appels, 97,5347 s). 36 tests passent et le code final a été rejoué. Consulter `bilan-demo.md` pour les quatre essais conservés, les commandes actualisées et les validations encore requises.

Branche locale : `hassan/agent-sandbox`. Aucun push, aucune fusion vers main, aucun tag créé. Cette note est préparée dans le dépôt, pas envoyée à Colin.

| Commit | Contenu |
|---|---|
| `58a4bfd` | Quatre interfaces JSON et contrat de recherche |
| `89469ee` | Isolation Bubblewrap et limites système |
| `5ef0d44` | Intégration de l’historique de Mohammad |
| `076b69e` | Propositions Q28–Q40, T11–T15, solutions, LoRA 50/10, guides de validation |
| `4cefd43` | Agent Ollama borné, adaptateur du moteur de Mohammad, configuration BM25 |
| `9a975d7` | Banc des 225 essais, contrôles et preuves d’exécution réelles |

Commande de démonstration, après disponibilité d’Ollama et de qwen3:1.7b :

```bash
PYTHONPATH=src .venv/bin/python -m verifdoc.agent --recherche config/recherche-mohammad.json --max-steps 6 --trace /tmp/verifdoc-demo-nouvelle.jsonl
```

Commandes effectivement exécutées pour cette livraison :

```bash
.venv/bin/python scripts/preparer_lora_hassan.py
.venv/bin/python scripts/valider_lot_hassan.py --tests
.venv/bin/python scripts/evaluer_agent.py
.venv/bin/python scripts/verifier_securite.py --sortie resultats/hassan/controles-finaux
.venv/bin/python scripts/preparer_relecture_mohammad.py
.venv/bin/python scripts/diagnostic_agent.py
.venv/bin/python scripts/demo_outils.py --trace resultats/hassan/trajectoire-outils-reels.jsonl
.venv/bin/python scripts/explorer_solutions_hassan.py
PYTHONPATH=src .venv/bin/python -m verifdoc.agent --trace resultats/hassan/tentative-ollama.jsonl
.venv/bin/python -m compileall -q src/verifdoc scripts tests
.venv/bin/python verifier_depot.py . --sortie resultats/hassan/verification-depot.md
git diff --check
```

Résultats : 29 tests techniques réussis, 0 échec, 0 ignoré ; quatre vrais appels d’outils réussis ; cinq exemples de solutions Hassan exécutés ; cinq solutions Mohammad passent ses tests existants. La validation structurelle de Hassan réussit et signale toujours les 18 questions/tâches en attente humaine. `--tests` n’a exécuté aucun test personnel de Hassan, puisqu’ils sont encore vides. Le plan de 225 essais a été produit sans lancer les essais. Le vérificateur global, exécuté au commit `4cefd43`, relève 41 points à examiner sur le projet complet ; les données définitives ne sont pas assemblées.

Contrôles système effectivement vérifiés : fichiers hôtes invisibles, runtime en lecture seule, réseau hôte inaccessible depuis le sandbox, environnement vidé, répertoire temporaire indépendant, limites CPU/mémoire/durée/sortie/processus/descripteurs/taille de fichier/espace temporaire, limites dures non relevables. La frontière OS est testée indépendamment du filtre AST.

Blocages v0.3 : Ollama et qwen3:1.7b indisponibles (tentative réelle : connexion refusée, zéro appel, aucune réponse finale) ; dépendances E5/RRF absentes ; configuration finale mesurée de Mohammad à confirmer. Les injections avec modèle, l’ASR et les 225 essais ne sont pas mesurés. Hassan doit écrire ses tests, gérer le quota IA des questions avec le groupe, relire son LoRA et les contributions de Mohammad ; Colin doit relire le lot de Hassan. Aucune validation humaine n’est inventée.

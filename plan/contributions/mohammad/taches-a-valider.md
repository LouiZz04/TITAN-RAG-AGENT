# Tâches T06–T10 · Lot de Mohammad SWAYDAN (B)

Périmètre strict : **NetworkX 3.7**, uniquement `networkx.algorithms.shortest_paths` et `networkx.algorithms.flow`.

## Répartition des 5 tâches (dont 2 difficiles)

| ID | Difficulté | Fichier solution | Règles |
|---|---|---|---|
| T06 | `facile` | `solutions/T06.py` | 1 fonction simple (`shortest_paths` ou `flow`), contrat précis, tests `assert` écrits par Mohammad |
| T07 | `facile` | `solutions/T07.py` | Idem |
| T08 | `moyen` | `solutions/T08.py` | Paramètres non triviaux (ex. `cutoff`, `capacity`, `weight`, gestion d'exception) |
| T09 | `difficile` | `solutions/T09.py` | Combine 2 fonctions ou traite des cas limites délicats (déconnexion, graphe vide, etc.) |
| T10 | `difficile` | `solutions/T10.py` | Idem (ex. flot de coût minimal ou coupe minimale + vérification de faisabilité) |

## Format d'une ligne dans `plan/contributions/mohammad/taches.jsonl`

```json
{"id": "T06", "enonce": "Écrire une fonction ...", "tests": "assert ...", "symboles_utiles": ["networkx.algorithms.flow.maximum_flow_value"], "difficulte": "facile", "auteur": "B", "verifie_par": null}
```

## Jeu LoRA (`lora/train.jsonl` et `lora/test.jsonl`)

- `lora/train.jsonl` : **50 exemples** au format `messages` (`system`, `user`, `assistant`).
- `lora/test.jsonl` : **10 exemples** sur des scénarios **strictement distincts** de l'entraînement, relus manuellement.
- `assistant.content` est une chaîne JSON valide contenant exactement les 3 clés : `{"reponse": "...", "symboles": [...], "code": "..."}`.
- Les citations utilisent la forme `[symbole#0]`.

Vérifie ton lot complet (questions, tâches, solutions exécutées sous NetworkX 3.7 et LoRA) avec :

```bash
.venv/bin/python scripts/valider_lot_mohammad.py
```

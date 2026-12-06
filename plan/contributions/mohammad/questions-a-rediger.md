# Questions Q15–Q27 · Lot de Mohammad SWAYDAN (B)

Périmètre strict : **NetworkX 3.7**, uniquement `networkx.algorithms.shortest_paths` et `networkx.algorithms.flow`.

> **Attention au quota IA du groupe :** dans `plan/contributions/colin/questions-a-rediger.md`, Colin a déjà prévu jusqu'à 8 brouillons `ia_relue` sur les 10 autorisés au maximum pour l'ensemble des 40 questions (≤ 25 %). Rédige donc tes 13 questions toi-même (`"origine": "humain"`), avec `"auteur": "B"` et `"verifie_par": null` (Hassan relira ton lot et renseignera `"C"`).

## Répartition exacte des 13 questions (quotas `plan/contributions-v0.1.md`)

| ID | Type obligatoire | Règles à respecter |
|---|---|---|
| Q15 | `parametre` | Question en français sur un paramètre d'une fonction du corpus + `preuves` avec `symbole` exact et extrait `contient` |
| Q16 | `parametre` | Idem (autre fonction) |
| Q17 | `defaut` | Valeur par défaut d'un argument documenté dans la signature ou la docstring |
| Q18 | `defaut` | Idem |
| Q19 | `defaut` | Idem |
| Q20 | `exception` | Exception levée dans un cas précis (`NetworkXNoPath`, `NodeNotFound`, `NetworkXUnbounded`, `NetworkXUnfeasible`, etc.) |
| Q21 | `exception` | Idem |
| Q22 | `comparaison` | Compare deux fonctions du corpus (`preuves` cite les deux symboles) |
| Q23 | `comparaison` | Idem |
| Q24 | `reformulation` | **Ne pas nommer la fonction** dans la question ; décrire le besoin en français |
| Q25 | `reformulation` | Idem |
| Q26 | `inexistant` | Fonction inventée (vérifier `hasattr(..., ...) == False`), `"preuves": []`, `"symboles_attendus": []` |
| Q27 | `inexistant` | Idem |

## Format d'une ligne dans `plan/contributions/mohammad/questions.jsonl`

```json
{"id": "Q15", "question": "...", "type": "parametre", "preuves": [{"symbole": "networkx.algorithms.shortest_paths.dijkstra_path", "contient": "..."}], "reponse_attendue": "...", "symboles_attendus": ["networkx.algorithms.shortest_paths.dijkstra_path"], "auteur": "B", "verifie_par": null, "origine": "humain"}
```

Vérifie ton fichier à tout moment avec :

```bash
.venv/bin/python scripts/valider_lot_mohammad.py
```

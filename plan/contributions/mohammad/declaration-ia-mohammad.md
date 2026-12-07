# Déclaration d'usage de l'IA — Contribution Mohammad SWAYDAN (lot v0.1)

*(À fusionner dans `declaration-ia.md` à la racine lors de l'intégration avec Colin.)*

- **6 décembre 2026 (lot v0.1 de Mohammad) :** Un assistant IA (Antigravity) a aidé à :
  1. écrire et exécuter `src/verifdoc/tokenisation.py` pour produire le comparatif Qwen3/SmolLM2 (`resultats/tokenisation.csv` et `resultats/tokenisation.md`) ;
  2. préparer les brouillons des 13 questions `Q15`–`Q27` (`plan/contributions/mohammad/questions.jsonl`, avec `verifie_par: null` et `origine: null` en attente de validation humaine), des 5 tâches `T06`–`T10` et de leurs solutions de référence vérifiées sous NetworkX 3.7 (`taches.jsonl`, `solutions/T06.py`..`T10.py`), ainsi que des 50/10 conversations LoRA disjointes (`lora/train.jsonl`, `lora/test.jsonl`) ;
  3. créer le script de validation locale `scripts/valider_lot_mohammad.py`.
- **Contrôle humain requis avant assemblage dans `data/` :** Mohammad relit et valide ses questions, ses tests et ses 10 exemples de test LoRA (en veillant avec Colin à ce que le total de questions `ia_relue` du groupe reste ≤ 10 sur 40, soit ≤ 25 %, en réécrivant en `humain` le nombre nécessaire), et Hassan réalise la relecture croisée (`verifie_par: "C"`).

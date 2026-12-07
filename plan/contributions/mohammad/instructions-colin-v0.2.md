# Livraison Mohammad — Scripts clés en main pour v0.2 & interface de recherche

## 1. Interface stable de recherche (pour Colin / RAG et Hassan / Agent)

- Module : `src/verifdoc/recherche.py`
- Format des passages retournés : liste ordonnée d'objets `{"id": "<symbole>#<i>", "symbole": "<symbole>", "texte": "...", "score": <float>}`.
- Configurations supportées : `bm25_symbole`, `bm25_fenetre`, `e5_symbole`, `e5_fenetre`, `rrf_symbole`, `rrf_fenetre`.

**Appel CLI (JSON pour l'agent de Hassan) :**
```bash
python src/verifdoc/recherche.py --requete "calculer le flot maximal" --config bm25_symbole --k 5 --json
```

**Appel Python (pour le RAG de Colin) :**
```python
from src.verifdoc.recherche import MoteurRecherche
moteur = MoteurRecherche.charger(decoupage="symbole", avec_e5=True)
passages = moteur.rechercher("calculer le flot maximal", methode="rrf", k=5)
```

---

## 2. Commandes lourdes à lancer sur le PC de Colin (RTX 3070 / 16 Gio RAM)

Une fois `data/questions.jsonl` (40 questions) et `data/lora/{train,test}.jsonl` (150/30) assemblés :

### A. Perplexité + 24 paires vrai/inventé (lot 2 / v0.2)
```bash
python src/verifdoc/perplexite.py \
  --modele HuggingFaceTB/SmolLM2-360M-Instruct \
  --sortie-ppl resultats/ppl.jsonl \
  --sortie-vf resultats/vrai_faux.jsonl \
  --sortie-manuel resultats/ppl_detail_manuel.json
python evaluer.py ppl resultats/ppl.jsonl resultats/vrai_faux.jsonl
```

### B. Entraînement LoRA SmolLM2-360M-Instruct avant/après (lot 3 / v0.2)
*(Les poids de l'adaptateur restent dans `.cache/lora_smollm2/`, hors Git.)*
```bash
python src/verifdoc/lora_train.py \
  --train data/lora/train.jsonl \
  --test data/lora/test.jsonl \
  --sortie-format resultats/format.jsonl \
  --sortie-metrics resultats/lora_metrics.json
python evaluer.py format resultats/format.jsonl --bib networkx
```

### C. Banc d'essai recherche complet BM25 + E5 + RRF × 2 découpages (lots 4 / v0.2–v0.3)
```bash
python src/verifdoc/recherche.py \
  --questions data/questions.jsonl \
  --sortie resultats/recherche.jsonl \
  --configs bm25_symbole bm25_fenetre e5_symbole e5_fenetre rrf_symbole rrf_fenetre
python evaluer.py recherche data/questions.jsonl resultats/recherche.jsonl
```

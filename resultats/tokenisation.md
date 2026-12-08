# Comparatif de tokenisation · Qwen3 vs SmolLM2 (lot 2 / v0.1)

## 1. Tokenizers et versions

- Bibliothèque `tokenizers` : `0.23.3` (`huggingface_hub` `2.4.0`)
- Corpus source : `data/corpus` (82 symboles NetworkX 3.7 : `shortest_paths` et `flow`)
- Source des questions françaises : data/questions.jsonl

| Nom court | Dépôt Hugging Face | Taille vocabulaire | Rôle dans VérifDoc |
|---|---|---:|---|
| `qwen3-1.7b` | `Qwen/Qwen3-1.7B` | 151669 | Génération principale (Ollama, contexte 4 096) |
| `smollm2-360m-instruct` | `HuggingFaceTB/SmolLM2-360M-Instruct` | 49152 | Fine-tuning LoRA (format JSON) |

## 2. Ratios tokens/mot et tokens/caractère

| Tokenizer | Catégorie | Textes | Tokens | Mots | Caractères | Tokens / mot | Tokens / caractère |
|---|---|---:|---:|---:|---:|---:|---:|
| `qwen3-1.7b` | `docstrings_en` | 82 | 40744 | 23512 | 154705 | 1.7329 | 0.2634 |
| `qwen3-1.7b` | `questions_fr` | 40 | 1125 | 657 | 4562 | 1.7123 | 0.2466 |
| `qwen3-1.7b` | `code_python` | 132 | 8918 | 2833 | 27060 | 3.1479 | 0.3296 |
| `smollm2-360m-instruct` | `docstrings_en` | 82 | 44722 | 23512 | 154705 | 1.9021 | 0.2891 |
| `smollm2-360m-instruct` | `questions_fr` | 40 | 1453 | 657 | 4562 | 2.2116 | 0.3185 |
| `smollm2-360m-instruct` | `code_python` | 132 | 10955 | 2833 | 27060 | 3.8669 | 0.4048 |

### Observations rapides
- `Qwen/Qwen3-1.7B` (vocabulaire 3× plus grand : 151 669 vs 49 152) produit systématiquement moins de tokens par mot et par caractère sur les trois catégories, avec un gain particulièrement net sur les questions françaises (mots accentués et élisions mieux couverts par son vocabulaire multilingue).
- Sur le code Python et les noms qualifiés NetworkX, les deux tokenizers fragmentent les identifiants longs (`networkx.algorithms.shortest_paths.*`), mais Qwen3 regroupe davantage de sous-mots fréquents (`.short`, `_paths`, `_path`).

## 3. Trois découpages commentés

### Exemple 1 — Docstring anglaise + symbole qualifié

```text
networkx.algorithms.shortest_paths.dijkstra_path(G, source, target, weight='weight') — Returns the shortest weighted path from source to target in G.
```

- **`qwen3-1.7b`** (33 tokens) : `network | x | .al | gorithms | .short | est | _paths | .d | ijkstra | _path | (G | , | ▁source | , | ▁target | , | ▁weight | =' | weight | ') | ▁âĢĶ | ▁Returns | ▁the | ▁shortest | ▁weighted | ▁path | ▁from | ▁source | ▁to | ▁target | ▁in | ▁G | .`
- **`smollm2-360m-instruct`** (40 tokens) : `network | x | . | alg | orithms | . | short | est | _ | paths | . | d | ijk | stra | _ | path | ( | G | , | ▁source | , | ▁target | , | ▁weight | =' | weight | ') | ▁âĢĶ | ▁Returns | ▁the | ▁shortest | ▁weighted | ▁path | ▁from | ▁source | ▁to | ▁target | ▁in | ▁G | .`

### Exemple 2 — Question française (accents et apostrophes)

```text
Quelle exception lève min_cost_flow si l’offre totale ne correspond pas à la demande du réseau ?
```

- **`qwen3-1.7b`** (24 tokens) : `Qu | elle | ▁exception | ▁l | Ã¨ve | ▁min | _cost | _flow | ▁si | ▁l | âĢĻ | off | re | ▁tot | ale | ▁ne | ▁correspond | ▁pas | ▁Ãł | ▁la | ▁demande | ▁du | ▁rÃ©seau | ▁?`
- **`smollm2-360m-instruct`** (32 tokens) : `Q | uel | le | ▁exception | ▁l | Ã¨ | ve | ▁min | _ | cost | _ | flow | ▁si | ▁l | âĢĻ | off | re | ▁tot | ale | ▁ne | ▁correspond | ▁pas | ▁Ãł | ▁la | ▁demand | e | ▁du | ▁r | Ã© | se | au | ▁?`

### Exemple 3 — Code Python NetworkX

```text
import networkx as nx
G = nx.DiGraph()
G.add_edge('s', 't', capacity=4, weight=2)
flow_val, flow_dict = nx.algorithms.flow.maximum_flow(G, 's', 't')
```

- **`qwen3-1.7b`** (49 tokens) : `import | ▁network | x | ▁as | ▁nx | \n | G | ▁= | ▁nx | .Di | Graph | ()\n | G | .add | _edge | (' | s | ', | ▁' | t | ', | ▁capacity | = | 4 | , | ▁weight | = | 2 | )\n | flow | _val | , | ▁flow | _dict | ▁= | ▁nx | .al | gorithms | .flow | .maximum | _flow | (G | , | ▁' | s | ', | ▁' | t | ')\n`
- **`smollm2-360m-instruct`** (62 tokens) : `import | ▁network | x | ▁as | ▁nx | \n | G | ▁= | ▁nx | . | Di | Graph | () | \n | G | . | add | _ | edge | (' | s | ', | ▁' | t | ', | ▁capacity | = | 4 | , | ▁weight | = | 2 | ) | \n | flow | _ | val | , | ▁flow | _ | dict | ▁= | ▁nx | . | alg | orithms | . | flow | . | maximum | _ | flow | ( | G | , | ▁' | s | ', | ▁' | t | ') | \n`

## 4. Coût d'un prompt RAG à 5 passages

Prompt mesuré : consigne système VérifDoc + 5 fiches complètes du corpus NetworkX (`maximum_flow`, `maximum_flow_value`, `minimum_cut`, `minimum_cut_value`, `preflow_push`) + question utilisateur française.

| Tokenizer | Système | 5 passages (somme) | Question | Total prompt | Fenêtre de travail | % de la fenêtre | Marge restante |
|---|---:|---:|---:|---:|---:|---:|---:|
| `qwen3-1.7b` | 76 | 7165 | 49 | **7306** | 4096 | 178.4 % | -3210 tokens |
| `smollm2-360m-instruct` | 91 | 8044 | 56 | **8218** | 2048 | 401.3 % | -6170 tokens |

### Implication pour le découpage RAG (lot 4)
- Avec 5 fiches entières de `networkx.algorithms.flow` (qui contiennent de longues docstrings avec exemples et références bibliographiques), le prompt dépasse déjà la fenêtre de 4 096 tokens (ou l'occupe presque entièrement).
- **Décision technique à retenir pour le lot 4 :** tronquer ou découper les passages longs (par exemple en fenêtres de 250–350 tokens ou en gardant signature + résumé + paramètres/exceptions) afin que 5 passages restent autour de 1 200–1 800 tokens et laissent une marge confortable pour la génération dans la fenêtre de 4 096 tokens de `qwen3:1.7b`.

## Perplexité par modèle et catégorie de texte (log naturel)

| modèle | catégorie | tokens | NLL moy. (nats/token) | perplexité |
|---|---|---|---|---|
| HuggingFaceTB/SmolLM2-360M-Instruct | code_python | 6499 | 0.644 | 1.904 |
| HuggingFaceTB/SmolLM2-360M-Instruct | docstrings_en | 6499 | 1.128 | 3.091 |
| HuggingFaceTB/SmolLM2-360M-Instruct | francais | 6499 | 2.608 | 13.570 |

## Le modèle préfère-t-il le vrai nom d'API au nom inventé ?

| modèle | paires | taux vrai > inventé |
|---|---|---|
| HuggingFaceTB/SmolLM2-360M-Instruct | 24 | 0.792 |

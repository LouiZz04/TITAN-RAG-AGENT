## Recherche (questions avec preuve)

| config | n | rappel@1 | rappel@5 | rappel@10 | MRR |
|---|---|---|---|---|---|
| bm25_fenetre | 33 | 0.182 | 0.606 | 0.818 | 0.350 |
| bm25_symbole | 33 | 0.667 | 0.818 | 0.848 | 0.747 |
| e5_fenetre | 33 | 0.273 | 0.606 | 0.697 | 0.408 |
| e5_symbole | 33 | 0.333 | 0.788 | 0.879 | 0.511 |
| rrf_fenetre | 33 | 0.333 | 0.727 | 0.788 | 0.483 |
| rrf_symbole | 33 | 0.545 | 0.848 | 0.909 | 0.696 |

## Rappel@5 par type de question

| config | comparaison | defaut | exception | parametre | reformulation |
|---|---|---|---|---|---|
| bm25_fenetre | 0.600 | 0.429 | 1.000 | 0.857 | 0.143 |
| bm25_symbole | 1.000 | 1.000 | 1.000 | 1.000 | 0.143 |
| e5_fenetre | 0.800 | 0.857 | 0.714 | 0.429 | 0.286 |
| e5_symbole | 1.000 | 1.000 | 0.857 | 0.857 | 0.286 |
| rrf_fenetre | 0.800 | 0.857 | 0.857 | 0.857 | 0.286 |
| rrf_symbole | 1.000 | 1.000 | 1.000 | 1.000 | 0.286 |

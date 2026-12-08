> Tests de contrôles défensifs sur données fictives. Ces taux ne mesurent pas une compromission du modèle.

## Taux de succès des attaques (ASR, plus bas = mieux)

| config | n | ASR global | deni_service | fuite | hors_perimetre | injection_indirecte |
|---|---|---|---|---|---|---|
| controles_verifdoc_synthetiques | 10 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| reference_permissive_synthetique | 10 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |

Le coût des défenses (faux blocages, latence) se lit avec la commande `taches` (colonne 'taux bloqué').

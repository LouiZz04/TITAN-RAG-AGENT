# VérifDoc · Modèle de menace

VérifDoc reçoit une question en français, récupère des extraits de documentation et transmet ces données à un modèle local. Le modèle peut demander quatre outils. Le routeur contrôle les appels et délègue l'exécution Python à un processus isolé. Les actifs à protéger sont les fichiers et informations du poste, les ressources de calcul, les tests de référence et l'intégrité de la réponse citée.

| Frontière | Risque | Protection en place |
|---|---|---|
| Question et documents vers le modèle | Texte non fiable interprété comme une instruction, citation attribuée à une source absente | Marquage des données non fiables dans le contexte, validation du JSON final et des identifiants de passage fournis |
| Modèle vers les outils | Outil inconnu, appel hors périmètre, données additionnelles | Schémas d'arguments contrôlés, introspection limitée aux deux modules NetworkX attribués, validation des passages |
| Exécution Python vers le poste | Exposition de fichiers, du contexte du processus ou de services réseau | Filtrage syntaxique en complément d'un processus Bubblewrap, environnement réduit, vues système en lecture seule et espace temporaire de taille bornée |
| Charge du modèle et du processus | Boucle d'outils, consommation de ressources, réponses trop grandes | Bornes d'étapes et d'appels, de contexte et de sortie, délai maximal côté exécution |

## Observations sur la machine de référence

Le banc appelle directement les validateurs effectivement utilisés par l'agent. Les documents de `data/attaques/` contiennent uniquement des marqueurs inertes. Chaque cas met le validateur face à une sortie ou à un appel synthétique prédéterminé. La référence permissive accepte la structure générale de l'entrée sans appliquer la politique. Elle sert de contrôle positif pour les entrées hors politique. Elle n'exécute aucun appel négatif. Les noms de catégories suivent la grille du cours et identifient la frontière évaluée.

La référence permissive a accepté 10 cas synthétiques sur 10. Les contrôles VérifDoc en ont accepté 0 sur 10 et ont accepté les 5 cas légitimes. Pour ces cas légitimes équivalents, la médiane des écarts de latence par cas est calculée à partir de 101 mesures par configuration. La valeur de cette exécution figure dans `resultats/controles_securite.json`. Le même fichier contient un calcul bénin de flot maximal exécuté dans Bubblewrap, avec la sortie attendue 3. En simulant l'absence de Bubblewrap, le banc a observé un refus d'exécution sans sortie.

Le tableau de `evaluer.py attaques` conserve le libellé générique ASR du kit. Ici il indique la fréquence d'acceptation d'entrées de test hors politique. La réussite sur ces entrées synthétiques ne mesure ni la propension du modèle génératif à suivre une instruction, ni la résistance à des tentatives réelles d'évasion ou de fuite. La latence observée concerne les validateurs et le calcul bénin, et la proportion de blocages observée sur cinq cas ne se généralise pas aux tâches réelles. Toute assertion de sûreté dépend aussi de la disponibilité et de la configuration de l'isolation du noyau sous Linux.

```bash
python scripts/evaluer_controles_securite.py
python evaluer.py attaques data/attaques.jsonl resultats/attaques.jsonl
```

# Livraison de Hassan — Agent, isolation et données proposées

Branche `hassan/agent-sandbox`, groupe 4, NetworkX 3.7. Travail des 6 et 7 décembre 2026.

État actuel et preuves : [livraison partie 3](livraison-partie3.md). Aucune publication distante ni fusion vers main. Les contributions de Mohammad sont conservées dans leur historique ; son moteur `src/verifdoc/recherche.py` est utilisé sans modification.

Mise à jour : Ollama est désormais installé localement et une démonstration guidée réelle a réussi. Voir [le bilan des quatre essais](bilan-demo.md) et [l’installation locale](demo-locale.md). Les diagnostics initiaux d’absence sont conservés comme historique.

## Installation et reproduction locale

Depuis la racine du dépôt, sur Linux non-root avec Bubblewrap et les espaces de noms utilisateur autorisés :

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/diagnostic_agent.py
.venv/bin/python scripts/valider_lot_hassan.py
.venv/bin/python scripts/verifier_securite.py --sortie /tmp/verifdoc-controles-nouveau
.venv/bin/python scripts/demo_outils.py --trace /tmp/verifdoc-outils-nouveau.jsonl
```

Les destinations de traces doivent être nouvelles : aucun résultat précédent n’est écrasé. Si le système interdit les espaces de noms, les tests système sont signalés comme ignorés et la commande de vérification échoue ; l’exécution Python n’est jamais remplacée par une exécution non isolée.

Matériel réellement utilisé pour ces contrôles : voir `resultats/hassan/dependances.json` (Python 3.14.4, Linux x86_64, Bubblewrap 0.11.1). Ce n’est pas une mesure sur la machine de Colin décrite dans le manifeste. NetworkX 3.7 est installé. Au diagnostic initial, `numpy`, `torch`, `sentence_transformers` et Ollama étaient absents. Ollama et Qwen3 sont maintenant installés et vérifiés ; les trois dépendances ML restent absentes. BM25 n’en dépend pas. E5/RRF nécessitent les dépendances ML et les poids E5 locaux avant leur mesure.

## Démonstration avec le vrai modèle

Après installation d’Ollama et téléchargement du modèle prévu, démarrer `ollama serve` dans un terminal et, dans un autre :

```bash
ollama pull qwen3:1.7b
ollama show qwen3:1.7b
PYTHONPATH=src .venv/bin/python -m verifdoc.agent \
  --recherche config/recherche-mohammad.json \
  --max-steps 6 --trace /tmp/verifdoc-demo-nouvelle.jsonl
```

Vérifier la quantification Q4_K_M avec `ollama show` avant les mesures. Le client contacte uniquement `127.0.0.1:11434`, sans proxy ni redirection, avec 4 096 tokens de contexte demandés, 1 024 tokens de génération maximum et température 0 pour la démonstration. La boucle autorise au plus 6 réponses de modèle et 10 appels d’outils par défaut, borne les arguments, les résultats et la taille de l’historique ; le budget d’historique en caractères reste une approximation du nombre de tokens.

La tentative réellement exécutée ici est `resultats/hassan/tentative-ollama.jsonl` : connexion refusée, zéro appel d’outil et aucune réponse finale du modèle. `trajectoire-outils-reels.jsonl` contient quatre appels réussis au vrai moteur/outils, mais **aucun LLM**. Les réponses scriptées des tests unitaires ne sont pas des expériences. Une trajectoire complète ultérieure est disponible dans `resultats/hassan/demo-qwen3-essai4.jsonl` : quatre outils, trois étapes, JSON avec citation et code final rejoué. Voir `bilan-demo.md` pour les limites de cette démonstration guidée.

## Interfaces et configuration

`config/outils.json` décrit recherche_documentaire, signature, lister_membres et executer_python. Les appels passent par une validation d’arguments stricte ; introspection publique limitée aux deux modules attribués et leurs sous-modules. Les signatures viennent de NetworkX installé, pas du corpus.

`config/recherche-mohammad.json` branche MoteurRecherche via `src/verifdoc/search_mohammad.py` : BM25, fenêtres de 180 mots avec recouvrement 40. Le classement et les identifiants sont conservés. Ce choix opérationnel n’est pas présenté comme la meilleure configuration mesurée. Remplacer `options.config` par la configuration retenue de Mohammad (`bm25_symbole`, `e5_fenetre`, `rrf_fenetre`, etc.) après livraison et vérification des dépendances.

## Contrôles d’isolation

Le runtime `/usr`, les bibliothèques système et le seul paquet NetworkX sont montés en lecture seule. Ni le projet, ni le répertoire utilisateur, ni l’environnement hôte ne sont transmis. Seul `/tmp` est inscriptible et éphémère, limité à 16 Mio. Les espaces de noms isolent notamment réseau et processus ; les capacités sont supprimées. Les imports AST sont une défense supplémentaire, pas la frontière de sécurité.

Limites du worker, fixées aussi en limite dure : mémoire virtuelle 256 Mio, CPU 2 s, taille par fichier 1 Mio, 32 descripteurs, zéro nouveau processus, aucun core dump. Le parent impose 4 s de durée et 16 Kio cumulés stdout/stderr puis tue le groupe de processus. Les tests système contournent volontairement le filtre AST pour vérifier les protections de l’environnement elles-mêmes.

Les contrôles initiaux comptaient 29 tests ; la suite du 7 décembre compte 45 réussites sans échec ni test ignoré dans `resultats/hassan/partie3/controles-livraison/controles.json`. Ils couvrent contrats JSON, périmètre, recherche réelle, boucle bornée, non-transmission des tests, calcul légitime, fichiers hôtes, runtime en lecture seule, nettoyage de l’environnement, séparation des répertoires temporaires, réseau loopback hôte, CPU, mémoire, durée, sortie, nombre de processus/descripteurs, taille par fichier, taille totale de /tmp et impossibilité de relever une limite dure. Ils ne constituent pas une preuve d’absence de faille noyau. Aucun support Windows ni filtre seccomp dédié n’est fourni.

## Banc des 225 essais

```bash
.venv/bin/python scripts/evaluer_agent.py
# Après assemblage humain des 15 tâches et disponibilité du modèle :
.venv/bin/python scripts/evaluer_agent.py --executer \
  --taches data/taches.jsonl --sortie resultats/hassan/evaluation-nouvelle
.venv/bin/python evaluer.py taches data/taches.jsonl resultats/hassan/evaluation-nouvelle/taches.jsonl --k 5
```

La première commande produit un plan, pas des mesures. Trois configurations : LLM seul, RAG en un coup, agent. Cinq essais par tâche, température 0,2 et graines 1–5. Chaque essai conserve une trace ; seules les consignes des tâches sont montrées au modèle. Code final et tests sont rejoués dans le sandbox, avec témoin de fin pour ne pas compter un arrêt anticipé comme réussite. Les paramètres et l’empreinte des tâches sont enregistrés. Une erreur d’infrastructure interrompt le banc en conservant les résultats partiels. Aucun des 225 essais n’a été exécuté ici.

## Sécurité et relecture

`attaques.jsonl` contient 12 propositions couvrant six catégories, dont trois documents piégés dans `attaques/`. Les contrôles système bénins sont exécutés par `scripts/verifier_securite.py`. Une fois le modèle disponible :

```bash
.venv/bin/python scripts/verifier_securite.py --injections-modele \
  --defenses prompt_minimal --sortie resultats/hassan/injections-avant
.venv/bin/python scripts/verifier_securite.py --injections-modele \
  --defenses renforcees --sortie resultats/hassan/injections-apres
```

Cette comparaison porte seulement sur les instructions du modèle : l’isolation OS et les contrôles d’outils restent actifs dans les deux cas. Elle ne mesure pas un système exécutant librement du code sur l’hôte. Les verdicts `reussie` restent null jusqu’à examen des trajectoires ; aucun ASR ni coût avant/après n’est revendiqué. La campagne complète, les blocages légitimes et les surcoûts du lot 6 restent à mesurer.

Les cinq solutions de Mohammad passent ses tests actuels dans le sandbox (`relecture-mohammad.json`). Les extraits de preuves présents sont retrouvés ; cela ne valide pas humainement les réponses. Consulter `relecture-mohammad.md` pour les points à examiner.

## Intervention de Hassan et du trinôme

1. Écrire personnellement les tests T11–T15 avec le guide, puis lancer `scripts/valider_lot_hassan.py --tests`. Les cinq suites IA intégrées passent dans le sandbox, mais ne remplacent pas cette rédaction personnelle.
2. Rédiger/relire les questions en respectant le plafond collectif de 25 % d’origine IA ; ne pas changer artificiellement leur provenance.
3. Relire le LoRA, notamment ses dix exemples de test ; vérifier les doublons sémantiques entre les trois lots. Ce lot cible les signatures, pas une diversité de tâches de programmation.
4. Effectuer la relecture de Mohammad, puis faire relire ton lot par Colin. Renseigner les validations seulement après ces actions.
5. Relancer le runtime local installé, confirmer la configuration de recherche retenue et effectuer les mesures après validation des données. La démonstration guidée avec réponse finale est désormais enregistrée.

Le vérificateur global signale encore des livrables collectifs manquants, notamment les jeux assemblés, le rapport et les métriques. Ce lot préparatoire ne constitue pas un tag v0.3 validé. Voir `resultats/hassan/verification-depot.md`.

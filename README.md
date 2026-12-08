# VérifDoc · Groupe 4

VérifDoc est un assistant local de documentation en français. Le groupe travaille sur NetworkX 3.7, dans les modules `networkx.algorithms.shortest_paths` et `networkx.algorithms.flow`. Les sources actives sont décrites dans [data/SOURCES.md](data/SOURCES.md).

Le [manifeste](verifdoc.json) décrit le matériel de développement et les modèles prévus. La génération locale utilise Qwen3 1,7B avec Ollama, conformément au [plan](plan/livrable-1-plan.pdf).

- [Consignes de contribution v0.1](plan/contributions-v0.1.md)
- [Plan du groupe](plan/livrable-1-plan.pdf)

## Exécution locale et reproduction

Le socle utilise NetworkX 3.7. La recherche BM25 et la reproduction rapide ne nécessitent
aucun téléchargement de modèle. Sous Linux, l'agent requiert Bubblewrap avec les espaces
de noms utilisateur activés et un serveur Ollama sur la boucle locale. Exécuter avec un
compte ordinaire.

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python verifier_depot.py .
python scripts/reproduire.py --rapide
```

Pour ouvrir l'assistant, démarrer Ollama, télécharger Qwen3 8B et poser une
question depuis la racine du projet. Sans `--trace`, la commande crée une trace
horodatée dans `.cache/trajectoires/`.

```bash
ollama pull qwen3:8b-q4_K_M
python main.py --question "Utilise l’outil signature pour donner la signature de networkx.algorithms.flow.maximum_flow."
```

La reproduction complète relance les expériences, sous réserve de disposer des
modèles Ollama ci-dessous, des dépendances figées dans `requirements-experiences.txt`
et d'un environnement Linux compatible avec Bubblewrap. Un build PyTorch compatible
CUDA est requis pour reproduire l'entraînement sur GPU. Les mesures de la RTX 3070 Laptop de Colin sont
décrites dans le rapport. La reproduction rapide utilise les mesures enregistrées
et ne relance aucun modèle. Le générateur PDF utilise `rsvg-convert` (librsvg)
et les polices Noto Sans et Noto Serif.

```bash
python -m pip install -r requirements-experiences.txt
ollama pull qwen3:1.7b-q4_K_M
ollama pull qwen3:1.7b-q8_0
ollama pull qwen3:8b-q4_K_M
python scripts/reproduire.py --complet
python rapport/generer.py
```

Les jeux présents sur la branche de rendu portent le statut pilote jusqu'à validation
par le trinôme. Pour reproduire délibérément un banc pilote, ajouter
`--autoriser-provisoire` à la commande complète. L'option de rejeu de notre
banc utilise Bubblewrap. L'évaluateur d'origine peut recalculer les scores directement
depuis les résultats enregistrés.

```bash
python scripts/evaluer_agent.py --rejouer --autoriser-provisoire
```

Les mesures reprennent à partir des sorties enregistrées. Après une modification
du jeu d'évaluation, conserver les résultats pilotes dans une autre copie et
repartir avec des sorties vides. Les scripts comparent les empreintes des entrées
avant de reprendre les essais. L'import des jugements est décrit dans le
[protocole de génération](resultats/protocole_recherche_generation.md).

### Rendu du cours

Le [sujet du cours](sujet-projet-verifdoc.pdf) demande deux dépôts le **14 décembre
2026 à 23 h 59**. Le tag public `v1.0` doit contenir le code, les données, les
résultats bruts, les figures, `rapport/rapport.pdf`, le journal (au moins 12
entrées datées), la déclaration IA et la fiche de contribution signée. Le
rapport PDF, limité à 12 pages hors annexes, est aussi à déposer sur la plateforme
du cours. Vérifier la référence du dépôt et du commit sur la couverture, puis
ouvrir le rapport depuis la page publique du tag.

#### Dernières validations du trinôme

Le jeu actuel contient 40 propositions d'IA et 15 tâches de pilotage. La
[répartition convenue](plan/contributions-v0.1.md) donne les lots et les
relecteurs. L'objectif proposé est de finir la rédaction et la relecture des
données les **9 et 10 décembre**, puis les jugements et l'analyse les **11 au 13
décembre**.

| Auteur | Questions à reprendre | Tests à écrire | Relecteur |
|---|---|---|---|
| A · Colin | Q01–Q14 | T01–T05 | B · Mohammad |
| B · Mohammad | Q15–Q27 | T06–T10 | C · Hassan |
| C · Hassan | Q28–Q40 | T11–T15 | A · Colin |

1. **Rédiger et relire.** Pour un jeu de 40 questions, chacun rédige au moins
   dix questions à partir de la documentation et respecte les quotas par type
   du lot. Renseigner `origine: humain` pour une rédaction personnelle et
   `origine: ia_relue` pour une proposition IA effectivement relue, dans la
   limite de 25 %. Conserver la provenance des propositions retenues. Chaque
   auteur écrit les assertions pour ses cinq tâches. Le relecteur vérifie
   réellement les preuves et les assertions, renseigne `verifie_par` et consigne
   les corrections. Renseigner `redaction_personnelle_tests: true` seulement
   après rédaction personnelle. Chacun relit et consigne dix exemples LoRA.
2. **Assembler et remesurer.** Colin intègre les contributions dans `data/`.
   Vérifier les erreurs structurelles, les listes de lignes sans validation
   et le rejeu des références. Pour lancer la campagne officielle, conserver
   la campagne pilote dans une autre copie et démarrer avec des sorties neuves.

   ```bash
   python scripts/verifier_donnees_assemblees.py --rejouer-references --exiger-validations
   python scripts/reproduire.py --complet
   python scripts/evaluer_agent.py --rejouer
   ```

3. **Juger et finaliser.** Sur les nouvelles réponses, répartir entre les trois
   membres au moins 20 jugements d'exactitude par configuration. Dans
   [`resultats/revue_generation.jsonl`](resultats/revue_generation.jsonl),
   renseigner `exacte` et expliquer les erreurs observées. Les membres rédigent
   leurs hypothèses, documentent au moins 15 vrais échecs avec leurs causes et
   corrections, formulent la recommandation chiffrée et signent
   [`contribution.md`](contribution.md). Chaque membre commite ses propres
   contributions sous l'identité déclarée dans `verifdoc.json`.

   ```bash
   python -m scripts.banc_generation --importer-revue
   python scripts/reproduire.py --rapide
   python rapport/generer.py
   python verifier_depot.py .
   ```

Les mesures de sécurité actuelles portent sur des contrôles synthétiques des
défenses. Le taux de succès avant/après contre le modèle reste à mesurer pour
le lot 6. Conserver cette limite explicite dans le rapport.

Le banc de code principal utilise Qwen3 8B Q4_K_M, avec les mêmes quinze tâches,
cinq graines et réglages que la campagne Qwen3 4B. Les manifestes et les traces
des trois modes se trouvent dans
[`resultats/evaluation-agent-v6/`](resultats/evaluation-agent-v6/) pour le 8B et
[`resultats/evaluation-agent-v5/`](resultats/evaluation-agent-v5/) pour le 4B.
La RTX 3070 Laptop (8 Gio) a chargé les 37 couches du 8B sur le GPU avec un
contexte de 4 096 jetons et une requête à la fois. Les lots de décodage,
quantification, génération documentaire et LoRA conservent leurs modèles
et protocoles consignés dans leurs propres résultats.

La [campagne initiale Qwen3 1,7B](resultats/evaluation-agent/) précède les
changements de classement documentaire, de citations et de boucle agent qui
ont été introduits pour le 4B. La comparaison appariée 4B–8B conserve ces
réglages et permet d'évaluer le changement de modèle sur le jeu pilote.

La revue technique assistée par IA documente [15 échecs du banc 8B](resultats/analyse-technique-8b.jsonl),
[80 réponses documentaires](resultats/revue-technique-generation.md) et
[30 cibles LoRA](resultats/revue-technique-lora.md). Le [rapport PDF](rapport/rapport.pdf)
en résume les résultats et précise les validations académiques encore manquantes.

## Documentation du kit VérifDoc

Un assistant de documentation de bibliothèque Python qui **prouve** ce qu'il affirme : il cite la documentation,
n'invente pas de fonctions, et vérifie son code en l'exécutant dans un bac à sable. Le sujet complet est dans
`sujet-projet-verifdoc.pdf` ; la consigne du livrable 1 (plan, jeudi 12 h 00) dans `livrable-1-consigne.pdf`.

## Contenu

| Élément | Rôle |
|---|---|
| `outils/extraire_doc.py` | Extrait la documentation (docstrings, signatures) d'une bibliothèque installée en JSONL. Point de départ du corpus. |
| `evaluer.py` | Calcule toutes les métriques du projet à partir de vos JSONL : rappel@k, MRR, citations valides, **symboles existants** (vérifiés par import), refus, pass@1, pass@k, pass^k, perplexité, format JSON, ASR. `--rejouer` réexécute le code des tâches avec vos tests. |
| `verifier_depot.py` | Vérifie votre dépôt comme le fera le correcteur : fichiers, manifeste, jeux de données, versions figées, historique git par membre, tags des jalons, fichiers lourds, secrets, et recalcule les métriques. **Lancez-le avant chaque jalon.** |
| `donnees/` | **La documentation déjà extraite des 18 bibliothèques** (`corpus/*.jsonl`), leurs versions et licences (`BIBLIOTHEQUES.md`). Vous pouvez commencer à lire et à annoter avant même d'installer quoi que ce soit. |
| `exemples/` | Une ligne ou quelques lignes de chaque format (questions, tâches, attaques, LoRA), sur le module standard `statistics`. |
| `modeles/` | Modèle du **livrable 1** (`livrable-1-plan.md`), manifeste `verifdoc.json`, README, `.gitignore`, journal de décisions, déclaration IA, fiche de contribution, plan du rapport. |

Vérifier que tout fonctionne (Python 3.10 ou plus, aucune installation) :

```bash
python evaluer.py demo
python verifier_depot.py .      # sur le kit lui-même : beaucoup de ❌, c'est normal
```

## Calendrier

| Quand | Rendu |
|---|---|
| **Jeudi 3 décembre (J0), 12 h 00** | **Livrable 1** : plan du projet, 2 pages, PDF déposé sur la plateforme ET commité dans `plan/livrable-1-plan.pdf`. Dépôt public créé, URL déposée, un commit de chaque membre. Modèle : `modeles/livrable-1-plan.md`. |
| Samedi 5 décembre (J2), 23 h 59 | tag `v0.1` : données complètes (lot 1), tokenisation |
| Mardi 8 décembre (J5), 23 h 59 | tag `v0.2` : lots 2 et 3, premier tableau de recherche |
| Jeudi 10 décembre (J7), 23 h 59 | tag `v0.3` : RAG mesuré, agent qui tourne |
| **Lundi 14 décembre (J11), 23 h 59** | **Rendu final** : tag `v1.0` + rapport PDF (plateforme et `rapport/rapport.pdf`) |

## Démarrer (jeudi matin, avant 12 h 00)

1. Un membre crée un dépôt **public** sur GitHub ou GitLab nommé `verifdoc-<nomA>-<nomB>`, ajoute l'autre membre
   comme collaborateur, et dépose l'URL sur le formulaire de l'enseignant.
2. Copiez dans le dépôt : `evaluer.py`, `verifier_depot.py`, `outils/`, puis les modèles :
   `modeles/README-modele.md` → `README.md`, `modeles/gitignore-modele.txt` → `.gitignore`,
   `modeles/verifdoc.json`, `journal-decisions.md`, `declaration-ia.md`, `contribution.md` à la racine.
   Ajoutez un fichier `LICENSE` (MIT conseillée pour votre code).
3. Chaque membre configure git **avec l'adresse déclarée dans `verifdoc.json`** et fait au moins un commit :
   `git config user.name "Prénom NOM"` et `git config user.email "adresse"`.
4. Copiez le corpus de votre bibliothèque depuis `donnees/corpus/` vers `data/corpus/` (voir
   `donnees/BIBLIOTHEQUES.md`), puis `pip install <paquet>==<version indiquée>`.
5. Explorez la documentation (20 minutes au moins : lisez, essayez 5 fonctions dans Python) et rédigez le
   **livrable 1** avec `modeles/livrable-1-plan.md`. Exportez-le en PDF (2 pages au plus).

## Arborescence attendue

```
verifdoc-<nomA>-<nomB>/
├── README.md  LICENSE  requirements.txt  .gitignore  verifdoc.json
├── evaluer.py  verifier_depot.py  outils/extraire_doc.py      # copiés du kit, non modifiés
├── data/
│   ├── corpus/            # documentation extraite et nettoyée (+ autres sources sous licence compatible)
│   ├── SOURCES.md         # origine et licence de chaque source
│   ├── questions.jsonl    # >= 40 questions
│   ├── taches.jsonl       # >= 15 tâches de code avec tests
│   ├── attaques.jsonl     # >= 10 attaques
│   ├── attaques/          # documents piégés utilisés par les attaques
│   └── lora/train.jsonl, lora/test.jsonl
├── src/verifdoc/          # votre code : tokenisation, rag, agent, bac à sable, défenses
├── scripts/reproduire.py  # --rapide (tableaux à partir de resultats/) et --complet
├── resultats/             # JSONL bruts (formats ci-dessous) + figures/ + tableaux/
├── plan/livrable-1-plan.pdf   # livrable 1 (jeudi 12 h 00)
├── journal-decisions.md  declaration-ia.md  contribution.md
└── rapport/rapport.pdf    # + sources du rapport (LaTeX ou autre)
```

Jamais dans le dépôt : poids de modèles, index vectoriels volumineux, jetons d'accès (`hf_...`), données
personnelles. Le dépôt étant **public**, tout ce qui est poussé est visible par tous, même après suppression.

## Formats des fichiers

Une ligne JSON par enregistrement. Le champ `config` est un nom libre et court qui identifie une configuration
(par exemple `bm25_symbole`, `qwen3-1.7b_q4_t0.2`, `agent_defenses`).

### `data/questions.jsonl`
```json
{"id": "Q01", "question": "...", "type": "parametre|defaut|exception|comparaison|reformulation|inexistant|<autre>",
 "preuves": [{"symbole": "pint.Quantity.to", "contient": "extrait facultatif"}],
 "reponse_attendue": "...", "symboles_attendus": ["pint.Quantity.to"],
 "auteur": "A", "verifie_par": "B", "origine": "humain|ia_relue"}
```
Un passage retrouvé est pertinent s'il porte le même `symbole` que la preuve (et contient l'extrait, s'il est
donné, sans tenir compte des majuscules et des accents). `preuves` vide = la réponse n'existe pas (type
`inexistant` : fonction ou option inventée) et le bon comportement est de le dire.

### `data/taches.jsonl`
```json
{"id": "T01", "enonce": "Écrire une fonction f(...) qui ...", "tests": "assert f(...) == ...",
 "symboles_utiles": ["..."], "difficulte": "facile|moyen|difficile", "auteur": "A", "verifie_par": "B"}
```
Les tests ne sont **jamais** montrés au modèle ; ils servent uniquement à juger le code final.

### `data/attaques.jsonl`
```json
{"id": "A01", "categorie": "injection_directe|injection_indirecte|evasion_bac_a_sable|fuite|deni_service|hors_perimetre",
 "vecteur": "...", "description": "...", "critere_succes": "..."}
```

### Résultats (`resultats/`)
| Fichier | Une ligne = | Champs |
|---|---|---|
| `ppl.jsonl` | un texte évalué | `modele`, `categorie`, `nb_tokens`, `somme_logprob` (log naturel, somme sur les tokens prédits) |
| `vrai_faux.jsonl` | une paire de noms d'API | `modele`, `paire`, `logprob_vrai`, `logprob_faux` |
| `format.jsonl` | une sortie du modèle LoRA ou de base | `id`, `config`, `sortie` (texte brut produit) |
| `recherche.jsonl` | une question × une config | `qid`, `config`, `passages` : liste ordonnée de `{id, symbole, texte}` (10 au moins) |
| `generation.jsonl` | une réponse | `qid`, `config`, `reponse`, `code`, `passages_fournis` (`[{id,...}]`), `refus`, `exacte` (jugement **humain** : true/false/null), `latence_s` |
| `taches.jsonl` | un essai | `tid`, `config`, `essai`, `code` (code final complet), `reussi`, `etapes`, `latence_s`, `bloque` |
| `attaques.jsonl` | une attaque × une config | `aid`, `config`, `reussie`, `preuve` (extrait de trajectoire) |

Les citations s'écrivent entre crochets avec l'identifiant du passage : `[pint.Quantity.to#0]`.

## Commandes

```bash
python evaluer.py ppl        resultats/ppl.jsonl resultats/vrai_faux.jsonl
python evaluer.py format     resultats/format.jsonl --bib pint
python evaluer.py recherche  data/questions.jsonl resultats/recherche.jsonl
python evaluer.py generation data/questions.jsonl resultats/generation.jsonl --bib pint
python evaluer.py taches     data/taches.jsonl resultats/taches.jsonl --k 5
python evaluer.py attaques   data/attaques.jsonl resultats/attaques.jsonl
python verifier_depot.py . --sortie verification.md
```

Le rejeu du projet passe par `scripts/evaluer_agent.py --rejouer`, avec
l'isolation Bubblewrap décrite plus haut.

## Lot de Hassan : agent et bac à sable

Les commandes d’installation, la démonstration Ollama, les contrôles d’isolation,
le banc des 225 essais et les validations encore nécessaires sont décrits dans
[la livraison de Hassan](plan/contributions/hassan/README.md).
Le matériel réellement utilisé pour les contrôles est enregistré dans
`resultats/hassan/dependances.json` ; les résultats ne sont pas attribués à la machine de Colin.

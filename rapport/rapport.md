# VérifDoc

Assistant local de documentation pour NetworkX 3.7

Colin GHANEM · Mohammad SWAYDAN · Hassan HUSSEIN DIT SAFADI

[Dépôt public · https://github.com/LouiZz04/TITAN-RAG-AGENT](https://github.com/LouiZz04/TITAN-RAG-AGENT)

[Branche publique du dossier technique · colin/verifdoc-rendu](https://github.com/LouiZz04/TITAN-RAG-AGENT/tree/colin/verifdoc-rendu)

Révision des données et du code  eb98e478f048d5c52ffda3267dd948b9fafc6c93

Commit du tag v1.0  aucun tag v1.0 dans la copie au moment de la génération

## 1. Résumé

VérifDoc associe une recherche documentaire, un modèle local et une exécution Python isolée. Le prototype répond en français sur les chemins et les flots. Les passages numérotés permettent de retrouver la documentation et le contrôle de sortie vérifie les identifiants cités.

| Repère | Résultat observé |
| --- | --- |
| Corpus NetworkX | 82 fiches de symboles |
| Tokenisation Qwen3 | 1,73 tokens/mot sur les docstrings enregistrées |
| Démonstration historique | 4 appels réels, rejeu donnant 3 |
| Recherche sur le pilote | 84,8 % au rappel@5 avec rrf_symbole |
| Banc de tâches | 67/225 essais réussis · qwen3:8b-q4_K_M |

## Statut de la version

Dossier technique provisoire. Les métriques sur les propositions non validées servent à éprouver le pipeline. Les auteurs doivent compléter les exigences de rédaction personnelle, de relecture, de jugement d’exactitude et de signature avant le rendu académique.

Banc local sur NVIDIA GeForce RTX 3070 Laptop GPU (8.0 GiB de mémoire vidéo). Ollama 0.15.2, 37/37 couches sur le GPU, contexte de 4096 jetons, une requête à la fois.

Proposition technique à discuter par le trinôme. Utiliser la recherche avec citations pour orienter vers une API, puis réserver l’exécution aux exemples isolés sous contrôle humain.


---

# Corpus et modèle

## 2. Données

Les seules sources indexées sont les extractions shortest_paths et flow, sous BSD-3-Clause. Le corpus contient 47 fiches de chemins et 35 de flots. Les 24 071 mots incluent identifiants et signatures. La définition des 43 391 jetons lexicaux figure dans data/SOURCES.md.

| Type de question | Effectif | Type de question | Effectif |
| --- | --- | --- | --- |
| parametre | 7 | comparaison | 5 |
| defaut | 7 | reformulation | 7 |
| exception | 7 | inexistant | 7 |

40 questions dans le jeu lu, dont 40 avec provenance IA déclarée. 15 tâches, dont 5 difficiles. Questions relues par un membre identifié sur 0/40 lignes. La synthèse des retouches attend la relecture du trinôme.

Les fichiers LoRA comptent 150 lignes d’entraînement et 30 de test dans les fichiers canoniques. La vérification des paraphrases et la relecture des exemples de test relèvent des auteurs.

## 3. Comprendre le modèle

| Tokenizer | Texte | Tokens | Tok./mot | Tok./car. |
| --- | --- | --- | --- | --- |
| qwen3-1.7b | docstrings_en | 40744 | 1,733 | 0,263 |
| qwen3-1.7b | questions_fr | 1125 | 1,712 | 0,247 |
| qwen3-1.7b | code_python | 8918 | 3,148 | 0,330 |
| smollm2-360m-instruct | docstrings_en | 44722 | 1,902 | 0,289 |
| smollm2-360m-instruct | questions_fr | 1453 | 2,212 | 0,319 |
| smollm2-360m-instruct | code_python | 10955 | 3,867 | 0,405 |

| Tokenizer | Cinq fiches complètes | Fenêtre d’essai |
| --- | --- | --- |
| qwen3-1.7b | 7 306 tokens | 4 096 tokens |
| smollm2-360m-instruct | 8 218 tokens | 2 048 tokens |

Pour l’exemple conservé, les cinq fiches complètes dépassent la fenêtre d’essai pour les deux tokenizers. Le moteur de génération limite donc la longueur des passages.

Les extractions, les trois découpages et le coût comparatif du contexte RAG à cinq passages sont documentés dans resultats/tokenisation.md. Le code est particulièrement fragmenté dans le comparatif de départ. Le mélange de ponctuation, d’indentation et de noms composés augmente le coût d’un exemple Python.

Tableaux à partir de data/questions.jsonl, data/taches.jsonl et resultats/tokenisation.csv.


---

# Perplexité et décodage

## 3. Comprendre le modèle · suite

| Modèle | Catégorie | Tokens | NLL moy. | Perplexité |
| --- | --- | --- | --- | --- |
| HuggingFaceTB/SmolLM2-360M-Instruct | code_python | 6499 | 0,64 | 1,90 |
| HuggingFaceTB/SmolLM2-360M-Instruct | docstrings_en | 6499 | 1,13 | 3,09 |
| HuggingFaceTB/SmolLM2-360M-Instruct | francais | 6499 | 2,61 | 13,57 |

Nom vrai favorisé dans 19/24 paires. La comparaison dépend aussi de la segmentation des noms et du contexte.

Le calcul sur trois tokens donne exp(−(-15,300 + -4,469 + -1,395) / 3) = 1 158,421. Somme calculée avant arrondi.

## 4. Inférence et adaptation · décodage

| Décodage | Essais | Pass@1 | Pass@5 |
| --- | --- | --- | --- |
| qwen3:1.7b-q4_K_M_0.0 | 75 | 0,0 % | 0,0 % |
| qwen3:1.7b-q4_K_M_0.4 | 75 | 1,3 % | 6,7 % |
| qwen3:1.7b-q4_K_M_0.8 | 75 | 0,0 % | 0,0 % |
| qwen3:1.7b-q4_K_M_1.2 | 75 | 0,0 % | 0,0 % |

![decodage](../resultats/figures/decodage.svg)

Le pass@1 moyenne les réussites par essai. Le pass@5 compte les tâches qui ont réussi au moins une fois parmi cinq essais enregistrés.

Mesures relues dans resultats/ppl.jsonl, vrai_faux.jsonl, ppl_detail_manuel.json et decodage.jsonl. Les tests du banc de décodage sont provisoires tant que leurs auteurs ne les ont pas validés.


---

# Quantification et LoRA

## 4. Inférence et adaptation · suite

| Quantification | Essais | Pass@1 | tok./s | VRAM Gio | Lat. s méd. |
| --- | --- | --- | --- | --- | --- |
| qwen3:1.7b-q4_K_M_0.4 | 15 | 0,0 % | 219,67 | 1,79 | 1,19 |
| qwen3:1.7b-q8_0_0.4 | 15 | 0,0 % | 170,86 | 2,59 | 1,34 |

Avec 1,7 milliard de paramètres, 4 bits représentent environ 0,85 Go et 8 bits 1,70 Go pour les seuls poids théoriques. Les poids GGUF, le cache et le moteur expliquent l’écart entre calcul de taille et empreinte observée.

LoRA cuda, rang 8. Paramètres entraînables comptés 819 200. Calcul par somme de r × (entrée + sortie) 819 200. Perte finale train 0,55, validation 0,59.

32 × 8 × (960 + 960) + 32 × 8 × (960 + 320) = 819 200.

| Époque | Perte train | Perte validation |
| --- | --- | --- |
| 1 | 1,0386 | 0,8639 |
| 2 | 0,6935 | 0,6654 |
| 3 | 0,5544 | 0,5926 |

![lora](../resultats/figures/lora.svg)

| LoRA · format | Sorties | JSON valide | Symboles OK |
| --- | --- | --- | --- |
| base | 30 | 0,0 % | — |
| lora | 30 | 93,3 % | 92,9 % |

Mesures relues dans resultats/quantification.jsonl, lora_metrics.json et format.jsonl. Le contrôle des symboles du tableau requiert NetworkX 3.7 installé.


---

# 5. RAG · recherche

Le moteur compare les passages par symbole et les fenêtres de texte. Il peut utiliser BM25, l’encodeur multilingue E5 ou la fusion des rangs RRF. Les questions sans preuve ne contribuent pas au rappel. Les passages et identifiants fournis au modèle sont conservés dans les sorties.

## Recherche · rappel et rang

| Configuration | N preuve | Rappel@1 | Rappel@5 | MRR |
| --- | --- | --- | --- | --- |
| bm25_fenetre | 33 | 18,2 % | 60,6 % | 0,350 |
| bm25_symbole | 33 | 66,7 % | 81,8 % | 0,747 |
| e5_fenetre | 33 | 27,3 % | 60,6 % | 0,408 |
| e5_symbole | 33 | 33,3 % | 78,8 % | 0,511 |
| rrf_fenetre | 33 | 33,3 % | 72,7 % | 0,483 |
| rrf_symbole | 33 | 54,5 % | 84,8 % | 0,696 |

![recherche-k](../resultats/figures/recherche-k.svg)

Augmenter k élargit la recherche et augmente la quantité de texte à fournir au modèle. La longueur de contexte enregistrée permet de juger ce coût.

## Rappel@5 par type de question

| Configuration | Param. | Défaut | Except. | Compar. | Reform. |
| --- | --- | --- | --- | --- | --- |
| bm25_fenetre | 85,7 % | 42,9 % | 100,0 % | 60,0 % | 14,3 % |
| bm25_symbole | 100,0 % | 100,0 % | 100,0 % | 100,0 % | 14,3 % |
| e5_fenetre | 42,9 % | 85,7 % | 71,4 % | 80,0 % | 28,6 % |
| e5_symbole | 85,7 % | 100,0 % | 85,7 % | 100,0 % | 28,6 % |
| rrf_fenetre | 85,7 % | 85,7 % | 85,7 % | 80,0 % | 28,6 % |
| rrf_symbole | 100,0 % | 100,0 % | 100,0 % | 100,0 % | 28,6 % |

Mesures relues dans resultats/recherche.jsonl, recherche_par_type.csv et recherche_k.csv.


---

# 5. RAG · génération

La comparaison utilise les mêmes questions et un modèle local. Le RAG remet au modèle des passages numérotés. La configuration sans RAG fournit la question sans les extraits. Les données du pilote attendent toujours leur validation humaine.

Modèle utilisé pour les questions documentaires · qwen3:1.7b-q4_K_M. La page suivante présente le banc de code.

## Génération · citations, API et refus

| Configuration | N | Cites OK | API OK | Refus OK | Exactitude | Lat. s |
| --- | --- | --- | --- | --- | --- | --- |
| rag_rrf_symbole_k5 | 40 | 83/83 | 85/85 | 5/7 | À juger | 0,89 |
| sans_rag | 40 | — | 3/5 | 7/7 | À juger | 0,56 |

| Configuration | Jugements | Faux refus | Réponses citées | P95 (s) |
| --- | --- | --- | --- | --- |
| rag_rrf_symbole_k5 | 0/40 | 18/33 | 17/17 | 1,23 |
| sans_rag | 0/40 | 30/33 | — | 1,13 |

Le modèle choisit des étiquettes, que le banc résout vers les identifiants de passage. Une citation dont l’identifiant est valide demande encore une vérification de fond. L’exactitude demande au moins vingt jugements par configuration. Le compteur d’API reprend le calcul du kit et inclut les noms présents dans les identifiants cités. Un tiret indique un dénominateur nul.

Mesures relues dans resultats/generation.jsonl. Les annotations humaines sont à reporter dans le champ exacte après examen des réponses.


---

# 6. Agent et sécurité

Les quatre outils de l’agent couvrent la recherche documentaire, la signature, le listage des membres et exécution Python isolée. Une limite borne la boucle et le nombre d’appels. Le bac à sable sépare les fichiers et le réseau au niveau système et borne la durée ainsi que la taille des sorties. Les traces distinguent erreurs d’appel et échecs de code.

Sur la démonstration guidée enregistrée, l’agent termine en 3 étapes et 4 appels. Le code final rejoué retourne 3. Temps observé de la trajectoire 97,53 s. Cet essai guidé reste séparé du banc apparié de tâches.

Sur la machine de Colin, la démonstration a produit 3 via Python isolé. En 3 étapes, 4/5 appels ont réussi, en 22,85 s. La trace conserve le refus de l’appel supplémentaire.

## Comparaison des modes

Modèle qwen3:8b-q4_K_M, recherche bm25_symbole, trois passages en mode RAG.

| Mode | Tâches | Essais | Pass@1 | Pass@5 | Pass⁵ | Étapes | Lat. s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| agent | 15 | 75 | 33,3 % | 40,0 % | 26,7 % | 3,09 | 8,69 |
| llm_seul | 15 | 75 | 26,7 % | 40,0 % | 6,7 % | 1,00 | 6,64 |
| rag_un_coup | 15 | 75 | 29,3 % | 40,0 % | 20,0 % | 1,00 | 6,98 |

Les jeux et tests du banc sont provisoires. Pass⁵ exige cinq réussites sur cinq et n’est affiché que pour une configuration ayant terminé les quinze tâches. Le pass@5 prend en compte les tâches pour lesquelles cinq essais ont été enregistrés.

## Menace et contrôles défensifs

L’objectif est de protéger la machine et la fiabilité des réponses face à un document non fiable, une requête hors périmètre et un programme généré. Les contrôles séparent les instructions des documents, limitent l’accès aux ressources et refusent les opérations non autorisées.

| Configuration de contrôle | Cas | Signal observé |
| --- | --- | --- |
| controles_verifdoc_synthetiques | 10 | 0,0 % |
| reference_permissive_synthetique | 10 | 100,0 % |

Le signal est la proportion d’entrées synthétiques négatives acceptées. La référence permissive est un témoin de test. L’expérience mesure la validation des entrées et sorties, tandis que le taux de succès contre un modèle réel reste à mesurer.

Cas légitimes synthétiques acceptés 5/5. Surcoût médian apparié du validateur 1,226 µs. Exécution bénigne isolée 0,403 s.

Sources dans rapport/menaces.md, resultats/taches.jsonl, resultats/attaques.jsonl, controles_securite.json et demo-agent-colin.jsonl. La démonstration historique est sous resultats/hassan/.


---

# 7. Analyse d’erreurs

Cette liste sert de point de départ à l’analyse personnelle. Les observations proviennent des sorties enregistrées. Les auteurs doivent examiner chaque cas, établir sa cause et vérifier ou argumenter une correction avant de signer l’analyse.

Banc initial Qwen3 1,7B · 0/225 réussites. La recherche et le protocole de réponse ont changé après ce banc, en plus du modèle.

Qwen3 4B → 8B, à protocole identique sur les 225 essais du pilote. LLM seul 10/75 → 20/75, RAG 5/75 → 22/75, agent 8/75 → 25/75. La latence médiane tous modes passe de 4,9 à 7,4 s. Cette mesure porte sur les tâches et graines retenues.

Dans le banc initial, 75/75 sorties du RAG en un coup sont marquées invalides par le contrôle final. Le diagnostic isolé des rejets figure dans resultats/evaluation-agent/diagnostic-rejets.jsonl.

| Cas | Configuration | Observation à examiner |
| --- | --- | --- |
| Q11 | sans_rag | API introuvable · networkx.algorithms.flow.max_flow |
| Q36 | sans_rag | API introuvable · networkx.algorithms.shortest_paths.dijkstra |
| T02 | agent · essai 1 | Échec au rejeu · TypeError |
| T03 | agent · essai 1 | Échec au rejeu · TypeError |
| T04 | agent · essai 1 | Code final absent ou sortie invalide |
| T05 | agent · essai 1 | Échec au rejeu · KeyError |
| T07 | agent · essai 1 | Échec au rejeu · TypeError |
| T08 | agent · essai 1 | Échec au rejeu · MemoryError |
| T10 | agent · essai 1 | Code final absent ou sortie invalide |
| Q10 | bm25_symbole | Preuve hors top 5 |
| Q11 | bm25_symbole | Preuve hors top 5 |
| Q12 | bm25_symbole | Preuve hors top 5 |
| Q15 | e5_symbole | Preuve hors top 5 |
| Q24 | e5_symbole | Preuve hors top 5 |
| Démo 1 | Agent guidé historique | Réponse finale hors JSON |
| Démo 2 | Agent guidé historique | Appel outil invalide et code incomplet |
| Démo 3 | Agent guidé historique | Citation absente après correction |

Cas extraits de resultats/taches.jsonl, resultats/recherche.jsonl ou de son pilote et les traces historiques sous resultats/hassan/. Une observation répétée n’établit pas à elle seule une cause. L’analyse signée doit indiquer la correction et sa preuve.


---

# De la mesure à la remise

## 8. Recommandation et limites

Proposition de configuration pour discussion par le trinôme. Utiliser la recherche documentaire pour présenter des passages vérifiables et autoriser l’exécution uniquement dans le bac à sable, sur des exemples bornés. Si une réponse n’a pas de preuve dans le périmètre, renvoyer le cas vers la documentation ou un humain.

La comparaison complète nécessite un jeu admissible, des tests écrits par leurs auteurs, des réponses jugées par les membres et l’analyse d’au moins quinze échecs. Les mesures pilotes et la démonstration attestent du fonctionnement observé dans leurs conditions propres. Elles ne remplacent pas cette validation.

## 9. Reproductibilité

Exécuter les commandes depuis la racine du dépôt avec les dépendances décrites dans le README. La reproduction rapide relit les résultats conservés. Le générateur du rapport recalcule les tables et graphiques inclus sans refaire les inférences.

python scripts/reproduire.py --rapide

python rapport/generer.py

python verifier_depot.py .

Le rejeu local a comparé les verdicts de 199 sorties avec code. 26 essais n’avaient pas de code et 0 verdicts divergent. Voir resultats/rejeu_agent.json.

Les entrées de mesure sont dans resultats/. Les commandes de campagne et paramètres figurent dans le README et les manifestes des bancs. La version de documentation reste NetworkX 3.7. Les profils de latence et mémoire s’interprètent avec le matériel et le moteur notés dans le manifeste et les traces.

## Vérification avant dépôt

Vérifier la conformité de la provenance des questions, les tests et relectures validés, les jugements d’exactitude, les analyses et signatures, puis publier le tag du dépôt et déposer le PDF séparément sur la plateforme du cours.

Les modèles de référence sont sujet-projet-verifdoc.pdf, modeles/plan-rapport.md, modeles/contribution.md et modeles/declaration-ia.md.

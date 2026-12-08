# Journal de décisions

## 2026-12-03 · Périmètre des données actives

Le groupe 4 utilise les deux extractions du kit pour NetworkX 3.7. Le contrôle des lignes JSON, des préfixes des symboles et de leur unicité permet de réutiliser les deux fichiers sans transformer leurs preuves. Les tailles et la licence figurent dans `data/SOURCES.md`.

## 2026-12-03 · Répartition et relecture du lot v0.1

Les quotas par membre totalisent 40 questions et 15 tâches, dont cinq difficiles. Le circuit prévu par le plan est Colin → Mohammad → Hassan → Colin pour la transmission à la relecture. Le champ `verifie_par` sera rempli après contrôle réel. Les brouillons restent dans `plan/contributions/` jusqu’à validation.

## 2026-12-07 · Reprise des branches de contribution

L’intégration reprend la branche de Hassan, qui contient déjà les commits de Mohammad. Une branche de rendu séparée conserve les auteurs et les commits historiques. La branche principale et les tags publics sont réservés au rendu approuvé.

## 2026-12-07 · Données de débogage et provenance

Les contributions disponibles permettent de constituer un jeu de pilotage technique. Les données restent marquées comme provisoires lorsque leur rédaction personnelle ou leur relecture n’est pas attestée. Les contrôles automatiques ne remplissent pas le champ de relecture humaine.

## 2026-12-07 · Référence et isolation des mesures de code

Les tests de tâches sont réservés à l’évaluation et restent hors des entrées envoyées au modèle. Le rejeu des réponses générées passe par le bac à sable. Le banc distingue erreur d’outil, erreur de code et indisponibilité de l’infrastructure.

## 2026-12-07 · Nature des contrôles défensifs

Les mesures de validation portent sur des cas fictifs bornés et une référence synthétique permissive. Elles estiment le comportement des contrôles sur ces seuls cas. La démonstration bénigne en confinement reste distincte de ce comparatif.

## 2026-12-07 · Résultats bruts et publication différée

Les essais et leurs paramètres sont conservés pour permettre un contrôle indépendant. La reproduction rapide relit ces sorties. Le rapport cite la révision Git de départ et distingue le tag final vérifié des résultats encore en cours de validation.

## 2026-12-07 · Protocoles décodage et quantification

Le balayage du décodage fait varier la température avec une quantification constante. La comparaison de quantification conserve les mêmes paramètres de génération et ne change que Q4_K_M et Q8_0. Les deux cohortes sont stockées dans des fichiers distincts pour garder lisibles les dénominateurs et les mesures de mémoire.

## 2026-12-07 · Révisions de modèles et découpage LoRA

Le banc conserve les révisions des poids et tokenizers qu’il utilise. La validation LoRA est extraite de manière déterministe des 150 lignes d’entraînement. Les 30 lignes du jeu de test restent réservées à la comparaison avant/après.

## 2026-12-07 · Reprise des essais pilotes

Les bancs enregistrent les empreintes des données et réglages avec les essais. La reprise utilise les mêmes entrées et préserve les lignes terminées. Une campagne lancée sur le jeu provisoire reste associée à ce jeu, y compris si un membre fournit ensuite ses propres tests.

## 2026-12-07 · Budget de cinq passages

Le comparatif de tokenisation montre que cinq fiches complètes dépassent la fenêtre d’essai de 4 096 tokens de Qwen3. Le banc de génération utilise des extraits bornés en conservant les identifiants des passages. La mesure de rappel sur les passages sélectionnés reste distincte de la longueur réellement fournie à Qwen3.

## 2026-12-07 · Latence et partage du GPU

Le serveur de génération local et l’entraînement utilisent le matériel du même poste. Les traces distinguent la durée murale de la durée d’inférence déclarée par Ollama. L’empreinte retenue pour la comparaison est celle déclarée pour le modèle chargé, ventilation VRAM comprise. Une contention entre campagnes peut affecter les temps muraux.

## 2026-12-07 · Rejeu des sorties par le lanceur isolé

La reproduction rapide recalcule les métriques à partir des traces persistées. Pour vérifier le code généré, le projet lance le rejeu dans le bac à sable dédié. Le recalcul sans exécution du vérificateur du kit sert à contrôler les formats et les tableaux.

## 2026-12-08 · Mesures reprises et comparaison des réponses

Conserver les 300 essais de décodage et les 225 essais agent déjà enregistrés. Le rejeu Bubblewrap retrouve les mêmes verdicts pour les 120 essais qui ont renvoyé du code. Les 105 autres essais sont comptés séparément. La quantification compare 15 tâches par modèle après échauffement, hors campagne d'inférence concurrente. Le premier pilote de génération omettait les citations longues. La campagne de référence technique propose au modèle des étiquettes courtes et enregistre ses choix. Les deux conditions sont rejouées en alternance sur le même serveur.

## 2026-12-08 · Révision du banc de code après le pilote

Conserver la campagne Qwen3 1,7B et ses rejets. Les premières traces de vérification ont montré des réponses RAG sans identifiant de citation et des recherches rejetées lorsque la sortie de l’outil dépassait son budget. Le banc révisé limite les extraits, réserve le dernier tour de l’agent à la réponse et contraint le champ source aux identifiants réellement fournis. Comparer les trois modes avec Qwen3 4B, sur les mêmes énoncés, assertions et graines. Le changement de modèle, de classement et de protocole entre campagnes empêche d’attribuer l’écart à un seul facteur.

## 2026-12-08 · Comparaison appariée Qwen3 4B et 8B

Le 8B quantifié Q4_K_M tient sur la RTX 3070 Laptop (8 Gio) avec un contexte de 4 096 jetons. Étendre l'essai exploratoire sur une graine à cinq graines. Garder les 45 lignes et traces existantes après vérification de leur manifeste, puis lancer les quatre graines restantes avec les mêmes tests, prompts, paramètres et configuration de recherche que le 4B. Conserver les deux campagnes complètes séparément. Traiter le premier essai comme un choix de configuration assisté par les données pilotes.

## 2026-12-08 · Audit technique postérieur aux mesures

Relier un échec Qwen3 8B par tâche aux essais et à leurs traces. Vérifier les 15 solutions de référence dans le bac à sable, examiner les réponses documentaires archivées et signaler les erreurs ou ambiguïtés des cibles LoRA. Consigner séparément les observations et recommandations assistées par IA.

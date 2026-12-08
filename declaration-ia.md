# Déclaration d’usage de l’IA

Le 3 décembre, Codex a aidé à préparer le corpus, documenter son périmètre et fixer les formats de contribution. Il a aussi préparé huit propositions de questions, cinq propositions d’énoncés et leurs solutions candidates, ainsi que des conversations LoRA pour le lot de Colin. Ces propositions sont identifiées comme brouillons dans `plan/contributions/colin/`.

Aucune question de ces brouillons n’a encore été validée à titre humain. L’origine `ia_relue` et le relecteur sont consignés seulement après une relecture effective. Les auteurs rédigent leurs tests, puis les relecteurs exécutent ces tests sur les solutions de référence. Les hypothèses, jugements, analyses et recommandations restent à documenter par les membres au fil du projet.

La première proposition pour T04 supposait que `dijkstra_path_length` lèverait `NodeNotFound` pour chacun des deux terminaux absents. Un essai avec NetworkX 3.7 a renvoyé `NetworkXNoPath` pour une cible absente et `NodeNotFound` pour une source absente. La solution candidate vérifie donc les deux terminaux avant le calcul.

## Contributions de Mohammad et Hassan

Mohammad déclare l’usage d’Antigravity pour le comparatif de tokenisation, les scripts de validation et ses propositions de questions, tâches et exemples LoRA. Hassan déclare l’usage de Codex pour le code des outils, l’agent, le bac à sable, les scripts et tests techniques, ses propositions de données et les suites d’essai identifiées comme générées. Les documents d’origine et les corrections observées sont conservés dans `plan/contributions/mohammad/declaration-ia-mohammad.md` et `plan/contributions/hassan/declaration-ia-hassan.md`.

## Intégration du 7 décembre

Codex a aidé à intégrer les branches, assembler et vérifier un jeu technique provisoire, outiller les campagnes locales, régénérer les tableaux et préparer une version du rapport. Les sorties de Qwen3 et SmolLM2 sont des objets d’expérience, identifiés dans les traces et fichiers de résultats. L’éditeur de code a vérifié les formats, relancé les contrôles autorisés et extrait des observations consignées. Les mesures provisoires et leur couverture figurent dans le rapport.

Les propositions de questions et les tests de pilotage conservent leur provenance. Les champs de validation humaine restent à renseigner par les membres après relecture. Le plafond de 25 % de questions proposées par une IA s’applique au jeu académique, pas à l’étiquette « humain » d’une question simplement retouchée. Les auteurs rédigent leurs tests, hypothèses, analyses et recommandations et portent eux-mêmes les jugements d’exactitude. La fiche de contribution attend leurs signatures.

Le 8 décembre, Codex a repris les mesures locales, ajouté les étiquettes courtes dans le banc de génération pour recueillir les citations du modèle et vérifié la concordance du rejeu isolé. Les réponses et leurs sources sont conservées pour la relecture du trinôme. Aucun jugement humain n'a été ajouté automatiquement.

Codex a aussi aidé à diagnostiquer les échecs du premier banc de code et à corriger le budget de sortie de l'outil de recherche et la finalisation. Le banc révisé utilise Qwen3 4B en local. Les deux campagnes et leurs protocoles sont conservés. Les tests de tâches du pilote sont restés identiques pendant la comparaison.

Codex a aidé à mesurer Qwen3 8B sur le même jeu de tâches, à vérifier ses traces et à intégrer les mesures au rapport. Le passage au 8B concerne l'assistant et le banc de code. Les mesures d'autres lots gardent leur provenance et leurs modèles d'origine.

Codex a examiné 15 échecs du banc de code 8B, 80 réponses documentaires du banc 1,7B et 30 cibles LoRA. Les diagnostics, la recommandation technique et les deux revues sont identifiés comme assistés par IA. Les verdicts et signatures des membres restent dans leurs champs dédiés.

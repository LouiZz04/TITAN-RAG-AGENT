# Déclaration d’usage de l’IA

Le 3 décembre, Codex a aidé à préparer le corpus, documenter son périmètre et fixer les formats de contribution. Il a aussi préparé huit propositions de questions, cinq propositions d’énoncés et leurs solutions candidates, ainsi que des conversations LoRA pour le lot de Colin. Ces propositions sont identifiées comme brouillons dans `plan/contributions/colin/`.

Aucune question de ces brouillons n’a encore été validée à titre humain. L’origine `ia_relue` et le relecteur sont consignés seulement après une relecture effective. Les auteurs rédigent leurs tests, puis les relecteurs exécutent ces tests sur les solutions de référence. Les hypothèses, jugements, analyses et recommandations restent à documenter par les membres au fil du projet.

La première proposition pour T04 supposait que `dijkstra_path_length` lèverait `NodeNotFound` pour chacun des deux terminaux absents. Un essai avec NetworkX 3.7 a renvoyé `NetworkXNoPath` pour une cible absente et `NodeNotFound` pour une source absente. La solution candidate vérifie donc les deux terminaux avant le calcul.

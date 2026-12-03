# Message pour Mohammad et Hassan

**Objet** VérifDoc · Répartition et formats du lot v0.1

Bonjour Mohammad et Hassan,

Merci de déposer vos contributions vendredi 4 décembre sur vos branches Git et de me transmettre les hashes. On assemble samedi 5 avant 18 h. On reste sur NetworkX 3.7 et les modules `networkx.algorithms.shortest_paths` et `networkx.algorithms.flow`.

Pour les questions, l’ordre des quotas est paramètre, défaut, exception, comparaison, reformulation, inexistant.

- Colin · Q01–Q14 (3/2/2/2/3/2) et T01–T05, dont deux difficiles.
- Mohammad · Q15–Q27 (2/3/2/2/2/2) et T06–T10, dont deux difficiles.
- Hassan · Q28–Q40 (2/2/3/1/2/3) et T11–T15, dont une difficile.

Les fichiers `questions_exemple.jsonl`, `taches_exemple.jsonl` et `lora_exemple.jsonl` du dossier `exemples/` donnent les formats. Pour chaque tâche, écrivez les `assert` et joignez la solution de référence par ID. Pour la LoRA, chacun fournit 50 conversations d’entraînement et 10 de test dans deux fichiers séparés, au format `messages`. Réservez des scénarios différents au test et relisez chacun vos dix exemples de test.

Mohammad relit le lot de Colin, Hassan celui de Mohammad et Colin celui de Hassan. Après votre contrôle, renseignez `verifie_par` et notez le nombre et la raison des corrections. Mohammad, joins aussi ton comparatif de tokenisation sur les trois types de textes, tes trois découpages commentés et le coût d’un prompt RAG à cinq passages.

Colin

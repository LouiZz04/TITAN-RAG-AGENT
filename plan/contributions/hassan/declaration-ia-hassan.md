# Déclaration IA — lot de Hassan, 6 décembre 2026

Codex a aidé à implémenter les outils, l’adaptateur du moteur de Mohammad, l’agent, l’isolation, les scripts d’évaluation et les tests techniques ; il a proposé Q28–Q40, T11–T15 et leurs solutions ainsi que les 50/10 exemples LoRA. Les tests techniques de l’infrastructure sont assistés par IA. Les tests personnels des tâches ne sont pas écrits ni revendiqués : le champ `tests` était initialement vide. Aucune hypothèse scientifique, analyse humaine, signature de contribution ou validation croisée n’est attribuée à Hassan automatiquement.

Exemple de correction pendant le travail : l’inspection initiale de main ne montrait pas le moteur de Mohammad. L’actualisation des références distantes a révélé sa branche v0.2 ; elle a été intégrée en conservant ses auteurs et le moteur a été réutilisé plutôt que remplacé. Une recherche de secours initiale est conservée uniquement comme configuration de développement explicite.

Les premières exécutions depuis l’environnement restreint ne pouvaient pas créer les espaces de noms : elles étaient signalées ignorées. Les contrôles système ont ensuite été exécutés dans un environnement autorisant Bubblewrap ; les preuves enregistrées distinguent ces cas. Au diagnostic initial, Ollama était indisponible : la trace d’échec et les appels réels d’outils ne sont jamais présentés comme une trajectoire LLM réussie.

Les questions gardent `origine: null` et `verifie_par: null`. La provenance IA doit être conservée après relecture ; le groupe doit respecter le plafond collectif du sujet. Le LoRA est un brouillon extrait des signatures et des corpus NetworkX 3.7 du kit (BSD-3-Clause, voir `donnees/BIBLIOTHEQUES.md`).

Références techniques consultées pour l’implémentation : documentation officielle Ollama, https://docs.ollama.com/capabilities/tool-calling ; politique de confinement Bubblewrap, https://github.com/containers/bubblewrap/blob/main/README.md ; distribution NetworkX 3.7, https://pypi.org/project/networkx/3.7/ .


Mise à jour après installation locale : Codex a téléchargé le runtime officiel Ollama et qwen3:1.7b dans le cache ignoré, puis exécuté quatre essais réels. Les erreurs observées (JSON, citation, argument symbol/symbole et arguments source/puits manquants) sont conservées et décrites dans `bilan-demo.md`. Un défaut du message de correction a été corrigé : il indiquait seulement des citations autorisées sans expliquer que l’absence de citation était la cause du refus. Le quatrième essai guidé réussit les contrôles mécaniques et son code final a été rejoué. Ce bilan n’est ni une relecture humaine ni un résultat du banc de 225 essais.

## Mise à jour du 7 décembre 2026

À la demande explicite de Hassan, Codex a rédigé cinq suites complètes dans `tests-ia/`, intégrées à `taches.jsonl`, sans toucher aux squelettes personnels. Elles portent `origine_tests: ia_non_relue` et `redaction_personnelle_tests: false`. Les contrôles techniques, mutations, audit des preuves et signatures et revue préparatoire de Mohammad sont automatiques. Aucune validation humaine n’est déclarée. Les 13 questions portent `provenance_proposition: ia` ; elles restent hors du jeu final, car le quota collectif maximal est 10 sur 40. Voir `livraison-partie3.md` pour les résultats et les obligations personnelles restantes.

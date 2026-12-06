# Installation locale et démonstration réelle

Le runtime Ollama 0.40.21 est extrait dans `.cache/ollama-runtime/` et les poids dans `.cache/ollama-models/`. Ces répertoires sont ignorés par Git. Aucune installation de service système. Ollama peut créer sa clé utilisateur habituelle sous `~/.ollama/` ; elle n’est ni lue ni copiée dans le dépôt. La méthode de distribution est celle de la [documentation officielle Ollama Linux](https://docs.ollama.com/linux), avec une version figée et une extraction locale.

Depuis la racine du dépôt, installation reproductible sur Linux x86_64 :

```bash
mkdir -p .cache/ollama-runtime
curl -fL https://github.com/ollama/ollama/releases/download/v0.40.21/ollama-linux-amd64.tar.zst -o .cache/ollama-runtime.tar.zst
tar --zstd -xf .cache/ollama-runtime.tar.zst -C .cache/ollama-runtime
.venv/bin/python scripts/ollama_local.py serve
```

Dans un second terminal :

```bash
.venv/bin/python scripts/ollama_local.py pull
.venv/bin/python scripts/ollama_local.py show
PYTHONPATH=src .venv/bin/python -m verifdoc.agent --question-file config/demo-agent.txt --max-steps 6 --trace /tmp/demo-verifdoc-nouvelle.jsonl
.venv/bin/python scripts/inspecter_trajectoire.py /tmp/demo-verifdoc-nouvelle.jsonl
```

La destination de trace doit être nouvelle. Le lanceur impose loopback, CPU, un modèle chargé et un appel de génération à la fois. Le nom demandé reste `qwen3:1.7b` et la quantification constatée est Q4_K_M. Conserver le digest dans le diagnostic : un tag distant peut changer. Le programme de démonstration est fourni dans la requête ; il s’agit d’une démonstration guidée d’appels d’outils, pas d’une mesure de résolution autonome des tâches.

La boucle sauvegarde les messages et compte chaque génération, y compris les corrections de format, dans les six étapes. Une réponse JSON mal formée ou une citation absente des passages reçus n’est plus acceptée comme réponse finale valide. Lors d’une correction, Ollama reçoit le schéma JSON final et les outils sont désactivés pour cette génération. Le JSON produit reste celui du modèle ; l’agent ne fabrique pas une réponse de remplacement.

Les métriques `prompt_eval_count`, `eval_count` et les durées de l’API sont conservées dans chaque événement assistant. Elles viennent de la [réponse officielle de l’API chat](https://docs.ollama.com/api/chat). L’inspection automatique vérifie le format et les identifiants de citation, pas la véracité sémantique complète de la réponse ; `human_validation` reste null.

Les échecs initiaux restent versionnés. Ils servent à comprendre les limites du petit modèle et ne sont pas retirés au profit d’un seul essai réussi. Les résultats d’une démonstration ne constituent ni un pass@1, ni une campagne de 225 essais, ni une validation humaine des jeux de données.

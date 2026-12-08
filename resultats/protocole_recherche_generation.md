# Protocole de recherche et de génération

## Recherche

Le banc utilise les 40 questions candidates du groupe. Les 33 questions qui portent une preuve entrent dans le calcul du rappel et du rang réciproque moyen. Une preuve correspond à un symbole et, selon la question, à un extrait de sa fiche. Les sept demandes d’API inexistante servent à mesurer les refus de génération. Le lot reste soumis à la relecture humaine prévue dans le projet.

Les variantes utilisent soit la fiche entière d’un symbole, soit des fenêtres de 180 mots avec recouvrement de 40 mots. BM25 classe les passages par recouvrement lexical. E5 classe les passages par similarité des embeddings normalisés et reçoit les préfixes `query:` et `passage:`. Le texte d’un passage encodé est plafonné à 1 500 caractères. RRF fusionne les deux classements avec une constante de 60. L’encodeur utilisé dans le banc complet est `intfloat/multilingual-e5-small` à la révision `614241f622f53c4eeff9890bdc4f31cfecc418b3`, exécuté sur CPU. [Révision de l’encodeur](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3)

Le SHA-256 du fichier de poids `model.safetensors` utilisé est `1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477`. L’environnement de ce calcul utilise Sentence Transformers 5.5.1. Le cache des modèles est exclu de Git.

Les classements contiennent dix passages par question. `recherche_par_type.csv` détaille les métriques par type. `recherche_k.csv` fait varier le nombre de passages retenus (1, 3, 5 ou 10), avec le rappel, le MRR tronqué et la longueur moyenne des passages bruts. Cette longueur en caractères décrit le classement et diffère de la longueur effective après troncature pour la génération. Comparer les configurations sur ce jeu donne une mesure exploratoire. La généralisation de la configuration retenue demanderait un second jeu de questions.

```bash
python -m scripts.banc_recherche --modele-e5 .cache/ml/models/multilingual-e5-small
python -m scripts.banc_recherche --tableaux-seuls
python evaluer.py recherche data/questions.jsonl resultats/recherche.jsonl
```

Le premier appel exige le modèle local. Les deux appels suivants régénèrent les métriques à partir des résultats déjà conservés.

## Génération

Le modèle local Qwen3 1,7B Q4_K_M reçoit la même question et la même consigne dans les deux conditions. La condition RAG fournit cinq passages, chacun plafonné à 1 400 caractères. Le modèle sélectionne les sources par leurs étiquettes courtes dans le JSON. Le banc résout ces étiquettes vers les identifiants des passages originaux. La validité de l’identifiant est donc contrôlée par construction et l’adéquation de la citation à l’affirmation reste à juger. La génération sans RAG laisse le modèle répondre à partir de ses connaissances. Les preuves attendues et les réponses de référence restent réservées à l’évaluation. Chaque ligne conserve le texte fourni, la sortie brute, la latence murale et les compteurs d’Ollama ainsi que l’empreinte du modèle. Le banc alterne les deux conditions question par question sur le même serveur. Une sortie invalide reste observable séparément avec `sortie_valide = false`.

```bash
python -m scripts.banc_generation --port 11439 --rag rrf_symbole --k 5
python evaluer.py generation data/questions.jsonl resultats/generation.jsonl --bib networkx
```

Le classement RRF par symbole atteint le meilleur rappel@5 du pilote avec 28 preuves sur 33. Pour renseigner les jugements humains, ouvrir `revue_generation.jsonl`, comparer la réponse et le code à la référence et fixer `exacte` à `true` ou `false`. Le sujet exige au moins 20 réponses jugées par condition. Les cas en attente gardent `null`. Les identifiants de revue permettent d’importer les jugements après validation.

```bash
python -m scripts.banc_generation --importer-revue
```

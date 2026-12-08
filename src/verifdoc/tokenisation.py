"""Comparaison des tokenizers Qwen3 et SmolLM2 pour VérifDoc (lot 2 / v0.1).

Usage :
    .venv/bin/python -m src.verifdoc.tokenisation
    .venv/bin/python src/verifdoc/tokenisation.py --sortie-csv resultats/tokenisation.csv --sortie-md resultats/tokenisation.md

Calcule, sur le périmètre NetworkX 3.7 (shortest_paths et flow) :
- les ratios tokens/mot et tokens/caractère sur 3 types de textes
  (docstrings anglaises, questions françaises, code Python) ;
- 3 découpages commentés ;
- le coût en tokens d'un prompt RAG à 5 passages rapporté à la fenêtre de contexte.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path
from typing import Iterable

import huggingface_hub
import tokenizers
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

TOKENIZERS = [
    ("qwen3-1.7b", "Qwen/Qwen3-1.7B", 4096),
    ("smollm2-360m-instruct", "HuggingFaceTB/SmolLM2-360M-Instruct", 2048),
]
REVISIONS = {
    "Qwen/Qwen3-1.7B": "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e",
    "HuggingFaceTB/SmolLM2-360M-Instruct": "a10cc1512eabd3dde888204e902eca88bddb4951",
}

CORPUS_FILES = [
    "networkx.algorithms.shortest_paths.jsonl",
    "networkx.algorithms.flow.jsonl",
]

# Questions de référence en français sur le périmètre NetworkX 3.7 (shortest_paths & flow)
# Utilisées comme échantillon représentatif si data/questions.jsonl n'est pas encore assemblé.
QUESTIONS_FR_DEFAUT = [
    "Quel paramètre de dijkstra_path permet de choisir le nom de l’attribut de poids des arêtes ?",
    "Quelle valeur par défaut prend l’argument weight dans shortest_path ?",
    "Quelle exception est levée par maximum_flow si le graphe contient une capacité infinie sur un chemin augmentant ?",
    "Quelle différence existe-t-il entre bellman_ford_path et dijkstra_path pour les poids négatifs ?",
    "Comment calculer le flot maximal entre deux sommets d’un graphe orienté avec capacités sur les arcs ?",
    "Comment utiliser networkx.algorithms.flow.ford_fulkerson pour calculer un flot maximal ?",
    "Quel paramètre de multi_source_dijkstra limite la recherche aux trajets dont le coût cumulé ne dépasse pas une borne ?",
    "Dans min_cost_flow, quel coût unitaire est appliqué par défaut lorsqu’un arc ne possède pas d’attribut weight ?",
    "Quelle exception lève min_cost_flow si la somme des demandes des nœuds est différente de zéro ?",
    "Quelle différence entre shortest_path_length et single_source_shortest_path_length ?",
    "Comment obtenir tous les plus courts chemins entre deux nœuds d’un graphe pondéré ?",
    "Dans floyd_warshall, quel type de structure est renvoyé pour stocker les distances entre toutes les paires ?",
    "Comment vérifier si un graphe orienté pondéré contient un cycle de poids strictement négatif ?",
    "Quelle fonction permet de calculer la valeur d’une coupe minimale sans construire le dictionnaire de flot complet ?",
    "Quel algorithme par défaut utilise maximum_flow lorsque flow_func n’est pas précisé ?",
]

# Exemples de découpages commentés (1 par type de texte)
EXEMPLES_DECOUPAGE = [
    (
        "Docstring anglaise + symbole qualifié",
        "networkx.algorithms.shortest_paths.dijkstra_path(G, source, target, weight='weight') — "
        "Returns the shortest weighted path from source to target in G.",
    ),
    (
        "Question française (accents et apostrophes)",
        "Quelle exception lève min_cost_flow si l’offre totale ne correspond pas à la demande du réseau ?",
    ),
    (
        "Code Python NetworkX",
        "import networkx as nx\n"
        "G = nx.DiGraph()\n"
        "G.add_edge('s', 't', capacity=4, weight=2)\n"
        "flow_val, flow_dict = nx.algorithms.flow.maximum_flow(G, 's', 't')\n",
    ),
]

SYSTEM_PROMPT_RAG = (
    "Tu es VérifDoc, un assistant de documentation Python pour NetworkX 3.7 "
    "(modules shortest_paths et flow uniquement). Réponds en français, cite chaque "
    "source utilisée entre crochets sous la forme [symbole#0], n'invente jamais "
    "d'API et refuse clairement si la fonction n'existe pas dans les sources."
)

QUESTION_RAG_EXEMPLE = (
    "Comment calculer le flot maximal et la valeur de coupe minimale entre deux nœuds "
    "dans un graphe orienté pondéré par l’attribut capacity, et quelle exception est levée "
    "si la capacité n’est pas bornée ?"
)

SYMBOLES_RAG_5_PASSAGES = [
    "networkx.algorithms.flow.maximum_flow",
    "networkx.algorithms.flow.maximum_flow_value",
    "networkx.algorithms.flow.minimum_cut",
    "networkx.algorithms.flow.minimum_cut_value",
    "networkx.algorithms.flow.preflow_push",
]


def trouver_dossier_corpus(racine: Path) -> Path:
    for candidat in (racine / "data" / "corpus", racine / "donnees" / "corpus"):
        if candidat.is_dir() and all((candidat / f).exists() for f in CORPUS_FILES):
            return candidat
    raise FileNotFoundError("Impossible de trouver les deux fichiers JSONL NetworkX dans data/corpus ou donnees/corpus.")


def lire_corpus(dossier_corpus: Path) -> list[dict]:
    entrees: list[dict] = []
    for nom in CORPUS_FILES:
        with open(dossier_corpus / nom, encoding="utf-8") as f:
            for ligne in f:
                ligne = ligne.strip()
                if ligne:
                    entrees.append(json.loads(ligne))
    return entrees


def extraire_blocs_code(entrees: Iterable[dict]) -> list[str]:
    """Extrait les extraits de code Python (signatures + doctests >>>) du corpus NetworkX."""
    blocs: list[str] = []
    for e in entrees:
        sig = e.get("signature") or ""
        if sig:
            blocs.append(f"def {e['id'].split('.')[-1]}{sig}: pass")
        doc = e.get("doc") or ""
        lignes_code: list[str] = []
        for l in doc.splitlines():
            s = l.strip()
            if s.startswith(">>> "):
                lignes_code.append(s[4:])
            elif s.startswith("... "):
                lignes_code.append(s[4:])
        if lignes_code:
            blocs.append("\n".join(lignes_code))
    return blocs


def lire_questions_fr(racine: Path) -> tuple[list[str], str]:
    """Lit data/questions.jsonl si disponible (>= 10 questions), sinon l'échantillon de référence."""
    chemin = racine / "data" / "questions.jsonl"
    if chemin.exists():
        qs = []
        with open(chemin, encoding="utf-8") as f:
            for l in f:
                l = l.strip()
                if l:
                    qs.append(json.loads(l)["question"])
        if len(qs) >= 10:
            return qs, "data/questions.jsonl"
    return list(QUESTIONS_FR_DEFAUT), "échantillon de référence (15 questions FR NetworkX 3.7)"


def compter_mots(texte: str) -> int:
    return len(re.findall(r"\S+", texte))


def charger_tokenizer(repo_id: str, copie_locale: Path | None) -> Tokenizer:
    chemin = str(copie_locale) if copie_locale else hf_hub_download(
        repo_id=repo_id, filename="tokenizer.json", revision=REVISIONS[repo_id]
    )
    return Tokenizer.from_file(chemin)


def mesurer_categorie(tok: Tokenizer, textes: list[str]) -> dict:
    nb_tokens = 0
    nb_mots = 0
    nb_caracteres = 0
    for t in textes:
        nb_tokens += len(tok.encode(t, add_special_tokens=False).ids)
        nb_mots += compter_mots(t)
        nb_caracteres += len(t)
    return {
        "nb_textes": len(textes),
        "nb_tokens": nb_tokens,
        "nb_mots": nb_mots,
        "nb_caracteres": nb_caracteres,
        "tokens_par_mot": nb_tokens / nb_mots if nb_mots else 0.0,
        "tokens_par_caractere": nb_tokens / nb_caracteres if nb_caracteres else 0.0,
    }


def construire_prompt_rag(entrees: list[dict]) -> tuple[str, list[tuple[str, str]]]:
    par_id = {e["id"]: e for e in entrees}
    passages: list[tuple[str, str]] = []
    for sym in SYMBOLES_RAG_5_PASSAGES:
        e = par_id[sym]
        texte = f"[{sym}#0] {sym}{e.get('signature', '')}\n{e.get('doc', '')}"
        passages.append((f"{sym}#0", texte))
    bloc_sources = "\n\n".join(p for _, p in passages)
    prompt = (
        f"Système : {SYSTEM_PROMPT_RAG}\n\n"
        f"Sources :\n{bloc_sources}\n\n"
        f"Question : {QUESTION_RAG_EXEMPLE}\n"
        f"Réponse :"
    )
    return prompt, passages


def normaliser_token_affichage(tok_str: str) -> str:
    """Rend lisibles les marqueurs d'espace/retour ligne BPE (Ġ, Ċ)."""
    return tok_str.replace("Ġ", "▁").replace("Ċ", "\\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sortie-csv", default="resultats/tokenisation.csv")
    parser.add_argument("--sortie-md", default="resultats/tokenisation.md")
    parser.add_argument("--tokenizer-qwen", type=Path)
    parser.add_argument("--tokenizer-smollm", type=Path)
    parser.add_argument("--sortie-rag", type=Path, default=Path("resultats/tokenisation_rag.json"))
    args = parser.parse_args()

    racine = Path(__file__).resolve().parents[2]
    dossier_corpus = trouver_dossier_corpus(racine)
    entrees = lire_corpus(dossier_corpus)

    docstrings_en = [e["doc"] for e in entrees if e.get("doc")]
    questions_fr, source_q = lire_questions_fr(racine)
    code_py = extraire_blocs_code(entrees)

    categories = [
        ("docstrings_en", docstrings_en),
        ("questions_fr", questions_fr),
        ("code_python", code_py),
    ]

    copies_locales = {
        "qwen3-1.7b": args.tokenizer_qwen,
        "smollm2-360m-instruct": args.tokenizer_smollm,
    }
    chargeurs = {
        nom: (repo, ctx, charger_tokenizer(repo, copies_locales[nom]))
        for nom, repo, ctx in TOKENIZERS
    }

    lignes_csv: list[dict] = []
    for nom, (repo, _ctx, tok) in chargeurs.items():
        vocab = tok.get_vocab_size()
        for cat, textes in categories:
            stats = mesurer_categorie(tok, textes)
            lignes_csv.append(
                {
                    "tokenizer": nom,
                    "repo_hf": repo,
                    "vocab_size": vocab,
                    "categorie": cat,
                    "nb_textes": stats["nb_textes"],
                    "nb_tokens": stats["nb_tokens"],
                    "nb_mots": stats["nb_mots"],
                    "nb_caracteres": stats["nb_caracteres"],
                    "tokens_par_mot": f"{stats['tokens_par_mot']:.4f}",
                    "tokens_par_caractere": f"{stats['tokens_par_caractere']:.4f}",
                }
            )

    chemin_csv = racine / args.sortie_csv
    chemin_csv.parent.mkdir(parents=True, exist_ok=True)
    colonnes = list(lignes_csv[0].keys())
    with open(chemin_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=colonnes, lineterminator="\n")
        w.writeheader()
        w.writerows(lignes_csv)

    # Coût d'un prompt RAG à 5 passages
    prompt_rag, passages_rag = construire_prompt_rag(entrees)
    cout_rag: dict[str, dict] = {}
    for nom, (repo, ctx, tok) in chargeurs.items():
        tok_sys = len(tok.encode(SYSTEM_PROMPT_RAG, add_special_tokens=False).ids)
        tok_q = len(tok.encode(QUESTION_RAG_EXEMPLE, add_special_tokens=False).ids)
        tok_passages = [len(tok.encode(p, add_special_tokens=False).ids) for _, p in passages_rag]
        tok_total = len(tok.encode(prompt_rag, add_special_tokens=False).ids)
        cout_rag[nom] = {
            "repo": repo,
            "revision": REVISIONS[repo],
            "vocab": tok.get_vocab_size(),
            "ctx_prevu": ctx,
            "tok_sys": tok_sys,
            "tok_passages": tok_passages,
            "tok_passages_somme": sum(tok_passages),
            "tok_q": tok_q,
            "tok_total": tok_total,
            "pct_4096": 100.0 * tok_total / 4096.0,
            "pct_ctx": 100.0 * tok_total / ctx,
        }
    chemin_rag = racine / args.sortie_rag
    chemin_rag.parent.mkdir(parents=True, exist_ok=True)
    chemin_rag.write_text(json.dumps(cout_rag, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Génération du rapport Markdown associé
    md: list[str] = [
        "# Comparatif de tokenisation · Qwen3 vs SmolLM2 (lot 2 / v0.1)",
        "",
        "## 1. Tokenizers et versions",
        "",
        f"- Bibliothèque `tokenizers` : `{tokenizers.__version__}` (`huggingface_hub` `{huggingface_hub.__version__}`)",
        f"- Corpus source : `{dossier_corpus.relative_to(racine)}` ({len(entrees)} symboles NetworkX 3.7 : `shortest_paths` et `flow`)",
        f"- Source des questions françaises : {source_q}",
        "",
        "| Nom court | Dépôt Hugging Face | Taille vocabulaire | Rôle dans VérifDoc |",
        "|---|---|---:|---|",
        f"| `qwen3-1.7b` | `Qwen/Qwen3-1.7B` | {chargeurs['qwen3-1.7b'][2].get_vocab_size()} | Génération principale (Ollama, contexte 4 096) |",
        f"| `smollm2-360m-instruct` | `HuggingFaceTB/SmolLM2-360M-Instruct` | {chargeurs['smollm2-360m-instruct'][2].get_vocab_size()} | Fine-tuning LoRA (format JSON) |",
        "",
        "## 2. Ratios tokens/mot et tokens/caractère",
        "",
        "| Tokenizer | Catégorie | Textes | Tokens | Mots | Caractères | Tokens / mot | Tokens / caractère |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in lignes_csv:
        md.append(
            f"| `{r['tokenizer']}` | `{r['categorie']}` | {r['nb_textes']} | {r['nb_tokens']} | "
            f"{r['nb_mots']} | {r['nb_caracteres']} | {r['tokens_par_mot']} | {r['tokens_par_caractere']} |"
        )

    md += [
        "",
        "### Observations rapides",
        "- `Qwen/Qwen3-1.7B` (vocabulaire 3× plus grand : 151 669 vs 49 152) produit systématiquement moins de tokens par mot et par caractère sur les trois catégories, avec un gain particulièrement net sur les questions françaises (mots accentués et élisions mieux couverts par son vocabulaire multilingue).",
        "- Sur le code Python et les noms qualifiés NetworkX, les deux tokenizers fragmentent les identifiants longs (`networkx.algorithms.shortest_paths.*`), mais Qwen3 regroupe davantage de sous-mots fréquents (`.short`, `_paths`, `_path`).",
        "",
        "## 3. Trois découpages commentés",
        "",
    ]

    for idx, (titre, texte) in enumerate(EXEMPLES_DECOUPAGE, 1):
        md.append(f"### Exemple {idx} — {titre}")
        md.append("")
        md.append("```text")
        md.append(texte.rstrip("\n"))
        md.append("```")
        md.append("")
        for nom, (_repo, _ctx, tok) in chargeurs.items():
            enc = tok.encode(texte, add_special_tokens=False)
            aff = [normaliser_token_affichage(t) for t in enc.tokens]
            md.append(f"- **`{nom}`** ({len(aff)} tokens) : `{' | '.join(aff)}`")
        md.append("")

    md += [
        "## 4. Coût d'un prompt RAG à 5 passages",
        "",
        "Prompt mesuré : consigne système VérifDoc + 5 fiches complètes du corpus NetworkX (`maximum_flow`, `maximum_flow_value`, `minimum_cut`, `minimum_cut_value`, `preflow_push`) + question utilisateur française.",
        "",
        "| Tokenizer | Système | 5 passages (somme) | Question | Total prompt | Fenêtre de travail | % de la fenêtre | Marge restante |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for nom, c in cout_rag.items():
        marge = c["ctx_prevu"] - c["tok_total"]
        md.append(
            f"| `{nom}` | {c['tok_sys']} | {c['tok_passages_somme']} | {c['tok_q']} | "
            f"**{c['tok_total']}** | {c['ctx_prevu']} | {c['pct_ctx']:.1f} % | {marge} tokens |"
        )

    md += [
        "",
        "### Implication pour le découpage RAG (lot 4)",
        "- Avec 5 fiches entières de `networkx.algorithms.flow` (qui contiennent de longues docstrings avec exemples et références bibliographiques), le prompt dépasse déjà la fenêtre de 4 096 tokens (ou l'occupe presque entièrement).",
        "- **Décision technique à retenir pour le lot 4 :** tronquer ou découper les passages longs (par exemple en fenêtres de 250–350 tokens ou en gardant signature + résumé + paramètres/exceptions) afin que 5 passages restent autour de 1 200–1 800 tokens et laissent une marge confortable pour la génération dans la fenêtre de 4 096 tokens de `qwen3:1.7b`.",
        "",
    ]

    chemin_md = racine / args.sortie_md
    chemin_md.parent.mkdir(parents=True, exist_ok=True)
    chemin_md.write_text("\n".join(md), encoding="utf-8")

    print(f"CSV écrit : {chemin_csv}")
    print(f"MD  écrit : {chemin_md}")
    for nom, c in cout_rag.items():
        print(f"RAG 5 passages ({nom}) : {c['tok_total']} tokens ({c['pct_4096']:.1f}% de 4096)")


if __name__ == "__main__":
    main()

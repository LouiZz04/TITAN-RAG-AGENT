"""Moteur de recherche documentaire VérifDoc (NetworkX 3.7 : shortest_paths & flow).

Fournit :
- 2 stratégies de découpage :
    * `symbole` : 1 passage par fiche symbole (`id = "<symbole>#0"`)
    * `fenetre` : fenêtres glissantes de mots avec recouvrement (`id = "<symbole>#<i>"`)
- 3 méthodes de recherche :
    * `bm25` : Okapi BM25 pur Python (léger, rapide sur CPU, aucune dépendance lourde)
    * `e5`   : encodage dense `intfloat/multilingual-e5-small` (nécessite `sentence-transformers` ou `transformers` + `torch`)
    * `rrf`  : fusion Reciprocal Rank Fusion (BM25 + E5, constante k_rrf=60)

Interface stable pour Colin (RAG) et Hassan (agent) :
    from src.verifdoc.recherche import MoteurRecherche
    moteur = MoteurRecherche.charger(decoupage="symbole", avec_e5=False)
    passages = moteur.rechercher("calculer le flot maximal", methode="bm25", k=5)

Exemples CLI :
    # Requête unitaire (format JSON pour l'agent de Hassan / RAG de Colin)
    .venv/bin/python src/verifdoc/recherche.py --requete "flot maximal capacité" --config bm25_symbole --k 5 --json

    # Banc d'essai complet -> resultats/recherche.jsonl (compatible evaluer.py recherche)
    .venv/bin/python src/verifdoc/recherche.py --questions data/questions.jsonl --sortie resultats/recherche.jsonl --configs bm25_symbole bm25_fenetre
"""
from __future__ import annotations

import argparse
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Iterable

CORPUS_FILES = (
    "networkx.algorithms.shortest_paths.jsonl",
    "networkx.algorithms.flow.jsonl",
)
MODELE_E5 = "intfloat/multilingual-e5-small"


def normaliser_mots(texte: str) -> list[str]:
    """Tokenisation légère multilingue FR/EN + identifiants Python (snake_case et noms pointés)."""
    t = unicodedata.normalize("NFKD", texte.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    # Garde les mots alphanumériques et éclate aussi les underscores/points pour le rappel lexical
    bruts = re.findall(r"[a-z0-9_]+", t)
    tokens: list[str] = []
    for w in bruts:
        tokens.append(w)
        if "_" in w:
            tokens.extend(p for p in w.split("_") if p)
    return tokens


def trouver_dossier_corpus(racine: Path | None = None) -> Path:
    racine = racine or Path(__file__).resolve().parents[2]
    for candidat in (racine / "data" / "corpus", racine / "donnees" / "corpus"):
        if candidat.is_dir() and all((candidat / f).exists() for f in CORPUS_FILES):
            return candidat
    raise FileNotFoundError("Corpus NetworkX introuvable dans data/corpus/ ou donnees/corpus/.")


def charger_corpus(dossier_corpus: Path | None = None) -> list[dict]:
    dossier = dossier_corpus or trouver_dossier_corpus()
    entrees: list[dict] = []
    for nom in CORPUS_FILES:
        with open(dossier / nom, encoding="utf-8") as f:
            for l in f:
                l = l.strip()
                if l:
                    entrees.append(json.loads(l))
    return entrees


def decouper_corpus(
    entrees: Iterable[dict],
    mode: str = "symbole",
    taille_fenetre: int = 180,
    recouvrement: int = 40,
) -> list[dict]:
    """Construit la liste des passages `{id, symbole, texte}`."""
    passages: list[dict] = []
    for e in entrees:
        sym = e["id"]
        sig = e.get("signature") or ""
        doc = e.get("doc") or ""
        entete = f"{sym}{sig}"
        texte_complet = f"{entete}\n{doc}".strip()
        if mode == "symbole":
            passages.append({"id": f"{sym}#0", "symbole": sym, "texte": texte_complet})
        elif mode == "fenetre":
            mots = doc.split()
            if len(mots) <= taille_fenetre:
                passages.append({"id": f"{sym}#0", "symbole": sym, "texte": texte_complet})
            else:
                pas = max(1, taille_fenetre - recouvrement)
                idx = 0
                for debut in range(0, len(mots), pas):
                    bloc = " ".join(mots[debut : debut + taille_fenetre])
                    passages.append(
                        {"id": f"{sym}#{idx}", "symbole": sym, "texte": f"{entete}\n{bloc}"}
                    )
                    idx += 1
                    if debut + taille_fenetre >= len(mots):
                        break
        else:
            raise ValueError(f"Mode de découpage inconnu : {mode!r} (attendu : 'symbole' ou 'fenetre')")
    return passages


class IndexBM25:
    """Okapi BM25 pur Python (k1=1.5, b=0.75)."""

    def __init__(self, passages: list[dict], k1: float = 1.5, b: float = 0.75) -> None:
        self.passages = passages
        self.k1 = k1
        self.b = b
        self.docs_tf: list[Counter[str]] = []
        self.doc_lens: list[int] = []
        df: Counter[str] = Counter()
        for p in passages:
            toks = normaliser_mots(p["texte"])
            tf = Counter(toks)
            self.docs_tf.append(tf)
            self.doc_lens.append(len(toks))
            for terme in tf:
                df[terme] += 1
        self.n = len(passages)
        self.avgdl = sum(self.doc_lens) / self.n if self.n else 1.0
        self.idf = {
            terme: math.log(1.0 + (self.n - freq + 0.5) / (freq + 0.5))
            for terme, freq in df.items()
        }

    def scores(self, requete: str) -> list[float]:
        q_toks = normaliser_mots(requete)
        res = [0.0] * self.n
        for i, tf in enumerate(self.docs_tf):
            dl = self.doc_lens[i]
            denom_base = self.k1 * (1.0 - self.b + self.b * dl / self.avgdl)
            s = 0.0
            for t in q_toks:
                f = tf.get(t, 0)
                if f:
                    s += self.idf.get(t, 0.0) * (f * (self.k1 + 1.0)) / (f + denom_base)
            res[i] = s
        return res

    def classer(self, requete: str) -> list[tuple[int, float]]:
        sc = self.scores(requete)
        return sorted(enumerate(sc), key=lambda x: (-x[1], x[0]))


class IndexE5:
    """Index dense `intfloat/multilingual-e5-small` (chargement paresseux)."""

    def __init__(self, passages: list[dict], modele: str = MODELE_E5, batch_size: int = 16) -> None:
        try:
            import numpy as np
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise ImportError(
                "IndexE5 requiert `sentence-transformers` et `numpy` "
                "(ex. `pip install sentence-transformers`)."
            ) from exc
        self._np = np
        self.passages = passages
        self.model = SentenceTransformer(modele, device="cpu")
        textes = [f"passage: {p['texte'][:1500]}" for p in passages]
        self.embs = self.model.encode(
            textes, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False
        )

    def classer(self, requete: str) -> list[tuple[int, float]]:
        q_emb = self.model.encode(
            [f"query: {requete}"], normalize_embeddings=True, show_progress_bar=False
        )[0]
        sims = self._np.dot(self.embs, q_emb)
        return sorted(((i, float(sims[i])) for i in range(len(self.passages))), key=lambda x: (-x[1], x[0]))


def fusion_rrf(
    classements: list[list[tuple[int, float]]],
    k_rrf: int = 60,
) -> list[tuple[int, float]]:
    scores: Counter[int] = Counter()
    for cl in classements:
        for rang, (idx, _score) in enumerate(cl, start=1):
            scores[idx] += 1.0 / (k_rrf + rang)
    return sorted(scores.items(), key=lambda x: (-x[1], x[0]))


class MoteurRecherche:
    """Façade stable pour la recherche documentaire VérifDoc."""

    def __init__(self, passages: list[dict], avec_e5: bool = False, modele_e5: str = MODELE_E5) -> None:
        self.passages = passages
        self.bm25 = IndexBM25(passages)
        self.e5 = IndexE5(passages, modele=modele_e5) if avec_e5 else None

    @classmethod
    def charger(
        cls,
        decoupage: str = "symbole",
        avec_e5: bool = False,
        dossier_corpus: Path | None = None,
        taille_fenetre: int = 180,
        recouvrement: int = 40,
    ) -> "MoteurRecherche":
        entrees = charger_corpus(dossier_corpus)
        passages = decouper_corpus(entrees, mode=decoupage, taille_fenetre=taille_fenetre, recouvrement=recouvrement)
        return cls(passages, avec_e5=avec_e5)

    def rechercher(self, requete: str, methode: str = "bm25", k: int = 10) -> list[dict]:
        if methode == "bm25":
            cl = self.bm25.classer(requete)
        elif methode == "e5":
            if self.e5 is None:
                raise RuntimeError("L'index E5 n'est pas chargé (passez avec_e5=True).")
            cl = self.e5.classer(requete)
        elif methode == "rrf":
            if self.e5 is None:
                raise RuntimeError("La fusion RRF requiert l'index E5 (passez avec_e5=True).")
            cl = fusion_rrf([self.bm25.classer(requete), self.e5.classer(requete)])
        else:
            raise ValueError(f"Méthode inconnue : {methode!r} (attendu : bm25, e5, rrf)")

        out: list[dict] = []
        for idx, score in cl[:k]:
            p = self.passages[idx]
            out.append({"id": p["id"], "symbole": p["symbole"], "texte": p["texte"], "score": round(score, 6)})
        return out


def analyser_config(nom: str) -> tuple[str, str]:
    """Décode un nom de configuration du type `bm25_symbole`, `e5_fenetre`, `rrf_symbole`."""
    parties = nom.split("_", 1)
    if len(parties) != 2 or parties[0] not in ("bm25", "e5", "rrf") or parties[1] not in ("symbole", "fenetre"):
        raise ValueError(f"Configuration invalide : {nom!r} (format attendu : <bm25|e5|rrf>_<symbole|fenetre>)")
    return parties[0], parties[1]


def executer_banc(
    chemin_questions: Path,
    chemin_sortie: Path,
    configs: list[str],
    top_k: int = 10,
) -> None:
    questions = []
    with open(chemin_questions, encoding="utf-8") as f:
        for l in f:
            l = l.strip()
            if l:
                questions.append(json.loads(l))

    besoin_e5 = {dec: False for dec in ("symbole", "fenetre")}
    paires_cfg = []
    for cfg in configs:
        meth, dec = analyser_config(cfg)
        paires_cfg.append((cfg, meth, dec))
        if meth in ("e5", "rrf"):
            besoin_e5[dec] = True

    moteurs: dict[str, MoteurRecherche] = {}
    for dec in sorted({d for _, _, d in paires_cfg}):
        moteurs[dec] = MoteurRecherche.charger(decoupage=dec, avec_e5=besoin_e5[dec])

    chemin_sortie.parent.mkdir(parents=True, exist_ok=True)
    nb_lignes = 0
    with open(chemin_sortie, "w", encoding="utf-8") as out:
        for cfg, meth, dec in paires_cfg:
            moteur = moteurs[dec]
            for q in questions:
                passages = moteur.rechercher(q["question"], methode=meth, k=top_k)
                # Format attendu par evaluer.py recherche : {qid, config, passages: [{id, symbole, texte}]}
                enr = {
                    "qid": q["id"],
                    "config": cfg,
                    "passages": [
                        {"id": p["id"], "symbole": p["symbole"], "texte": p["texte"]}
                        for p in passages
                    ],
                }
                out.write(json.dumps(enr, ensure_ascii=False) + "\n")
                nb_lignes += 1
    print(f"{nb_lignes} lignes écrites dans {chemin_sortie} (configs: {', '.join(configs)})")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--requete", help="Requête unique en français/anglais")
    ap.add_argument("--config", default="bm25_symbole", help="Configuration pour --requete (ex. bm25_symbole, rrf_fenetre)")
    ap.add_argument("--k", type=int, default=5, help="Nombre de passages renvoyés pour --requete")
    ap.add_argument("--json", action="store_true", help="Affiche la sortie au format JSON (pour l'agent / RAG)")
    ap.add_argument("--questions", type=Path, help="Fichier JSONL de questions pour lancer un banc d'essai")
    ap.add_argument("--sortie", type=Path, default=Path("resultats/recherche.jsonl"))
    ap.add_argument(
        "--configs",
        nargs="+",
        default=["bm25_symbole", "bm25_fenetre"],
        help="Configurations à évaluer (bm25_symbole, bm25_fenetre, e5_symbole, e5_fenetre, rrf_symbole, rrf_fenetre)",
    )
    ap.add_argument("--top-k", type=int, default=10, help="Nombre de passages enregistrés par question (≥ 10 pour evaluer.py)")
    a = ap.parse_args()

    if a.requete:
        meth, dec = analyser_config(a.config)
        moteur = MoteurRecherche.charger(decoupage=dec, avec_e5=meth in ("e5", "rrf"))
        res = moteur.rechercher(a.requete, methode=meth, k=a.k)
        if a.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            for i, p in enumerate(res, 1):
                print(f"{i}. [{p['id']}] (score={p['score']}) — {p['texte'].splitlines()[0][:100]}")
        return

    if a.questions:
        executer_banc(a.questions, a.sortie, a.configs, top_k=a.top_k)
        return

    ap.error("Précisez --requete ou --questions.")


if __name__ == "__main__":
    main()

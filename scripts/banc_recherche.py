"""Compare les configurations de recherche sur le jeu de questions du groupe."""

import argparse
import csv
import json
from pathlib import Path
from statistics import mean
from time import perf_counter

from evaluer import est_pertinent, lire_jsonl
from src.verifdoc.recherche import MODELE_E5, MoteurRecherche, charger_corpus, decouper_corpus, fusion_rrf

PROFONDEURS = (1, 3, 5, 10)


def extraire_passages(classement, moteur):
    return [moteur.passages[index] for index, _ in classement[:max(PROFONDEURS)]]


def evaluer_classements(questions, modele_e5, bm25_seul):
    corpus = charger_corpus()
    revision = Path(modele_e5) / "REVISION"
    provenance = {
        "encodeur": MODELE_E5,
        "revision_encodeur": revision.read_text(encoding="utf-8").strip() if revision.is_file() else None,
    }
    for mode in ("symbole", "fenetre"):
        moteur = MoteurRecherche(decouper_corpus(corpus, mode), avec_e5=not bm25_seul, modele_e5=modele_e5)
        for question in questions:
            recherche = question["question"]
            debut = perf_counter()
            bm25 = moteur.bm25.classer(recherche)
            temps_bm25 = perf_counter() - debut
            yield {
                "qid": question["id"], "config": f"bm25_{mode}",
                "passages": extraire_passages(bm25, moteur), "latence_recherche_s": temps_bm25,
            }
            if moteur.e5 is not None:
                debut = perf_counter()
                dense = moteur.e5.classer(recherche)
                temps_dense = perf_counter() - debut
                debut = perf_counter()
                hybride = fusion_rrf([bm25, dense])
                temps_hybride = temps_bm25 + temps_dense + perf_counter() - debut
                for nom, classement, duree in (("e5", dense, temps_dense), ("rrf", hybride, temps_hybride)):
                    yield {
                        "qid": question["id"], "config": f"{nom}_{mode}",
                        "passages": extraire_passages(classement, moteur), "latence_recherche_s": duree,
                        **provenance,
                    }


def produire_tableaux(questions, lignes, dossier):
    types = sorted({q["type"] for q in questions.values() if q.get("preuves")})
    par_config = {}
    for ligne in lignes:
        question = questions[ligne["qid"]]
        if not question.get("preuves"):
            continue
        rangs = (
            i for i, passage in enumerate(ligne["passages"], 1)
            if any(est_pertinent(passage, p) for p in question["preuves"])
        )
        par_config.setdefault(ligne["config"], []).append(
            (question["type"], next(rangs, None), ligne["passages"])
        )

    def rappel(echantillon, k):
        return mean(1 if rang and rang <= k else 0 for _, rang, _ in echantillon)

    with (dossier / "recherche_par_type.csv").open("w", newline="", encoding="utf-8") as flux:
        csv_type = csv.writer(flux, lineterminator="\n")
        csv_type.writerow(["config", "type", "n", "rappel@1", "rappel@5", "rappel@10", "MRR@10"])
        for config, toutes in sorted(par_config.items()):
            for type_question in ["tous", *types]:
                echantillon = [e for e in toutes if type_question == "tous" or e[0] == type_question]
                csv_type.writerow([
                    config, type_question, len(echantillon), rappel(echantillon, 1),
                    rappel(echantillon, 5), rappel(echantillon, 10),
                    mean(1 / rang if rang else 0 for _, rang, _ in echantillon),
                ])
    with (dossier / "recherche_k.csv").open("w", newline="", encoding="utf-8") as flux:
        csv_k = csv.writer(flux, lineterminator="\n")
        csv_k.writerow(["config", "k", "n", "rappel", "MRR", "caracteres_contexte_moyens"])
        for config, echantillon in sorted(par_config.items()):
            for k in PROFONDEURS:
                csv_k.writerow([
                    config, k, len(echantillon), rappel(echantillon, k),
                    mean(1 / rang if rang and rang <= k else 0 for _, rang, _ in echantillon),
                    mean(sum(len(p["texte"]) for p in passages[:k]) for _, _, passages in echantillon),
                ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", type=Path, default=Path("data/questions.jsonl"))
    parser.add_argument("--dossier", type=Path, default=Path("resultats"))
    parser.add_argument("--modele-e5", default=MODELE_E5)
    parser.add_argument("--bm25-seul", action="store_true")
    parser.add_argument("--tableaux-seuls", action="store_true")
    args = parser.parse_args()
    questions = {q["id"]: q for q in lire_jsonl(args.questions)}
    args.dossier.mkdir(parents=True, exist_ok=True)
    sortie = args.dossier / "recherche.jsonl"
    if args.tableaux_seuls:
        lignes = lire_jsonl(sortie)
    else:
        lignes = list(evaluer_classements(list(questions.values()), args.modele_e5, args.bm25_seul))
        with sortie.open("w", encoding="utf-8") as flux:
            for ligne in lignes:
                flux.write(json.dumps(ligne, ensure_ascii=False) + "\n")
    produire_tableaux(questions, lignes, args.dossier)
    print(f"{len(lignes)} classements et deux tableaux écrits sous {args.dossier}")


if __name__ == "__main__":
    main()

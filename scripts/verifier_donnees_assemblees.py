"""Contrôles mécaniques des données assemblées, avec rejeu isolé en option."""

from __future__ import annotations

import argparse
import ast
from collections import Counter
import importlib
import json
from pathlib import Path
import re
import secrets
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from evaluer import norm
from verifier_depot import MIN_TYPES_Q
from verifdoc.recherche import charger_corpus, decouper_corpus
from verifdoc.sandbox import Sandbox
from verifdoc.tools import check_version

MEMBRES = {"A": "colin", "B": "mohammad", "C": "hassan"}
ORIGINES = {"humain", "ia_relue"}
NOM_API = re.compile(r"networkx\.algorithms\.(shortest_paths|flow)\.(\w+)")


def lire_jsonl(relatif):
    with (ROOT / relatif).open(encoding="utf-8") as fichier:
        return [json.loads(ligne) for ligne in fichier if ligne.strip()]


def ids_attendus(lignes, préfixe, minimum):
    ids = {ligne["id"] for ligne in lignes}
    return len(ids) == len(lignes) and {f"{préfixe}{i:02}" for i in range(1, minimum + 1)} <= ids


def est_exception_networkx(symbole):
    module, _, nom = symbole.rpartition(".")
    if module != "networkx":
        return False
    classe = getattr(importlib.import_module(module), nom, None)
    return isinstance(classe, type) and issubclass(classe, Exception)


def vérifier_questions(questions, passages, erreurs):
    types = Counter(q["type"] for q in questions)
    if not ids_attendus(questions, "Q", 40):
        erreurs.append("IDs de questions uniques Q01–Q40 requis")
    for type_, minimum in MIN_TYPES_Q.items():
        if types[type_] < minimum:
            erreurs.append(f"{type_} : {types[type_]} questions, minimum {minimum}")
    for question in questions:
        id_ = question["id"]
        preuves = question["preuves"]
        if question["type"] == "inexistant":
            faux_noms = NOM_API.findall(question["question"])
            if preuves or question["symboles_attendus"] or not faux_noms:
                erreurs.append(f"{id_} : faux symbole explicite et preuves vides requis")
            for module, nom in faux_noms:
                if hasattr(importlib.import_module(f"networkx.algorithms.{module}"), nom):
                    erreurs.append(f"{id_} : {nom} existe réellement")
        elif not preuves or not question["symboles_attendus"]:
            erreurs.append(f"{id_} : une question documentée exige au moins une preuve et un symbole")
        for preuve in preuves:
            symbole = preuve["symbole"]
            if symbole not in passages or norm(preuve.get("contient", "")) not in norm(passages.get(symbole, "")):
                erreurs.append(f"{id_} : preuve introuvable pour {symbole}")
        extras = set(question["symboles_attendus"]) - passages.keys()
        if any(not est_exception_networkx(symbole) for symbole in extras):
            erreurs.append(f"{id_} : symbole attendu hors corpus")
    return dict(types)


def vérifier_tâches(tâches, passages, erreurs):
    if not ids_attendus(tâches, "T", 15):
        erreurs.append("IDs de tâches uniques T01–T15 requis")
    if sum(tâche["difficulte"] == "difficile" for tâche in tâches) < 5:
        erreurs.append("Cinq tâches difficiles requises")
    for tâche in tâches:
        id_ = tâche["id"]
        arbre = ast.parse(tâche["tests"], filename=id_)
        if not any(isinstance(nœud, ast.Assert) for nœud in ast.walk(arbre)):
            erreurs.append(f"{id_} : aucune assertion")
        if set(tâche["symboles_utiles"]) - passages.keys():
            erreurs.append(f"{id_} : symbole utile hors corpus")


def clé_question(texte):
    sans_sources = texte.split("\nSources :", 1)[0].removeprefix("Question :")
    return " ".join(unicodedata.normalize("NFKC", sans_sources).casefold().split())


def vérifier_lora(lignes, minimum, split, passages, erreurs):
    clefs = set()
    if len(lignes) < minimum:
        erreurs.append(f"LoRA {split} : {len(lignes)} lignes, minimum {minimum}")
    for numéro, ligne in enumerate(lignes, 1):
        messages = ligne["messages"]
        if [message["role"] for message in messages] != ["system", "user", "assistant"]:
            erreurs.append(f"LoRA {split}:{numéro} : rôles non conformes")
            continue
        clef = clé_question(messages[1]["content"])
        if clef in clefs:
            erreurs.append(f"LoRA {split}:{numéro} : question répétée")
        clefs.add(clef)
        réponse = json.loads(messages[-1]["content"])
        if (set(réponse) != {"reponse", "symboles", "code"}
                or not isinstance(réponse["reponse"], str)
                or not isinstance(réponse["code"], str)
                or not isinstance(réponse["symboles"], list)):
            erreurs.append(f"LoRA {split}:{numéro} : réponse JSON invalide")
        elif set(réponse["symboles"]) - passages.keys():
            erreurs.append(f"LoRA {split}:{numéro} : symbole hors corpus")
    return clefs


def rejouer_références(tâches):
    sandbox = Sandbox()
    probe = sandbox.execute('print("prêt")')
    if probe["status"] != "ok":
        return {"statut": "indisponible", "diagnostic": probe["stderr"][:500], "tâches": []}
    résultats = []
    for tâche in tâches:
        id_ = tâche["id"]
        nom = MEMBRES[tâche["auteur"]]
        chemin = ROOT / "plan/contributions" / nom / "solutions" / f"{id_}.py"
        if not chemin.is_file():
            résultats.append({"id": id_, "statut": "solution_absente"})
            continue
        témoin = secrets.token_hex(16)
        code = f"{chemin.read_text(encoding='utf-8')}\n{tâche['tests']}\nprint({témoin!r})"
        résultat = sandbox.execute(code)
        statut = résultat["status"]
        if statut == "ok" and témoin not in résultat["stdout"].splitlines():
            statut = "tests_interrompus"
        entrée = {"id": id_, "statut": statut}
        if statut != "ok":
            entrée["diagnostic"] = résultat["stderr"][:500]
        résultats.append(entrée)
    return {"statut": "terminé", "tâches": résultats}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rejouer-references", action="store_true", dest="rejouer")
    parser.add_argument("--exiger-validations", action="store_true",
                        help="Échoue si la provenance ou les validations humaines sont incomplètes.")
    args = parser.parse_args()
    check_version()

    questions = lire_jsonl("data/questions.jsonl")
    tâches = lire_jsonl("data/taches.jsonl")
    train = lire_jsonl("data/lora/train.jsonl")
    test = lire_jsonl("data/lora/test.jsonl")
    passages = {p["symbole"]: p["texte"] for p in decouper_corpus(charger_corpus())}
    erreurs = []
    types = vérifier_questions(questions, passages, erreurs)
    vérifier_tâches(tâches, passages, erreurs)
    clés_train = vérifier_lora(train, 150, "train", passages, erreurs)
    clés_test = vérifier_lora(test, 30, "test", passages, erreurs)
    commun = len(clés_train & clés_test)
    if commun:
        erreurs.append(f"{commun} questions communes à train et test")

    questions_à_relire = [
        q["id"] for q in questions
        if q.get("origine") not in ORIGINES or q.get("auteur") not in MEMBRES
        or q.get("verifie_par") not in (MEMBRES.keys() - {q["auteur"]})
        or (q.get("origine") == "humain" and str(q.get("provenance_proposition", "")).startswith("ia"))
    ]
    tâches_à_relire = [
        t["id"] for t in tâches
        if t.get("auteur") not in MEMBRES or t.get("verifie_par") not in (MEMBRES.keys() - {t["auteur"]})
        or t.get("redaction_personnelle_tests") is not True
    ]
    questions_ia_relues = sum(q.get("origine") == "ia_relue" for q in questions)
    plafond_dépassé = 4 * questions_ia_relues > len(questions)
    validations_manquantes = bool(questions_à_relire or tâches_à_relire or plafond_dépassé)
    rapport = {
        "statut": "pilote_technique" if validations_manquantes else "relus",
        "corpus_symboles": len(passages),
        "questions": len(questions),
        "types": types,
        "tâches": len(tâches),
        "tâches_difficiles": sum(t["difficulte"] == "difficile" for t in tâches),
        "lora": {"train": len(train), "test": len(test), "questions_communes_exactes": commun},
        "questions_provenance_proposition_ia": sum(str(q.get("provenance_proposition", "")).startswith("ia") for q in questions),
        "questions_ia_relues": questions_ia_relues,
        "plafond_ia_relue_dépassé": plafond_dépassé,
        "questions_sans_validation_humaine": questions_à_relire,
        "tâches_sans_validation_humaine": tâches_à_relire,
        "erreurs_structurelles": erreurs,
    }
    échec_rejeu = False
    if args.rejouer and not erreurs:
        références = rejouer_références(tâches)
        rapport["rejeu_isolé_références"] = références
        échec_rejeu = références["statut"] != "terminé" or any(
            t["statut"] != "ok" for t in références["tâches"]
        )
    print(json.dumps(rapport, ensure_ascii=False, indent=2))
    return int(bool(erreurs) or échec_rejeu or (args.exiger_validations and validations_manquantes))


if __name__ == "__main__":
    raise SystemExit(main())

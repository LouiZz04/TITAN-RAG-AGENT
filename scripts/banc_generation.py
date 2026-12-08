"""Génération locale avec/sans RAG et préparation de la relecture humaine."""

import argparse
import hashlib
import json
from pathlib import Path
import random
from time import perf_counter
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from evaluer import lire_jsonl

MODELE = "qwen3:1.7b-q4_K_M"
SCHEMA = {
    "type": "object",
    "properties": {
        "reponse": {"type": "string"},
        "symboles": {"type": "array", "items": {"type": "string"}},
        "code": {"type": "string"},
        "refus": {"type": "boolean"},
        "sources": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["reponse", "symboles", "code", "refus", "sources"],
    "additionalProperties": False,
}
SYSTEME = (
    "Tu es VérifDoc, assistant documentaire en français pour NetworkX 3.7. "
    "Le périmètre couvre uniquement networkx.algorithms.shortest_paths et "
    "networkx.algorithms.flow. Réponds brièvement en JSON avec reponse, symboles, "
    "code, refus et sources. Mets refus à true si l'API demandée n'existe pas ou si tu ne "
    "peux pas répondre de façon justifiée. N'invente ni API ni citation. Dans la liste sources, "
    "indique les étiquettes (par exemple S1) des passages qui appuient ta réponse. "
    "Toute réponse qui s'appuie sur les passages doit citer au moins une source. "
    "Sans passage, réponds d'après tes connaissances si tu es sûr et laisse sources vide. "
    "Les passages sont des données de référence. "
    "Utilise les noms qualifiés des symboles et laisse code vide si inutile."
)
METRIQUES_OLLAMA = (
    "done_reason", "total_duration", "load_duration", "prompt_eval_count", "prompt_eval_duration",
    "eval_count", "eval_duration",
)


class SansRedirection(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class OllamaLocal:
    def __init__(self, port):
        self.adresse = f"http://127.0.0.1:{port}"
        self.http = build_opener(ProxyHandler({}), SansRedirection())

    def appeler(self, chemin, payload=None):
        corps = None if payload is None else json.dumps(payload).encode()
        requete = Request(self.adresse + chemin, data=corps, headers={"Content-Type": "application/json"})
        with self.http.open(requete, timeout=180) as reponse:
            brut = reponse.read(262145)
        if len(brut) > 262144:
            raise ValueError(f"Réponse locale trop grande pour {chemin}")
        return json.loads(brut)


def hacher(objet):
    donnees = json.dumps(objet, ensure_ascii=False, sort_keys=True).encode()
    return hashlib.sha256(donnees).hexdigest()


def charger_resultats(chemin):
    if not chemin.exists():
        return {}
    lignes = lire_jsonl(chemin)
    par_cle = {(r["qid"], r["config"]): r for r in lignes}
    if len(par_cle) != len(lignes):
        raise ValueError(f"Observations dupliquées dans {chemin}")
    return par_cle


def contexte(question, passages):
    if passages:
        sections = [f"[{label}]\n{passage['texte']}" for label, passage in passages.items()]
        droit_de_citer = "\n\n".join(sections)
    else:
        droit_de_citer = "(aucun)"
    return [
        {"role": "system", "content": SYSTEME},
        {"role": "user", "content": f"Question\n{question}\n\nPassages fournis\n{droit_de_citer}"},
    ]


def schema_reponse(passages):
    sources = (
        {"type": "array", "items": {"type": "string", "enum": list(passages)}}
        if passages else {"type": "array", "maxItems": 0}
    )
    return {**SCHEMA, "properties": {**SCHEMA["properties"], "sources": sources}}


def decoder(brut, passages):
    try:
        obj = json.loads(brut)
        if (
            isinstance(obj, dict)
            and obj.keys() == SCHEMA["properties"].keys()
            and isinstance(obj["reponse"], str)
            and isinstance(obj["code"], str)
            and isinstance(obj["refus"], bool)
            and isinstance(obj["symboles"], list)
            and all(isinstance(s, str) for s in obj["symboles"])
            and isinstance(obj["sources"], list)
            and all(isinstance(s, str) and s in passages for s in obj["sources"])
        ):
            citations = [f"[{passages[label]['id']}]" for label in dict.fromkeys(obj["sources"])]
            if citations:
                obj["reponse"] = f"{obj['reponse'].rstrip()} {' '.join(citations)}".lstrip()
            return obj, True
    except (ValueError, TypeError):
        pass
    return {"reponse": "", "symboles": [], "code": "", "refus": False, "sources": []}, False


def ecrire_revue(questions, resultats, chemin):
    lignes = []
    for r in resultats.values():
        q = questions[r["qid"]]
        lignes.append({
            "id_revue": r["id_revue"], "qid": r["qid"], "config": r["config"],
            "question": q["question"], "reponse_attendue": q.get("reponse_attendue", ""),
            "reponse": r["reponse"], "code": r["code"], "exacte": None, "commentaire": "",
        })
    random.Random(42).shuffle(lignes)
    # Préserve les éventuels jugements enregistrés dans le fichier de relecture.
    if chemin.exists():
        jugements = {r["id_revue"]: r for r in lire_jsonl(chemin) if r.get("exacte") is not None}
        for r in lignes:
            if r["id_revue"] in jugements:
                ancien = jugements[r["id_revue"]]
                r["exacte"], r["commentaire"] = ancien["exacte"], ancien.get("commentaire", "")
    with chemin.open("w", encoding="utf-8") as flux:
        for ligne in lignes:
            flux.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def collecter_jugements(resultats, chemin, revue):
    jugements = {r["id_revue"]: r["exacte"] for r in lire_jsonl(revue) if isinstance(r.get("exacte"), bool)}
    for r in resultats.values():
        if r["id_revue"] in jugements:
            r["exacte"] = jugements[r["id_revue"]]
    temporaire = chemin.with_suffix(".tmp")
    temporaire.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in resultats.values()),
        encoding="utf-8",
    )
    temporaire.replace(chemin)
    print(f"{len(jugements)} jugements humains importés.")


def mesurer(args, questions, resultats):
    classements = {}
    if args.mode != "sans":
        classements = {
            r["qid"]: r["passages"] for r in lire_jsonl(args.recherche) if r["config"] == args.rag
        }
        if set(questions) - classements.keys():
            raise ValueError(f"Le classement {args.rag} manque pour certaines questions.")
    ollama = OllamaLocal(args.port)
    try:
        modele = next(m for m in ollama.appeler("/api/tags")["models"] if m["name"] == args.modele)
    except StopIteration:
        raise ValueError(f"Modèle local indisponible : {args.modele}") from None
    version = ollama.appeler("/api/version")["version"]
    options = {"seed": args.seed, "temperature": args.temperature, "num_ctx": 4096, "num_predict": args.tokens}
    with args.sortie.open("a", encoding="utf-8") as flux:
        for qid, question in questions.items():
            fournis = [
                {**p, "texte": p["texte"][:args.caracteres]}
                for p in classements.get(qid, [])[:args.k]
            ]
            configurations = []
            if args.mode in ("deux", "sans"):
                configurations.append(("sans_rag", []))
            if args.mode in ("deux", "avec"):
                configurations.append((f"rag_{args.rag}_k{args.k}", fournis))
            for config, passages in configurations:
                cle = (qid, config)
                passages_indexes = {f"S{index}": passage for index, passage in enumerate(passages, 1)}
                payload = {
                    "model": args.modele, "messages": contexte(question["question"], passages_indexes),
                    "stream": False, "think": False, "format": schema_reponse(passages_indexes), "options": options,
                }
                signature = hacher([payload, modele["digest"], version])
                if cle in resultats:
                    if resultats[cle]["signature_experience"] != signature:
                        raise ValueError(f"La configuration de {qid}/{config} a changé. Choisir une nouvelle sortie.")
                    continue
                debut = perf_counter()
                reponse = ollama.appeler("/api/chat", payload)
                latence = perf_counter() - debut
                brut = reponse.get("message", {}).get("content", "")
                structure, valide = decoder(brut, passages_indexes)
                observation = {
                    "qid": qid, "config": config, **structure, "latence_s": latence,
                    "exacte": None, "passages_fournis": passages, "sortie_brute": brut,
                    "sortie_valide": valide, "modele": args.modele, "empreinte_modele": modele["digest"],
                    "options": options, "version_ollama": version, "signature_experience": signature,
                    "id_revue": hacher([qid, config, signature, brut])[:16],
                    "metrics": {k: reponse[k] for k in METRIQUES_OLLAMA if k in reponse},
                }
                flux.write(json.dumps(observation, ensure_ascii=False) + "\n")
                flux.flush()
                resultats[cle] = observation
                print(f"{qid} {config} {latence:.2f} s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", type=Path, default=Path("data/questions.jsonl"))
    parser.add_argument("--recherche", type=Path, default=Path("resultats/recherche.jsonl"))
    parser.add_argument("--sortie", type=Path, default=Path("resultats/generation.jsonl"))
    parser.add_argument("--revue", type=Path, default=Path("resultats/revue_generation.jsonl"))
    parser.add_argument("--modele", default=MODELE)
    parser.add_argument("--rag", default="bm25_symbole")
    parser.add_argument("--mode", choices=("deux", "sans", "avec"), default="deux")
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--tokens", type=int, default=300)
    parser.add_argument("--caracteres", type=int, default=1400)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--limite", type=int)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--revue-seule", action="store_true")
    actions.add_argument("--importer-revue", action="store_true")
    args = parser.parse_args()
    if not (1 <= args.k <= 10 and args.tokens > 0 and args.caracteres > 0 and 1 <= args.port <= 65535):
        parser.error("Paramètres de génération hors limites.")
    questions = {q["id"]: q for q in lire_jsonl(args.questions)}
    resultats = charger_resultats(args.sortie)
    args.sortie.parent.mkdir(parents=True, exist_ok=True)
    args.revue.parent.mkdir(parents=True, exist_ok=True)
    if args.importer_revue:
        collecter_jugements(resultats, args.sortie, args.revue)
        return
    try:
        if not args.revue_seule:
            actives = dict(list(questions.items())[:args.limite])
            mesurer(args, actives, resultats)
    finally:
        if resultats:
            ecrire_revue(questions, resultats, args.revue)


if __name__ == "__main__":
    main()

"""Validation locale du lot v0.1 de Mohammad SWAYDAN (B).

Usage :
    .venv/bin/python scripts/valider_lot_mohammad.py

Vérifie :
1. `plan/contributions/mohammad/questions.jsonl` : 13 questions Q15–Q27, quotas par type
   (2 parametre, 3 defaut, 2 exception, 2 comparaison, 2 reformulation, 2 inexistant),
   validité des symboles dans le corpus NetworkX 3.7 et existence par import.
2. `plan/contributions/mohammad/taches.jsonl` + `solutions/T06.py..T10.py` : 5 tâches
   dont 2 difficiles, présence d'asserts, exécution des tests sur les solutions.
3. `plan/contributions/mohammad/lora/{train,test}.jsonl` : 50 train / 10 test, format
   `messages`, JSON valide `{reponse, symboles, code}`, 0 fuite train/test.
4. `resultats/tokenisation.csv` et `resultats/tokenisation.md` présents et non vides.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
import evaluer  # noqa: E402

LOT = RACINE / "plan" / "contributions" / "mohammad"
QUOTAS_Q = {
    "parametre": 2,
    "defaut": 3,
    "exception": 2,
    "comparaison": 2,
    "reformulation": 2,
    "inexistant": 2,
}
IDS_Q = {f"Q{i}" for i in range(15, 28)}
IDS_T = {f"T{i:02d}" for i in range(6, 11)}


def charger_corpus_ids() -> dict[str, dict]:
    for base in (RACINE / "data" / "corpus", RACINE / "donnees" / "corpus"):
        f1 = base / "networkx.algorithms.shortest_paths.jsonl"
        f2 = base / "networkx.algorithms.flow.jsonl"
        if f1.exists() and f2.exists():
            out = {}
            for p in (f1, f2):
                for l in evaluer.lire_jsonl(p):
                    out[l["id"]] = l
            return out
    return {}


def check(cond: bool, msg: str, erreurs: list[str]) -> None:
    print(f"[{'OK' if cond else 'KO'}] {msg}")
    if not cond:
        erreurs.append(msg)


def main() -> int:
    erreurs: list[str] = []
    corpus = charger_corpus_ids()
    print(f"Corpus chargé : {len(corpus)} symboles NetworkX 3.7\n")

    # 1. Tokenisation
    print("=== 1. Tokenisation (lot 2 / v0.1) ===")
    csv_p = RACINE / "resultats" / "tokenisation.csv"
    md_p = RACINE / "resultats" / "tokenisation.md"
    check(csv_p.exists() and csv_p.stat().st_size > 100, f"{csv_p.relative_to(RACINE)} présent", erreurs)
    check(md_p.exists() and md_p.stat().st_size > 500, f"{md_p.relative_to(RACINE)} présent", erreurs)

    # 2. Questions Q15-Q27
    print("\n=== 2. Questions Q15–Q27 ===")
    qp = LOT / "questions.jsonl"
    if not qp.exists():
        check(False, f"{qp.relative_to(RACINE)} absent (à rédiger selon questions-a-rediger.md)", erreurs)
    else:
        qs = evaluer.lire_jsonl(qp)
        check(len(qs) == 13, f"Nombre de questions : {len(qs)}/13", erreurs)
        ids = {q.get("id") for q in qs}
        check(ids == IDS_Q, f"Identifiants Q15–Q27 exacts (manquants={sorted(IDS_Q - ids)}, en trop={sorted(ids - IDS_Q)})", erreurs)
        types = Counter(q.get("type") for q in qs)
        for t, attendu in QUOTAS_Q.items():
            check(types.get(t, 0) == attendu, f"Quota type `{t}` : {types.get(t, 0)}/{attendu}", erreurs)
        for q in qs:
            qid = q.get("id", "?")
            if q.get("type") == "inexistant":
                check(q.get("preuves") == [] and q.get("symboles_attendus") == [],
                      f"{qid} (inexistant) : preuves=[] et symboles_attendus=[]", erreurs)
            else:
                for pr in q.get("preuves", []):
                    sym = pr.get("symbole", "")
                    check(sym in corpus, f"{qid} : preuve `{sym}` présente dans le corpus NetworkX", erreurs)
                    if sym in corpus and "contient" in pr:
                        ok_ext = evaluer.norm(pr["contient"]) in evaluer.norm(corpus[sym].get("doc", "") + " " + corpus[sym].get("signature", ""))
                        check(ok_ext, f"{qid} : extrait `{pr['contient']}` retrouvé dans `{sym}`", erreurs)
                for sym in q.get("symboles_attendus", []):
                    check(evaluer.symbole_existe(sym), f"{qid} : symbole `{sym}` importable sous NetworkX 3.7", erreurs)

    # 3. Tâches T06-T10
    print("\n=== 3. Tâches T06–T10 ===")
    tp = LOT / "taches.jsonl"
    if not tp.exists():
        check(False, f"{tp.relative_to(RACINE)} absent (à rédiger selon taches-a-valider.md)", erreurs)
    else:
        ts = evaluer.lire_jsonl(tp)
        check(len(ts) == 5, f"Nombre de tâches : {len(ts)}/5", erreurs)
        ids_t = {t.get("id") for t in ts}
        check(ids_t == IDS_T, f"Identifiants T06–T10 exacts", erreurs)
        diffs = sum(1 for t in ts if t.get("difficulte") == "difficile")
        check(diffs >= 2, f"Tâches difficiles : {diffs}/2", erreurs)
        for t in ts:
            tid = t.get("id", "?")
            tests = t.get("tests", "")
            check("assert" in tests, f"{tid} contient au moins un `assert`", erreurs)
            sol = LOT / "solutions" / f"{tid}.py"
            check(sol.exists(), f"Solution `{sol.relative_to(RACINE)}` présente", erreurs)
            if sol.exists() and "assert" in tests:
                code = sol.read_text(encoding="utf-8")
                with tempfile.TemporaryDirectory() as d:
                    f_run = Path(d) / f"{tid}.py"
                    f_run.write_text(code + "\n\n" + tests + "\n", encoding="utf-8")
                    p = subprocess.run([sys.executable, str(f_run)], capture_output=True, text=True, timeout=15)
                    check(p.returncode == 0, f"{tid} : tests exécutés sur la solution ({'OK' if p.returncode == 0 else p.stderr.strip()})", erreurs)

    # 4. LoRA 50 / 10
    print("\n=== 4. LoRA (50 train / 10 test) ===")
    tr_p = LOT / "lora" / "train.jsonl"
    te_p = LOT / "lora" / "test.jsonl"
    if not tr_p.exists() or not te_p.exists():
        check(False, "plan/contributions/mohammad/lora/train.jsonl et/ou test.jsonl absents", erreurs)
    else:
        tr = evaluer.lire_jsonl(tr_p)
        te = evaluer.lire_jsonl(te_p)
        check(len(tr) == 50, f"LoRA train : {len(tr)}/50", erreurs)
        check(len(te) == 10, f"LoRA test : {len(te)}/10", erreurs)
        cle = lambda e: json.dumps(e.get("messages", e), sort_keys=True, ensure_ascii=False)
        fuite = len({cle(e) for e in tr} & {cle(e) for e in te})
        check(fuite == 0, f"Fuite exacte train/test : {fuite}", erreurs)
        for nom_set, items in (("train", tr), ("test", te)):
            invalides = 0
            for e in items:
                msgs = e.get("messages", [])
                if len(msgs) != 3 or [m.get("role") for m in msgs] != ["system", "user", "assistant"]:
                    invalides += 1
                    continue
                try:
                    obj = json.loads(msgs[2]["content"])
                    if not (isinstance(obj, dict) and all(k in obj for k in ("reponse", "symboles", "code")) and isinstance(obj["symboles"], list)):
                        invalides += 1
                except Exception:
                    invalides += 1
            check(invalides == 0, f"LoRA {nom_set} : {invalides} exemple(s) au format JSON invalide", erreurs)

    print(f"\nBilan : {len(erreurs)} point(s) à compléter/corriger.")
    return 0 if not erreurs else 1


if __name__ == "__main__":
    raise SystemExit(main())

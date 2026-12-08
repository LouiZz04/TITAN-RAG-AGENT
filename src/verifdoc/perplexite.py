"""Mesure de perplexité (3 catégories ≥ 5 000 tokens) et paires vrai/inventé (lot 2 / v0.2).

Script clé en main prévu pour être exécuté sur la machine de Colin (RTX 3070 / CPU)
ou sur Colab/Kaggle gratuit (nécessite `torch` et `transformers`).

Vérification locale sans PyTorch (vérifie les 24 paires vrai/inventé sous NetworkX 3.7) :
    .venv/bin/python src/verifdoc/perplexite.py --verifier-paires

Exécution complète (sur PC de Colin ou Colab) :
    python src/verifdoc/perplexite.py \
        --modele HuggingFaceTB/SmolLM2-360M-Instruct \
        --sortie-ppl resultats/ppl.jsonl \
        --sortie-vf resultats/vrai_faux.jsonl \
        --sortie-manuel resultats/ppl_detail_manuel.json
    python evaluer.py ppl resultats/ppl.jsonl resultats/vrai_faux.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
import evaluer  # noqa: E402

CORPUS_FILES = (
    "networkx.algorithms.shortest_paths.jsonl",
    "networkx.algorithms.flow.jsonl",
)
MODELE_SMOLLM = "HuggingFaceTB/SmolLM2-360M-Instruct"
REVISION_SMOLLM = "a10cc1512eabd3dde888204e902eca88bddb4951"

# 24 paires (vrai symbole NetworkX 3.7, nom inventé crédible) sur shortest_paths et flow
PAIRES_VRAI_FAUX: list[tuple[str, str]] = [
    ("networkx.algorithms.shortest_paths.dijkstra_path", "networkx.algorithms.shortest_paths.dijkstra_shortest"),
    ("networkx.algorithms.shortest_paths.dijkstra_path_length", "networkx.algorithms.shortest_paths.dijkstra_distance"),
    ("networkx.algorithms.shortest_paths.bellman_ford_path", "networkx.algorithms.shortest_paths.bellman_ford_shortest"),
    ("networkx.algorithms.shortest_paths.bellman_ford_path_length", "networkx.algorithms.shortest_paths.bellman_ford_cost"),
    ("networkx.algorithms.shortest_paths.astar_path", "networkx.algorithms.shortest_paths.astar_search"),
    ("networkx.algorithms.shortest_paths.astar_path_length", "networkx.algorithms.shortest_paths.astar_distance"),
    ("networkx.algorithms.shortest_paths.floyd_warshall", "networkx.algorithms.shortest_paths.floyd_warshall_paths"),
    ("networkx.algorithms.shortest_paths.floyd_warshall_numpy", "networkx.algorithms.shortest_paths.floyd_warshall_matrix"),
    ("networkx.algorithms.shortest_paths.multi_source_dijkstra", "networkx.algorithms.shortest_paths.multi_target_dijkstra"),
    ("networkx.algorithms.shortest_paths.all_shortest_paths", "networkx.algorithms.shortest_paths.k_shortest_paths"),
    ("networkx.algorithms.shortest_paths.negative_edge_cycle", "networkx.algorithms.shortest_paths.has_negative_cycle"),
    ("networkx.algorithms.shortest_paths.find_negative_cycle", "networkx.algorithms.shortest_paths.get_negative_cycle"),
    ("networkx.algorithms.shortest_paths.johnson", "networkx.algorithms.shortest_paths.johnson_shortest_paths"),
    ("networkx.algorithms.shortest_paths.goldberg_radzik", "networkx.algorithms.shortest_paths.spfa_shortest_path"),
    ("networkx.algorithms.flow.maximum_flow", "networkx.algorithms.flow.ford_fulkerson"),
    ("networkx.algorithms.flow.maximum_flow_value", "networkx.algorithms.flow.max_flow_total"),
    ("networkx.algorithms.flow.minimum_cut", "networkx.algorithms.flow.min_cut_partition"),
    ("networkx.algorithms.flow.minimum_cut_value", "networkx.algorithms.flow.min_cut_capacity"),
    ("networkx.algorithms.flow.min_cost_flow", "networkx.algorithms.flow.minimum_cost_flow"),
    ("networkx.algorithms.flow.min_cost_flow_cost", "networkx.algorithms.flow.min_cost_flow_value"),
    ("networkx.algorithms.flow.max_flow_min_cost", "networkx.algorithms.flow.min_cost_max_flow"),
    ("networkx.algorithms.flow.edmonds_karp", "networkx.algorithms.flow.edmonds_karp_flow"),
    ("networkx.algorithms.flow.preflow_push", "networkx.algorithms.flow.push_relabel_max_flow"),
    ("networkx.algorithms.flow.gomory_hu_tree", "networkx.algorithms.flow.gomory_hu_cuts"),
]

# Phrase courte dédiée à la vérification du calcul manuel de la perplexité
TEXTE_CALCUL_MANUEL = (
    "In NetworkX, networkx.algorithms.flow.maximum_flow computes the maximum flow "
    "between a source and a sink using edge capacities."
)


def verifier_paires() -> int:
    erreurs = 0
    for vrai, faux in PAIRES_VRAI_FAUX:
        ok_v = evaluer.symbole_existe(vrai)
        ok_f = not evaluer.symbole_existe(faux)
        if not (ok_v and ok_f):
            print(f"[KO] vrai={vrai} ({ok_v}) | faux={faux} (inexistant={ok_f})")
            erreurs += 1
    print(f"Vérification des {len(PAIRES_VRAI_FAUX)} paires vrai/faux sous NetworkX : {erreurs} erreur(s).")
    return 0 if erreurs == 0 else 1


def charger_corpus_textes() -> tuple[str, str, str]:
    """Assemble 3 grands textes (docstrings EN, français technique, code Python) pour ≥ 5 000 tokens chacun."""
    dossier = None
    for cand in (RACINE / "data" / "corpus", RACINE / "donnees" / "corpus"):
        if cand.is_dir() and all((cand / f).exists() for f in CORPUS_FILES):
            dossier = cand
            break
    if dossier is None:
        raise FileNotFoundError("Corpus NetworkX introuvable.")

    docs_en: list[str] = []
    codes_py: list[str] = []
    for nom in CORPUS_FILES:
        for e in evaluer.lire_jsonl(dossier / nom):
            if e.get("doc"):
                docs_en.append(f"{e['id']}{e.get('signature', '')}\n{e['doc']}")
            extraits = []
            for l in (e.get("doc") or "").splitlines():
                s = l.strip()
                if s.startswith(">>> ") or s.startswith("... "):
                    extraits.append(s[4:])
            if extraits:
                codes_py.append("\n".join(extraits))

    # Textes français stables du kit et des contributions, avec les questions du projet.
    fr_parts: list[str] = []
    candidats_fr = [
        RACINE / "donnees" / "BIBLIOTHEQUES.md",
    ]
    candidats_fr += sorted((RACINE / "modeles").glob("*.md"))
    candidats_fr += sorted((RACINE / "plan").rglob("*.md"))
    questions = RACINE / "data" / "questions.jsonl"
    if questions.exists():
        fr_parts.extend(e["question"] for e in evaluer.lire_jsonl(questions))
    for p in candidats_fr:
        if p.exists():
            fr_parts.append(p.read_text(encoding="utf-8", errors="ignore"))

    return "\n\n".join(docs_en), "\n\n".join(fr_parts), "\n\n".join(codes_py)


def calculer_somme_logprob(
    model,
    tokenizer,
    texte: str,
    device: str,
    max_len: int = 512,
    stride: int = 256,
    max_tokens: int = 8000,
) -> tuple[float, int]:
    """Calcule (somme_logprob, nb_tokens) par fenêtre glissante (log naturel)."""
    import torch

    enc = tokenizer(texte, return_tensors="pt", add_special_tokens=False)
    input_ids = enc["input_ids"][0][:max_tokens]
    n = input_ids.size(0)
    if n < 2:
        return 0.0, 0

    somme_lp = 0.0
    nb_tok = 0
    prev_end = 0
    for debut in range(0, n, stride):
        fin = min(debut + max_len, n)
        trg_len = fin - prev_end
        chunk = input_ids[debut:fin].unsqueeze(0).to(device)
        with torch.no_grad():
            logits = model(chunk).logits
        # Décalage standard causal LM : logits[t] prédit chunk[t+1]
        log_probs = torch.log_softmax(logits[:, :-1, :], dim=-1)
        targets = chunk[:, 1:]
        tok_lp = log_probs.gather(-1, targets.unsqueeze(-1)).squeeze(-1)[0]
        # Ne compter que les nouveaux tokens non encore scorés
        decalage = max(0, (fin - debut) - 1 - trg_len) if debut > 0 else 0
        utiles = tok_lp[decalage:]
        somme_lp += float(utiles.sum().item())
        nb_tok += int(utiles.numel())
        prev_end = fin
        if fin == n:
            break
    return somme_lp, nb_tok


def logprob_sequence_exacte(
    model, tokenizer, texte: str, device: str, debut: int = 0
) -> tuple[float, list[dict]]:
    """Renvoie (somme_logprob, detail_par_token) pour une phrase courte (calcul manuel ou paire)."""
    import torch

    enc = tokenizer(texte, return_tensors="pt", add_special_tokens=False, return_offsets_mapping=True)
    ids = enc["input_ids"].to(device)
    with torch.no_grad():
        logits = model(ids).logits
    log_probs = torch.log_softmax(logits[:, :-1, :], dim=-1)
    targets = ids[:, 1:]
    tok_lp = log_probs.gather(-1, targets.unsqueeze(-1)).squeeze(-1)[0]
    details = []
    for i in range(tok_lp.numel()):
        if int(enc["offset_mapping"][0, i + 1, 1]) <= debut:
            continue
        tid = int(targets[0, i].item())
        lp = float(tok_lp[i].item())
        details.append({"token": tokenizer.decode([tid]), "token_id": tid, "logprob": lp, "prob": math.exp(lp)})
    return sum(token["logprob"] for token in details), details


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verifier-paires", action="store_true", help="Vérifie les 24 paires sous NetworkX 3.7 sans PyTorch")
    ap.add_argument("--modele", default=MODELE_SMOLLM)
    ap.add_argument("--modele-local", type=Path, help="Copie locale du modèle indiqué par --modele")
    ap.add_argument("--revision", help="Révision du dépôt de modèles")
    ap.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    ap.add_argument("--max-tokens", type=int, default=6500, help="Nombre cible de tokens par catégorie (≥ 5000)")
    ap.add_argument("--sortie-ppl", type=Path, default=Path("resultats/ppl.jsonl"))
    ap.add_argument("--sortie-vf", type=Path, default=Path("resultats/vrai_faux.jsonl"))
    ap.add_argument("--sortie-manuel", type=Path, default=Path("resultats/ppl_detail_manuel.json"))
    a = ap.parse_args()
    revision = a.revision or (REVISION_SMOLLM if a.modele == MODELE_SMOLLM else None)

    if a.verifier_paires:
        return verifier_paires()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = ("cuda" if torch.cuda.is_available() else "cpu") if a.device == "auto" else a.device
    dtype = torch.bfloat16 if device == "cuda" else torch.float32
    print(f"Chargement de {a.modele} sur {device} ({dtype})...")
    source = str(a.modele_local) if a.modele_local else a.modele
    tok = AutoTokenizer.from_pretrained(source, revision=revision)
    model = AutoModelForCausalLM.from_pretrained(source, revision=revision, torch_dtype=dtype).to(device)
    model.eval()

    doc_en, fr_txt, code_py = charger_corpus_textes()
    cats = [("docstrings_en", doc_en), ("francais", fr_txt), ("code_python", code_py)]

    a.sortie_ppl.parent.mkdir(parents=True, exist_ok=True)
    with open(a.sortie_ppl, "w", encoding="utf-8") as f:
        for cat, texte in cats:
            slp, ntok = calculer_somme_logprob(model, tok, texte, device, max_tokens=a.max_tokens)
            ppl = math.exp(-slp / ntok) if ntok else float("nan")
            print(f"[{cat}] tokens={ntok}, somme_logprob={slp:.2f}, ppl={ppl:.3f}")
            f.write(
                json.dumps(
                    {
                        "modele": a.modele, "revision": revision, "device": device,
                        "categorie": cat, "nb_tokens": ntok, "somme_logprob": slp,
                        "sha256_texte": hashlib.sha256(texte.encode("utf-8")).hexdigest(),
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

    a.sortie_vf.parent.mkdir(parents=True, exist_ok=True)
    if verifier_paires():
        return 1
    with open(a.sortie_vf, "w", encoding="utf-8") as f:
        for vrai, faux in PAIRES_VRAI_FAUX:
            prefixe = "In NetworkX 3.7, call `"
            lp_v, tokens_v = logprob_sequence_exacte(model, tok, prefixe + vrai, device, len(prefixe))
            lp_f, tokens_f = logprob_sequence_exacte(model, tok, prefixe + faux, device, len(prefixe))
            nom_paire = f"{vrai.split('.')[-1]}/{faux.split('.')[-1]}"
            f.write(
                json.dumps(
                    {
                        "modele": a.modele, "paire": nom_paire, "logprob_vrai": lp_v, "logprob_faux": lp_f,
                        "nb_tokens_vrai": len(tokens_v), "nb_tokens_faux": len(tokens_f),
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

    slp_m, details_m = logprob_sequence_exacte(model, tok, TEXTE_CALCUL_MANUEL, device)
    n_m = len(details_m)
    trois = details_m[:3]
    slp_trois = sum(t["logprob"] for t in trois)
    a.sortie_manuel.parent.mkdir(parents=True, exist_ok=True)
    a.sortie_manuel.write_text(
        json.dumps(
            {
                "modele": a.modele,
                "texte": TEXTE_CALCUL_MANUEL,
                "nb_tokens_predits": n_m,
                "somme_logprob": slp_m,
                "nll_moyenne": -slp_m / n_m,
                "perplexite": math.exp(-slp_m / n_m),
                "tokens": details_m,
                "echantillon_3_tokens": {
                    "tokens": trois,
                    "somme_logprob": slp_trois,
                    "perplexite": math.exp(-slp_trois / len(trois)),
                },
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Fichiers écrits : {a.sortie_ppl}, {a.sortie_vf}, {a.sortie_manuel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

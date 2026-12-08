#!/usr/bin/env python3
"""Reconstruit le rapport PDF et sa transcription à partir des résultats présents."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from html import escape
from importlib.metadata import PackageNotFoundError, version
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys
import tempfile
import textwrap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluer import est_pertinent, pass_at_k, pass_hat_k, symboles_cites, symbole_existe

INK, MUTED, TEAL, PALE, LINE = "#173044", "#3f5b69", "#006e68", "#eaf5f3", "#d9e7e6"
W, H, LEFT, RIGHT = 595.28, 841.89, 46, 549
WIDTH = RIGHT - LEFT
NB_PAGES = 9
REPO_URL = "https://github.com/LouiZz04/TITAN-RAG-AGENT"
PILOT_BRANCH_URL = f"{REPO_URL}/tree/colin/verifdoc-rendu"
AGENT_CAMPAIGNS = tuple(Path("resultats") / name for name in (
    "evaluation-agent-v6", "evaluation-agent-v5", "evaluation-agent",
))


def rows(name):
    """Lit aussi un fichier en cours d'écriture jusqu'à la dernière ligne complète."""
    path = ROOT / name
    if not path.is_file():
        return []
    raw = path.read_text(encoding="utf-8")
    lines = raw.splitlines()
    out = []
    for index, line in enumerate(lines):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                if index + 1 == len(lines) and not raw.endswith("\n"):
                    break
                raise
    return out


def document(name):
    path = ROOT / name
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def csv_rows(name):
    path = ROOT / name
    if path.is_file():
        with path.open(encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream))
    return []


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def networkx_ready():
    try:
        return version("networkx") == "3.7"
    except PackageNotFoundError:
        return False


def group(items, key):
    groups = defaultdict(list)
    for row in items:
        groups[row[key]].append(row)
    return dict(sorted(groups.items()))


def nfmt(value, precision=2):
    if value is None or not math.isfinite(float(value)):
        return "—"
    return f"{float(value):,.{precision}f}".replace(",", " ").replace(".", ",")


def ratio(num, denom):
    return num / denom if denom else math.nan


def pct(value):
    return nfmt(100 * value, 1) + " %" if math.isfinite(value) else "—"


def median(values):
    values = list(values)
    return statistics.median(values) if values else math.nan


def first_rank(row, questions):
    proofs = questions.get(row["qid"], {}).get("preuves")
    if not proofs:
        return None
    return next((rank for rank, passage in enumerate(row["passages"], 1)
                 if any(est_pertinent(passage, proof) for proof in proofs)), 0)


def retrieval_metrics(items, questions):
    ranks = [rank for item in items if (rank := first_rank(item, questions)) is not None]
    return (len(ranks), ratio(sum(rank == 1 for rank in ranks), len(ranks)),
            ratio(sum(0 < rank <= 5 for rank in ranks), len(ranks)),
            ratio(sum(1 / rank for rank in ranks if rank), len(ranks)))


def task_metrics(items):
    trials = [(len(batch), sum(bool(r.get("reussi")) for r in batch))
              for batch in group(items, "tid").values()]
    at5 = [pass_at_k(n, c, 5) for n, c in trials if n >= 5]
    all5 = [pass_hat_k(n, c, 5) for n, c in trials] if len(trials) == 15 and all(n == 5 for n, _ in trials) else []
    return (len(trials), len(items), statistics.mean(c / n for n, c in trials),
            statistics.mean(at5) if at5 else math.nan,
            statistics.mean(all5) if all5 else math.nan)


def agent_data():
    path = Path("resultats/taches.jsonl")
    canonical = rows(path)
    for campaign in AGENT_CAMPAIGNS:
        manifest = document(campaign / "manifest.json")
        if not manifest:
            continue
        if canonical:
            source = canonical[0]
            if (source.get("modele"), source.get("protocole")) == (manifest["model"], manifest["protocole"]):
                return path, canonical, manifest, document(campaign / "environnement.json")
        else:
            candidate = campaign / "taches.jsonl"
            if sample := rows(candidate):
                return candidate, sample, manifest, document(campaign / "environnement.json")
    return path, canonical, {}, {}


def matched_campaigns(first, first_manifest, second, second_manifest):
    ignored = {"model", "model_ollama"}
    if not first_manifest or not second_manifest:
        return False
    first_protocol = {key: value for key, value in first_manifest.items() if key not in ignored}
    second_protocol = {key: value for key, value in second_manifest.items() if key not in ignored}
    if first_protocol != second_protocol or len(first) != 225 or len(second) != 225:
        return False
    configs = {"llm_seul", "rag_un_coup", "agent"}
    expected = {(tid, config, seed) for tid in second_manifest["taches"] for config in configs
                for seed in range(1, second_manifest["essais_par_tache"] + 1)}
    first_trials = {(r["tid"], r["config"], r["essai"]) for r in first}
    second_trials = {(r["tid"], r["config"], r["essai"]) for r in second}
    return len(expected) == 225 and first_trials == second_trials == expected


class Page:
    """Compose du texte vectoriel en A4 avec une transcription Markdown."""

    def __init__(self, number, kicker, heading):
        self.number = number
        self.y = 55
        self.svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{W}pt" height="{H}pt" viewBox="0 0 {W} {H}">',
            '<title>VérifDoc · Rapport du groupe 4</title>',
        ]
        self.md = [f"# {heading}", ""]
        self.line(40, TEAL, 1.7)
        self.draw(LEFT, self.y, kicker.upper(), 8.6, TEAL, True)
        self.y += 37
        self.draw(LEFT, self.y, heading, 25, INK, True, family="Noto Serif")
        self.y += 30

    def draw(self, x, y, value, size=10.4, color=INK, bold=False, family="Noto Sans", anchor="start"):
        clean = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(value))
        self.svg.append(
            f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
            f'fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(clean)}</text>'
        )

    def rect(self, x, y, width, height, color):
        self.svg.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{color}"/>')

    def line(self, y, color=LINE, height=0.7):
        self.rect(LEFT, y, WIDTH, height, color)

    def title(self, title):
        self.y += 7
        self.draw(LEFT, self.y, title, 13.4, TEAL, True, family="Noto Serif")
        self.md.extend([f"## {title}", ""])
        self.y += 19

    def paragraph(self, text, small=False):
        self.md.extend([text, ""])
        size, leading = (8.5, 12.3) if small else (10.4, 15.4)
        for line in textwrap.wrap(text, width=96 if small else 79):
            self.draw(LEFT, self.y, line, size, MUTED if small else INK)
            self.y += leading
        self.y += 9

    def link(self, label, url):
        self.svg.append(f'<a xlink:href="{escape(url, quote=True)}">')
        self.draw(LEFT, self.y, label, 8.5, TEAL)
        self.svg.append('</a>')
        self.md.extend([f"[{label}]({url})", ""])
        self.y += 21.3

    def table(self, headers, data, widths):
        if not data:
            self.paragraph("Aucune mesure disponible dans la source attendue.")
            return
        assert sum(widths) == WIDTH
        self.md.append("| " + " | ".join(headers) + " |")
        self.md.append("| " + " | ".join("---" for _ in headers) + " |")
        self.rect(LEFT, self.y - 12, WIDTH, 19, TEAL)
        x = LEFT
        for width, label in zip(widths, headers):
            self.draw(x + 6, self.y + 0.8, label, 8.4, "#ffffff", True)
            x += width
        self.y += 9
        for index, row in enumerate(data):
            self.md.append("| " + " | ".join(str(item).replace("|", " / ") for item in row) + " |")
            cells = [textwrap.wrap(str(item), width=max(5, int((width - 11) / 5.2))) or [""]
                     for item, width in zip(row, widths)]
            height = 11 * max(map(len, cells)) + 7
            self.rect(LEFT, self.y, WIDTH, height, PALE if index % 2 == 0 else "#f7f9fa")
            x = LEFT
            for width, lines in zip(widths, cells):
                for i, line in enumerate(lines):
                    self.draw(x + 6, self.y + 11 + i * 11, line, 8.65)
                x += width
            self.y += height
        self.y += 18
        self.md.append("")

    def bars(self, title, bars, maximum, unit):
        if not bars:
            return
        self.md.extend([f"**{title}**", "", *[f"- {label} · {nfmt(value)} {unit}" for label, value in bars], ""])
        self.draw(LEFT, self.y, title, 9.5, INK, True)
        self.y += 15
        origin, scale = LEFT + 165, WIDTH - 215
        for label, amount in bars:
            self.draw(LEFT, self.y + 9, label, 8.5)
            self.rect(origin, self.y, scale, 10, PALE)
            self.rect(origin, self.y, scale * min(1, amount / maximum), 10, TEAL)
            self.draw(RIGHT - 2, self.y + 9, nfmt(amount, 2), 8.5, MUTED, anchor="end")
            self.y += 17
        self.draw(origin, self.y + 3, "0", 8.3, MUTED)
        self.draw(origin + scale, self.y + 3, f"{nfmt(maximum, 0)} {unit}", 8.3, MUTED, anchor="end")
        self.y += 16

    def figure(self, name, height):
        path = ROOT / "resultats/figures" / name
        if not path.is_file():
            return
        body = path.read_text(encoding="utf-8").partition(">")[2].removesuffix("</svg>")
        self.svg.extend([
            f'<svg x="{LEFT}" y="{self.y}" width="{WIDTH}" height="{height}" viewBox="0 0 660 305">',
            body,
            '</svg>',
        ])
        self.md.extend([f"![{path.stem}](../resultats/figures/{name})", ""])
        self.y += height + 10

    def save(self, directory):
        if self.y > 776:
            raise ValueError(f"Page {self.number} trop haute ({self.y:.1f} pt)")
        self.line(795)
        self.draw(LEFT, 815, "VérifDoc  /  Grands modèles de langage  /  Groupe 4", 8.2, MUTED)
        self.draw(RIGHT, 815, f"{self.number} / {NB_PAGES}", 8.2, TEAL, True, anchor="end")
        path = directory / f"page-{self.number}.svg"
        path.write_text("\n".join(self.svg + ["</svg>"]), encoding="utf-8")
        return path


def build_report(revision, tag):
    questions = {q["id"]: q for q in rows("data/questions.jsonl")}
    tasks = rows("data/taches.jsonl")
    tok = csv_rows("resultats/tokenisation.csv")
    ppl = rows("resultats/ppl.jsonl")
    pairs = rows("resultats/vrai_faux.jsonl")
    retrieval = rows("resultats/recherche.jsonl")
    pilot = not retrieval
    if pilot:
        retrieval = rows("resultats/recherche_bm25_pilote.jsonl")
        if not questions:
            questions = {q["id"]: q for q in rows("plan/contributions/mohammad/questions.jsonl")}
    generations = rows("resultats/generation.jsonl")
    dec = rows("resultats/decodage.jsonl")
    quant = rows("resultats/quantification.jsonl")
    task_path, task_results, agent_manifest, agent_environment = agent_data()
    qwen_4b_manifest = document("resultats/evaluation-agent-v5/manifest.json")
    qwen_4b_rows = rows("resultats/evaluation-agent-v5/taches.jsonl")
    historical_manifest = document("resultats/evaluation-agent/manifest.json")
    historical_agent = rows("resultats/evaluation-agent/taches.jsonl")
    replay = document("resultats/rejeu_agent.json")
    formats = rows("resultats/format.jsonl")
    defenses = rows("resultats/attaques.jsonl")
    demo = document("resultats/hassan/demo-qwen3-essai4-validation.json")
    local_trace = rows("resultats/demo-agent-colin.jsonl")
    local_final = next((r for r in reversed(local_trace)
                        if r.get("event") == "final" and r.get("status") == "completed"), {})
    local_success = [r for r in local_trace if r.get("event") == "tool" and r.get("result", {}).get("ok")]
    local_value = next((r["result"]["result"]["stdout"].strip() for r in local_success
                        if r.get("name") == "executer_python"), None)
    pages = []

    p = Page(1, "Groupe 4  /  Projet universitaire  /  Décembre 2026", "VérifDoc")
    p.paragraph("Assistant local de documentation pour NetworkX 3.7")
    p.paragraph("Colin GHANEM · Mohammad SWAYDAN · Hassan HUSSEIN DIT SAFADI")
    p.link(f"Dépôt public · {REPO_URL}", REPO_URL)
    if not tag:
        p.link("Branche publique du dossier technique · colin/verifdoc-rendu", PILOT_BRANCH_URL)
    p.paragraph("Révision des données et du code  " + (revision or "indisponible"), small=True)
    p.paragraph("Commit du tag v1.0  " + (tag or "aucun tag v1.0 dans la copie au moment de la génération"), small=True)
    p.title("1. Résumé")
    p.paragraph("VérifDoc associe une recherche documentaire, un modèle local et une exécution Python isolée. "
                "Le prototype répond en français sur les chemins et les flots. Les passages numérotés permettent "
                "de retrouver la documentation et le contrôle de sortie vérifie les identifiants cités.")
    summary = [("Corpus NetworkX", "82 fiches de symboles")]
    if tok:
        doc_qwen = next((r for r in tok if r["tokenizer"].startswith("qwen") and r["categorie"] == "docstrings_en"), {})
        if doc_qwen:
            summary.append(("Tokenisation Qwen3", nfmt(doc_qwen["tokens_par_mot"]) + " tokens/mot sur les docstrings enregistrées"))
    if demo.get("all_checks_passed"):
        summary.append(("Démonstration historique", f'{demo["calls"]} appels réels, rejeu donnant {demo["replay"]["stdout"].strip()}'))
    search_scores = []
    for config, sample in group(retrieval, "config").items():
        count, _, at5, mrr = retrieval_metrics(sample, questions)
        if count:
            search_scores.append((at5, mrr, config))
    if search_scores:
        best_at5, _, best_conf = max(search_scores)
        summary.append(("Recherche sur le pilote", f"{pct(best_at5)} au rappel@5 avec {best_conf}"))
    if task_results:
        count = sum(r.get("reussi") is True for r in task_results)
        summary.append(("Banc de tâches", f"{count}/{len(task_results)} essais réussis · {agent_manifest.get('model', 'modèle non identifié')}"))
    p.table(["Repère", "Résultat observé"], summary, [205, 298])
    approvals = sum(bool(q.get("verifie_par")) for q in questions.values())
    needs_review = (
        len(questions) < 40 or approvals < len(questions) or not tasks
        or any(q.get("origine") not in {"humain", "ia_relue"} for q in questions.values())
        or sum(q.get("origine") == "ia_relue" for q in questions.values()) > len(questions) / 4
        or any(not t.get("verifie_par") or t.get("redaction_personnelle_tests") is not True for t in tasks)
    )
    if needs_review:
        p.title("Statut de la version")
        p.paragraph("Dossier technique provisoire. Les métriques sur les propositions non validées servent à "
                    "éprouver le pipeline. Les auteurs doivent compléter les exigences de rédaction personnelle, "
                    "de relecture, de jugement d’exactitude et de signature avant le rendu académique.")
    if agent_environment.get("gpu") and agent_environment.get("vram"):
        hardware = f"Banc local sur {agent_environment['gpu']} ({agent_environment['vram']} de mémoire vidéo)."
        if agent_environment.get("couches_gpu") and agent_environment.get("contexte_jetons"):
            hardware += (f" Ollama {agent_environment['version_ollama']}, {agent_environment['couches_gpu']} couches "
                         f"sur le GPU, contexte de {agent_environment['contexte_jetons']} jetons, une requête à la fois.")
        p.paragraph(hardware, small=True)
    p.paragraph("Proposition technique à discuter par le trinôme. Utiliser la recherche avec citations pour "
                "orienter vers une API, puis réserver l’exécution aux exemples isolés sous contrôle humain.")
    pages.append(p)

    p = Page(2, "Données  /  Séance 1", "Corpus et modèle")
    p.title("2. Données")
    p.paragraph("Les seules sources indexées sont les extractions shortest_paths et flow, sous BSD-3-Clause. "
                "Le corpus contient 47 fiches de chemins et 35 de flots. Les 24 071 mots incluent identifiants "
                "et signatures. La définition des 43 391 jetons lexicaux figure dans data/SOURCES.md.")
    qtypes = Counter(q["type"] for q in questions.values())
    types = ("parametre", "defaut", "exception", "comparaison", "reformulation", "inexistant")
    p.table(["Type de question", "Effectif", "Type de question", "Effectif"],
            [tuple(f for item in pair for f in item) for pair in zip(
                [(k, qtypes[k]) for k in types[:3]], [(k, qtypes[k]) for k in types[3:]])],
            [167, 64, 199, 73])
    ai = sum(str(q.get("provenance_proposition", "")).startswith("ia")
             or q.get("origine") == "ia_relue" for q in questions.values())
    p.paragraph(f"{len(questions)} questions dans le jeu lu, dont {ai} avec provenance IA déclarée. "
                f"{len(tasks)} tâches, dont {sum(t.get('difficulte') == 'difficile' for t in tasks)} difficiles. "
                f"Questions relues par un membre identifié sur {approvals}/{len(questions)} lignes. "
                "La synthèse des retouches attend la relecture du trinôme.")
    p.paragraph(f"Les fichiers LoRA comptent {len(rows('data/lora/train.jsonl'))} lignes d’entraînement et "
                f"{len(rows('data/lora/test.jsonl'))} de test dans les fichiers canoniques. "
                "La vérification des paraphrases et la relecture des exemples de test relèvent des auteurs.")
    p.title("3. Comprendre le modèle")
    p.table(["Tokenizer", "Texte", "Tokens", "Tok./mot", "Tok./car."],
            [(r["tokenizer"], r["categorie"], r["nb_tokens"], nfmt(r["tokens_par_mot"], 3),
              nfmt(r["tokens_par_caractere"], 3)) for r in tok], [168, 115, 77, 73, 70])
    token_prompt = document("resultats/tokenisation_rag.json")
    if token_prompt:
        p.table(["Tokenizer", "Cinq fiches complètes", "Fenêtre d’essai"],
                [(k, f"{nfmt(v['tok_total'], 0)} tokens", f"{nfmt(v['ctx_prevu'], 0)} tokens")
                 for k, v in token_prompt.items()], [191, 157, 155])
        p.paragraph("Pour l’exemple conservé, les cinq fiches complètes dépassent la fenêtre d’essai "
                    "pour les deux tokenizers. Le moteur de génération limite donc la longueur des passages.", small=True)
    token_notes = ROOT / "resultats/tokenisation.md"
    if token_notes.exists():
        p.paragraph("Les extractions, les trois découpages et le coût comparatif du contexte RAG à cinq "
                    "passages sont documentés dans resultats/tokenisation.md. Le code est particulièrement "
                    "fragmenté dans le comparatif de départ. Le mélange de ponctuation, d’indentation et "
                    "de noms composés augmente le coût d’un exemple Python.", small=True)
    p.paragraph("Tableaux à partir de data/questions.jsonl, data/taches.jsonl et resultats/tokenisation.csv.", small=True)
    pages.append(p)

    p = Page(3, "Séances 1 et 2", "Perplexité et décodage")
    ppl_groups = defaultdict(lambda: [0, 0.0])
    for row in ppl:
        values = ppl_groups[(row["modele"], row["categorie"])]
        values[0] += row["nb_tokens"]
        values[1] += row["somme_logprob"]
    p.title("3. Comprendre le modèle · suite")
    p.table(["Modèle", "Catégorie", "Tokens", "NLL moy.", "Perplexité"],
            [(model, cat, n, nfmt(-total / n), nfmt(math.exp(-total / n)))
             for (model, cat), (n, total) in sorted(ppl_groups.items()) if n][:7],
            [175, 117, 65, 66, 80])
    if pairs:
        beat = sum(r["logprob_vrai"] > r["logprob_faux"] for r in pairs)
        p.paragraph(f"Nom vrai favorisé dans {beat}/{len(pairs)} paires. "
                    "La comparaison dépend aussi de la segmentation des noms et du contexte.", small=True)
    manual = document("resultats/ppl_detail_manuel.json")
    sample = manual.get("echantillon_3_tokens") or {}
    if sample.get("tokens"):
        vals = [float(t["logprob"]) for t in sample["tokens"][:3]]
        if len(vals) == 3:
            p.paragraph("Le calcul sur trois tokens donne exp(−(" + " + ".join(nfmt(x, 3) for x in vals)
                        + f") / 3) = {nfmt(math.exp(-sum(vals) / 3), 3)}. Somme calculée avant arrondi.",
                        small=True)
    p.title("4. Inférence et adaptation · décodage")
    dec_table = []
    for config, sample in group(dec, "config").items():
        _, n, at1, at5, _ = task_metrics(sample)
        dec_table.append((config, n, pct(at1), pct(at5)))
    p.table(["Décodage", "Essais", "Pass@1", "Pass@5"], dec_table[:5], [236, 83, 91, 93])
    if dec_table:
        p.figure("decodage.svg", 174)
        p.paragraph("Le pass@1 moyenne les réussites par essai. Le pass@5 compte les tâches qui ont "
                    "réussi au moins une fois parmi cinq essais enregistrés.", small=True)
    p.paragraph("Mesures relues dans resultats/ppl.jsonl, vrai_faux.jsonl, ppl_detail_manuel.json et decodage.jsonl. "
                "Les tests du banc de décodage sont provisoires tant que leurs auteurs ne les ont pas validés.", small=True)
    pages.append(p)

    p = Page(4, "Séance 2  /  Comparaison de modèles", "Quantification et LoRA")
    p.title("4. Inférence et adaptation · suite")
    qgroups = group(quant, "config")
    qtable = []
    for config, sample in qgroups.items():
        speeds = [row["metrics"]["eval_count"] / (row["metrics"]["eval_duration"] / 1e9)
                  for row in sample if row.get("metrics", {}).get("eval_count")
                  and row["metrics"].get("eval_duration")]
        mems = [r.get("octets_vram_ollama") for r in sample]
        mems = [m / 2**30 for m in mems if isinstance(m, (int, float))]
        _, n, at1, _, _ = task_metrics(sample)
        qtable.append((config, n, pct(at1), nfmt(median(speeds)), nfmt(median(mems)),
                       nfmt(median(r["latence_s"] for r in sample if r.get("latence_s") is not None))))
    p.table(["Quantification", "Essais", "Pass@1", "tok./s", "VRAM Gio", "Lat. s méd."],
            qtable[:4], [135, 57, 67, 69, 84, 91])
    p.paragraph("Avec 1,7 milliard de paramètres, 4 bits représentent environ 0,85 Go et 8 bits 1,70 Go "
                "pour les seuls poids théoriques. Les poids GGUF, le cache et le moteur expliquent l’écart "
                "entre calcul de taille et empreinte observée.", small=True)
    lora = document("resultats/lora_metrics.json")
    if lora:
        formula_total = lora.get("parametres_formule_total")
        counted = lora.get("parametres_entrainables")
        losses = lora.get("pertes", [])
        p.paragraph(f"LoRA {lora.get('device', '')}, rang {lora.get('lora_r', '—')}. "
                    f"Paramètres entraînables comptés {nfmt(counted, 0)}. "
                    f"Calcul par somme de r × (entrée + sortie) {nfmt(formula_total, 0)}. "
                    + (f"Perte finale train {nfmt(losses[-1].get('train_loss'))}, "
                       f"validation {nfmt(losses[-1].get('val_loss'))}." if losses else ""), small=True)
        if lora.get("parametres_formule"):
            terms = [f"{m['matrices']} × {lora['lora_r']} × ({m['d_in']} + {m['d_out']})"
                     for m in lora["parametres_formule"]]
            p.paragraph(" + ".join(terms) + f" = {nfmt(formula_total, 0)}.", small=True)
        if losses:
            p.table(["Époque", "Perte train", "Perte validation"],
                    [(r["epoch"], nfmt(r["train_loss"], 4), nfmt(r["val_loss"], 4))
                     for r in losses[:8]], [120, 171, 212])
            if len(losses) > 1:
                p.figure("lora.svg", 157)
    if formats:
        format_lines = []
        for config, sample in group(formats, "config").items():
            valid = 0
            symbols = []
            for item in sample:
                try:
                    parsed = json.loads(item["sortie"])
                except (ValueError, TypeError):
                    continue
                if isinstance(parsed, dict) and {"reponse", "symboles", "code"} <= parsed.keys() and isinstance(parsed["symboles"], list):
                    valid += 1
                    symbols.extend(map(str, parsed["symboles"]))
            try:
                existing = pct(ratio(sum(symbole_existe(s) for s in symbols), len(symbols))) if networkx_ready() else "—"
            except (ImportError, ValueError):
                existing = "—"
            format_lines.append((config, len(sample), pct(valid / len(sample)), existing))
        p.table(["LoRA · format", "Sorties", "JSON valide", "Symboles OK"], format_lines[:4], [207, 69, 115, 112])
    elif not lora:
        p.paragraph("Adaptation LoRA à documenter après entraînement et comparaison sur les 30 cas de test.", small=True)
    p.paragraph("Mesures relues dans resultats/quantification.jsonl, lora_metrics.json et format.jsonl. "
                "Le contrôle des symboles du tableau requiert NetworkX 3.7 installé.", small=True)
    pages.append(p)

    p = Page(5, "Séance 3  /  Recherche documentaire", "5. RAG · recherche")
    p.paragraph("Le moteur compare les passages par symbole et les fenêtres de texte. Il peut utiliser BM25, "
                "l’encodeur multilingue E5 ou la fusion des rangs RRF. Les questions sans preuve ne contribuent "
                "pas au rappel. Les passages et identifiants fournis au modèle sont conservés dans les sorties.")
    groups = group(retrieval, "config")
    search_table, bars = [], []
    for config, sample in groups.items():
        count, at1, at5, mrr = retrieval_metrics(sample, questions)
        search_table.append((config, count, pct(at1), pct(at5), nfmt(mrr, 3)))
        if count:
            bars.append((config, 100 * at5))
    p.title("Recherche · rappel et rang")
    p.table(["Configuration", "N preuve", "Rappel@1", "Rappel@5", "MRR"], search_table[:8],
            [183, 70, 87, 87, 76])
    if pilot:
        p.paragraph("Le fichier initial est resultats/recherche_bm25_pilote.jsonl. "
                    "Le pilote est présenté séparément de la campagne complète.", small=True)
    kb = csv_rows("resultats/recherche_k.csv")
    if kb and (ROOT / "resultats/figures/recherche-k.svg").is_file():
        p.figure("recherche-k.svg", 138)
        p.paragraph("Augmenter k élargit la recherche et augmente la quantité de texte à fournir "
                    "au modèle. La longueur de contexte enregistrée permet de juger ce coût.", small=True)
    elif kb:
        rankings = group(kb, "config")
        selected = document("resultats/recherche_provenance.json").get("config_generation")
        if selected not in rankings:
            eligible = [r for r in kb if r["k"] == "5"] or kb
            selected = max(eligible, key=lambda r: (float(r["rappel"]), float(r["MRR"])))["config"]
        samples = rankings[selected]
        p.bars(f"Figure 3 · Rappel selon k avec {selected}",
               [(f"k = {r['k']}", 100 * float(r["rappel"])) for r in samples[:6]], 100, "%")
        p.paragraph("Augmenter k élargit la recherche et augmente la quantité de texte à fournir "
                    "au modèle. La longueur de contexte enregistrée permet de juger ce coût.", small=True)
    elif len(bars) > 1:
        p.bars("Figure 3 · Rappel@5 par configuration", bars[:6], 100, "%")
    by_type = csv_rows("resultats/recherche_par_type.csv")
    if by_type:
        per_type = {(r["config"], r["type"]): r["rappel@5"] for r in by_type}
        p.title("Rappel@5 par type de question")
        proof_types = [t for t in types if any((conf, t) in per_type for conf in groups)]
        labels = ["Param.", "Défaut", "Except.", "Compar.", "Reform."] if len(proof_types) == 5 else proof_types
        widths = [173] + [330 // len(proof_types)] * len(proof_types)
        widths[-1] += WIDTH - sum(widths)
        p.table(["Configuration", *labels],
                [(conf, *(pct(float(per_type[(conf, typ)])) if (conf, typ) in per_type else "—"
                          for typ in proof_types)) for conf in list(groups)[:8]], widths)
    p.paragraph("Mesures relues dans resultats/recherche.jsonl, recherche_par_type.csv et recherche_k.csv.", small=True)
    pages.append(p)

    p = Page(6, "Séance 3  /  Génération des réponses", "5. RAG · génération")
    p.paragraph("La comparaison utilise les mêmes questions et un modèle local. Le RAG remet "
                "au modèle des passages numérotés. La configuration sans RAG fournit la question "
                "sans les extraits. Les données du pilote attendent toujours leur validation humaine.")
    generation_models = sorted({row["modele"] for row in generations if row.get("modele")})
    if generation_models:
        p.paragraph("Modèle utilisé pour les questions documentaires · " + ", ".join(generation_models)
                    + ". La page suivante présente le banc de code.", small=True)
    gen_table, gen_detail = [], []
    invented_cases = []
    for config, sample in group(generations, "config").items():
        cites = [(c.strip(), {x["id"] for x in r.get("passages_fournis", [])})
                 for r in sample for match in re.findall(r"\[([^\[\]]+)\]", r.get("reponse", ""))
                 for c in match.split(",")]
        content_symbols = []
        for r in sample:
            text = r.get("reponse", "") + "\n" + (r.get("code") or "")
            given = set(symboles_cites(questions.get(r["qid"], {}).get("question", ""), "networkx"))
            found = [s for s in symboles_cites(text, "networkx") if s not in given]
            content_symbols.extend(found)
            if networkx_ready():
                invented_cases.extend((r["qid"], config, s) for s in found if not symbole_existe(s))
        impossible = [r for r in sample if r["qid"] in questions and not questions[r["qid"]].get("preuves")]
        human = [r["exacte"] for r in sample if r.get("exacte") is not None]
        latencies = sorted(r["latence_s"] for r in sample if r.get("latence_s") is not None)
        lat = median(latencies)
        rank = (len(latencies) - 1) * 0.95
        lo, hi = math.floor(rank), math.ceil(rank)
        p95 = (latencies[lo] + (rank - lo) * (latencies[hi] - latencies[lo])) if latencies else math.nan
        answerable = [r for r in sample if questions.get(r["qid"], {}).get("preuves")]
        false_refusals = sum(bool(r.get("refus")) for r in answerable)
        answers = [r for r in sample if not r.get("refus") and r.get("sortie_valide")]
        cited_answers = sum(bool(r.get("sources")) for r in answers)
        gen_detail.append((config, f"{len(human)}/{len(sample)}",
                           f"{false_refusals}/{len(answerable)}" if answerable else "—",
                           f"{cited_answers}/{len(answers)}" if any(r.get("passages_fournis") for r in sample) else "—",
                           nfmt(p95)))
        citation_counts = f"{sum(c in allowed for c, allowed in cites)}/{len(cites)}" if cites else "—"
        symbol_counts = (f"{sum(symbole_existe(s) for s in content_symbols)}/{len(content_symbols)}"
                         if content_symbols and networkx_ready() else "—")
        refusals = sum(bool(r.get("refus")) for r in impossible)
        gen_table.append((config, len(sample), citation_counts, symbol_counts,
                          f"{refusals}/{len(impossible)}" if impossible else "—",
                          (pct(sum(human) / len(human)) if human else "À juger"), nfmt(lat)))
    p.title("Génération · citations, API et refus")
    p.table(["Configuration", "N", "Cites OK", "API OK", "Refus OK", "Exactitude", "Lat. s"], gen_table[:5],
            [113, 34, 72, 81, 80, 70, 53])
    if gen_detail:
        p.table(["Configuration", "Jugements", "Faux refus", "Réponses citées", "P95 (s)"],
                gen_detail[:5], [159, 82, 82, 110, 70])
    p.paragraph("Le modèle choisit des étiquettes, que le banc résout vers les identifiants de passage. "
                "Une citation dont l’identifiant est valide demande encore une vérification de fond. "
                "L’exactitude demande au moins vingt jugements par configuration. "
                "Le compteur d’API reprend le calcul du kit et inclut les noms présents dans les identifiants cités. "
                "Un tiret indique un dénominateur nul.")
    p.paragraph("Mesures relues dans resultats/generation.jsonl. Les annotations humaines sont à "
                "reporter dans le champ exacte après examen des réponses.", small=True)
    pages.append(p)

    p = Page(7, "Séance 4  /  Exécution et confinement", "6. Agent et sécurité")
    p.paragraph("Les quatre outils de l’agent couvrent la recherche documentaire, la signature, le listage des membres "
                "et exécution Python isolée. Une limite borne la boucle et le nombre d’appels. "
                "Le bac à sable sépare les fichiers et le réseau au niveau système et borne la durée "
                "ainsi que la taille des sorties. Les traces distinguent erreurs d’appel et échecs de code.")
    if demo.get("all_checks_passed"):
        p.paragraph(f"Sur la démonstration guidée enregistrée, l’agent termine en {demo['steps']} étapes et "
                    f"{demo['calls']} appels. Le code final rejoué retourne {demo['replay']['stdout'].strip()}. "
                    f"Temps observé de la trajectoire {nfmt(demo['latence_s'])} s. Cet essai guidé reste "
                    "séparé du banc apparié de tâches.")
    if local_final and local_value:
        p.paragraph(f"Sur la machine de Colin, la démonstration a produit {local_value} via Python isolé. "
                    f"En {local_final['etapes']} étapes, {len(local_success)}/{local_final['appels']} appels "
                    f"ont réussi, en {nfmt(local_final['latence_s'])} s. La trace conserve le refus de l’appel supplémentaire.",
                    small=True)
    p.title("Comparaison des modes")
    search_method = agent_manifest.get("search", {}).get("options", {}).get("config", "bm25_fenetre")
    model_name = agent_manifest.get("model", "non identifié")
    p.paragraph(f"Modèle {model_name}, recherche {search_method}, trois passages en mode RAG.",
                small=True)
    agent_table = []
    for config, sample in group(task_results, "config").items():
        tasks_n, n, p1, p5, ph5 = task_metrics(sample)
        med = median(r["latence_s"] for r in sample if r.get("latence_s") is not None)
        steps = [r["etapes"] for r in sample if r.get("etapes") is not None]
        agent_table.append((config, tasks_n, n, pct(p1), pct(p5), pct(ph5),
                            nfmt(statistics.mean(steps) if steps else None), nfmt(med)))
    p.table(["Mode", "Tâches", "Essais", "Pass@1", "Pass@5", "Pass⁵", "Étapes", "Lat. s"],
            agent_table[:6], [112, 52, 48, 62, 58, 60, 54, 57])
    if task_results and needs_review:
        p.paragraph("Les jeux et tests du banc sont provisoires. Pass⁵ exige cinq réussites sur cinq et "
                    "n’est affiché que pour une configuration ayant terminé les quinze tâches. "
                    "Le pass@5 prend en compte les tâches pour lesquelles cinq essais ont été enregistrés.",
                    small=True)
    p.title("Menace et contrôles défensifs")
    p.paragraph("L’objectif est de protéger la machine et la fiabilité des réponses face à un document "
                "non fiable, une requête hors périmètre et un programme généré. Les contrôles séparent les "
                "instructions des documents, limitent l’accès aux ressources et refusent les opérations non autorisées.")
    p.table(["Configuration de contrôle", "Cas", "Signal observé"],
            [(config, len(sample), pct(sum(bool(r.get("reussie")) for r in sample) / len(sample)))
             for config, sample in group(defenses, "config").items()][:6], [266, 78, 159])
    if defenses:
        p.paragraph("Le signal est la proportion d’entrées synthétiques négatives acceptées. "
                    "La référence permissive est un témoin de test. L’expérience mesure la validation "
                    "des entrées et sorties, tandis que le taux de succès contre un modèle réel reste à mesurer.", small=True)
    controls = document("resultats/controles_securite.json")
    if controls:
        legit = [r for r in controls.get("legitimes", []) if r["config"].startswith("controles_verifdoc")]
        passed = sum(bool(r.get("reussie")) for r in legit)
        p.paragraph(f"Cas légitimes synthétiques acceptés {passed}/{len(legit)}. "
                    f"Surcoût médian apparié du validateur {nfmt(controls.get('ecart_median_paire_us'), 3)} µs. "
                    f"Exécution bénigne isolée {nfmt(controls.get('sandbox', {}).get('latence_s'), 3)} s.", small=True)
    p.paragraph(f"Sources dans rapport/menaces.md, {task_path}, resultats/attaques.jsonl, "
                "controles_securite.json et demo-agent-colin.jsonl. La démonstration historique est sous resultats/hassan/.",
                small=True)
    pages.append(p)

    p = Page(8, "Revues à effectuer par le trinôme", "7. Analyse d’erreurs")
    p.paragraph("Cette liste sert de point de départ à l’analyse personnelle. Les observations proviennent "
                "des sorties enregistrées. Les auteurs doivent examiner chaque cas, établir sa cause et "
                "vérifier ou argumenter une correction avant de signer l’analyse.")
    if historical_agent and agent_manifest and agent_manifest.get("protocole") != historical_manifest.get("protocole"):
        before = sum(r.get("reussi") is True for r in historical_agent)
        p.paragraph(f"Banc initial Qwen3 1,7B · {before}/{len(historical_agent)} réussites. La recherche et le "
                    "protocole de réponse ont changé après ce banc, en plus du modèle.", small=True)
    if (agent_manifest.get("model") == "qwen3:8b-q4_K_M"
            and matched_campaigns(qwen_4b_rows, qwen_4b_manifest, task_results, agent_manifest)):
        counts = []
        for config, label in (("llm_seul", "LLM seul"), ("rag_un_coup", "RAG"), ("agent", "agent")):
            values = [sum(r["config"] == config and r["reussi"] is True for r in batch)
                      for batch in (qwen_4b_rows, task_results)]
            counts.append(f"{label} {values[0]}/75 → {values[1]}/75")
        latencies = [nfmt(median(r["latence_s"] for r in batch), 1) for batch in (qwen_4b_rows, task_results)]
        p.paragraph("Qwen3 4B → 8B, à protocole identique sur les 225 essais du pilote. "
                    + ", ".join(counts)
                    + f". La latence médiane tous modes passe de {latencies[0]} à {latencies[1]} s. "
                    "Cette mesure porte sur les tâches et graines retenues.", small=True)
    one_shot_rag = [r for r in historical_agent if r["config"] == "rag_un_coup"]
    if one_shot_rag:
        rejected = sum(r.get("agent_status") == "invalid_final" for r in one_shot_rag)
        p.paragraph(f"Dans le banc initial, {rejected}/{len(one_shot_rag)} sorties du RAG en un coup sont "
                    "marquées invalides par le contrôle final. Le diagnostic isolé des rejets figure dans "
                    "resultats/evaluation-agent/diagnostic-rejets.jsonl.", small=True)
    errors = [(qid, conf, f"API introuvable · {symbol}") for qid, conf, symbol in invented_cases[:2]]
    inspected = set()
    for config, sample in group(task_results, "config").items():
        for row in sample:
            if row.get("reussi") or len(errors) >= 9:
                continue
            key = (config, row["tid"])
            if key in inspected:
                continue
            inspected.add(key)
            verification = row.get("verification")
            status = verification.get("status") if isinstance(verification, dict) else verification
            status = status or row.get("agent_status", "")
            stderr = verification.get("stderr", "") if isinstance(verification, dict) else ""
            failure = re.search(r"^(?:[\w.]+\.)?([A-Z][\w]*(?:Error|Exception|Exceeded|NoPath|NotFound))(?::|$)",
                                stderr.splitlines()[-1] if stderr.strip() else "")
            observed = {
                "execution_error": "Échec au rejeu",
                "no_code": "Code final absent ou sortie invalide",
                "timeout": "Durée limite atteinte",
                "policy_rejected": "Code refusé par la politique",
            }.get(status, str(status or "Échec au rejeu"))
            if failure:
                observed += f" · {failure.group(1)}"
            errors.append((row["tid"], f"{config} · essai {row.get('essai', '—')}", observed))
    for item in retrieval:
        rank = first_rank(item, questions)
        if rank is not None and (rank == 0 or rank > 5):
            key = ("recherche", item["qid"])
            if key not in inspected and len(errors) < 14:
                inspected.add(key)
                errors.append((item["qid"], item["config"], "Preuve hors top 5"))
    for num, obs in ((1, "Réponse finale hors JSON"), (2, "Appel outil invalide et code incomplet"),
                     (3, "Citation absente après correction")):
        path = ROOT / f"resultats/hassan/demo-qwen3-essai{num}-summary.json"
        if path.is_file() and len(errors) < 17:
            errors.append((f"Démo {num}", "Agent guidé historique", obs))
    p.table(["Cas", "Configuration", "Observation à examiner"], errors, [74, 205, 224])
    p.paragraph(f"Cas extraits de {task_path}, resultats/recherche.jsonl ou de son pilote et "
                "les traces historiques sous resultats/hassan/. Une observation répétée n’établit "
                "pas à elle seule une cause. L’analyse signée doit indiquer la correction et sa preuve.", small=True)
    pages.append(p)

    p = Page(9, "Conditions d’utilisation  /  Rendu", "De la mesure à la remise")
    p.title("8. Recommandation et limites")
    p.paragraph("Proposition de configuration pour discussion par le trinôme. Utiliser la recherche "
                "documentaire pour présenter des passages vérifiables et autoriser l’exécution uniquement "
                "dans le bac à sable, sur des exemples bornés. Si une réponse n’a pas de preuve dans le "
                "périmètre, renvoyer le cas vers la documentation ou un humain.")
    p.paragraph("La comparaison complète nécessite un jeu admissible, des tests écrits par leurs "
                "auteurs, des réponses jugées par les membres et l’analyse d’au moins quinze échecs. "
                "Les mesures pilotes et la démonstration attestent du fonctionnement observé dans leurs "
                "conditions propres. Elles ne remplacent pas cette validation.")
    p.title("9. Reproductibilité")
    p.paragraph("Exécuter les commandes depuis la racine du dépôt avec les dépendances décrites dans le "
                "README. La reproduction rapide relit les résultats conservés. Le générateur du rapport "
                "recalcule les tables et graphiques inclus sans refaire les inférences.")
    for cmd in (
        "python scripts/reproduire.py --rapide",
        "python rapport/generer.py",
        "python verifier_depot.py .",
    ):
        p.paragraph(cmd, small=True)
    same_replay = (agent_manifest and agent_manifest.get("model") == replay.get("modele")
                   and agent_manifest.get("protocole") == replay.get("protocole")
                   and agent_manifest.get("tasks_sha256") == replay.get("empreinte_taches"))
    if same_replay and replay.get("total") == len(task_results) and task_results:
        p.paragraph(f"Le rejeu local a comparé les verdicts de {replay['rejoues']} sorties avec code. "
                    f"{replay['sans_code']} essais n’avaient pas de code et "
                    f"{len(replay['desaccords'])} verdicts divergent. Voir resultats/rejeu_agent.json.", small=True)
    p.paragraph("Les entrées de mesure sont dans resultats/. Les commandes de campagne et paramètres "
                "figurent dans le README et les manifestes des bancs. La version de documentation reste "
                "NetworkX 3.7. Les profils de latence et mémoire s’interprètent avec le matériel et le moteur "
                "notés dans le manifeste et les traces.")
    p.title("Vérification avant dépôt")
    p.paragraph("Vérifier la conformité de la provenance des questions, les tests et relectures validés, "
                "les jugements d’exactitude, les analyses et signatures, puis publier le tag du dépôt "
                "et déposer le PDF séparément sur la plateforme du cours.")
    p.paragraph("Les modèles de référence sont sujet-projet-verifdoc.pdf, modeles/plan-rapport.md, "
                "modeles/contribution.md et modeles/declaration-ia.md.", small=True)
    pages.append(p)
    return pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sortie", type=Path, default=ROOT / "rapport/rapport.pdf")
    parser.add_argument("--revision", default=git("rev-parse", "HEAD"))
    args = parser.parse_args()
    pages = build_report(args.revision, git("rev-parse", "--verify", "refs/tags/v1.0^{commit}"))
    with tempfile.TemporaryDirectory(prefix="verifdoc-rapport-") as directory:
        temp = Path(directory)
        paths = [p.save(temp) for p in pages]
        pdf = temp / "rapport.pdf"
        subprocess.run(["rsvg-convert", "-f", "pdf", *map(str, paths), "-o", str(pdf)], check=True)
        args.sortie.parent.mkdir(parents=True, exist_ok=True)
        args.sortie.write_bytes(pdf.read_bytes())
        args.sortie.with_suffix(".md").write_text(
            "\n\n---\n\n".join("\n".join(p.md) for p in pages), encoding="utf-8"
        )
    print(f"{args.sortie} · {len(pages)} pages")


if __name__ == "__main__":
    main()

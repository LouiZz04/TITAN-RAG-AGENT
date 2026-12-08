"""Reproduce the VérifDoc tables and figures, or rerun the measured pipelines."""

import argparse
from collections import defaultdict
from contextlib import redirect_stdout
import csv
from html import escape
import io
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
import evaluer
from scripts.banc_recherche import produire_tableaux

DATA = ROOT / "data"
RESULTS = ROOT / "resultats"


def read_rows(name):
    path = RESULTS / name
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def write_csv(name, fields, rows):
    with (RESULTS / "tableaux" / name).open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def chart(name, title, xlabel, ylabel, series):
    points = [(x, y) for _, coordinates in series for x, y in coordinates]
    if not points:
        (RESULTS / "figures" / name).unlink(missing_ok=True)
        return
    xmin, xmax = min(x for x, _ in points), max(x for x, _ in points)
    top = max(max(y for _, y in points), 1.0)
    colors = ("#00756f", "#97531b", "#384f8d")
    x_at = lambda x: 82 + 525 * (x - xmin) / max(xmax - xmin, 0.00001)
    y_at = lambda y: 244 - 178 * y / top
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="660" height="305" viewBox="0 0 660 305">',
        '<rect width="660" height="305" fill="#ffffff"/>',
        '<g font-family="sans-serif" font-size="12" fill="#193044">',
        f'<text x="20" y="24" font-size="17" font-weight="bold">{escape(title)}</text>',
        f'<text x="345" y="292" text-anchor="middle">{escape(xlabel)}</text>',
        f'<text x="18" y="155" text-anchor="middle" transform="rotate(-90 18 155)">{escape(ylabel)}</text>',
    ]
    for fraction in (0, 0.25, 0.5, 0.75, 1):
        y = y_at(top * fraction)
        lines.append(f'<path d="M75 {y}H625" stroke="#dbe4e9"/>')
        lines.append(f'<text x="68" y="{y + 4}" text-anchor="end">{top * fraction:.2f}</text>')
    for x in sorted({x for x, _ in points}):
        lines.append(f'<text x="{x_at(x)}" y="264" text-anchor="middle">{x:g}</text>')
    for index, (label, coordinates) in enumerate(series):
        color = colors[index % len(colors)]
        polyline = " ".join(f"{x_at(x)},{y_at(y)}" for x, y in coordinates)
        lines.append(f'<polyline points="{polyline}" fill="none" stroke="{color}" stroke-width="2"/>')
        for x, y in coordinates:
            lines.append(f'<circle cx="{x_at(x)}" cy="{y_at(y)}" r="3.6" fill="{color}"/>')
        lines.append(f'<text x="{350 + 100 * index}" y="48" fill="{color}">{escape(label)}</text>')
    lines.append("</g></svg>")
    (RESULTS / "figures" / name).write_text("\n".join(lines), encoding="utf-8")


def group(rows, key):
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    return groups


def from_decoding():
    decoded = []
    for temperature, rows in sorted(group(read_rows("decodage.jsonl"), lambda row: row["temperature"]).items()):
        tasks = group(rows, lambda row: row["tid"])
        pass_one = sum(sum(t["reussi"] for t in trials) / len(trials) for trials in tasks.values()) / len(tasks)
        eligible = [trials for trials in tasks.values() if len(trials) >= 5]
        pass_five = (
            sum(evaluer.pass_at_k(len(trials), sum(t["reussi"] for t in trials), 5) for trials in eligible)
            / len(eligible)
        ) if eligible else None
        decoded.append((temperature, len(rows), len(tasks), len(eligible), pass_one, pass_five))
    write_csv("decodage.csv", ["temperature", "essais", "taches", "taches_pass5", "pass@1", "pass@5"], decoded)
    chart("decodage.svg", "Réussite selon la température · Qwen3 Q4", "Température", "Proportion",
          [("pass@1", [(t, p1) for t, _, _, _, p1, _ in decoded]),
           ("pass@5", [(t, p5) for t, _, _, _, _, p5 in decoded if p5 is not None])])

    quantized = []
    for model, rows in sorted(group(read_rows("quantification.jsonl"), lambda row: row["modele"]).items()):
        rates = [
            row["metrics"]["eval_count"] * 1e9 / row["metrics"]["eval_duration"]
            for row in rows if row["metrics"].get("eval_duration")
        ]
        quantized.append((
            model, len(rows), sum(t["reussi"] for t in rows) / len(rows),
            median(t["latence_s"] for t in rows), median(rates) if rates else None,
            median(t["octets_alloues_ollama"] for t in rows),
            median(t["octets_vram_ollama"] for t in rows),
        ))
    write_csv("quantification.csv",
              ["modele", "essais", "pass@1", "latence_mediane_s", "tokens_s_mediens", "octets_alloues", "octets_vram"],
              quantized)


def from_retrieval():
    rows = read_rows("recherche.jsonl")
    questions = {q["id"]: q for q in evaluer.lire_jsonl(DATA / "questions.jsonl")}
    if rows:
        produire_tableaux(questions, rows, RESULTS)
    ranks = defaultdict(list)
    for row in rows:
        proofs = questions.get(row["qid"], {}).get("preuves", [])
        if proofs:
            rank = next((i for i, passage in enumerate(row["passages"], 1)
                         if any(evaluer.est_pertinent(passage, proof) for proof in proofs)), None)
            ranks[row["config"]].append(rank)
    series = []
    for name in sorted(ranks, key=lambda config: (
        -sum(rank is not None and rank <= 5 for rank in ranks[config]) / len(ranks[config]), config
    ))[:3]:
        values = ranks[name]
        series.append((name, [(k, sum(rank is not None and rank <= k for rank in values) / len(values))
                              for k in (1, 3, 5, 10)]))
    chart("recherche-k.svg", "Rappel selon le nombre de passages retenus", "k (passages)", "Rappel", series)


def from_lora():
    path = RESULTS / "lora_metrics.json"
    values = json.loads(path.read_text()) if path.exists() else {}
    epochs = values.get("history", values.get("epochs_log", values.get("pertes", values.get("courbes", []))))
    if isinstance(epochs, list):
        series = [
            (label, [(row.get("epoch", index), row[key])
                     for index, row in enumerate(epochs, 1) if isinstance(row, dict) and key in row])
            for label, key in (("Entraînement", "train_loss"), ("Validation", "val_loss"))
        ]
        chart("lora.svg", "Perte de la LoRA par époque", "Époque", "Perte moyenne", series)


def fast():
    tables = RESULTS / "tableaux"
    tables.mkdir(parents=True, exist_ok=True)
    (RESULTS / "figures").mkdir(parents=True, exist_ok=True)
    bibliography = "networkx"
    commands = [
        ("ppl", evaluer.cmd_ppl, ("ppl.jsonl",), {"vrai_faux": RESULTS / "vrai_faux.jsonl"}),
        ("format", evaluer.cmd_format, ("format.jsonl",), {"bib": bibliography}),
        ("recherche", evaluer.cmd_recherche, ("recherche.jsonl",), {"questions": DATA / "questions.jsonl"}),
        ("generation", evaluer.cmd_generation, ("generation.jsonl",), {"questions": DATA / "questions.jsonl", "bib": bibliography}),
        ("agent", evaluer.cmd_taches, ("taches.jsonl",), {"taches": DATA / "taches.jsonl", "rejouer": False, "k": 5, "delai": 20}),
        ("defenses", evaluer.cmd_attaques, ("attaques.jsonl",), {"attaques": DATA / "attaques.jsonl"}),
    ]
    for key, command, names, options in commands:
        source = RESULTS / names[0]
        dest = tables / f"{key}.md"
        if not source.exists() and key == "agent":
            source = RESULTS / "evaluation-agent" / "taches.jsonl"
        if not source.exists() or source.stat().st_size == 0:
            dest.unlink(missing_ok=True)
            print(f"{key} : données brutes non disponibles")
            continue
        if key == "ppl" and not options["vrai_faux"].exists():
            options["vrai_faux"] = None
        output = io.StringIO()
        with redirect_stdout(output):
            command(SimpleNamespace(resultats=source, **options))
        prefix = (
            "> Tests de contrôles défensifs sur données fictives. Ces taux ne mesurent pas une compromission du modèle.\n\n"
            if key == "defenses" else ""
        )
        dest.write_text(prefix + output.getvalue(), encoding="utf-8")
        print(dest.relative_to(ROOT))
    from_decoding()
    from_retrieval()
    from_lora()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--rapide", action="store_true")
    modes.add_argument("--complet", action="store_true")
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--autoriser-provisoire", action="store_true")
    parser.add_argument("--cache-modeles", type=Path, help="Cache local avec qwen3, smollm2 et multilingual-e5-small")
    args = parser.parse_args()
    if args.complet:
        full(args.port, args.autoriser_provisoire, args.cache_modeles)
    fast()
    return 0


def full(port, provisional, model_cache):
    if not provisional:
        tasks = evaluer.lire_jsonl(DATA / "taches.jsonl")
        questions = evaluer.lire_jsonl(DATA / "questions.jsonl")
        invalid_task = any(not t.get("verifie_par") or t.get("redaction_personnelle_tests") is not True
                           for t in tasks)
        invalid_question = any(not q.get("verifie_par") or q.get("origine") not in {"humain", "ia_relue"}
                               for q in questions)
        if invalid_task or invalid_question or sum(q["origine"] == "ia_relue" for q in questions) > len(questions) / 4:
            raise SystemExit("Validation humaine manquante. Pour les données pilote, ajouter --autoriser-provisoire.")
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(
        [str(ROOT / "src"), os.environ.get("PYTHONPATH", "")]
    )}
    flag = ["--autoriser-provisoire"] if provisional else []
    port_options = ["--port", str(port)]
    tokenizer_options, smol_options, e5_options = [], [], []
    if model_cache:
        model_cache = model_cache.resolve()
        tokenizer_options = [
            "--tokenizer-qwen", str(model_cache / "qwen3" / "tokenizer.json"),
            "--tokenizer-smollm", str(model_cache / "smollm2" / "tokenizer.json"),
        ]
        smol_options = ["--modele-local", str(model_cache / "smollm2")]
        e5_options = ["--modele-e5", str(model_cache / "multilingual-e5-small")]
    generation = read_rows("generation.jsonl")
    rag_config = next((row["config"][4:].rsplit("_k", 1)[0] for row in generation
                       if row.get("config", "").startswith("rag_")), "rrf_symbole")
    commands = [
        ["-m", "verifdoc.tokenisation", *tokenizer_options],
        ["-m", "verifdoc.perplexite", *smol_options],
        ["-m", "verifdoc.lora_train", *smol_options],
        ["scripts/mesurer_decodage.py", "--mode", "q4", *port_options, *flag],
        ["scripts/mesurer_decodage.py", "--mode", "quant-q4", *port_options, *flag],
        ["scripts/mesurer_decodage.py", "--mode", "quant-q8", *port_options, *flag],
        ["-m", "scripts.banc_recherche", *e5_options],
        ["-m", "scripts.banc_generation", "--rag", rag_config, *port_options],
        ["scripts/evaluer_agent.py", "--executer", *port_options, *flag],
        ["scripts/evaluer_agent.py", "--exporter", "resultats/taches.jsonl", *flag],
        ["scripts/evaluer_controles_securite.py"],
    ]
    for command in commands:
        subprocess.run([sys.executable, *command], cwd=ROOT, env=env, check=True)


if __name__ == "__main__":
    raise SystemExit(main())

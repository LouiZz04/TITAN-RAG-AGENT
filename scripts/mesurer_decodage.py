"""Measure Qwen3 decoding and quantization on the same local NetworkX tasks."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from verifdoc.agent import Ollama
from verifdoc.sandbox import Sandbox, check_solution

Q4 = "qwen3:1.7b-q4_K_M"
Q8 = "qwen3:1.7b-q8_0"
TEMPERATURES = (0.4, 0.0, 0.8, 1.2)
SYSTEM = (
    "Tu écris du Python pour NetworkX 3.7. Utilise seulement les algorithmes "
    "shortest_paths et flow. Renvoie un objet JSON avec les clés reponse, "
    "symboles et code. Mets la fonction complète dans code et garde le reste bref."
)


def sample_memory(client, port):
    with client.http.open(f"http://127.0.0.1:{port}/api/ps", timeout=15) as response:
        models = json.load(response)["models"]
    model = next((model for model in models if model["name"] == client.model), None)
    if model is None:
        raise RuntimeError(f"Modèle absent de la mémoire Ollama : {client.model}")
    return {
        "octets_alloues_ollama": model["size"],
        "octets_vram_ollama": model["size_vram"],
        "digest": model["digest"],
    }


def plan(tasks, mode):
    if mode == "q4":
        return [
            (Q4, temperature, attempt, task)
            for attempt in range(1, 6)
            for task in tasks
            for temperature in TEMPERATURES
        ]
    model = Q4 if mode == "quant-q4" else Q8
    return [(model, 0.4, 1, task) for task in tasks]


def decode_code(content):
    try:
        value = json.loads(content)
    except ValueError:
        return ""
    if isinstance(value, dict) and isinstance(value.get("code"), str):
        return value["code"]
    return ""


def row_key(row):
    return row["modele"], row["temperature"], row["essai"], row["tid"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--taches", type=Path, default=Path("data/taches.jsonl"))
    parser.add_argument("--sortie", type=Path, default=None)
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--mode", choices=("q4", "quant-q4", "quant-q8"), required=True)
    parser.add_argument("--autoriser-provisoire", action="store_true")
    args = parser.parse_args()
    if args.sortie is None:
        args.sortie = Path("resultats/decodage.jsonl" if args.mode == "q4" else "resultats/quantification.jsonl")
    task_bytes = args.taches.read_bytes()
    tasks = [json.loads(line) for line in task_bytes.splitlines() if line.strip()]
    if {task["id"] for task in tasks} != {f"T{i:02d}" for i in range(1, 16)} or len(tasks) != 15:
        parser.error("Le banc attend 15 tâches distinctes T01–T15.")
    if any(not task.get("tests") for task in tasks):
        parser.error("Chaque tâche doit disposer de tests exécutables.")
    provisional = any(
        not task.get("verifie_par") or task.get("redaction_personnelle_tests") is not True
        for task in tasks
    )
    if provisional and not args.autoriser_provisoire:
        parser.error("La validation humaine est incomplète. Utiliser --autoriser-provisoire pour un pilote.")
    digest = hashlib.sha256(task_bytes).hexdigest()
    existing = []
    if args.sortie.exists():
        existing = [json.loads(line) for line in args.sortie.read_text().splitlines() if line.strip()]
    if any(row["empreinte_taches"] != digest or row["provisoire"] != provisional for row in existing):
        parser.error("La sortie existante correspond à un autre jeu de tâches ou statut de validation.")
    completed = {row_key(row) for row in existing}
    if len(completed) != len(existing):
        parser.error("La sortie contient des essais dupliqués.")
    pending = [
        (model, temperature, attempt, task)
        for model, temperature, attempt, task in plan(tasks, args.mode)
        if (model, temperature, attempt, task["id"]) not in completed
    ]
    if not pending:
        print(f"Aucun essai restant pour {args.mode}.")
        return 0

    box = Sandbox()
    probe = box.execute("print(1)")
    if probe["status"] != "ok":
        raise RuntimeError(f"Exécution isolée indisponible : {probe}")
    client = Ollama(model=pending[0][0], port=args.port, num_predict=320)
    client.chat([{"role": "user", "content": "Réponds uniquement OK."}], [])
    actual_digest = sample_memory(client, args.port)["digest"]
    if any(row["modele"] == client.model and row["digest"] != actual_digest for row in existing):
        parser.error("Le modèle en mémoire diffère de celui des essais déjà enregistrés.")
    args.sortie.parent.mkdir(parents=True, exist_ok=True)
    with args.sortie.open("a", encoding="utf-8", buffering=1) as output:
        for index, (model, temperature, attempt, task) in enumerate(pending, 1):
            client.temperature = temperature
            client.seed = attempt
            started = time.monotonic()
            message = client.finalize([
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": task["enonce"]},
            ])
            latency = time.monotonic() - started
            metrics = client.last_metrics
            memory = sample_memory(client, args.port)
            if memory["digest"] != actual_digest:
                raise RuntimeError("Le modèle a changé pendant les mesures.")
            code = decode_code(message.get("content", ""))
            verification = check_solution(box, code, task["tests"]) if code else {
                "status": "no_code", "reussi": False
            }
            if verification["status"] == "unavailable":
                raise RuntimeError(f"Sandbox indisponible : {verification}")
            row = {
                "tid": task["id"], "config": f"{model}_{temperature:.1f}", "essai": attempt,
                "modele": model, "temperature": temperature, "graine": attempt,
                "code": code, "reussi": verification["reussi"], "verification": verification["status"],
                "etapes": 1, "bloque": verification["status"] in {"policy_rejected", "timeout", "output_limit"},
                "latence_s": round(latency, 6), **memory, "metrics": metrics,
                "provisoire": provisional, "empreinte_taches": digest,
            }
            print(json.dumps(row, ensure_ascii=False), file=output)
            if index == 1 or index % 20 == 0 or index == len(pending):
                print(f"{args.mode} · {index}/{len(pending)} essais enregistrés", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

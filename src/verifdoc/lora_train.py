"""Entraînement LoRA de SmolLM2-360M-Instruct et évaluation avant/après (lot 3 / v0.2).

Script clé en main prévu pour la RTX 3070 de Colin (8 Gio VRAM, BF16, lot 1, 256 tokens)
ou Colab/Kaggle gratuit (nécessite `torch`, `transformers`, `peft`).

Les poids/adaptateurs sont enregistrés uniquement dans `.cache/lora_smollm2/` (hors Git).
Les sorties versionnées sont :
- `resultats/format.jsonl` (évaluable par `python evaluer.py format resultats/format.jsonl --bib networkx`)
- `resultats/lora_metrics.json` (paramètres entraînables, pertes par époque, pic VRAM)

Usage (PC de Colin ou Colab) :
    python src/verifdoc/lora_train.py \
        --train data/lora/train.jsonl \
        --test data/lora/test.jsonl \
        --sortie-format resultats/format.jsonl \
        --sortie-metrics resultats/lora_metrics.json
    python evaluer.py format resultats/format.jsonl --bib networkx
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


def lire_jsonl(chemin: Path) -> list[dict]:
    lignes = []
    with open(chemin, encoding="utf-8") as f:
        for l in f:
            l = l.strip()
            if l:
                lignes.append(json.loads(l))
    return lignes


def formater_prompt_inference(tokenizer, messages: list[dict]) -> str:
    entree = [m for m in messages if m["role"] in ("system", "user")]
    if hasattr(tokenizer, "apply_chat_template") and tokenizer.chat_template:
        return tokenizer.apply_chat_template(entree, tokenize=False, add_generation_prompt=True)
    return "\n".join(f"{m['role'].upper()}: {m['content']}" for m in entree) + "\nASSISTANT:"


def formater_exemple_complet(tokenizer, messages: list[dict]) -> str:
    if hasattr(tokenizer, "apply_chat_template") and tokenizer.chat_template:
        return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=False)
    return "\n".join(f"{m['role'].upper()}: {m['content']}" for m in messages)


def generer_format(model, tokenizer, exemples_test: list[dict], config: str, device: str, max_new_tokens: int = 160) -> list[dict]:
    import torch

    model.eval()
    resultats = []
    for idx, ex in enumerate(exemples_test, 1):
        prompt = formater_prompt_inference(tokenizer, ex["messages"])
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512).to(device)
        with torch.no_grad():
            out = model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=tokenizer.eos_token_id,
            )
        gen_ids = out[0][inputs["input_ids"].shape[1] :]
        sortie = tokenizer.decode(gen_ids, skip_special_tokens=True).strip()
        resultats.append({"id": f"F{idx:02d}", "config": config, "sortie": sortie})
    return resultats


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modele", default="HuggingFaceTB/SmolLM2-360M-Instruct")
    ap.add_argument("--train", type=Path, default=Path("data/lora/train.jsonl"))
    ap.add_argument("--test", type=Path, default=Path("data/lora/test.jsonl"))
    ap.add_argument("--sortie-format", type=Path, default=Path("resultats/format.jsonl"))
    ap.add_argument("--sortie-metrics", type=Path, default=Path("resultats/lora_metrics.json"))
    ap.add_argument("--dossier-adapter", type=Path, default=Path(".cache/lora_smollm2"))
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--max-length", type=int, default=256)
    ap.add_argument("--grad-accum", type=int, default=4)
    ap.add_argument("--r", type=int, default=8)
    ap.add_argument("--dry-run", action="store_true", help="Vérifie uniquement les fichiers d'entrée sans PyTorch")
    a = ap.parse_args()

    train_data = lire_jsonl(a.train)
    test_data = lire_jsonl(a.test)
    print(f"Jeux chargés : {len(train_data)} train, {len(test_data)} test.")
    if a.dry_run:
        print("Dry-run OK.")
        return 0

    import torch
    from peft import LoraConfig, get_peft_model
    from torch.utils.data import DataLoader, Dataset
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if device == "cuda" else torch.float32
    print(f"Chargement de {a.modele} sur {device} ({dtype})...")

    tokenizer = AutoTokenizer.from_pretrained(a.modele)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(a.modele, torch_dtype=dtype).to(device)

    # 1. Évaluation AVANT LoRA (modèle de base)
    print("Évaluation du modèle de base sur les exemples de test...")
    res_base = generer_format(model, tokenizer, test_data, "base", device)

    # 2. Préparation LoRA (r=8, alpha=16 sur q_proj/v_proj)
    lora_cfg = LoraConfig(
        r=a.r,
        lora_alpha=a.r * 2,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "v_proj"],
    )
    model = get_peft_model(model, lora_cfg)
    nb_train = sum(p.numel() for p in model.parameters() if p.requires_grad)
    nb_total = sum(p.numel() for p in model.parameters())
    print(f"Paramètres entraînables : {nb_train:,} / {nb_total:,} ({100.0 * nb_train / nb_total:.3f} %)")

    class JsonlSFTDataset(Dataset):
        def __init__(self, items: list[dict]) -> None:
            self.items = items

        def __len__(self) -> int:
            return len(self.items)

        def __getitem__(self, idx: int) -> dict:
            txt = formater_exemple_complet(tokenizer, self.items[idx]["messages"])
            enc = tokenizer(
                txt,
                truncation=True,
                max_length=a.max_length,
                padding="max_length",
                return_tensors="pt",
            )
            ids = enc["input_ids"].squeeze(0)
            mask = enc["attention_mask"].squeeze(0)
            labels = ids.clone()
            labels[mask == 0] = -100
            return {"input_ids": ids, "attention_mask": mask, "labels": labels}

    loader = DataLoader(JsonlSFTDataset(train_data), batch_size=1, shuffle=True)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr)

    t0 = time.time()
    historique_pertes = []
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()

    for ep in range(1, a.epochs + 1):
        model.train()
        opt.zero_grad()
        somme_perte = 0.0
        for step, batch in enumerate(loader, 1):
            batch = {k: v.to(device) for k, v in batch.items()}
            loss = model(**batch).loss / a.grad_accum
            loss.backward()
            somme_perte += float(loss.item()) * a.grad_accum
            if step % a.grad_accum == 0 or step == len(loader):
                opt.step()
                opt.zero_grad()
        perte_moy = somme_perte / max(1, len(loader))
        historique_pertes.append({"epoch": ep, "train_loss": round(perte_moy, 4)})
        print(f"Epoch {ep}/{a.epochs} — train_loss={perte_moy:.4f}")

    duree_s = round(time.time() - t0, 2)
    pic_vram_mio = round(torch.cuda.max_memory_allocated() / (1024**2), 1) if device == "cuda" else 0.0

    # Sauvegarde locale de l'adaptateur hors Git
    a.dossier_adapter.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(a.dossier_adapter)

    # 3. Évaluation APRÈS LoRA sur les mêmes exemples de test
    print("Évaluation du modèle après LoRA sur les mêmes exemples de test...")
    res_lora = generer_format(model, tokenizer, test_data, "lora", device)

    a.sortie_format.parent.mkdir(parents=True, exist_ok=True)
    with open(a.sortie_format, "w", encoding="utf-8") as f:
        for r in res_base + res_lora:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    metrics = {
        "modele": a.modele,
        "device": device,
        "dtype": str(dtype),
        "nb_train_exemples": len(train_data),
        "nb_test_exemples": len(test_data),
        "lora_r": a.r,
        "lora_alpha": a.r * 2,
        "max_length": a.max_length,
        "epochs": a.epochs,
        "lr": a.lr,
        "parametres_entrainables": nb_train,
        "parametres_totaux": nb_total,
        "pourcentage_entrainable": round(100.0 * nb_train / nb_total, 4),
        "pertes": historique_pertes,
        "duree_s": duree_s,
        "pic_vram_mio": pic_vram_mio,
    }
    a.sortie_metrics.parent.mkdir(parents=True, exist_ok=True)
    a.sortie_metrics.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Résultats écrits : {a.sortie_format} et {a.sortie_metrics}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

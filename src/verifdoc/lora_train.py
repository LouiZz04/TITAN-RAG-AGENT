"""Entraînement LoRA de SmolLM2-360M-Instruct et évaluation avant/après (lot 3 / v0.2).

Script prévu pour la RTX 3070 de Colin (8 Gio VRAM, BF16, lot 1 en entraînement)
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
import random
import time
from pathlib import Path

MODELE_SMOLLM = "HuggingFaceTB/SmolLM2-360M-Instruct"
REVISION_SMOLLM = "a10cc1512eabd3dde888204e902eca88bddb4951"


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


def generer_format(
    model, tokenizer, exemples_test: list[dict], config: str, device: str, taille_lot: int = 4
) -> list[dict]:
    import torch

    model.eval()
    resultats = []
    for debut in range(0, len(exemples_test), taille_lot):
        prompts = [
            formater_prompt_inference(tokenizer, ex["messages"])
            for ex in exemples_test[debut : debut + taille_lot]
        ]
        inputs = tokenizer(
            prompts, add_special_tokens=False, padding=True, return_tensors="pt", truncation=True, max_length=512
        ).to(device)
        with torch.no_grad():
            out = model.generate(
                **inputs,
                max_new_tokens=256,
                do_sample=False,
                pad_token_id=tokenizer.pad_token_id,
            )
        gen_ids = out[:, inputs["input_ids"].shape[1] :]
        for idx, sortie in enumerate(tokenizer.batch_decode(gen_ids, skip_special_tokens=True), debut + 1):
            resultats.append({"id": f"F{idx:02d}", "config": config, "sortie": sortie.strip()})
    return resultats


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modele", default=MODELE_SMOLLM)
    ap.add_argument("--modele-local", type=Path, help="Copie locale du modèle indiqué par --modele")
    ap.add_argument("--revision", help="Révision du dépôt de modèles")
    ap.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    ap.add_argument("--train", type=Path, default=Path("data/lora/train.jsonl"))
    ap.add_argument("--test", type=Path, default=Path("data/lora/test.jsonl"))
    ap.add_argument("--sortie-format", type=Path, default=Path("resultats/format.jsonl"))
    ap.add_argument("--sortie-metrics", type=Path, default=Path("resultats/lora_metrics.json"))
    ap.add_argument("--dossier-adapter", type=Path, default=Path(".cache/lora_smollm2"))
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--max-length", type=int, default=448)
    ap.add_argument("--grad-accum", type=int, default=4)
    ap.add_argument("--r", type=int, default=8)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--dry-run", action="store_true", help="Vérifie uniquement les fichiers d'entrée sans PyTorch")
    a = ap.parse_args()
    revision = a.revision or (REVISION_SMOLLM if a.modele == MODELE_SMOLLM else None)

    donnees = lire_jsonl(a.train)
    test_data = lire_jsonl(a.test)
    if not donnees or not test_data or a.epochs < 1 or a.grad_accum < 1:
        ap.error("jeux non vides, nombre d'époques et accumulation strictement positifs requis")
    print(f"Jeux chargés : {len(donnees)} apprentissage/validation, {len(test_data)} test.")
    if a.dry_run:
        print("Dry-run OK.")
        return 0

    import torch
    from peft import LoraConfig, get_peft_model
    from torch.utils.data import DataLoader, Dataset
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.manual_seed(a.seed)
    ordre = list(range(len(donnees)))
    random.Random(a.seed).shuffle(ordre)
    if len(ordre) < 2:
        ap.error("au moins deux exemples sont requis pour séparer apprentissage et validation")
    taille_val = max(1, len(ordre) // 10)
    val_data = [donnees[i] for i in ordre[:taille_val]]
    train_data = [donnees[i] for i in ordre[taille_val:]]

    device = ("cuda" if torch.cuda.is_available() else "cpu") if a.device == "auto" else a.device
    dtype = torch.bfloat16 if device == "cuda" and torch.cuda.is_bf16_supported() else torch.float32
    print(f"Chargement de {a.modele} sur {device} ({dtype})...")

    source = str(a.modele_local) if a.modele_local else a.modele
    tokenizer = AutoTokenizer.from_pretrained(source, revision=revision)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "left"

    model = AutoModelForCausalLM.from_pretrained(source, revision=revision, torch_dtype=dtype).to(device)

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
    dimensions = {}
    for nom, module in model.named_modules():
        projection = nom.rsplit(".", 1)[-1]
        if projection in lora_cfg.target_modules:
            cle = (projection, module.in_features, module.out_features)
            dimensions[cle] = dimensions.get(cle, 0) + 1
    formule = [
        {"projection": projection, "d_in": entrees, "d_out": sorties, "matrices": n,
         "parametres": n * a.r * (entrees + sorties)}
        for (projection, entrees, sorties), n in sorted(dimensions.items())
    ]
    model = get_peft_model(model, lora_cfg)
    nb_train = sum(p.numel() for p in model.parameters() if p.requires_grad)
    nb_total = sum(p.numel() for p in model.parameters())
    nb_formule = sum(ligne["parametres"] for ligne in formule)
    if nb_formule != nb_train:
        raise RuntimeError(f"Le compte LoRA calculé ({nb_formule}) diffère du modèle ({nb_train})")
    print(f"Paramètres entraînables : {nb_train:,} / {nb_total:,} ({100.0 * nb_train / nb_total:.3f} %)")

    class JsonlSFTDataset(Dataset):
        def __init__(self, items: list[dict]) -> None:
            self.items = []
            self.longueurs = []
            for item in items:
                messages = item["messages"]
                texte = formater_exemple_complet(tokenizer, messages)
                prompt = formater_prompt_inference(tokenizer, messages)
                if not texte.startswith(prompt):
                    raise ValueError("Le gabarit d'entraînement ne commence pas par le prompt d'inférence.")
                enc = tokenizer(texte, add_special_tokens=False, return_offsets_mapping=True)
                masque = [fin > len(prompt) for _, fin in enc["offset_mapping"]]
                debut_cible = masque.index(True)
                ids = enc["input_ids"]
                self.longueurs.append(len(ids))
                if len(ids) - debut_cible >= a.max_length:
                    raise ValueError(f"Réponse trop longue pour {a.max_length} tokens.")
                # Garde toute la réponse et au moins un token de son contexte causal.
                debut = max(0, len(ids) - a.max_length)
                ids = torch.tensor(ids[debut:], dtype=torch.long)
                labels = ids.clone()
                labels[:debut_cible - debut] = -100
                self.items.append({"input_ids": ids, "labels": labels})

        def __len__(self) -> int:
            return len(self.items)

        def __getitem__(self, idx: int) -> dict:
            return self.items[idx]

    train_set = JsonlSFTDataset(train_data)
    val_set = JsonlSFTDataset(val_data)
    loader = DataLoader(train_set, batch_size=1, shuffle=True)
    val_loader = DataLoader(val_set, batch_size=1)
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
            perte = model(**batch).loss
            debut_groupe = (step - 1) // a.grad_accum * a.grad_accum
            taille_groupe = min(a.grad_accum, len(loader) - debut_groupe)
            (perte / taille_groupe).backward()
            somme_perte += float(perte.item())
            if step % a.grad_accum == 0 or step == len(loader):
                opt.step()
                opt.zero_grad()
        perte_moy = somme_perte / max(1, len(loader))
        model.eval()
        with torch.no_grad():
            perte_val = sum(
                float(model(**{k: v.to(device) for k, v in batch.items()}).loss.item())
                for batch in val_loader
            ) / len(val_loader)
        historique_pertes.append({"epoch": ep, "train_loss": round(perte_moy, 4), "val_loss": round(perte_val, 4)})
        print(f"Epoch {ep}/{a.epochs} — train_loss={perte_moy:.4f} val_loss={perte_val:.4f}")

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
        "revision": revision,
        "device": device,
        "dtype": str(dtype),
        "nb_train_exemples": len(train_data),
        "nb_corpus_train": len(donnees),
        "nb_val_exemples": len(val_data),
        "nb_test_exemples": len(test_data),
        "seed": a.seed,
        "indices_validation": sorted(ordre[:taille_val]),
        "troncature_contexte_train": sum(n > a.max_length for n in train_set.longueurs),
        "troncature_contexte_val": sum(n > a.max_length for n in val_set.longueurs),
        "lora_r": a.r,
        "lora_alpha": a.r * 2,
        "max_length": a.max_length,
        "epochs": a.epochs,
        "lr": a.lr,
        "parametres_entrainables": nb_train,
        "parametres_formule": formule,
        "parametres_formule_total": nb_formule,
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

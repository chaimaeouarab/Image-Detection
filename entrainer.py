"""Fine-tuning de D-FINE nano sur vos propres objets (fonctionne sur processeur, sans GPU).

    python entrainer.py                    # utilise le dossier donnees/
    python entrainer.py --epoques 40

Le dossier contient images/, labels/ (format YOLO) et classes.txt.
S'il contient images/train et images/val, cette séparation est respectée ;
sinon 20 % des images sont gardées pour la validation.
"""
import argparse
import random
import sys
import time
from pathlib import Path

import numpy as np

from detecteur import DOSSIER, DOSSIER_MODELES, MODELES  # fixe aussi HF_HOME

import torch
from PIL import Image, ImageEnhance, ImageOps
from torchvision.ops import box_iou
from transformers import AutoImageProcessor, DFineForObjectDetection

EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def lister(dossier, partie=""):
    images = sorted(p for p in (dossier / "images" / partie).glob("*") if p.suffix.lower() in EXTENSIONS)
    exemples = []
    for chemin in images:
        label = dossier / "labels" / partie / f"{chemin.stem}.txt"
        lignes = label.read_text().split("\n") if label.exists() else []
        valeurs = [[float(v) for v in ligne.split()[:5]] for ligne in lignes if ligne.strip()]
        exemples.append((chemin, torch.tensor(valeurs, dtype=torch.float32).reshape(-1, 5)))
    return exemples


def separer(dossier, graine): #80 % des images pour apprendre, 20 % pour vérifier
    if (dossier / "images" / "train").exists():
        return lister(dossier, "train"), lister(dossier, "val")
    exemples = lister(dossier)
    random.Random(graine).shuffle(exemples)
    n_val = max(1, round(len(exemples) * 0.2))
    return exemples[n_val:], exemples[:n_val]


def charger(chemin, annotations, augmenter):
    image = ImageOps.exif_transpose(Image.open(chemin)).convert("RGB")
    a = annotations.clone()
    if augmenter:
        if random.random() < 0.5:  # miroir horizontal
            image = ImageOps.mirror(image)
            a[:, 1] = 1 - a[:, 1]
        for effet in (ImageEnhance.Brightness, ImageEnhance.Contrast, ImageEnhance.Color):
            image = effet(image).enhance(random.uniform(0.7, 1.3))
        if random.random() < 0.5:  # dézoom : l'objet apparaît plus petit et ailleurs
            f = random.uniform(1.1, 1.8)
            w, h = image.size
            fond = Image.new("RGB", (int(w * f), int(h * f)), (114, 114, 114))
            dx, dy = random.randint(0, fond.width - w), random.randint(0, fond.height - h)
            fond.paste(image, (dx, dy))
            a[:, 1] = (a[:, 1] * w + dx) / fond.width
            a[:, 2] = (a[:, 2] * h + dy) / fond.height
            a[:, 3] *= w / fond.width
            a[:, 4] *= h / fond.height
            image = fond
    return image, {"class_labels": a[:, 0].long(), "boxes": a[:, 1:]}


def map50(predictions, verites):
    """Précision moyenne (mAP) avec un recouvrement (IoU) d'au moins 0,5, sur 101 points."""
    scores_ap = []
    for classe in {c for _, labels in verites for c in labels.tolist()}:
        lignes, total = [], 0
        for (scores, labels, boites), (vraies, vrais_labels) in zip(predictions, verites):
            cibles = vraies[vrais_labels == classe]
            total += len(cibles)
            garde = labels == classe
            s, b = scores[garde], boites[garde]
            libres = torch.ones(len(cibles), dtype=torch.bool)
            iou = box_iou(b, cibles) if len(b) and len(cibles) else None
            for i in s.argsort(descending=True).tolist():
                trouve = False
                if iou is not None:
                    valeurs = iou[i] * libres
                    j = int(valeurs.argmax())
                    if valeurs[j] >= 0.5:
                        libres[j] = False
                        trouve = True
                lignes.append((s[i].item(), trouve))
        if not lignes:
            scores_ap.append(0.0)
            continue
        lignes.sort(key=lambda l: -l[0])
        vrais = np.cumsum([l[1] for l in lignes])
        rappel, precision = vrais / total, vrais / np.arange(1, len(lignes) + 1)
        scores_ap.append(
            np.mean([precision[rappel >= t].max(initial=0) for t in np.linspace(0, 1, 101)])
        )
    return float(np.mean(scores_ap)) if scores_ap else 0.0


def evaluer(modele, processeur, exemples, taille):
    modele.eval()
    predictions, verites = [], []
    for chemin, annotations in exemples:
        image, cible = charger(chemin, annotations, False)
        entrees = processeur(images=image, return_tensors="pt", size=taille)
        with torch.inference_mode():
            sorties = modele(**entrees)
        r = processeur.post_process_object_detection(sorties, target_sizes=[(1, 1)], threshold=0.01)[0]
        predictions.append((r["scores"], r["labels"], r["boxes"]))
        c, d = cible["boxes"][:, :2], cible["boxes"][:, 2:] / 2
        verites.append((torch.cat([c - d, c + d], 1), cible["class_labels"]))
    return map50(predictions, verites)


def main():
    p = argparse.ArgumentParser(description="Entraîner le modèle sur vos objets")
    p.add_argument("--donnees", type=Path, default=DOSSIER / "donnees")
    p.add_argument("--sortie", type=Path, default=DOSSIER_MODELES / "perso")
    p.add_argument("--epoques", type=int, default=30)
    p.add_argument("--lot", type=int, default=4, help="images par lot (2 si la mémoire manque)")
    p.add_argument("--taille", type=int, default=480, choices=[320, 480, 640])
    p.add_argument("--lr", type=float, default=4e-4)
    p.add_argument("--graine", type=int, default=0)
    args = p.parse_args()

    sys.stdout.reconfigure(errors="replace")  # noms non latins dans une console Windows
    random.seed(args.graine)
    torch.manual_seed(args.graine)

    fichier_classes = args.donnees / "classes.txt"
    if not fichier_classes.exists():
        raise SystemExit("Aucune donnée : annotez d'abord des images dans l'onglet « Mes objets ».")
    classes = fichier_classes.read_text(encoding="utf-8").split("\n")
    classes = [c.strip() for c in classes if c.strip()]
    train, val = separer(args.donnees, args.graine)
    if len(train) < 8:
        raise SystemExit(f"Seulement {len(train)} images d'entraînement. Il en faut au moins 10 au total, "
                         "et plutôt 50 par objet pour un bon résultat.")
    mauvais = [c.name for c, a in train + val if len(a) and int(a[:, 0].max()) >= len(classes)]
    if mauvais:
        raise SystemExit(f"Numéro de classe absent de classes.txt dans : {mauvais[:5]}")

    base = DOSSIER_MODELES / "dfine-nano"
    source = str(base) if (base / "config.json").exists() else MODELES["dfine-nano"]["source"]
    processeur = AutoImageProcessor.from_pretrained(source) #Prend D-FINE nano déjà entraîné
    modele = DFineForObjectDetection.from_pretrained(
        source,
        num_labels=len(classes),
        id2label=dict(enumerate(classes)),
        label2id={c: i for i, c in enumerate(classes)},
        ignore_mismatched_sizes=True,  # la tête de classification est neuve
    )

    # Le CNN sait déjà lire une image : on le gèle, ce qui rend l'entraînement possible sur CPU.
    for nom, parametre in modele.named_parameters():
        if "backbone" in nom: 
            parametre.requires_grad = False  #Gèle le CNN
    # La tête de classification est neuve : elle apprend plus vite que le reste, déjà entraîné.
    tete = [q for n, q in modele.named_parameters() if q.requires_grad and "class_embed" in n]
    reste = [q for n, q in modele.named_parameters() if q.requires_grad and "class_embed" not in n]
    optimiseur = torch.optim.AdamW(
        [{"params": tete, "lr": args.lr * 5}, {"params": reste, "lr": args.lr}], weight_decay=1e-4
    )
    pas_total = args.epoques * -(-len(train) // args.lot)
    planning = torch.optim.lr_scheduler.OneCycleLR(
        optimiseur, max_lr=[args.lr * 5, args.lr], total_steps=pas_total, pct_start=0.1
    )

    taille = {"height": args.taille, "width": args.taille}
    print(f"{len(train)} images d'entraînement, {len(val)} de validation, classes : {', '.join(classes)}")
    meilleur, debut = -1.0, time.time()
    for epoque in range(1, args.epoques + 1):
        modele.train()
        for nom, module in modele.named_modules():
            if nom.endswith("backbone"):
                module.eval()
        random.shuffle(train)
        perte_totale, lots = 0.0, 0
        for i in range(0, len(train), args.lot):
            images, cibles = zip(*(charger(c, a, True) for c, a in train[i : i + args.lot]))
            entrees = processeur(images=list(images), return_tensors="pt", size=taille)
            perte = modele(pixel_values=entrees["pixel_values"], labels=list(cibles)).loss
            optimiseur.zero_grad()
            perte.backward()   #Calcule comment corriger les erreurs
            torch.nn.utils.clip_grad_norm_(tete + reste, 0.1)
            optimiseur.step()  #Corrige les poids
            planning.step()
            perte_totale += perte.item()
            lots += 1
        score = evaluer(modele, processeur, val, taille)
        note = ""
        if score > meilleur:
            meilleur = score
            modele.save_pretrained(args.sortie)
            processeur.save_pretrained(args.sortie)
            note = "  <- meilleur, enregistré"
        reste_min = (time.time() - debut) / epoque * (args.epoques - epoque) / 60
        print(f"époque {epoque:>3}/{args.epoques}  perte {perte_totale / lots:7.3f}  "
              f"mAP50 {score:.3f}  reste ~{reste_min:.0f} min{note}", flush=True)  #Calcule la note
    print(f"\nTerminé. Meilleur mAP50 : {meilleur:.3f}. Modèle enregistré dans {args.sortie}")
    print("Dans l'application, choisissez « Mon modèle ».")


if __name__ == "__main__":
    main()

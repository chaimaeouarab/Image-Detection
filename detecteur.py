"""Cœur du projet : charge un modèle de la famille DETR et détecte les objets d'une image."""
import os
import threading
import time
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
DOSSIER_MODELES = DOSSIER / "modeles"
# Les modèles téléchargés restent dans le dossier du projet (donc sur E:), pas sur C:.
os.environ.setdefault("HF_HOME", str(DOSSIER_MODELES / "cache"))
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

import torch
from transformers import (
    AutoImageProcessor,
    DetrForObjectDetection,
    DetrImageProcessor,
    DFineForObjectDetection,
)

from noms_fr import NOMS_FR

# "taille" : l'utilisateur peut choisir la taille d'entrée (rapidité contre précision).
MODELES = {
    "dfine-nano": {
        "titre": "D-FINE nano (rapide, pour la caméra)",
        "source": "ustc-community/dfine-nano-coco",
        "revision": "main",
        "taille": True,
    },
    "dfine-small": {
        "titre": "D-FINE small (plus précis)",
        "source": "ustc-community/dfine-small-coco",
        "revision": "main",
        "taille": True,
    },
    "detr": {
        "titre": "DETR ResNet-50 (modèle du tutoriel, pour les photos)",
        "source": "facebook/detr-resnet-50",
        "revision": "no_timm",
        "taille": False,
    },
    "perso": {
        "titre": "Mon modèle (entraîné avec mes objets)",
        "source": None,  # créé par entrainer.py dans modeles/perso
        "revision": None,
        "taille": True,
    },
}


def modeles_disponibles():
    """Liste des modèles utilisables ; « perso » n'apparaît qu'après un entraînement."""
    return {
        cle: infos["titre"]
        for cle, infos in MODELES.items()
        if infos["source"] or (DOSSIER_MODELES / cle / "config.json").exists()
    }


class Detecteur:
    def __init__(self, cle):
        if cle not in modeles_disponibles():
            raise ValueError(f"Modèle inconnu ou pas encore entraîné : {cle}")
        infos = MODELES[cle]
        self.cle = cle
        self.taille_reglable = infos["taille"]

        local = DOSSIER_MODELES / cle
        if (local / "config.json").exists():  # copie locale : aucun téléchargement
            source, options = str(local), {}
        else:
            source, options = infos["source"], {"revision": infos["revision"]}

        if cle == "detr":
            self.processeur = DetrImageProcessor.from_pretrained(source, **options)
            self.modele = DetrForObjectDetection.from_pretrained(source, **options)
        else:
            self.processeur = AutoImageProcessor.from_pretrained(source, **options)
            self.modele = DFineForObjectDetection.from_pretrained(source, **options)
        self.modele.eval()
#préparer l'image → la donner au modèle → garder les scores au-dessus du seuil → renvoyer nom, score et rectangle
    def detecter(self, image, seuil=0.5, taille=640):
        """Renvoie (liste d'objets, durée en millisecondes) pour une image PIL en RGB."""
        debut = time.perf_counter()
        options = {}
        if self.taille_reglable:
            options["size"] = {"height": taille, "width": taille}
        entrees = self.processeur(images=image, return_tensors="pt", **options)
        with torch.inference_mode():
            sorties = self.modele(**entrees)
        resultat = self.processeur.post_process_object_detection(
            sorties, target_sizes=[(image.height, image.width)], threshold=seuil
        )[0]

        objets = []
        for score, label, boite in zip(
            resultat["scores"].tolist(), resultat["labels"].tolist(), resultat["boxes"].tolist()
        ):
            nom = self.modele.config.id2label[label]
            x0, y0, x1, y1 = boite
            objets.append(
                {
                    "nom": nom,
                    "nom_fr": NOMS_FR.get(nom, nom),
                    "score": round(score, 3),
                    "boite": [
                        round(max(0, x0), 1),
                        round(max(0, y0), 1),
                        round(min(image.width, x1), 1),
                        round(min(image.height, y1), 1),
                    ],
                }
            )
        objets.sort(key=lambda o: -o["score"])
        return objets, round((time.perf_counter() - debut) * 1000)


_charges = {}
_verrou = threading.Lock()


def obtenir(cle):
    """Charge chaque modèle une seule fois, et recharge « perso » après un nouvel entraînement."""
    fichier = DOSSIER_MODELES / cle / "model.safetensors"
    version = fichier.stat().st_mtime if fichier.exists() else 0
    with _verrou:
        if cle not in _charges or _charges[cle][0] != version:
            _charges[cle] = (version, Detecteur(cle))
        return _charges[cle][1]

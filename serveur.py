#Il reçoit l'image de l'interface, appelle detecteur.py et renvoie la réponse en JSON.
"""Application web locale. Lancer : python serveur.py  puis ouvrir http://127.0.0.1:8000"""
import io
import json
import sys
import threading
import time
import webbrowser

import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image, ImageOps, UnidentifiedImageError

from detecteur import DOSSIER, modeles_disponibles, obtenir

DONNEES = DOSSIER / "donnees"
PORT = 8000
app = FastAPI(title="Détection d'objets")
verrou_calcul = threading.Lock()  # un seul calcul à la fois : le processeur est partagé
verrou_donnees = threading.Lock()


def lire_image(fichier):
    try:
        image = Image.open(io.BytesIO(fichier.file.read()))
        # Les photos de téléphone sont souvent tournées : on applique l'orientation EXIF.
        return ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(400, "Ce fichier n'est pas une image lisible (JPG, PNG ou WebP).")


def lire_classes():
    fichier = DONNEES / "classes.txt"
    return fichier.read_text(encoding="utf-8").splitlines() if fichier.exists() else []


@app.get("/")
def page():
    return FileResponse(DOSSIER / "web" / "index.html")


@app.get("/api/modeles")
def liste_modeles():
    return modeles_disponibles()


@app.post("/api/detecter") #quand il recoit limage de frontend, il lenvoie a ladresse /api/detecter
def detecter(
    image: UploadFile = File(...),
    modele: str = Form("dfine-nano"),
    seuil: float = Form(0.5, ge=0.05, le=0.99),
    taille: int = Form(640),
):
    if taille not in (320, 480, 640):
        raise HTTPException(400, "Taille acceptée : 320, 480 ou 640.")
    if modele not in modeles_disponibles():
        raise HTTPException(400, "Ce modèle n'est pas disponible.")
    photo = lire_image(image) # 1. ouvre l'image reçue
    with verrou_calcul:
        try:
            detecteur = obtenir(modele) # 2. prend le modèle choisi
        except OSError as erreur:
            print(erreur)
            raise HTTPException(
                503, "Le modèle n'a pas pu être téléchargé. Vérifiez la connexion internet."
            )
        objets, duree = detecteur.detecter(photo, seuil, taille) # 3. cherche les objets
    return {"largeur": photo.width, "hauteur": photo.height, "duree_ms": duree, "objets": objets} # 4. renvoie la réponse json


@app.get("/api/donnees")
def resume_donnees():
    classes = lire_classes()
    compte = dict.fromkeys(classes, 0)
    images = 0
    for fichier in (DONNEES / "labels").glob("*.txt"):
        images += 1
        for ligne in fichier.read_text().splitlines():
            compte[classes[int(ligne.split()[0])]] += 1
    return {"images": images, "classes": compte}

#Elle est lancée quand vous cliquez sur « Enregistrer l'image » dans Mes objets
#reçoit la photo, le nom de l'objet et le rectangle ;
#ajoute le nom à la fin de classes.txt s'il est nouveau ;
#enregistre la photo dans donnees\images ;
#enregistre l'annotation dans donnees\labels, avec le même nom de fichier.
@app.post("/api/annoter")  
def annoter(image: UploadFile = File(...), boites: str = Form(...)):  
    """Enregistre une image annotée au format YOLO : classe, centre x, centre y, largeur, hauteur."""
    photo = lire_image(image)
    try:
        propres = []
        for boite in json.loads(boites):
            nom = " ".join(str(boite["nom"]).lower().split())[:40]
            x0, y0, x1, y1 = (min(1.0, max(0.0, float(v))) for v in boite["boite"])
            if not nom or x1 - x0 < 0.005 or y1 - y0 < 0.005:
                raise ValueError
            propres.append((nom, x0, y0, x1, y1))
        if not propres:
            raise ValueError
    except (ValueError, KeyError, TypeError):
        raise HTTPException(400, "Dessinez au moins un rectangle et donnez-lui un nom.")

    with verrou_donnees:
        (DONNEES / "images").mkdir(parents=True, exist_ok=True)
        (DONNEES / "labels").mkdir(parents=True, exist_ok=True)
        classes = lire_classes()
        lignes = []
        for nom, x0, y0, x1, y1 in propres:
            if nom not in classes:
                classes.append(nom)
            lignes.append(
                f"{classes.index(nom)} {(x0 + x1) / 2:.6f} {(y0 + y1) / 2:.6f} "
                f"{x1 - x0:.6f} {y1 - y0:.6f}"
            )
        (DONNEES / "classes.txt").write_text("\n".join(classes) + "\n", encoding="utf-8")
        nom_fichier = str(time.time_ns())
        photo.thumbnail((1280, 1280))
        photo.save(DONNEES / "images" / f"{nom_fichier}.jpg", quality=92)
        (DONNEES / "labels" / f"{nom_fichier}.txt").write_text("\n".join(lignes) + "\n")
    return resume_donnees()


if __name__ == "__main__":
    if "--api" in sys.argv:  # l'interface Next.js ouvre elle-même le navigateur
        print("\n  Serveur Python prêt pour Next.js. Laissez cette fenêtre ouverte.\n")
    else:
        print(f"\n  Ouvrez http://127.0.0.1:{PORT}  (Ctrl+C pour arrêter)\n")
        threading.Timer(1.5, webbrowser.open, [f"http://127.0.0.1:{PORT}"]).start()
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")

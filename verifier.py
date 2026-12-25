"""Vérifie l'installation : télécharge les modèles, teste une photo et mesure la vitesse."""
import io
import sys
import urllib.request

import torch
from PIL import Image

from detecteur import DOSSIER, obtenir

PHOTO = DOSSIER / "exemple_chats.jpg"
URL = "http://images.cocodataset.org/val2017/000000039769.jpg"


def main():
    print(f"Python {sys.version.split()[0]}, PyTorch {torch.__version__}, {torch.get_num_threads()} coeurs")
    if not PHOTO.exists():
        print("Téléchargement de la photo de test...")
        PHOTO.write_bytes(urllib.request.urlopen(URL, timeout=60).read())
    image = Image.open(io.BytesIO(PHOTO.read_bytes())).convert("RGB")
    ok = True
    for cle, taille in (("dfine-nano", 320), ("dfine-nano", 480), ("dfine-nano", 640), ("detr", 640)):
        detecteur = obtenir(cle)
        detecteur.detecter(image, 0.5, taille)  # premier passage : mise en route
        durees = []
        for _ in range(3 if cle == "detr" else 10):
            objets, ms = detecteur.detecter(image, 0.5, taille)
            durees.append(ms)
        ms = sorted(durees)[len(durees) // 2]
        trouve = any(o["nom"] == "cat" for o in objets)
        ok &= trouve
        nom = cle if cle == "detr" else f"{cle} {taille}"
        print(f"{nom:<16} {ms:>5} ms/image  {1000 / ms:5.1f} images/s  "
              f"{'OK' if trouve else 'ERREUR : chat non détecté'}  "
              f"({', '.join(o['nom_fr'] for o in objets)})")
    print("\nTout fonctionne." if ok else "\nUn modèle ne détecte pas correctement.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

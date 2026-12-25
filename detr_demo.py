"""Programme du tutoriel : python detr_demo.py photo.jpg 0.7"""
import sys

import detecteur  # garde les modèles téléchargés dans le dossier du projet
import torch
from PIL import Image, ImageDraw
from transformers import DetrForObjectDetection, DetrImageProcessor

# 1. Lire les arguments
chemin_image = sys.argv[1]
seuil = float(sys.argv[2]) if len(sys.argv) > 2 else 0.9

# 2. Charger le processeur et le modèle (téléchargés la première fois seulement)
processeur = DetrImageProcessor.from_pretrained("facebook/detr-resnet-50", revision="no_timm")
modele = DetrForObjectDetection.from_pretrained("facebook/detr-resnet-50", revision="no_timm")
modele.eval()

# 3. Ouvrir l'image
image = Image.open(chemin_image).convert("RGB")

# 4. Préparer l'image pour le modèle
entrees = processeur(images=image, return_tensors="pt")

# 5. Passer l'image dans le modèle
with torch.no_grad():
    sorties = modele(**entrees)

# 6. Transformer les sorties en résultats lisibles
tailles = torch.tensor([image.size[::-1]])  # (hauteur, largeur)
resultats = processeur.post_process_object_detection(
    sorties, target_sizes=tailles, threshold=seuil
)[0]

# 7. Afficher et dessiner les objets détectés
dessin = ImageDraw.Draw(image)
for score, label, boite in zip(resultats["scores"], resultats["labels"], resultats["boxes"]):
    nom = modele.config.id2label[label.item()]
    boite = [round(v, 1) for v in boite.tolist()]
    print(f"{nom:<15} confiance = {score.item():.3f} boîte = {boite}")
    dessin.rectangle(boite, outline="red", width=3)
    dessin.text((boite[0] + 4, boite[1] + 4), f"{nom} {score.item():.2f}", fill="red")

print(f"\n{len(resultats['scores'])} objet(s) détecté(s) avec un seuil de {seuil}")
image.save("resultat.jpg")
print("Image avec les boîtes : resultat.jpg")

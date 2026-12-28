# Détection d’objets

Projet de Chaimae Ouarab et Fatim Zahrae Bouarafa, encadré par le Pr Ismail Tigani.

Cette application détecte des objets sur une photo ou avec une caméra. Elle affiche leur nom et leur position dans l’image. Elle fonctionne localement sur votre ordinateur, avec le processeur (un GPU n’est pas nécessaire). Une connexion Internet est nécessaire pendant l’installation et au premier téléchargement des modèles.

## Ce que vous pouvez faire

- **Analyser une photo** et enregistrer l’image avec les rectangles de détection.
- **Utiliser une caméra** pour analyser les objets en direct.
- **Choisir un modèle**, régler le seuil de confiance et, pour les modèles D-FINE, choisir la résolution.
- **Créer un jeu d’entraînement** en ajoutant des images et en dessinant les rectangles des objets.
- **Entraîner « Mon modèle »** pour reconnaître les catégories de votre choix.

## Les modèles utilisés

Le projet propose des modèles pré-entraînés sur COCO ainsi qu’un modèle personnalisé :

| Modèle dans l’application | Technologie et origine | À choisir pour… |
|---|---|---|
| **DETR ResNet-50** | DETR avec un réseau ResNet-50 ; modèle `facebook/detr-resnet-50` | Analyser une photo. Il est plus lent sur processeur. C’est le choix initial de la page Photo. |
| **D-FINE nano** | Variante légère de D-FINE ; modèle `ustc-community/dfine-nano-coco` | La caméra et une détection plus rapide. C’est le choix initial de la page Caméra. |
| **D-FINE small** | Variante plus grande de D-FINE ; modèle `ustc-community/dfine-small-coco` | Privilégier la précision, en acceptant une analyse potentiellement plus lente. |
| **Mon modèle** | D-FINE nano ajusté sur les objets de votre jeu de données ; fichiers dans `modeles/perso` | Détecter les catégories personnalisées du modèle entraîné. |

DETR et D-FINE sont des détecteurs de bout en bout : ils prédisent directement les objets et leurs rectangles, au lieu de s’appuyer sur une étape séparée de suppression des rectangles redondants (NMS). D-FINE appartient à la famille des modèles DETR et est conçu pour offrir une détection plus rapide.

Les modèles pré-entraînés savent reconnaître les catégories de COCO. **Mon modèle** est spécialisé : la version fournie reconnaît neuf catégories — calculatrice, stylo, casque audio, lunettes, montre, appareil photo, lampe, porte et voiture — et ne remplace pas les modèles COCO pour les autres objets.

Les fichiers de D-FINE nano, D-FINE small et DETR sont téléchargés automatiquement au besoin et mis en cache dans `modeles/cache`. Les poids de **Mon modèle** sont déjà dans le dépôt. La première utilisation d’un modèle peut donc prendre quelques minutes.

## Réutiliser les modèles dans un autre projet Python

Il n’est pas nécessaire de reprendre l’interface web ou le serveur de ce dépôt : les modèles peuvent être chargés directement avec [Hugging Face Transformers](https://huggingface.co/docs/transformers). Dans l’environnement Python de votre autre projet, installez les bibliothèques nécessaires :

```bash
python -m pip install "torch>=2.6" "transformers>=5.0,<6" pillow
```

### D-FINE nano ou D-FINE small

Le code suivant télécharge D-FINE nano depuis Hugging Face la première fois, ouvre une image et affiche les objets détectés avec leur score et leurs coordonnées en pixels :

```python
from PIL import Image
import torch
from transformers import AutoImageProcessor, DFineForObjectDetection

model_id = "ustc-community/dfine-nano-coco"
processeur = AutoImageProcessor.from_pretrained(model_id)
modele = DFineForObjectDetection.from_pretrained(model_id).eval()

image = Image.open("photo.jpg").convert("RGB")
entrees = processeur(
    images=image,
    return_tensors="pt",
    size={"height": 480, "width": 480},
)

with torch.inference_mode():
    sorties = modele(**entrees)

resultat = processeur.post_process_object_detection(
    sorties,
    target_sizes=[(image.height, image.width)],
    threshold=0.5,
)[0]

for score, etiquette, boite in zip(
    resultat["scores"], resultat["labels"], resultat["boxes"]
):
    nom = modele.config.id2label[etiquette.item()]
    print(nom, round(score.item(), 3), boite.tolist())
```

Pour D-FINE small, remplacez `ustc-community/dfine-nano-coco` par `ustc-community/dfine-small-coco`. La taille `480` peut être remplacée par `320` ou `640` pour choisir le compromis vitesse/précision. `threshold` est le seuil de confiance : le baisser affiche plus de détections, avec un risque accru de faux positifs. Chaque `boite` contient `[x_min, y_min, x_max, y_max]` dans les coordonnées de l’image d’origine.

### DETR ResNet-50

Pour utiliser DETR plutôt que D-FINE, chargez les classes DETR et le modèle correspondant. Gardez ensuite les mêmes étapes d’inférence et de post-traitement, mais n’ajoutez pas l’argument `size` à l’appel du processeur :

```python
from transformers import DetrForObjectDetection, DetrImageProcessor

model_id = "facebook/detr-resnet-50"
processeur = DetrImageProcessor.from_pretrained(model_id, revision="no_timm")
modele = DetrForObjectDetection.from_pretrained(model_id, revision="no_timm").eval()
entrees = processeur(images=image, return_tensors="pt")
```

### Utiliser « Mon modèle »

Pour réutiliser le modèle personnalisé fourni ou un modèle que vous avez entraîné, copiez **tout le dossier** `modeles/perso` dans votre autre projet (ou indiquez son chemin). Le dossier doit contenir au minimum les poids et fichiers de configuration générés par l’entraînement, notamment `model.safetensors`, `config.json` et `preprocessor_config.json`. Chargez-le comme un D-FINE :

```python
from transformers import AutoImageProcessor, DFineForObjectDetection

model_id = "chemin/vers/modeles/perso"
processeur = AutoImageProcessor.from_pretrained(model_id)
modele = DFineForObjectDetection.from_pretrained(model_id).eval()
```

Utilisez ensuite le même code d’inférence D-FINE ci-dessus. Les noms des classes apprises sont disponibles dans `modele.config.id2label`. Le modèle fourni reconnaît les neuf catégories listées plus haut ; un modèle entraîné avec d’autres données aura ses propres catégories et ne reconnaîtra pas automatiquement tous les objets de COCO. L’inférence sur ces modèles se fait sur le processeur par défaut ; pour utiliser un GPU, il faut aussi déplacer le modèle et les entrées sur le même appareil.

Avant de redistribuer les poids ou de les intégrer à un produit, vérifiez les conditions d’utilisation et les licences indiquées sur la page du modèle Hugging Face et celles des données d’entraînement.

### Vitesse et taille d’image

Pour D-FINE, le réglage de la taille d’entrée permet de choisir entre rapidité et précision :

| Taille | Effet attendu |
|---|---|
| 320 pixels | Plus rapide, mais peut manquer des objets petits ou éloignés. |
| 480 pixels | Compromis entre vitesse et précision. |
| 640 pixels | Plus de détails, mais calcul plus long. |

Les mesures consignées pour ce projet sont indicatives : DETR prenait environ 1,3 seconde par image et D-FINE nano environ 10 analyses par seconde à 480 pixels sur un processeur Xeon à 2 cœurs et 2,3 GHz. Les résultats varient selon l’ordinateur.

Sur COCO128, les mAP50 mesurés pour D-FINE nano étaient de 0,41 à 320 pixels, 0,63 à 480 pixels et 0,74 à 640 pixels. Le mAP50 est une mesure de précision qui compte une détection comme correcte si son rectangle recouvre suffisamment celui de l’annotation (au moins 50 %). COCO128 est un petit jeu d’images de COCO : ces résultats servent surtout à comparer les tailles entre elles et ne garantissent pas les mêmes performances sur vos images.

## Installation sous Windows

1. Installez **Python 3.13 (64 bits)** depuis [python.org](https://www.python.org/downloads/). Pendant l’installation, cochez **Add python.exe to PATH**.
2. Récupérez le projet depuis [GitHub](https://github.com/chaimaeouarab/Image-Detection) (clonage Git ou téléchargement ZIP), puis ouvrez le dossier du projet.
3. Double-cliquez sur `1_INSTALLER.bat`. Le script crée l’environnement Python, installe les bibliothèques et vérifie les modèles avec une image de test.

L’installation nécessite Internet et plusieurs minutes. Les premiers téléchargements peuvent prendre du temps et demandent de l’espace disque. Attendez le message **« Installation terminee »** avant de continuer. Si une étape échoue, lisez le message affiché dans la fenêtre.

## Lancer l’application Next.js

L’interface Next.js nécessite [Node.js LTS](https://nodejs.org) (version 20.9 ou plus récente). Le serveur Python fournit l’API utilisée par l’interface ; le script de lancement démarre les deux.

1. Installez Node.js.
2. Double-cliquez sur `5_LANCER_NEXTJS.bat`.
3. Ouvrez [http://127.0.0.1:3000](http://127.0.0.1:3000) si le navigateur ne s’ouvre pas automatiquement.

Gardez ouvertes les fenêtres du serveur Python et de Next.js pendant l’utilisation. Pour arrêter l’application, fermez ces fenêtres.

```text
Navigateur → Next.js (port 3000) → API Python (port 8000) → modèle
```

## Utiliser l’application

### Analyser une photo

1. Ouvrez la page Photo et choisissez une image.
2. Choisissez un modèle dans les réglages. DETR est sélectionné au départ.
3. Attendez l’analyse : les rectangles, les noms et les scores de confiance s’affichent.
4. Réglez le seuil de confiance si nécessaire. Un seuil plus bas affiche davantage de détections, mais peut aussi ajouter des faux positifs.
5. Enregistrez le résultat si vous souhaitez télécharger l’image annotée.

### Analyser avec la caméra

1. Ouvrez la page Caméra et autorisez l’accès à la caméra dans le navigateur.
2. Choisissez un modèle. D-FINE nano est sélectionné au départ.
3. Ajustez le seuil et la taille d’image selon l’équilibre souhaité entre vitesse et précision.
4. Cliquez sur **Arrêter la caméra** pour terminer.

### Annoter des images pour votre modèle

1. Ouvrez **Mes objets**, puis choisissez une image ou prenez-en une avec la caméra.
2. Saisissez le nom d’une catégorie, par exemple `calculatrice`.
3. Dessinez un rectangle autour de chaque objet de cette catégorie dans l’image.
4. Répétez pour les autres catégories présentes, puis enregistrez l’image.

Une annotation correcte doit entourer tous les objets que le modèle doit apprendre à reconnaître. Les images et annotations sont enregistrées localement dans `donnees/`. Elles ne sont pas incluses dans le dépôt.

## Entraîner « Mon modèle »

Vous pouvez compléter vos données avec des images déjà annotées provenant d’Open Images :

1. Double-cliquez sur `4_TELECHARGER_IMAGES.bat` pour télécharger les catégories par défaut.
2. Ajoutez vos propres images annotées dans **Mes objets**. Elles aident le modèle à s’adapter à vos objets et à votre environnement.
3. Double-cliquez sur `3_ENTRAINER.bat` pour lancer l’entraînement.

Le script exige au moins 10 images au total ; il est préférable d’en avoir au moins 50 par catégorie, avec des angles, tailles et arrière-plans variés. L’entraînement peut durer longtemps sur processeur. Le meilleur modèle mesuré sur la partie de validation est enregistré dans `modeles/perso`.

**Attention :** l’entraînement remplace les fichiers de `modeles/perso`. Faites-en une copie avant de lancer un nouvel entraînement si vous souhaitez conserver le modèle actuel.

Le modèle personnalisé fourni a été entraîné sur 442 images et évalué sur 111 images. Son meilleur mAP50 enregistré est de 0,699 (époque 22 sur 30). Le score de validation peut être optimiste et ne prédit pas forcément les résultats sur de nouvelles photos.

## Organisation des fichiers

| Fichier ou dossier | Rôle |
|---|---|
| `detecteur.py` | Chargement des modèles et détection des objets. |
| `serveur.py` | API Python utilisée par l’interface Next.js. |
| `frontend/` | Interface Next.js : pages, composants et appels à l’API. |
| `entrainer.py` | Entraînement de D-FINE nano sur les données annotées. |
| `telecharger_images.py` | Téléchargement d’images annotées depuis Open Images. |
| `verifier.py` | Vérification de l’installation et mesure des temps de détection. |
| `modeles/perso/` | Modèle personnalisé fourni avec le projet. |
| `donnees/` | Images et annotations créées ou téléchargées pour l’entraînement. |

## Références

- Carion et al., [*End-to-End Object Detection with Transformers*](https://arxiv.org/abs/2005.12872), 2020.
- Peng et al., [*D-FINE*](https://arxiv.org/abs/2410.13842), 2024.
- Modèles : [DETR ResNet-50](https://huggingface.co/facebook/detr-resnet-50), [D-FINE nano](https://huggingface.co/ustc-community/dfine-nano-coco) et [D-FINE small](https://huggingface.co/ustc-community/dfine-small-coco).
- Images d’entraînement : [Open Images V7](https://storage.googleapis.com/openimages/web/download_v7.html).
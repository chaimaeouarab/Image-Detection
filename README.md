# Détection d'objets avec DETR

Projet de Chaimae Ouarab et Fatim Zahrae Bouarafa, encadré par Pr. Ismail Tigani.

L'application reconnaît les objets sur une photo ou en direct avec la caméra, affiche leur nom, et peut apprendre de nouveaux objets. Tout fonctionne sur le processeur, sans GPU.

## Installation (une seule fois)

1. Installer [Python 3.13](https://www.python.org/downloads/) (64 bits) en cochant **Add python.exe to PATH**, et [Git](https://git-scm.com/downloads/win).
2. Récupérer le projet dans PowerShell :
   ```
   git clone https://github.com/chaimaeouarab/Image-Detection.git
   ```
3. Dans le dossier `Image-Detection`, double-cliquer sur `1_INSTALLER.bat`. Il installe les bibliothèques, télécharge les modèles, puis teste la détection sur une photo de chats. Il faut une connexion internet et quelques Go libres. La fenêtre peut rester noire plusieurs minutes.

À la fin, le message `Tout fonctionne.` doit s'afficher.

## Utilisation

Double-cliquer sur `2_LANCER.bat`. La page http://127.0.0.1:8000 s'ouvre dans le navigateur.

- **Photo** : choisir une image, les objets sont entourés et nommés.
- **Caméra** : autoriser la caméra et montrer un objet.
- **Mes objets** : ajouter des images d'objets que le modèle ne connaît pas encore.

## Version Next.js

L'interface existe aussi en Next.js, dans le dossier `frontend`. Les modèles et le serveur Python sont les mêmes.

1. Installer [Node.js LTS](https://nodejs.org) (version 20.9 ou plus récente).
2. Double-cliquer sur `5_LANCER_NEXTJS.bat`. La première fois, Next.js s'installe.
3. La page http://127.0.0.1:3000 s'ouvre.

```
Navigateur  ->  Next.js (port 3000)  ->  serveur.py (port 8000)  ->  modèles
```

| Dossier | Contenu |
|---|---|
| `frontend/app` | Les trois pages : Photo, Caméra, Mes objets |
| `frontend/components` | Les éléments réutilisés : menu, réglages, liste |
| `frontend/hooks` | La caméra et la liste des modèles |
| `frontend/lib` | Les appels au serveur Python et le dessin des rectangles |

`2_LANCER.bat` ouvre toujours la première interface, sans Node.js.

## Quels modèles, et pourquoi deux ?

| Modèle | Rôle | Vitesse mesurée* |
|---|---|---|
| DETR ResNet-50 | Photos (modèle du tutoriel) | environ 1,3 s par image |
| D-FINE nano | Caméra | environ 10 analyses par seconde en 480 pixels |

\* Sur un processeur Xeon à 2 cœurs, 2,3 GHz. `verifier.py` donne les chiffres de votre PC.

DETR est trop lent sur processeur pour la vidéo. D-FINE est un modèle plus récent de la même famille : lui aussi utilise un Transformer, des requêtes d'objets et l'appariement hongrois, sans NMS. Il est simplement beaucoup plus léger.

Réglage « Vitesse » de la caméra, mAP50 mesuré avec D-FINE nano sur les 128 images de COCO128 :

| Taille | mAP50 |
|---|---|
| 320 | 0,41 |
| 480 | 0,63 |
| 640 | 0,74 |

COCO128 vient des images d'entraînement de COCO : ces chiffres servent à comparer les tailles entre elles, pas à annoncer la performance générale du modèle.

## Notre modèle

« Mon modèle » (`modeles/perso`) est inclus dans le dépôt. C'est D-FINE nano, adapté par fine-tuning à 9 objets : calculatrice, stylo, casque audio, lunettes, montre, appareil photo, lampe, porte et voiture.

| Mesure | Résultat |
|---|---|
| Images | 442 pour l'entraînement, 111 pour la validation |
| Meilleur mAP50 | 0,699 (époque 22 sur 30) |
| Durée | environ 2 h 20, sans GPU |

Le meilleur modèle est choisi sur les images de validation : le score est donc un peu optimiste. « Mon modèle » reconnaît seulement ces 9 objets, pas les 80 de départ.

## Entraîner sur d'autres objets

Les images d'entraînement ne sont pas dans le dépôt. Pour en obtenir :

1. `4_TELECHARGER_IMAGES.bat` télécharge des images déjà annotées depuis Open Images.
2. L'onglet **Mes objets** permet d'ajouter et d'annoter ses propres photos. Entourer **tous** les objets concernés sur chaque image.
3. `3_ENTRAINER.bat` lance l'entraînement.

**Attention :** un nouvel entraînement remplace `modeles/perso`. Copier ce dossier avant.

## Fichiers

| Fichier | Contenu |
|---|---|
| `detecteur.py` | Chargement des modèles et détection |
| `serveur.py`, `web/index.html` | Application web locale |
| `entrainer.py` | Fine-tuning et calcul du mAP50 |
| `telecharger_images.py` | Téléchargement d'images annotées |
| `verifier.py` | Test de l'installation et mesure de vitesse |
| `detr_demo.py` | Programme du tutoriel, en ligne de commande |

## Références

- Carion et al., *End-to-End Object Detection with Transformers*, 2020 : https://arxiv.org/abs/2005.12872
- Peng et al., *D-FINE*, 2024 : https://arxiv.org/abs/2410.13842
- Images d'entraînement : [Open Images V7](https://storage.googleapis.com/openimages/web/download_v7.html) (photos sous licence Creative Commons Attribution)

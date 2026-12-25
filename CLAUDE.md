# Projet : détection d'objets (DETR)

Projet étudiant de Chaimae Ouarab et Fatim Zahrae Bouarafa. Windows, disque externe E:, **pas de GPU**.
Expliquer simplement ce que tu fais : elles doivent pouvoir présenter le projet à leur professeur.

## Commandes (depuis la racine du projet)
- Installer : `python -m venv venv` puis `venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt`
- Vérifier : `venv\Scripts\python.exe verifier.py` (doit finir par « Tout fonctionne. »)
- Lancer : `venv\Scripts\python.exe serveur.py` puis http://127.0.0.1:8000
- Entraîner : `venv\Scripts\python.exe entrainer.py --epoques 30` (long : lancer en arrière-plan)

## Architecture
- `detecteur.py` : `Detecteur.detecter(image PIL, seuil, taille)`, utilisé partout. Fixe `HF_HOME` dans `modeles/cache`, donc l'importer avant `transformers`.
- Un dossier `modeles/<clé>/` contenant `config.json` est prioritaire sur Hugging Face.
- `serveur.py` : FastAPI. `web/index.html` : toute l'interface, sans dépendance.
- `entrainer.py` : D-FINE nano, backbone gelé, meilleur modèle dans `modeles/perso`.
- `telecharger_images.py` : images annotées Open Images vers `donnees/`.
- `modeles/perso` est versionné dans Git ; `donnees/` ne l'est pas (dépôt public, photos personnelles).
- `donnees/` : format YOLO, `classes.txt` (l'ordre des lignes = numéro de classe, ne jamais le changer).

## Règles
- DETR ResNet-50 pour les photos, D-FINE nano pour la caméra. Ne pas entraîner DETR ResNet-50 sur processeur : trop lent.
- Ne pas remplacer par YOLO : le sujet du projet est DETR.
- Ne jamais supprimer `donnees/` ni `modeles/perso/` sans demander.
- Ne pas inventer de résultats : n'annoncer que des mesures réellement obtenues.
- Interface, commentaires et messages en français.

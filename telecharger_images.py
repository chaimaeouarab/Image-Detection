"""Télécharge des images déjà annotées (Open Images, Google) pour entraîner « Mon modèle ».

    python telecharger_images.py                              # la liste par défaut
    python telecharger_images.py --objets calculatrice stylo  # seulement ces objets
    python telecharger_images.py --nombre 100                 # 100 images par objet
    python telecharger_images.py --liste                      # objets possibles

Les images et leurs rectangles vont dans donnees/, avec celles de l'onglet « Mes objets ».
"""
import argparse
import csv
import io
import itertools
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

DONNEES = Path(__file__).resolve().parent / "donnees"
CLASSES_URL = "https://storage.googleapis.com/openimages/v7/oidv7-class-descriptions-boxable.csv"
BOITES_URL = {
    "validation": "https://storage.googleapis.com/openimages/v5/validation-annotations-bbox.csv",
    "test": "https://storage.googleapis.com/openimages/v5/test-annotations-bbox.csv",
    "train": "https://storage.googleapis.com/openimages/v6/oidv6-train-annotations-bbox.csv",
}
IMAGE_URL = "https://open-images-dataset.s3.amazonaws.com/{partie}/{id}.jpg"

# nom français : nom dans Open Images. Aucun ne fait partie des 80 objets déjà connus.
OBJETS = {
    "calculatrice": "Calculator", "stylo": "Pen", "casque audio": "Headphones",
    "lunettes": "Glasses", "montre": "Watch", "appareil photo": "Camera",
    "lampe": "Lamp", "porte": "Door",
    "lunettes de soleil": "Sunglasses", "règle": "Ruler", "gomme": "Eraser",
    "agrafeuse": "Stapler", "trousse": "Pencil case", "taille-crayon": "Pencil sharpener",
    "ruban adhésif": "Adhesive tape", "enveloppe": "Envelope", "tableau blanc": "Whiteboard",
    "imprimante": "Printer", "écran": "Computer monitor", "tablette": "Tablet computer",
    "microphone": "Microphone", "ventilateur": "Mechanical fan", "interrupteur": "Light switch",
    "poignée de porte": "Door handle", "escalier": "Stairs", "fenêtre": "Window",
    "oreiller": "Pillow", "cadre photo": "Picture frame", "bougie": "Candle",
    "bouilloire": "Kettle", "chapeau": "Hat", "casque": "Helmet", "ceinture": "Belt",
    "écharpe": "Scarf", "collier": "Necklace", "boucles d'oreilles": "Earrings",
    "parfum": "Perfume", "rouge à lèvres": "Lipstick", "pièce de monnaie": "Coin",
    "dé": "Dice", "poupée": "Doll", "marteau": "Hammer", "tournevis": "Screwdriver",
    "perceuse": "Drill (Tool)", "lampe de poche": "Flashlight", "échelle": "Ladder",
    "guitare": "Guitar", "canette": "Tin can", "sac plastique": "Plastic bag",
}
PAR_DEFAUT = list(OBJETS)[:8]


def ouvrir(url):
    demande = urllib.request.Request(url, headers={"User-Agent": "projet-detr"})
    return urllib.request.urlopen(demande, timeout=60)


def choisir_boites(lignes, noms):
    """Garde les rectangles utiles d'une image, ou None si l'image ne convient pas."""
    boites = []
    for l in lignes:
        if l["LabelName"] not in noms:
            continue
        if l["IsGroupOf"] == "1" or l["IsDepiction"] == "1":
            return None  # groupe non détaillé, ou dessin de l'objet
        x0, x1, y0, y1 = (float(l[c]) for c in ("XMin", "XMax", "YMin", "YMax"))
        boites.append((noms[l["LabelName"]], x0, y0, x1, y1))
    # Au moins un objet assez grand, comme devant une caméra (1 % de l'image).
    if not any((x1 - x0) * (y1 - y0) >= 0.01 for _, x0, y0, x1, y1 in boites):
        return None
    return boites


def chercher(noms, nombre, minutes):
    """Lit les annotations au fil de l'eau (sans tout enregistrer) jusqu'à avoir assez d'images."""
    compte = dict.fromkeys(noms.values(), 0)
    trouvees = {}
    fin = time.time() + minutes * 60
    for partie, url in BOITES_URL.items():
        print(f"\nRecherche dans la partie « {partie} »...", flush=True)
        dernier = time.time()
        try:
            with ouvrir(url) as reponse:
                lecteur = csv.DictReader(io.TextIOWrapper(reponse, encoding="utf-8"))
                for identifiant, groupe in itertools.groupby(lecteur, key=lambda l: l["ImageID"]):
                    boites = choisir_boites(groupe, noms)
                    if boites:
                        presents = {b[0] for b in boites}
                        if any(compte[n] < nombre for n in presents):
                            trouvees[identifiant] = (partie, boites)
                            for n in presents:
                                compte[n] += 1
                    if all(v >= nombre for v in compte.values()):
                        return trouvees
                    if time.time() - dernier > 15:
                        dernier = time.time()
                        print("  " + ", ".join(f"{n} {min(v, nombre)}/{nombre}" for n, v in compte.items()), flush=True)
                    if time.time() > fin:
                        print(f"Arrêt après {minutes} minutes : on garde ce qui a été trouvé.")
                        return trouvees
        except OSError as erreur:
            print(f"  Connexion interrompue ({erreur}). On continue avec ce qui a été trouvé.")
    return trouvees


def telecharger(element):
    identifiant, (partie, boites) = element
    for essai in range(3):
        try:
            with ouvrir(IMAGE_URL.format(partie=partie, id=identifiant)) as reponse:
                image = Image.open(io.BytesIO(reponse.read())).convert("RGB")
            image.thumbnail((1024, 1024))
            return identifiant, image, boites
        except OSError:
            time.sleep(essai + 1)
    return identifiant, None, boites


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    p = argparse.ArgumentParser(description="Télécharger des images annotées")
    p.add_argument("--objets", nargs="+", default=PAR_DEFAUT, metavar="NOM")
    p.add_argument("--nombre", type=int, default=60, help="images par objet")
    p.add_argument("--minutes", type=float, default=20, help="durée maximale de la recherche")
    p.add_argument("--liste", action="store_true", help="afficher les objets possibles")
    args = p.parse_args()
    if args.liste:
        print("\n".join(OBJETS))
        return
    objets = list(dict.fromkeys(o.lower().strip() for o in args.objets))
    inconnus = [o for o in objets if o not in OBJETS]
    if inconnus:
        raise SystemExit(f"Objet absent de la liste : {', '.join(inconnus)}. Voir --liste.")

    print("Objets :", ", ".join(objets))
    try:
        with ouvrir(CLASSES_URL) as reponse:
            codes = {l[1]: l[0] for l in csv.reader(io.TextIOWrapper(reponse, encoding="utf-8")) if len(l) >= 2}
    except OSError as erreur:
        raise SystemExit(f"Open Images est inaccessible. Vérifiez internet. ({erreur})")
    absents = [o for o in objets if OBJETS[o] not in codes]
    if absents:
        raise SystemExit(f"Classe introuvable dans Open Images : {', '.join(absents)}")
    noms = {codes[OBJETS[o]]: o for o in objets}

    trouvees = chercher(noms, args.nombre, args.minutes)
    (DONNEES / "images").mkdir(parents=True, exist_ok=True)
    (DONNEES / "labels").mkdir(parents=True, exist_ok=True)
    nouvelles = {i: v for i, v in trouvees.items() if not (DONNEES / "images" / f"oi_{i}.jpg").exists()}
    print(f"\n{len(trouvees)} images trouvées, {len(nouvelles)} à télécharger.")

    fichier = DONNEES / "classes.txt"
    classes = fichier.read_text(encoding="utf-8").splitlines() if fichier.exists() else []
    classes += [o for o in objets if o not in classes]  # l'ordre existant ne change jamais
    fichier.write_text("\n".join(classes) + "\n", encoding="utf-8")

    bilan, echecs = dict.fromkeys(objets, 0), 0
    with ThreadPoolExecutor(8) as groupe:
        for n, (identifiant, image, boites) in enumerate(groupe.map(telecharger, nouvelles.items()), 1):
            if image is None:
                echecs += 1
            else:
                image.save(DONNEES / "images" / f"oi_{identifiant}.jpg", quality=90)
                lignes = [
                    f"{classes.index(nom)} {(x0 + x1) / 2:.6f} {(y0 + y1) / 2:.6f} {x1 - x0:.6f} {y1 - y0:.6f}"
                    for nom, x0, y0, x1, y1 in boites
                ]
                (DONNEES / "labels" / f"oi_{identifiant}.txt").write_text("\n".join(lignes) + "\n")
                for nom in {b[0] for b in boites}:
                    bilan[nom] += 1
            if n % 25 == 0 or n == len(nouvelles):
                print(f"  {n}/{len(nouvelles)} images", flush=True)

    print("\nImages ajoutées par objet :")
    for nom, nb in bilan.items():
        print(f"  {nom:<20} {nb}{'   <- peu : ajoutez vos propres photos' if nb < 30 else ''}")
    if echecs:
        print(f"{echecs} image(s) non téléchargée(s).")
    print("\nEnsuite : ajoutez quelques photos de vos objets dans « Mes objets », puis 3_ENTRAINER.bat")


if __name__ == "__main__":
    main()

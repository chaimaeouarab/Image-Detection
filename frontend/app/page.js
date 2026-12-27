'use client';
import { useEffect, useRef, useState } from 'react';
import ChoixImage from '@/components/ChoixImage';
import Etat from '@/components/Etat';
import Liste from '@/components/Liste';
import Reglages from '@/components/Reglages';
import { useModeles } from '@/hooks/useModeles';
import { detecter } from '@/lib/api';
import { dessinerResultat, pourcent, preparer } from '@/lib/dessin';

export default function PagePhoto() {
  const { modeles, modele, setModele, pret, erreur } = useModeles('detr');
  const [seuil, setSeuil] = useState(0.5);
  const [langue, setLangue] = useState('nom_fr');
  const [photo, setPhoto] = useState(null); // { fichier, url }
  const [resultat, setResultat] = useState(null);
  const [etat, setEtat] = useState({ texte: '' });
  const [survol, setSurvol] = useState(false);
  const imageRef = useRef(null);
  const calqueRef = useRef(null);

  function choisir(fichier) {
    setResultat(null);
    setPhoto({ fichier, url: URL.createObjectURL(fichier) });
  }

  // Libère la mémoire de l'ancienne photo.
  useEffect(() => () => { if (photo) URL.revokeObjectURL(photo.url); }, [photo]);

  // Relance l'analyse quand la photo, le modèle ou le seuil change.
  useEffect(() => {
    if (!photo || !pret) return;
    let annule = false;
    const attente = setTimeout(async () => {
      setEtat({ texte: 'Analyse en cours… La première fois, le modèle se télécharge : cela peut prendre quelques minutes.' });
      try {
        const taille = modele === 'perso' ? 480 : 640; // « Mon modèle » a été entraîné en 480
        const r = await detecter(photo.fichier, { modele, seuil, taille });
        if (annule) return;
        setResultat(r);
        const duree = (r.duree_ms / 1000).toFixed(1).replace('.', ',');
        setEtat({
          texte: r.objets.length
            ? `${r.objets.length} objet(s) en ${duree} s`
            : 'Aucun objet trouvé. Baissez le seuil de confiance.',
        });
      } catch (e) {
        if (!annule) setEtat({ texte: e.message, erreur: true });
      }
    }, 250);
    return () => { annule = true; clearTimeout(attente); };
  }, [photo, modele, seuil, pret]);

  // Dessine les rectangles.
  useEffect(() => {
    if (!calqueRef.current) return;
    if (resultat) dessinerResultat(calqueRef.current, resultat, langue);
    else preparer(calqueRef.current, 1, 1);
  }, [resultat, langue]);

  function enregistrer() {
    const image = imageRef.current;
    const canvas = document.createElement('canvas');
    canvas.width = resultat.largeur;
    canvas.height = resultat.hauteur;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
    ctx.drawImage(calqueRef.current, 0, 0);
    canvas.toBlob((blob) => {
      const lien = document.createElement('a');
      lien.href = URL.createObjectURL(blob);
      lien.download = 'resultat.jpg';
      lien.click();
      setTimeout(() => URL.revokeObjectURL(lien.href), 1000);
    }, 'image/jpeg', 0.92);
  }

  const message = !pret
    ? { texte: erreur || 'Démarrage du serveur Python…', erreur: !!erreur }
    : etat;

  return (
    <>
      <div className={survol ? 'scene survol' : 'scene'}
        onDragOver={(e) => { e.preventDefault(); setSurvol(true); }}
        onDragLeave={() => setSurvol(false)}
        onDrop={(e) => {
          e.preventDefault();
          setSurvol(false);
          if (e.dataTransfer.files[0]) choisir(e.dataTransfer.files[0]);
        }}>
        {photo ? (
          <div className="vue">
            <img ref={imageRef} src={photo.url} alt="Photo analysée"
              onError={() => { setPhoto(null); setEtat({ texte: "Ce fichier n'est pas une image lisible.", erreur: true }); }} />
            <canvas ref={calqueRef} />
          </div>
        ) : (
          <div className="invite">
            <p>Déposez une photo ici, ou choisissez-la sur votre ordinateur.</p>
            <ChoixImage principal onImage={choisir}>Choisir une photo</ChoixImage>
          </div>
        )}
      </div>
      <aside>
        {photo && (
          <div className="actions">
            <ChoixImage onImage={choisir}>Choisir une autre photo</ChoixImage>
            {resultat && <button type="button" onClick={enregistrer}>Enregistrer le résultat</button>}
          </div>
        )}
        <Etat {...message} />
        <Reglages {...{ modeles, modele, setModele, seuil, setSeuil, langue, setLangue }} />
        <Liste titre="Objets détectés" elements={(resultat?.objets ?? []).map((o) => ({ cle: o.nom, nom: o[langue], valeur: pourcent(o.score) }))} />
      </aside>
    </>
  );
}

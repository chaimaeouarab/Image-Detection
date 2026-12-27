'use client';
import { useEffect, useRef, useState } from 'react';
import Etat from '@/components/Etat';
import Liste from '@/components/Liste';
import Reglages from '@/components/Reglages';
import { capturer, useCamera } from '@/hooks/useCamera';
import { useModeles } from '@/hooks/useModeles';
import { detecter } from '@/lib/api';
import { dessinerResultat, pourcent, preparer } from '@/lib/dessin';

export default function PageCamera() {
  const { modeles, modele, setModele, pret, erreur } = useModeles('dfine-nano');
  const [seuil, setSeuil] = useState(0.5);
  const [taille, setTaille] = useState(480);
  const [langue, setLangue] = useState('nom_fr');
  const [objets, setObjets] = useState([]);
  const [etat, setEtat] = useState({ texte: '' });
  const { videoRef, active, ouvrir, fermer } = useCamera();
  const calqueRef = useRef(null);

  // La boucle lit toujours les derniers réglages, sans redémarrer la caméra.
  const reglages = useRef();
  useEffect(() => { reglages.current = { modele, seuil, taille, langue }; }, [modele, seuil, taille, langue]);

  async function demarrer() {
    setEtat({ texte: 'Ouverture de la caméra…' });
    try {
      await ouvrir();
    } catch (e) {
      setEtat({ texte: e.message, erreur: true });
    }
  }

  function arreter() {
    fermer();
    setObjets([]);
    setEtat({ texte: '' });
  }

  // Prend une image, l'envoie, dessine le résultat, puis recommence.
  useEffect(() => {
    if (!active) return;
    let continuer = true;
    const calque = calqueRef.current;
    async function boucle() {
      let moyenne = 0;
      setEtat({ texte: 'Chargement du modèle… La première fois, il se télécharge.' });
      while (continuer) {
        const debut = performance.now();
        try {
          const image = await capturer(videoRef.current, 800, 0.85);
          const resultat = await detecter(image, reglages.current);
          if (!continuer) return;
          const { langue: l } = reglages.current;
          dessinerResultat(calque, resultat, l);
          setObjets(resultat.objets);
          const duree = performance.now() - debut;
          moyenne = moyenne && duree < 2000 ? moyenne * 0.8 + duree * 0.2 : duree;
          setEtat({ texte: `${(1000 / moyenne).toFixed(1).replace('.', ',')} analyses par seconde` });
        } catch (e) {
          if (!continuer) return;
          fermer();
          setObjets([]);
          setEtat({ texte: e.message, erreur: true });
          return;
        }
        await new Promise(requestAnimationFrame);
      }
    }
    boucle();
    return () => { continuer = false; preparer(calque, 1, 1); };
  }, [active, fermer, videoRef]);

  const message = !pret
    ? { texte: erreur || 'Démarrage du serveur Python…', erreur: !!erreur }
    : etat;

  return (
    <>
      <div className="scene">
        {!active && (
          <div className="invite">
            <p>Montrez un objet à la caméra : son nom s&apos;affiche en direct.</p>
            <button type="button" className="principal" disabled={!pret} onClick={demarrer}>Ouvrir la caméra</button>
          </div>
        )}
        <div className="vue" hidden={!active}>
          <video ref={videoRef} playsInline muted />
          <canvas ref={calqueRef} />
        </div>
      </div>
      <aside>
        {active && (
          <div className="actions"><button type="button" onClick={arreter}>Arrêter la caméra</button></div>
        )}
        <Etat {...message} />
        <Reglages {...{ modeles, modele, setModele, seuil, setSeuil, langue, setLangue, taille, setTaille }} />
        <Liste titre="Objets détectés" elements={objets.map((o) => ({ cle: o.nom, nom: o[langue], valeur: pourcent(o.score) }))} />
      </aside>
    </>
  );
}

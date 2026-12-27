'use client';
import { useCallback, useEffect, useRef, useState } from 'react';
import ChoixImage from '@/components/ChoixImage';
import Etat from '@/components/Etat';
import Liste from '@/components/Liste';
import { capturer, useCamera } from '@/hooks/useCamera';
import { useModeles } from '@/hooks/useModeles';
import { annoter, lireDonnees } from '@/lib/api';
import { couleur, dessinerBoite, preparer } from '@/lib/dessin';

const borner = (v) => Math.min(1, Math.max(0, v));

export default function PageObjets() {
  const { pret, erreur } = useModeles('');
  const [donnees, setDonnees] = useState({ images: 0, classes: {} });
  const [photo, setPhoto] = useState(null); // { fichier, url }
  const [dimensions, setDimensions] = useState(null);
  const [nom, setNom] = useState('');
  const [boites, setBoites] = useState([]); // { nom, boite: [x0, y0, x1, y1] } entre 0 et 1
  const [trace, setTrace] = useState(null);
  const [envoi, setEnvoi] = useState(false);
  const [etat, setEtat] = useState({ texte: '' });
  const { videoRef, active, ouvrir, fermer } = useCamera();
  const calqueRef = useRef(null);
  const nomRef = useRef(null);
  const origine = useRef(null);

  useEffect(() => {
    if (pret) lireDonnees().then(setDonnees).catch((e) => setEtat({ texte: e.message, erreur: true }));
  }, [pret]);

  useEffect(() => () => { if (photo) URL.revokeObjectURL(photo.url); }, [photo]);

  const effacer = useCallback(() => {
    setPhoto(null);
    setDimensions(null);
    setBoites([]);
    setTrace(null);
  }, []);

  function choisir(fichier) {
    fermer();
    effacer();
    setPhoto({ fichier, url: URL.createObjectURL(fichier) });
    setEtat({ texte: "Écrivez le nom de l'objet, puis dessinez un rectangle autour." });
  }

  async function ouvrirCamera() {
    effacer();
    setEtat({ texte: 'Ouverture de la caméra…' });
    try {
      if (await ouvrir()) setEtat({ texte: "Cadrez l'objet puis prenez la photo." });
    } catch (e) {
      setEtat({ texte: e.message, erreur: true });
    }
  }

  // Dessine les rectangles déjà faits et celui en cours.
  useEffect(() => {
    if (!dimensions || !calqueRef.current) return;
    const { largeur, hauteur } = dimensions;
    const ctx = preparer(calqueRef.current, largeur, hauteur);
    for (const { nom: n, boite: [x0, y0, x1, y1] } of trace ? [...boites, trace] : boites) {
      dessinerBoite(ctx, [x0 * largeur, y0 * hauteur, x1 * largeur, y1 * hauteur], n, couleur(n));
    }
  }, [boites, trace, dimensions]);

  function position(e) {
    const cadre = calqueRef.current.getBoundingClientRect();
    return [borner((e.clientX - cadre.left) / cadre.width), borner((e.clientY - cadre.top) / cadre.height)];
  }

  function commencer(e) {
    const propre = nom.trim().toLowerCase();
    if (!propre) {
      e.preventDefault();
      setEtat({ texte: "Écrivez d'abord le nom de l'objet.", erreur: true });
      nomRef.current.focus();
      return;
    }
    origine.current = position(e);
    setTrace({ nom: propre, boite: [...origine.current, ...origine.current] });
    e.currentTarget.setPointerCapture(e.pointerId);
  }

  function continuer(e) {
    if (!trace) return;
    const [x, y] = position(e);
    const [a, b] = origine.current;
    setTrace({ ...trace, boite: [Math.min(a, x), Math.min(b, y), Math.max(a, x), Math.max(b, y)] });
  }

  function terminer() {
    if (!trace) return;
    const [x0, y0, x1, y1] = trace.boite;
    if (x1 - x0 > 0.01 && y1 - y0 > 0.01) {
      setBoites([...boites, trace]);
      setEtat({ texte: `${boites.length + 1} rectangle(s). Enregistrez l'image quand tout est entouré.` });
    }
    setTrace(null);
  }

  async function enregistrer() {
    if (!boites.length) {
      setEtat({ texte: 'Dessinez au moins un rectangle.', erreur: true });
      return;
    }
    setEnvoi(true);
    try {
      setDonnees(await annoter(photo.fichier, boites));
      effacer();
      setEtat({ texte: 'Image enregistrée. Ajoutez-en une autre.' });
    } catch (e) {
      setEtat({ texte: e.message, erreur: true });
    } finally {
      setEnvoi(false);
    }
  }

  const message = !pret
    ? { texte: erreur || 'Démarrage du serveur Python…', erreur: !!erreur }
    : etat;

  return (
    <>
      <div className="scene">
        {!photo && !active && (
          <div className="invite">
            <p>Ajoutez des images de vos objets, entourez-les et nommez-les. Elles serviront à entraîner votre modèle.</p>
            <div className="actions">
              <ChoixImage principal onImage={choisir}>Choisir une image</ChoixImage>
              <button type="button" onClick={ouvrirCamera}>Prendre avec la caméra</button>
            </div>
          </div>
        )}
        <div className="vue" hidden={!active}><video ref={videoRef} playsInline muted /></div>
        {photo && (
          <div className="vue dessin">
            <img src={photo.url} alt="Image à annoter" draggable={false}
              onLoad={(e) => setDimensions({ largeur: e.currentTarget.naturalWidth, hauteur: e.currentTarget.naturalHeight })}
              onError={() => { effacer(); setEtat({ texte: "Ce fichier n'est pas une image lisible.", erreur: true }); }} />
            <canvas ref={calqueRef} onPointerDown={commencer} onPointerMove={continuer}
              onPointerUp={terminer} onPointerCancel={() => setTrace(null)} />
          </div>
        )}
      </div>
      <aside>
        {active && (
          <div className="actions">
            <button type="button" className="principal"
              onClick={async () => choisir(await capturer(videoRef.current, 1280, 0.92))}>Prendre la photo</button>
            <button type="button" onClick={() => { fermer(); setEtat({ texte: '' }); }}>Arrêter la caméra</button>
          </div>
        )}
        {photo && (
          <div className="actions">
            <ChoixImage onImage={choisir}>Choisir une autre image</ChoixImage>
            <button type="button" onClick={ouvrirCamera}>Prendre avec la caméra</button>
          </div>
        )}
        <Etat {...message} />
        {photo && (
          <div className="reglages">
            <label>
              Nom de l&apos;objet
              <input ref={nomRef} type="text" maxLength={40} list="noms-connus" value={nom}
                placeholder="ex. : calculatrice" onChange={(e) => setNom(e.target.value)} />
            </label>
            <datalist id="noms-connus">{Object.keys(donnees.classes).map((n) => <option key={n} value={n} />)}</datalist>
            <div className="actions">
              <button type="button" disabled={!boites.length} onClick={() => setBoites(boites.slice(0, -1))}>Effacer le dernier rectangle</button>
              <button type="button" className="principal" disabled={envoi || !pret} onClick={enregistrer}>Enregistrer l&apos;image</button>
            </div>
          </div>
        )}
        <Liste titre={`Images enregistrées : ${donnees.images}`}
          elements={Object.entries(donnees.classes).map(([n, v]) => ({ cle: n, nom: n, valeur: `${v} exemple(s)` }))} />
      </aside>
    </>
  );
}

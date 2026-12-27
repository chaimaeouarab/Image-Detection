'use client';
import { useRef } from 'react';

/** Bouton qui ouvre le choix d'un fichier image. */
export default function ChoixImage({ children, principal, onImage }) {
  const champ = useRef(null);
  return (
    <>
      <button type="button" className={principal ? 'principal' : undefined} onClick={() => champ.current.click()}>
        {children}
      </button>
      <input ref={champ} type="file" accept="image/*" hidden
        onChange={(e) => {
          if (e.target.files[0]) onImage(e.target.files[0]);
          e.target.value = '';
        }} />
    </>
  );
}

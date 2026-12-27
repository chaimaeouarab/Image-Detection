'use client';
import { useEffect, useState } from 'react';
import { listerModeles, ServeurAbsent } from '@/lib/api';

/** Charge la liste des modèles ; réessaie tant que le serveur Python démarre. */
export function useModeles(parDefaut) {
  const [modeles, setModeles] = useState(null);
  const [erreur, setErreur] = useState('');

  useEffect(() => {
    let actif = true;
    let minuterie;
    async function charger() {
      try {
        const liste = await listerModeles();
        if (!actif) return;
        setModeles(liste);
        setErreur('');
      } catch (e) {
        if (!actif) return;
        setErreur(e instanceof ServeurAbsent ? '' : e.message);
        minuterie = setTimeout(charger, 2000);
      }
    }
    charger();
    return () => {
      actif = false;
      clearTimeout(minuterie);
    };
  }, []);

  const [modele, setModele] = useState(parDefaut);
  return { modeles, modele, setModele, pret: modeles !== null, erreur };
}

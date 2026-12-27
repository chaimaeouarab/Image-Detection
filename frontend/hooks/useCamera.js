'use client';
import { useCallback, useEffect, useRef, useState } from 'react';

const MESSAGES = {
  NotAllowedError: "Accès refusé. Autorisez la caméra dans la barre d'adresse du navigateur.",
  NotFoundError: 'Aucune caméra trouvée.',
};

/** Ouvre et ferme la webcam. La caméra s'éteint aussi quand on quitte la page. */
export function useCamera() {
  const videoRef = useRef(null);
  const fluxRef = useRef(null);
  const essaiRef = useRef(0);
  const [active, setActive] = useState(false);

  const fermer = useCallback(() => {
    essaiRef.current += 1;
    fluxRef.current?.getTracks().forEach((piste) => piste.stop());
    fluxRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    setActive(false);
  }, []);

  const ouvrir = useCallback(async () => {
    fermer();
    const essai = essaiRef.current;
    try {
      const flux = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 } },
      });
      if (essai !== essaiRef.current) {
        flux.getTracks().forEach((piste) => piste.stop());
        return false;
      }
      fluxRef.current = flux;
      videoRef.current.srcObject = flux;
      await videoRef.current.play();
      if (essai !== essaiRef.current) return false;
      setActive(true);
      return true;
    } catch (e) {
      if (essai !== essaiRef.current) return false;
      fermer();
      throw new Error(MESSAGES[e.name] || 'La caméra est peut-être utilisée par un autre programme.');
    }
  }, [fermer]);

  useEffect(() => fermer, [fermer]);
  return { videoRef, active, ouvrir, fermer };
}

/** Copie l'image actuelle de la vidéo dans un fichier JPEG. */
export function capturer(video, largeurMax, qualite) {
  const echelle = Math.min(1, largeurMax / video.videoWidth);
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(video.videoWidth * echelle);
  canvas.height = Math.round(video.videoHeight * echelle);
  canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
  return new Promise((resoudre) => canvas.toBlob(resoudre, 'image/jpeg', qualite));
}

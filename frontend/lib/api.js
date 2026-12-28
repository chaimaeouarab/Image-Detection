//envoie les images à Python
// Toutes les communications avec le serveur Python passent par ce fichier.
export class ServeurAbsent extends Error {}

async function appel(url, corps) {
  let reponse;
  try {
    reponse = await fetch(url, corps ? { method: 'POST', body: corps } : { cache: 'no-store' });
  } catch {
    throw new ServeurAbsent("L'application ne répond plus. Relancez 5_LANCER_NEXTJS.bat.");
  }
  const json = await reponse.json().catch(() => null);
  if (json === null) {
    // Next.js répond, mais pas le serveur Python.
    throw new ServeurAbsent('Le serveur Python ne répond pas. Regardez sa fenêtre.');
  }
  if (!reponse.ok) {
    throw new Error(typeof json.detail === 'string' ? json.detail : "Erreur pendant l'analyse.");
  }
  return json;
}

export const listerModeles = () => appel('/api/modeles');
export const lireDonnees = () => appel('/api/donnees');

export function detecter(image, { modele, seuil, taille }) {
  const formulaire = new FormData();
  formulaire.append('image', image, 'image.jpg');
  formulaire.append('modele', modele);
  formulaire.append('seuil', seuil);
  formulaire.append('taille', taille);
  return appel('/api/detecter', formulaire);
}

export function annoter(image, boites) {
  const formulaire = new FormData();
  formulaire.append('image', image, 'image.jpg');
  formulaire.append('boites', JSON.stringify(boites));
  return appel('/api/annoter', formulaire);
}

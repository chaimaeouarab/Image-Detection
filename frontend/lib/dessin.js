// Dessin des rectangles et des noms sur le canvas placé au-dessus de l'image.

/** Donne toujours la même couleur au même objet. */
export function couleur(nom) {
  let h = 0;
  for (const lettre of nom) h = (h * 31 + lettre.codePointAt(0)) % 360;
  return `hsl(${h} 75% 38%)`;
}

export const pourcent = (score) => `${Math.round(score * 100)} %`;

export function preparer(canvas, largeur, hauteur) {
  if (canvas.width !== largeur || canvas.height !== hauteur) {
    canvas.width = largeur;
    canvas.height = hauteur;
  }
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, largeur, hauteur);
  return ctx;
}

export function dessinerBoite(ctx, [x0, y0, x1, y1], texte, teinte) {
  const largeurImage = ctx.canvas.width;
  const echelle = largeurImage / 900;
  ctx.lineWidth = Math.max(2, 3 * echelle);
  ctx.strokeStyle = teinte;
  ctx.strokeRect(x0, y0, x1 - x0, y1 - y0);

  const police = Math.max(13, 17 * echelle);
  ctx.font = `600 ${police}px "Segoe UI", system-ui, sans-serif`;
  const largeur = ctx.measureText(texte).width + police * 0.7;
  const hauteur = police * 1.45;
  const x = Math.max(0, Math.min(x0, largeurImage - largeur));
  const y = y0 >= hauteur ? y0 - hauteur : y0;
  ctx.fillStyle = teinte;
  ctx.fillRect(x, y, largeur, hauteur);
  ctx.fillStyle = '#fff';
  ctx.textBaseline = 'middle';
  ctx.fillText(texte, x + police * 0.35, y + hauteur / 2);
}

export function dessinerResultat(canvas, resultat, langue) {
  const ctx = preparer(canvas, resultat.largeur, resultat.hauteur);
  // Les objets les plus sûrs sont dessinés en dernier, donc au-dessus.
  for (const objet of [...resultat.objets].reverse()) {
    dessinerBoite(ctx, objet.boite, `${objet[langue]} ${pourcent(objet.score)}`, couleur(objet.nom));
  }
}

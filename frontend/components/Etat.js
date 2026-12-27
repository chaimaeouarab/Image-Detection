export default function Etat({ texte, erreur }) {
  return <p className={erreur ? 'etat erreur' : 'etat'} role="status">{texte}</p>;
}

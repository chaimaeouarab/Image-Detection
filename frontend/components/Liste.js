import { couleur } from '@/lib/dessin';

/** elements : tableau de { cle, nom, valeur } */
export default function Liste({ titre, elements }) {
  return (
    <section>
      <h2>{titre}</h2>
      <ul>
        {elements.map(({ cle, nom, valeur }, i) => (
          <li key={i}>
            <span className="puce" style={{ background: couleur(cle) }} />
            <span>{nom}</span>
            <span className="valeur">{valeur}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

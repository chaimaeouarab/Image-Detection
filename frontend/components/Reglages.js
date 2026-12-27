'use client';

export default function Reglages({ modeles, modele, setModele, seuil, setSeuil, langue, setLangue, taille, setTaille }) {
  return (
    <div className="reglages">
      <label>
        Modèle
        <select value={modele} disabled={!modeles} onChange={(e) => setModele(e.target.value)}>
          {modeles ? (
            Object.entries(modeles).map(([cle, titre]) => <option key={cle} value={cle}>{titre}</option>)
          ) : (
            <option value={modele}>Chargement…</option>
          )}
        </select>
      </label>
      {setTaille && modele !== 'detr' && (
        <label>
          Vitesse
          <select value={taille} onChange={(e) => setTaille(Number(e.target.value))}>
            <option value={320}>Rapide (320 pixels)</option>
            <option value={480}>Équilibré (480 pixels)</option>
            <option value={640}>Précis (640 pixels)</option>
          </select>
        </label>
      )}
      <label>
        Seuil de confiance : <b>{Math.round(seuil * 100)} %</b>
        <input type="range" min="0.1" max="0.95" step="0.05" value={seuil}
          onChange={(e) => setSeuil(Number(e.target.value))} />
      </label>
      <label>
        Langue des noms
        <select value={langue} onChange={(e) => setLangue(e.target.value)}>
          <option value="nom_fr">Français</option>
          <option value="nom">Anglais</option>
        </select>
      </label>
    </div>
  );
}

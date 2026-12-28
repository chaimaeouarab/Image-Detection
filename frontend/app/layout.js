//le titre et le menu, communs à toutes les pages
import Navigation from '@/components/Navigation';
import './globals.css';

export const metadata = {
  title: "Détection d'objets",
  description: 'Détection d’objets sur photo et en direct avec DETR et D-FINE',
};

export default function Layout({ children }) {
  return (
    <html lang="fr">
      <body>
        <header>
          <h1>Détection d&apos;objets</h1>
          <Navigation />
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}

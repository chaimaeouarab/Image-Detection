'use client';
import Link from 'next/link';
import { usePathname } from 'next/navigation';

const PAGES = [
  ['/', 'Photo'],
  ['/camera', 'Caméra'],
  ['/objets', 'Mes objets'],
];

export default function Navigation() {
  const chemin = usePathname();
  return (
    <nav aria-label="Pages">
      {PAGES.map(([adresse, titre]) => (
        <Link key={adresse} href={adresse} aria-current={chemin === adresse ? 'page' : undefined}>
          {titre}
        </Link>
      ))}
    </nav>
  );
}

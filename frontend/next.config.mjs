import path from 'node:path';
import { fileURLToPath } from 'node:url';

const API = process.env.API_PYTHON || 'http://127.0.0.1:8000';

/** @type {import('next').NextConfig} */
export default {
  turbopack: { root: path.dirname(fileURLToPath(import.meta.url)) },
  // Les adresses /api/... sont transmises au serveur Python, qui fait tourner les modèles.
  async rewrites() {
    return [{ source: '/api/:chemin*', destination: `${API}/api/:chemin*` }];
  },
  // Le premier téléchargement d'un modèle peut durer plusieurs minutes.
  experimental: { proxyTimeout: 15 * 60 * 1000 },
};

// Permite `node --test` importar os .ts do projeto sem extensão (Node 22.18+/24 já remove os tipos sozinho).
import { register } from 'node:module';
register('./resolve-ts.mjs', import.meta.url);

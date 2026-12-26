// Hand-written (express-map slice 4, C77): route and middleware registration on a
// made app, a made router, `.route(…)` and an annotated router (C43); a `get` on an
// object that is no Express app is no point.
import express, { Router } from 'express';

const app = express();
const router = express.Router();

// ruleid: poi-javascript-ext-express-entrypoint-http-handler--express-Application-use
app.use((req, res, next) => next());
// ruleid: poi-javascript-ext-express-entrypoint-http-handler--express-Application-get
app.get('/', (req, res) => res.end('ok'));
// ruleid: poi-javascript-ext-express-entrypoint-http-handler--express-IRouter-post
router.post('/p', (req, res) => res.end());
// ruleid: poi-javascript-ext-express-entrypoint-http-handler--express-IRouter-use
router.use('/x', (req, res, next) => next());
// ruleid: poi-javascript-ext-express-entrypoint-http-handler--express-IRoute-get
router.route('/r').get((req, res) => res.end());

export function mount(r: Router) {
  // ruleid: poi-javascript-ext-express-entrypoint-http-handler--express-IRouter-get
  r.get('/t', (req, res) => res.end());
}

const settings = new Map<string, string>();
// ok: poi-javascript-ext-express-entrypoint-http-handler--express-IRouter-get
settings.get('title');

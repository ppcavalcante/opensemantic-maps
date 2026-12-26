// Hand-written (express-map slice 4, C77): the seed map's Request sources on the
// shapes the map claims (C43): a handler written inline in a route call on an app or
// router the file makes, a parameter annotated with an Express type, `.route(…)` on
// a made router. And on two it does not claim: a route call on an unannotated
// parameter (verdaccio search.ts:5's shape) and a handler a project wrapper takes.
// headers carries its Node parent's two labels (C19, C67).
import express, { Request, Router } from 'express';
import type { Response } from 'express';

const app = express();
const router = express.Router();

app.get('/item/:id', (req, res) => {
  // ruleid: poi-javascript-ext-express-source-http-request--express-Request-params
  const id = req.params.id;
  // ruleid: poi-javascript-ext-express-source-http-request--express-Request-query
  const q = req.query.q;
  res.end(`${id}${q}`);
});

router.post('/upload', function (req, res, next) {
  // ruleid: poi-javascript-ext-express-source-http-request--express-Request-body
  const b = req.body;
  // ruleid: poi-javascript-ext-express-source-http-request--express-Request-headers, poi-javascript-ext-express-source-network--express-Request-headers
  const h = req.headers['content-type'];
  next(b ? h : undefined);
});

router.route('/r').get((req, res) => {
  // ruleid: poi-javascript-ext-express-source-http-request--express-Request-url
  const u = req.url;
  res.end(u);
});

export function typed(req: Request, res: Response) {
  // ruleid: poi-javascript-ext-express-source-http-request--express-Request-method
  const m = req.method;
  // ruleid: poi-javascript-ext-express-source-http-request--express-Request-body
  return res.end(m + req.body);
}

export function onRouter(r: Router) {
  r.get('/t', (req, res) => {
    // ruleid: poi-javascript-ext-express-source-http-request--express-Request-query
    res.end(req.query.x);
  });
}

// not claimed: no point
export function untyped(r: any) {
  r.get('/u', (req: any, res: any) => {
    // ok: poi-javascript-ext-express-source-http-request--express-Request-body
    res.end(req.body);
  });
}

declare function wrap(h: (req: any) => void): void;
wrap((req) => {
  // ok: poi-javascript-ext-express-source-http-request--express-Request-query
  return req.query;
});

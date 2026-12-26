// Hand-written (express-map slice 4, C77): setHeader, an inherited row whose labels
// are its Node parent's (http.ServerResponse.setHeader, config/header; C19, C67),
// on an inline handler of a made app and on an annotated response; a header the
// program sets on its own outbound request is no Express point.
import express from 'express';
import type { Response } from 'express';
import * as http from 'http';

const app = express();
app.get('/cors', (req, res) => {
  // ruleid: poi-javascript-ext-express-config-header--express-Response-setHeader
  res.setHeader('Access-Control-Allow-Origin', String(req.headers.origin));
  res.end();
});

export function noCache(res: Response) {
  // ruleid: poi-javascript-ext-express-config-header--express-Response-setHeader
  res.setHeader('Cache-Control', 'no-store');
}

export function outbound() {
  const r = http.request('http://h/');
  // ok: poi-javascript-ext-express-config-header--express-Response-setHeader
  r.setHeader('x-a', '1');
}

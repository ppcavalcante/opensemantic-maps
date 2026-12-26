// Hand-written (express-map slice 4, C77): the seed map's Response sinks and the
// module's own sinks on the shapes the map claims (C43): inline handlers on a made
// app or router, an annotated parameter, a chain on a claimed response
// (`res.status(…).send(…)`), and calls on the module itself. A response the map does
// not claim (an unannotated parameter's route call) gets no point.
import express, { Router } from 'express';
import type { Request, Response } from 'express';
import * as path from 'path';

const app = express();
// ruleid: poi-javascript-ext-express-sink-deserialize--express-json
app.use(express.json());
// ruleid: poi-javascript-ext-express-sink-deserialize--express-urlencoded
app.use(express.urlencoded({ extended: true }));
// ruleid: poi-javascript-ext-express-sink-file-read--express-static
app.use('/assets', express.static(path.join(__dirname, 'public')));

app.get('/hello', (req, res) => {
  // ruleid: poi-javascript-ext-express-sink-html-render--express-Response-send
  res.send(`<p>${req.query.name}</p>`);
});

app.get('/go', (req, res) => {
  // ruleid: poi-javascript-ext-express-sink-redirect--express-Response-redirect
  res.redirect(302, String(req.query.to));
});

export function download(req: Request, res: Response) {
  // ruleid: poi-javascript-ext-express-sink-file-read--express-Response-sendFile
  res.sendFile(String(req.params.file), { root: '/srv' });
}

export function failed(r: Router) {
  r.get('/e', (req, res) => {
    // ruleid: poi-javascript-ext-express-sink-html-render--express-Response-send
    res.status(500).send('error: ' + req.url);
  });
  r.get('/raw', (req, res) => {
    // ruleid: poi-javascript-ext-express-sink-html-render--express-Response-end
    res.end(req.body);
  });
}

// not claimed: no point
export function untyped(r: any) {
  r.get('/u', (req: any, res: any) => {
    // ok: poi-javascript-ext-express-sink-html-render--express-Response-send
    res.send(req.body);
  });
}

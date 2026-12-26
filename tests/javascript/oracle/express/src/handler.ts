import express, { Request, Response } from 'express';

const app = express();
function h(req: Request, res: Response) {
  req.url;
  req.headers;
  res.end();
  req.on('data', (c) => c);
  req.body;
  res.json({ ok: true });
}
app.get('/', h);

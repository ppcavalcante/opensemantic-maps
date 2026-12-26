// express-map slice 3, E19: parameters annotated with an Express type (C31, C35, C37)
import express, { Request, Response as Res } from 'express';
import type { Request as Rq } from 'express';
import * as core from 'express-serve-static-core';
type U = { user: string };

function h(req: Request<{ id: string }>, res: express.Response) {
  res.json(req.body);
}
function g(req: Rq, res: Res<any>) {
  res.json(req.headers);
}
function i(req: Request & U, res: U & Res) {
  res.json(req.body);
}
function j(req: core.Request, res: core.Response<any>) {
  res.json(req.body);
}
function k(req: Rq<{}, any> & U, res: U & express.Response) {
  const b = req.body;
  res.json(b);
}
function notExpress(req: Request & U & U, res: { json(x: any): void }) {
  res.json(req.body);
}

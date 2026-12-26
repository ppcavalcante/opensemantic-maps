import * as express from 'express';
import type { Request as Req, Response } from 'express';

export function typed(req: Req, res: express.Response) { req.body; res.json(1); }
export function inter(req: Req & { u: string }) { req.body; }
export function chain(res: Response) { res.status(200).json(1); }
export function node(req: Req) { return req.url; }

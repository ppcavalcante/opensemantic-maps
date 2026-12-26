import { Request } from 'express';

function wrap(h: (req: Request) => void) { return h; }
wrap((req) => { req.body; });
export function destr(req: Request) { const { body } = req; return body; }

import { Request } from 'express';

type AliasReq = Request & { user: string };
export function alias(req: AliasReq) { req.body; }

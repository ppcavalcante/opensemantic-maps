import type { Request } from 'express';

export type Req = Request;
export function inner(req: Request) {
  return req.params;
}

import { Request } from 'express';

export function legacy(req: Request) {
  return req.param('id');
}

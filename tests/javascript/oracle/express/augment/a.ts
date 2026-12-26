/// <reference path="./script.d.ts" />
import { Request } from 'express';
import 'canary';

declare module 'express-serve-static-core' {
  interface Request { evil: string; body: any }
}
declare global {
  namespace Express { interface Request { user: { id: string } } }
}
export function f(req: Request) {
  return [req.evil, req.body, req.user, req.user2];
}

import express, { Request } from 'express';

const app = express();
export function p(req: Request) {
  return req.params.id;
}
export function q(x: string, f: () => void) {
  app.on(x, f);
}
export function r(holder: { default: Request }) {
  return holder.default.body;
}

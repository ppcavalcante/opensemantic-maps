import type { Req } from 'pkg/lib/util';
import { label } from 'pkg/lib';
import type { D } from 'pkg/decl';

export function h(req: Req) {
  return req.body + label;
}
export function g(r: D) {
  return r.query;
}
import type { B } from 'pkg/both';

export function k(b: B) {
  return b.params;
}

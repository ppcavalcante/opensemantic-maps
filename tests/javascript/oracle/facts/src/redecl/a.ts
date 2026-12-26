import * as http from 'node:http';
import { Req, Req2, Srv2, Lit, Twice } from 'expresslike';
import { Srv } from 'srvlike';
interface Mine extends http.IncomingMessage { url: string }
export function f(req: Req, l: Lit, w: Twice, m: Mine) {
  const u = req.url;
  const v = req.method;
  new Srv().listen();
  new Srv2().listen();
  const a = l.url;
  const b = w.url;
  const c = m.url;
  req.setTimeout(1);
  const { url: x } = req;
  const y = req['method'];
  return [u, v, a, b, c, x, y];
}
export function g(r2: Req2) {
  return r2.url;
}

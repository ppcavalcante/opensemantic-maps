// Hand-written (js-map slice 14, C122, C128 (1)): http.IncomingMessage.headers
// reaches a request a server or a client callback is handed, not a fetch
// Response or a request-options object in a file that imports http
// (slice-13.md: pm2 lib/API/pm2-plus/auth-strategies/CliAuth.js:230, :249,
// :256; verdaccio packages/core/url/src/index.ts:125, :126, :135). An express
// handler's req.headers is the accepted loss of C128 (1): its Request is
// express's type, which the per-project overlay reaches, not the map
import http from 'http';
import https from 'node:https';
import type { RequestOptions } from 'node:http';
import type { Request } from 'express';
declare const app: { get(p: string, h: (req: Request) => unknown): void };
export function serve() {
  http.createServer((req, res) => {
    // ok: poi-javascript-source-network--http-IncomingMessage-headers
    // ruleid: poi-javascript-source-http-request--http-IncomingMessage-headers
    const h = req.headers;
  });
  https.createServer({}, async function (request, response) {
    // ok: poi-javascript-source-network--http-IncomingMessage-headers
    // ruleid: poi-javascript-source-http-request--http-IncomingMessage-headers
    if (!request.headers.authorization) return;
  });
  https.get('https://h/', (res) => {
    // ok: poi-javascript-source-http-request--http-IncomingMessage-headers
    // ruleid: poi-javascript-source-network--http-IncomingMessage-headers
    const t = res.headers['content-type'];
  });
  app.get('/', (req: Request) => {
    // ok: poi-javascript-source-http-request--http-IncomingMessage-headers, poi-javascript-source-network--http-IncomingMessage-headers
    const a = req.headers;
  });
}
export async function out(u: string, requestOptions: RequestOptions) {
  // ok: poi-javascript-source-http-request--http-IncomingMessage-headers, poi-javascript-source-network--http-IncomingMessage-headers
  // ruleid: poi-javascript-source-network--globalThis-fetch
  const h = (await fetch(u)).headers;
  // ok: poi-javascript-source-http-request--http-IncomingMessage-headers, poi-javascript-source-network--http-IncomingMessage-headers
  // ruleid: poi-javascript-source-network--globalThis-fetch
  fetch(u).then(res => res.headers.get('x'));
  // ok: poi-javascript-source-http-request--http-IncomingMessage-headers, poi-javascript-source-network--http-IncomingMessage-headers
  const o = requestOptions.headers;
}

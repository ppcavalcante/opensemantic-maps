// Hand-written (js-map slice 14, C122, C128 (1)): http.IncomingMessage.headers
// reaches a request a server callback is handed, not a fetch Response or a
// request-options object in a file that imports http (slice-13.md: pm2
// lib/API/Serve.js:228, CliAuth.js:230, :249, :256)
const http = require('http');
function serve(options) {
  http.createServer(function (request, response) {
    // ok: poi-javascript-source-network--http-IncomingMessage-headers
    // ruleid: poi-javascript-source-http-request--http-IncomingMessage-headers
    if (!request.headers.authorization) return;
  });
}
async function out(u, requestOptions) {
  // ok: poi-javascript-source-http-request--http-IncomingMessage-headers, poi-javascript-source-network--http-IncomingMessage-headers
  // ruleid: poi-javascript-source-network--globalThis-fetch
  const h = (await fetch(u)).headers;
  // ok: poi-javascript-source-http-request--http-IncomingMessage-headers, poi-javascript-source-network--http-IncomingMessage-headers
  // ruleid: poi-javascript-source-network--globalThis-fetch
  fetch(u).then(res => res.headers.get('x'));
  // ok: poi-javascript-source-http-request--http-IncomingMessage-headers, poi-javascript-source-network--http-IncomingMessage-headers
  const o = requestOptions.headers;
  // ruleid: poi-javascript-source-network--http-IncomingMessage-headers
  http.get(u, (res) => res.headers['content-type']);
}
module.exports = { serve, out };

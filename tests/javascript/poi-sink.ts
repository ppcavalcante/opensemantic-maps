// Hand-written (js-map slice 14, C122, C128 (1)): fs.WriteStream.write reaches a
// WriteStream (made, or cast to the type), not a stdio stream or a project
// object with a write member in a file that imports fs (slice-13.md: pm2
// lib/API.js:294, :607, :608; verdaccio packages/logger/src/prettify.ts:110)
import fs from 'fs';
import type { WriteStream } from 'node:fs';
declare function make(): unknown;
class Out { write(x: string) {} }
export class K {
  out = new Out();
  f(p: string, x: string) {
    // ruleid: poi-javascript-sink-file-write--fs-WriteStream-write, poi-javascript-sink-file-write--fs-createWriteStream
    fs.createWriteStream(p).write(x);
    // ruleid: poi-javascript-sink-file-write--fs-createWriteStream
    const w = fs.createWriteStream(p);
    // ruleid: poi-javascript-sink-file-write--fs-WriteStream-write
    w.write(x);
    const d = make() as unknown as WriteStream;
    // ruleid: poi-javascript-sink-file-write--fs-WriteStream-write
    d.write(x);
    let e = make() as WriteStream;
    e = make() as Out;
    // ok: poi-javascript-sink-file-write--fs-WriteStream-write
    e.write(x);
    // ok: poi-javascript-sink-file-write--fs-WriteStream-write
    // ruleid: poi-javascript-sink-log-write--globalThis-NodeJS-Process-stdout
    process.stdout.write(x);
    // ok: poi-javascript-sink-file-write--fs-WriteStream-write
    this.out.write(x);
    // ok: poi-javascript-sink-file-write--fs-WriteStream-write
    // ruleid: poi-javascript-sink-log-write--globalThis-NodeJS-Process-stderr, poi-javascript-sink-log-write--globalThis-NodeJS-Process-stdout
    for (const std of [process.stdout, process.stderr]) std.write(x);
  }
}

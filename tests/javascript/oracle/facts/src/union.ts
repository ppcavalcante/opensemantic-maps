import * as net from 'node:net';
import * as tls from 'node:tls';
import * as stream from 'node:stream';
import * as fs from 'node:fs';
declare const b: Buffer;
declare const f: (chunk: unknown) => void;
declare const s: net.Socket | tls.TLSSocket;
s.write(b);
declare const d: stream.Readable | fs.ReadStream;
d.on('data', f);
class MySock extends net.Socket {}
const m = new MySock();
m.write(b);
export {};

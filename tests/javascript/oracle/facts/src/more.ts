import * as net from 'node:net';
declare const __x: NodeJS.WriteStream;
__x.write('a');
declare const s: net.Socket | null;
s?.write('b');
declare const w: NodeJS.WriteStream;
console.log(w);
function f(sock: net.Socket) { sock.write('c'); }
const { sock } = { sock: 42 };
class MySock extends net.Socket { go() { this.write('d'); } }
export { f, sock, MySock };

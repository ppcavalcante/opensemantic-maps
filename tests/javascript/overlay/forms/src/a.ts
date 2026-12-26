export class Ctl {
  ctl?: AbortController;
  run(sock: any, b: any, f: any, x: any, hdrs: any) {
    sock.write(b);
    const r = sock.remoteAddress;
    sock.remoteAddress = x;
    sock.on('data', f);
    const k = sock['remoteAddress'];
    const s = this.ctl?.signal;
    sock?.write(b);
    const h = hdrs[':authority'];
    x.remoteAddress = sock.remoteAddress;
    return [r, k, s, h];
  }
}

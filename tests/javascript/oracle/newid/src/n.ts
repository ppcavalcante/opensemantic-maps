import { PassThrough } from 'node:stream';
new PassThrough({ objectMode: true });
class S extends PassThrough {}
new S();
class T extends S { constructor() { super(); } }
new T();

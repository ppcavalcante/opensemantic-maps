import { PassThrough } from 'node:stream';
declare function make(): PassThrough;
declare const f: (chunk: unknown) => void;
declare const g: () => void;
export function run() {
  const pipe = make();
  pipe.on('data', f);
  pipe.once('end', g);
}

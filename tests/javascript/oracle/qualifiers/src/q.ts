import { spawn } from 'node:child_process';
declare const x: string;
Buffer.from(x);
const B = Buffer;
process.argv.slice(2);
const c = spawn('ls');
c.stdout.on('data', (d) => {});

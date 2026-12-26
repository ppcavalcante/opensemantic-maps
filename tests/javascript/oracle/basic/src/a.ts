import { handler } from 'fakeexp';
import { spawn } from 'child_process';
handler((req, res) => {
  req.on('data', d => {});
  res.write('x');
  const h = req.headers;
});
const c = spawn('ls');
c.stdout.on('data', d => {});
process.on('SIGINT', () => {});
require('fs').createWriteStream('p').write('y');

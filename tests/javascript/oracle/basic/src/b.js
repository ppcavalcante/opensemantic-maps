const fs = require('fs');
const { exec } = require('node:child_process');
const cp = require('child_process');
fs.createWriteStream('p').write('y');
exec('ls');
cp.execSync('ls').toString();
fs.promises.readFile('x');
const http = require('http');
http.createServer((req, res) => { req.on('end', () => {}); res.end(req.url); }).listen(80);

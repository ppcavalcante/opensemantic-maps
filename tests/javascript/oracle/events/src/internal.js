const net = require('net');
net.createServer().on('connection', () => {});
const cp = require('child_process');
cp.spawn('x').on('exit', () => {});
const srv = net.createServer();
srv['on']('connection', () => {});
const c = Math.random() > 0.5;
(c ? net.createServer() : cp.spawn('x')).on('close', () => {});

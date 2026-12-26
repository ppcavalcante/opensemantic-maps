const EventEmitter = require('events');
const e = new EventEmitter();
e.on('x\ty', () => {});
const k = String(Date.now());
e.on(k, () => {});

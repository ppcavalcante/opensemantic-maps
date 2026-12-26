const path = require('path');
path.join('a');
path.posix.join('a');
require('fs').promises.readFile('p');
const events = require('events');
const e = new events.EventEmitter();
events.once(e, 'x');
new (require('stream').Readable)();

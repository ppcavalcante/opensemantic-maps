const fs = require('fs');
fs.readFileSync('control');
require('../../outside/evil').readFileSync('outside');
require('./link').readFileSync('symlink');
require('evilpkg').readFileSync('parent-node-modules');

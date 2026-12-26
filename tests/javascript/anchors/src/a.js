const cp = require('child_process');
cp.execSync('top');                                                 // 2
function named() { cp.execSync('named'); }                          // 3
const arrow = () => { cp.execSync('arrow'); };                      // 4
server.on('request', (req, res) => { cp.execSync('callback'); });   // 5
class K { m() { cp.execSync('method'); } }                          // 6
module.exports = function () { cp.execSync('anon'); };              // 7

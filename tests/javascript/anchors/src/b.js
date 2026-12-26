const cp = require('child_process');
function outer() {
  server.on('request', (req, res) => { cp.execSync('inner'); });
}
class K { f = () => { cp.exec('field'); }; }
const o = { k: function () { cp.exec('key'); } };

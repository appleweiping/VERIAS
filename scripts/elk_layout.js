// Read an ELK JSON graph on stdin, write the laid-out graph on stdout (elkjs, layered + orthogonal routing).
'use strict';
const path = require('path');
const fs = require('fs');
// elkjs 0.9.3: $N2S_ELKJS, else tools/elk (npm install elkjs@0.9.3 there), else the round-2 server path
const candidates = [process.env.N2S_ELKJS || '',
  path.join(__dirname, '..', 'tools', 'elk', 'node_modules', 'elkjs', 'lib', 'elk.bundled.js'),
  '/home/user/tools/node_modules/elkjs/lib/elk.bundled.js',              // the round-8 container
  '/home/user/tools/weave/cli/node_modules/elkjs/lib/elk.bundled.js',
  '/media/lenovo/data2/netlist2schematic/tools/weave/cli/node_modules/elkjs/lib/elk.bundled.js'];
if (!candidates.find(p => p && fs.existsSync(p))) {
  console.error('elkjs 0.9.3 not found: set N2S_ELKJS to elk.bundled.js');
  process.exit(2);
}
const ELK = require(candidates.find(p => p && fs.existsSync(p)));
let buf = '';
process.stdin.on('data', d => (buf += d));
process.stdin.on('end', async () => {
  const elk = new ELK();
  try {
    const out = await elk.layout(JSON.parse(buf));
    process.stdout.write(JSON.stringify(out));
  } catch (e) {
    process.stderr.write(String(e && e.stack || e));
    process.exit(1);
  }
});

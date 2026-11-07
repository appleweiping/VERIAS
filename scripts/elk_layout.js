// Read an ELK JSON graph on stdin, write the laid-out graph on stdout (elkjs, layered + orthogonal routing).
'use strict';
const path = require('path');
const ELK = require(process.env.N2S_ELKJS || path.join('/media/lenovo/data2/netlist2schematic/tools/weave/cli/node_modules/elkjs/lib/elk.bundled.js'));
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

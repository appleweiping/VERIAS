#!/usr/bin/env node
// libavoid router for ANCHOR's realization stage (WP-F; I5 §5.4.7). Runs libavoid-js (LGPL-2.1, WASM) in this separate
// Node process: the Python side (n2s.routers.libavoid) never links it. Read one JSON job on stdin, write JSON on stdout.
//
// Input  {"shapes": [{"id": str, "box": [x0, y0, x1, y1], "pins": [{"pid": int, "x": abs_x, "y": abs_y, "dir": "U|D|L|R"}]}],
//         "obstacles": [[x0, y0, x1, y1], ...],              // boxes without pins (instance text, legend)
//         "nets": [{"key": int, "pins": [pid, ...]}],         // >= 2 pins each; multi-pin nets are decomposed below
//         "params": {"shapeBufferDistance": 10, "idealNudgingDistance": 10, "segmentPenalty": 50, ...},
//         "options": {"nudgeOrthogonalSegmentsConnectedToShapes": true, ...}}
// Output {"nets": [{"key": int, "paths": [[[x, y], ...], ...], "pairs": [[pid, pid], ...]}], "t_ms": float,
//         "version": "libavoid-js 0.5.0-beta.5"}
//
// This build of libavoid-js does not bind JunctionRef / the hyperedge router (checked 2026-10-14: the constructor is
// missing and ConnEnd.createConnEndFromJunctionRef reports unbound types), so a multi-pin net is routed as the edges of
// a Manhattan minimum spanning tree over its pins (Prim, ties by pin order). Every connector is orthogonal; pin
// directions become ShapeConnectionPin visibility flags; every pin box is an obstacle (shapeBufferDistance 10, nudging
// on). Snapping to the 10 px grid and the electrical checks are done by the caller.
"use strict";
const path = require("node:path");
const DIR = process.env.N2S_LIBAVOID_DIR || "/media/lenovo/data2/netlist2schematic/tools/libavoid";
const DIRS = { U: 1, D: 2, L: 4, R: 8 };          // libavoid ConnDirUp / Down / Left / Right

function readStdin() {
  return new Promise((resolve) => {
    let buf = "";
    process.stdin.on("data", (d) => (buf += d));
    process.stdin.on("end", () => resolve(buf));
  });
}

function mst(points) {
  // Prim over Manhattan distance; returns index pairs
  const n = points.length;
  if (n < 2) return [];
  const inT = new Array(n).fill(false);
  const best = new Array(n).fill(Infinity);
  const from = new Array(n).fill(-1);
  inT[0] = true;
  for (let j = 1; j < n; j++) {
    best[j] = Math.abs(points[j][0] - points[0][0]) + Math.abs(points[j][1] - points[0][1]);
    from[j] = 0;
  }
  const pairs = [];
  for (let k = 1; k < n; k++) {
    let m = -1;
    for (let j = 0; j < n; j++) if (!inT[j] && (m < 0 || best[j] < best[m])) m = j;
    inT[m] = true;
    pairs.push([from[m], m]);
    for (let j = 0; j < n; j++) {
      if (inT[j]) continue;
      const d = Math.abs(points[j][0] - points[m][0]) + Math.abs(points[j][1] - points[m][1]);
      if (d < best[j]) { best[j] = d; from[j] = m; }
    }
  }
  return pairs;
}

async function main() {
  const job = JSON.parse(await readStdin());
  const t0 = process.hrtime.bigint();
  const mod = await import(path.join(DIR, "node_modules/libavoid-js/dist/index-node.mjs"));
  const { AvoidLib } = mod;
  await AvoidLib.load(path.join(DIR, "node_modules/libavoid-js/dist/libavoid.wasm"));
  const A = AvoidLib.getInstance();
  const router = new A.Router(A.RouterFlag.OrthogonalRouting.value);
  const params = Object.assign({ shapeBufferDistance: 10, idealNudgingDistance: 10, segmentPenalty: 50 }, job.params || {});
  // embind enums are passed as the enum OBJECTS (passing `.value` silently sets a different parameter in this build:
  // checked 2026-10-15, shapeBufferDistance via `.value` left routes hugging the shapes)
  for (const [k, v] of Object.entries(params)) {
    if (A.RoutingParameter[k] === undefined) throw new Error("unknown routing parameter " + k);
    router.setRoutingParameter(A.RoutingParameter[k], Number(v));
  }
  // segments attached to pins are NOT nudged: nudging moves the end segment off the pin (the pin is a fixed point of
  // the drawing); parallel segments elsewhere are nudged apart (idealNudgingDistance = the 10 px grid)
  const options = Object.assign({ nudgeOrthogonalSegmentsConnectedToShapes: false,
                                  nudgeOrthogonalTouchingColinearSegments: true }, job.options || {});
  for (const [k, v] of Object.entries(options)) {
    if (A.RoutingOption[k] === undefined) throw new Error("unknown routing option " + k);
    router.setRoutingOption(A.RoutingOption[k], Boolean(v));
  }
  const pinEnd = new Map();     // pid -> {shape, x0, y0, x, y, dir, cls}
  const keep = [];              // keep every embind object reachable until the router is deleted
  let cls = 0;
  const perConnector = job.pin_mode === "per_connector";
  for (const s of job.shapes || []) {
    const [x0, y0, x1, y1] = s.box;
    const shape = new A.ShapeRef(router, new A.Rectangle(new A.Point(x0, y0), new A.Point(x1, y1)));
    keep.push(shape);
    for (const p of s.pins || []) {
      const e = { shape, x0, y0, x: p.x, y: p.y, dir: p.dir, cls: 0 };
      if (!perConnector) {
        cls += 1;
        const pin = new A.ShapeConnectionPin(shape, cls, p.x - x0, p.y - y0, false, 0, DIRS[p.dir] || 15);
        pin.setExclusive(false);           // one pin per terminal, shared by every connector of the terminal
        keep.push(pin);
        e.cls = cls;
      }
      pinEnd.set(p.pid, e);
    }
  }
  function connEnd(e) {
    if (!perConnector) return new A.ConnEnd(e.shape, e.cls);
    cls += 1;
    const pin = new A.ShapeConnectionPin(e.shape, cls, e.x - e.x0, e.y - e.y0, false, 0, DIRS[e.dir] || 15);
    pin.setExclusive(false);
    keep.push(pin);
    return new A.ConnEnd(e.shape, cls);
  }
  for (const [x0, y0, x1, y1] of job.obstacles || []) {
    new A.ShapeRef(router, new A.Rectangle(new A.Point(x0, y0), new A.Point(x1, y1)));
  }
  const conns = [];             // [netIndex, pidA, pidB, ConnRef]
  (job.nets || []).forEach((net, ni) => {
    const pts = net.pins.map((pid) => { const e = pinEnd.get(pid); if (!e) throw new Error("unknown pin " + pid); return [e.x, e.y]; });
    for (const [i, j] of mst(pts)) {
      const a = pinEnd.get(net.pins[i]);
      const b = pinEnd.get(net.pins[j]);
      const c = new A.ConnRef(router, connEnd(a), connEnd(b));
      conns.push([ni, net.pins[i], net.pins[j], c]);
    }
  });
  router.processTransaction();
  const out = (job.nets || []).map((net) => ({ key: net.key, paths: [], pairs: [] }));
  for (const [ni, pa, pb, c] of conns) {
    const r = c.displayRoute();
    const pts = [];
    for (let i = 0; i < r.size(); i++) pts.push([r.at(i).x, r.at(i).y]);
    out[ni].paths.push(pts);
    out[ni].pairs.push([pa, pb]);
  }
  router.delete();
  const t_ms = Number(process.hrtime.bigint() - t0) / 1e6;
  process.stdout.write(JSON.stringify({ nets: out, t_ms, version: "libavoid-js 0.5.0-beta.5" }));
}

main().catch((e) => {
  process.stderr.write(String((e && e.stack) || e));
  process.exit(1);
});

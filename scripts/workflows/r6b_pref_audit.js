export const meta = {
  name: 'r6b-pref-audit',
  description: 'Blind pairwise preference: two generated schematics (X, Y) of the same circuit vs the official drawing, two judges per batch with X/Y swapped',
  phases: [
    { title: 'Judge', detail: 'one agent per batch and orientation: which drawing is closer to the official arrangement, which is more readable' },
  ],
}

// args: the judge-facing batch file content written by scripts/r6b_pref_batches.py ({batches: [[{pair, netlist,
// official, judge1: {X, Y}, judge2: {X, Y}}]]}). The method names never reach a judge.
const CONTEXT = `Task: rating generated analog transistor-level schematics against the published drawing of the same circuit.
For each circuit you get its SPICE netlist, the OFFICIAL drawing (a designer's or a paper's figure) and two GENERATED drawings named X and Y.
X and Y are both verified electrically identical to the netlist (same devices, connections, parameters): do NOT judge connectivity, and do NOT reward or penalize drawing style, symbol shapes or fonts.
Judge as a senior analog designer:
(1) official: which of X and Y reproduces the OFFICIAL drawing's arrangement better - the relative positions of devices and blocks (which devices are above/left of which), mirrored/differential pairs about the same axis, current mirrors and bias branches where the designer put them, stacking (cascodes), where inputs, outputs and supplies enter, which nets the designer drew as wires vs name labels.
(2) readable: which of X and Y a designer would rather read - functional grouping, device orientation, symmetric pairs mirrored, signal flow, feedback readable, few crossings and detours, no text overlapping wires or symbols, no ports buried inside, no huge empty areas, no wires looping around the drawing.
Answer "tie" only when you really cannot prefer one. Open each PNG with the Read tool (large images are fine) and read the netlist. Be concrete in the reasons (name devices and nets). Read-only: do not modify any file.`

const PREF = {
  type: 'object',
  properties: {
    pairs: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          pair: { type: 'string' },
          official: { type: 'string', enum: ['X', 'Y', 'tie'], description: 'closer to the official arrangement' },
          readable: { type: 'string', enum: ['X', 'Y', 'tie'], description: 'more readable for a designer' },
          x_acceptable: { type: 'boolean', description: 'a designer would accept X without rework' },
          y_acceptable: { type: 'boolean', description: 'a designer would accept Y without rework' },
          reason: { type: 'string', description: 'one or two sentences, naming devices/nets' },
        },
        required: ['pair', 'official', 'readable', 'x_acceptable', 'y_acceptable', 'reason'],
      },
    },
  },
  required: ['pairs'],
}

// args.batches: inline batches (as above); or args.files: [{file, batch, judge, n}] - one text file per judge listing
// its circuits (pair, netlist, OFFICIAL, X, Y), written by the caller from the batch file
const batches = (args && args.batches) || []
const files = (args && args.files) || []
log(`${batches.length || files.length / 2} batches, 2 orientations each`)
phase('Judge')
const jobs = []
batches.forEach((b, bi) => {
  for (const j of ['judge1', 'judge2']) {
    const list = b.map((it, k) => `${k + 1}. pair ${it.pair}\n   netlist: ${it.netlist}\n   OFFICIAL: ${it.official}\n   X: ${it[j].X}\n   Y: ${it[j].Y}`).join('\n')
    jobs.push(() => agent(`${CONTEXT}\n\nCircuits (${b.length}):\n${list}\n\nReturn one entry per circuit with the pair id exactly as given.`,
      { label: `b${bi + 1}:${j}`, phase: 'Judge', schema: PREF })
      .then(r => ({ batch: bi, judge: j, pairs: (r && r.pairs) || [] })))
  }
})
files.forEach(f => {
  jobs.push(() => agent(`${CONTEXT}\n\nThe ${f.n} circuits to judge are listed in the text file ${f.file} (read it first with the Read tool: for each circuit its pair id, netlist path, OFFICIAL drawing path and the two drawings X and Y).\n\nReturn one entry per circuit with the pair id exactly as given.`,
    { label: `b${f.batch + 1}:${f.judge}`, phase: 'Judge', schema: PREF })
    .then(r => ({ batch: f.batch, judge: f.judge, pairs: (r && r.pairs) || [] })))
})
const res = (await parallel(jobs)).filter(Boolean)
const n = res.reduce((s, r) => s + r.pairs.length, 0)
log(`${res.length}/${jobs.length} judges returned, ${n} judgments`)
return { judgments: res }

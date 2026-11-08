export const meta = {
  name: 'r6b-visual-audit',
  description: 'Visual audit of before/after/official schematics per pair (batch file from args), with adversarial re-check of regressions, defects and positive verdicts',
  phases: [
    { title: 'Audit', detail: 'one agent per batch of ~10 pairs: look at the three drawings, list concrete findings' },
    { title: 'Recheck', detail: 'one skeptic per batch re-examines worse/defect claims' },
  ],
}

const CONTEXT = `Repository /home/user/Netlist2Schematic. Task: generating analog transistor-level schematics from SPICE netlists.
For each test pair you get three PNG drawings of the SAME circuit and its netlist:
- BEFORE: an earlier version of our framework (named in the batch file's comparison),
- AFTER: the new version of our framework (Claude plans the floor plan, an engine routes it exactly, Claude reviews the saved drawing and edits it),
- OFFICIAL: the published reference drawing (a designer's or a paper's figure; drawing style, symbols and fonts differ - judge the ARRANGEMENT, not the style).
Both generated drawings are already verified electrically exact (same devices, connections, parameters), so do NOT judge connectivity; judge how a senior analog designer would see the drawing: functional grouping, device orientation (NMOS drain up, PMOS source up, gates facing the signal), symmetric/differential pairs mirrored about one axis, current mirrors and bias branches placed as a designer would, cascodes stacked, supply on top / ground at bottom, signal flow left-to-right with inputs left and outputs right, feedback paths readable, and drawing defects (overlapping text, text on wires, wires through symbols, ports inside the drawing, huge empty areas, unreadably tiny/long layouts, crossings, needless labels).
Open each PNG with the Read tool (they are large; that is fine). Read the netlist file to know the device names and roles.
Be concrete: name devices and nets. Do not invent: if you cannot see something clearly, say so. Read-only: do not modify any file.`

const AUDIT = {
  type: 'object',
  properties: {
    pairs: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          pair: { type: 'string' },
          circuit_reading: { type: 'string', description: 'what the circuit is and its main blocks, in one sentence' },
          after_vs_before: { type: 'string', enum: ['better', 'same', 'worse', 'mixed'] },
          improvements: { type: 'array', items: { type: 'string' }, description: 'concrete things AFTER does better than BEFORE' },
          regressions: { type: 'array', items: { type: 'string' }, description: 'concrete things AFTER does worse than BEFORE' },
          deviations_from_official: { type: 'array', items: { type: 'string' }, description: 'how AFTER still differs from the official arrangement' },
          defects_after: { type: 'array', items: { type: 'string' }, description: 'readability defects visible in AFTER' },
          after_acceptable: { type: 'boolean', description: 'would a designer accept AFTER as a readable schematic of this circuit without rework' },
        },
        required: ['pair', 'circuit_reading', 'after_vs_before', 'improvements', 'regressions', 'deviations_from_official', 'defects_after', 'after_acceptable'],
      },
    },
  },
  required: ['pairs'],
}

const RECHECK = {
  type: 'object',
  properties: {
    checks: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          pair: { type: 'string' },
          claim: { type: 'string' },
          holds: { type: 'boolean' },
          note: { type: 'string' },
        },
        required: ['pair', 'claim', 'holds', 'note'],
      },
    },
  },
  required: ['checks'],
}

// args: {batch_file: "<repo-relative path written by scripts/r6b_audit_batches.py>", n_batches: N}
const BF = '/home/user/Netlist2Schematic/' + args.batch_file
const batches = Array.from({ length: args.n_batches }, (_, i) => ({ idx: i }))
const results = await pipeline(
  batches,
  (b, _b, i) => agent(`${CONTEXT}\n\nYour pairs: read the JSON file ${BF} (a list of batches) and take batch index ${b.idx} (0-based). Each entry gives pair, dataset, category, complexity, n_devices and the paths BEFORE (before), AFTER (after), OFFICIAL (official) and NETLIST (netlist), relative to the repository root. Return one entry per pair of that batch.`,
    { label: `audit:${i + 1}`, phase: 'Audit', schema: AUDIT }),
  (aud, batch, i) => {
    if (!aud) return null
    const claims = []
    for (const p of aud.pairs) {
      for (const r of p.regressions || []) claims.push({ pair: p.pair, claim: `regression: ${r}` })
      for (const d of p.defects_after || []) claims.push({ pair: p.pair, claim: `defect in AFTER: ${d}` })
      if (p.after_vs_before === 'worse') claims.push({ pair: p.pair, claim: 'AFTER is overall worse than BEFORE' })
      if (p.after_acceptable) claims.push({ pair: p.pair, claim: 'AFTER is acceptable to a designer without rework' })
      if (p.after_vs_before === 'better') claims.push({ pair: p.pair, claim: 'AFTER is overall better than BEFORE' })
    }
    if (!claims.length) return { batch: i + 1, audit: aud, checks: [] }
    return agent(`${CONTEXT}\n\nAnother reviewer made these claims about the AFTER drawings. Re-examine each claim against the images yourself and say whether it holds (default holds=false if you cannot confirm it in the picture). Files per pair:\n` +
      `(read the file paths of batch index ${batch.idx} in ${BF}; repository root /home/user/Netlist2Schematic)` +
      `\n\nClaims:\n` + claims.map((c, k) => `${k + 1}. [${c.pair}] ${c.claim}`).join('\n'),
      { label: `recheck:${i + 1}`, phase: 'Recheck', schema: RECHECK })
      .then(chk => ({ batch: i + 1, audit: aud, checks: chk ? chk.checks : [] }))
  },
)
return results.filter(Boolean)

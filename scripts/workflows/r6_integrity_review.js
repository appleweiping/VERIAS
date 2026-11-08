export const meta = {
  name: 'r6-integrity-review',
  description: 'Review round-6 framework code for bugs that could invalidate the experiment results, then adversarially verify each finding',
  phases: [
    { title: 'Find', detail: 'one reviewer per subsystem, read-only' },
    { title: 'Verify', detail: 'one skeptic per subsystem tries to refute every finding' },
  ],
}

const CONTEXT = `Repository: /home/user/Netlist2Schematic (Python). Project: SPICE netlist -> editable analog schematic. Round 6 framework:
- model access layer src/n2s/model/ (providers: claude_code CLI, anthropic, openai_compat, scripted; replay cache keyed by request text + image bytes; JSONL ledger; configs/models.toml)
- xschem editor layer src/n2s/xs/ (house.py writes house-style xschem objects + Tcl; editor.py runs xschem headless: build/apply/netlist/render/reopen_check; tcl_lib.py helper procs; verify.py = name-bound compare + Netgen LVS vs the ORIGINAL deck; read.py/render.py = own renderer of the saved .sch)
- engineering layer src/n2s/engineer/ (analysis.py brief, plan.py floor-plan DSL compiled EXACTLY into the engine placement, engine.py, checks.py house rules R1-R8, session.py versions + select(policy) incl. 'structure' (lowest house score among exact versions whose DF_pos vs the first plan >= 0.6), prompts.py, loop.py ARMS + run(), design.py hierarchical driver, cells.py cell symbols, loader.py deck loading incl. bare model tokens, evaluate.py layout_from_xsch/reference_score)
- engine changes in src/n2s/realize.py, src/n2s/symbols.py, src/n2s/extract.py, src/n2s/spice/grammar.py
- experiment scripts: scripts/r6_run_bench.py (one subprocess per job, resumable), scripts/r6_reselect.py (derives arms plan / plan_loop_housesel / plan_loop_last from plan_loop's kept versions), scripts/r6_evaluate.py, scripts/r6_reverify.py, scripts/r6_report.py, scripts/r6_make_tables.py, scripts/r6_loop_stats.py, scripts/r6_bench_build.py, scripts/r6_final.sh
- benchmark data/r6_bench/ (manifest.json with split dev/test by family; each pair: input.sp, reference.png, reference_annotation.json, meta.json)
- house rules text: src/n2s/engineer/knowledge/house_rules.md
Claims the paper will make: every delivered drawing is the saved xschem file that was re-opened (identical bytes), re-netlisted by xschem and found name-bound identical to the input (devices, kinds, models incl. bare tokens, all parameters, one injective net map, ports) AND Netgen MATCH vs the original deck (Netgen skipped only for designs with undefined black-box macros); the picture the model reviews is rendered from that same saved file (SHA-256); arms differ only as documented; ablations remove exactly the named component; selection-policy arms are exact derivations; DF/house/cost numbers are computed correctly; house rules and prompts were developed on the dev split only and the model never sees the official drawing or its annotation.
Rules for you: READ-ONLY review. Do not edit repository files, do not touch runs/, do not kill processes (a long experiment is running). Scratch files only under /tmp/claude-0/r6/review/. You may run small Python snippets after 'cd /home/user/Netlist2Schematic && source scripts/env_local.sh' (CPU is busy: keep them small, no benchmark runs). Report only concrete defects with a failure scenario (inputs/state -> wrong result), not style. Severity: critical = could make a reported result wrong (a non-exact drawing counted exact, wrong metric, arm not what it claims, leakage); major = wrong behaviour in a realistic case; minor = edge case. Cite file:line.`

const DIMS = [
  { key: 'verification', prompt: `Subsystem: electrical verification and file identity. Read src/n2s/xs/verify.py, src/n2s/xs/editor.py, src/n2s/xs/house.py, src/n2s/xs/tcl_lib.py, src/n2s/engineer/session.py (_record, from_draft, from_tcl, finalize), src/n2s/engineer/loader.py. Hunt for any way a drawing that is NOT exactly the input could be recorded electrical_ok=True (compare() holes: permutations, ports, params, models, extra nets/devices, hierarchical flatten path, black boxes, MATCH_EXPR/_expr_only leniency, UNAVAILABLE/SKIPPED verdicts counted ok), and any way the picture shown to the model, the checked netlist and the delivered file could differ (finalize copying, symbol files, reopen check, SHA).` },
  { key: 'evaluation', prompt: `Subsystem: evaluation and reporting. Read scripts/r6_evaluate.py, src/n2s/engineer/evaluate.py, the parts of src/n2s/designer_fidelity.py it calls, scripts/r6_report.py, scripts/r6_make_tables.py, scripts/r6_reselect.py, scripts/r6_reverify.py, scripts/r6_loop_stats.py. Hunt for wrong denominators (failures dropped from success rates), DF computed on the wrong file or wrong cell for hierarchical designs, mismatched pairing in paired comparisons, bootstrap/Wilcoxon misuse, macro name collisions, selection-analysis errors (version_DF vs delivered), cost/wall double counting or omissions (e.g. derived arms, hierarchical cells), and r6_reselect not reproducing what a live run of plan / plan_loop_housesel / plan_loop_last would deliver (compare against session.select and loop.run).` },
  { key: 'arms', prompt: `Subsystem: loop, arms and prompts. Read src/n2s/engineer/loop.py, src/n2s/engineer/prompts.py, src/n2s/engineer/session.py (select), src/n2s/engineer/plan.py, src/n2s/engineer/engine.py. Verify each ARMS entry does exactly what its name claims and differs from plan_loop only in the documented factor: plan_loop_noimg truly sends no image anywhere; plan_loop_norules removes the house-rule text from system prompt AND review prompt but keeps everything else; plan_loop_nobrief removes the analysis brief (facts/hints) everywhere; plan_loop_tcl only adds editor scripts; review starts from the rules draft; rules_fix uses deterministic repair with no model; rules_x2 doubles the search budget; direct/direct_loop get the same information budget; elk. Also check the claim that the review prompt and history do not depend on the selection policy (needed for r6_reselect exactness), round limits, early stop on accept, error handling when the model call fails (fallbacks that silently turn a model arm into a rules arm), and that the cost/budget of compared arms is comparable.` },
  { key: 'model_layer', prompt: `Subsystem: model access layer. Read src/n2s/model/__init__.py, base.py, providers.py, client.py and configs/models.toml, plus how loop.py calls it (_call). Hunt for: cache key collisions (requests differing only in image bytes, system prompt, model id or provider served from the same cache entry), cached responses being reused across arms where the experiment assumes independence, cost/token accounting errors (cached calls counted as cost or not, consistently?), JSON extraction mistakes (extract_json picking the wrong object), claude_code provider passing images (file reader) correctly and not leaking other files, timeouts/retries, secrets in logs or ledgers, and any provider-specific logic leaking into the engineering layer.` },
  { key: 'leakage', prompt: `Subsystem: benchmark integrity and leakage. Read scripts/r6_bench_build.py, data/r6_bench/README.md, data/r6_bench/ANNOTATION_SPEC.md, data/r6_bench/manifest.json (structure), a sample of data/r6_bench/*/meta.json, src/n2s/engineer/knowledge/house_rules.md, src/n2s/engineer/prompts.py, src/n2s/engineer/analysis.py, refine-logs/round6/ablation_subset.txt. Hunt for: test pairs whose family/topology duplicates a dev pair (split leakage: compare netlists by name-free topology where feasible), house rules or prompts that mention test-pair specifics, the model receiving the official drawing, its annotation, the circuit's source title or file names that reveal the reference (check what brief/netlist text the model actually gets: comments in input.sp, cell names, meta), the ablation subset not being stratified as claimed, and manifest/meta inconsistencies (complexity/category counts, n_devices_flat).` },
  { key: 'engine_hier', prompt: `Subsystem: engine realization, hierarchy and black boxes. Read src/n2s/engineer/design.py, src/n2s/engineer/cells.py, src/n2s/engineer/loader.py, src/n2s/engineer/plan.py (compile_placement, validate, complete), round-6 parts of src/n2s/realize.py (choose_symbol, CELL_SYMBOLS, SYMBOL_OVERRIDE, _place_port_edge, port_sides, label boxes), src/n2s/symbols.py (switch, npn4/pnp4), src/n2s/extract.py SYM_KIND changes. Hunt for: global mutable registries (CELL_SYMBOLS, CELL_NAMES_SIDE, SYMBOL_OVERRIDE) leaking state between cells or jobs within one process, pin-order mapping errors for cell/black-box symbols (positional vs named pins), plan compilation not being exact (a plan decision silently changed), fidelity report under-reporting what was not honoured, hierarchical child selection affecting the parent, and switch-glyph symbols changing device kind or pin roles.` },
]

const FIND = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          title: { type: 'string' }, file: { type: 'string' }, line: { type: 'integer' },
          severity: { type: 'string', enum: ['critical', 'major', 'minor'] },
          description: { type: 'string' }, failure_scenario: { type: 'string' }, evidence: { type: 'string' },
          suggested_fix: { type: 'string' },
        },
        required: ['title', 'file', 'severity', 'description', 'failure_scenario', 'evidence'],
      },
    },
    checked_ok: { type: 'array', items: { type: 'string' }, description: 'claims you checked and found to hold' },
  },
  required: ['findings', 'checked_ok'],
}

const VERDICT = {
  type: 'object',
  properties: {
    verdicts: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          title: { type: 'string' }, real: { type: 'boolean' },
          severity: { type: 'string', enum: ['critical', 'major', 'minor', 'none'] },
          affects_reported_results: { type: 'boolean' },
          reasoning: { type: 'string' }, reproduction: { type: 'string' },
        },
        required: ['title', 'real', 'severity', 'affects_reported_results', 'reasoning'],
      },
    },
  },
  required: ['verdicts'],
}

const results = await pipeline(
  DIMS,
  d => agent(`${CONTEXT}\n\n${d.prompt}\n\nReturn every concrete defect you can substantiate, and list the claims you verified to hold.`,
             { label: `find:${d.key}`, phase: 'Find', schema: FIND, effort: 'high' }),
  (found, d) => {
    if (!found || !found.findings.length) return { key: d.key, found, verdicts: [] }
    const list = found.findings.map((f, i) => `${i + 1}. [${f.severity}] ${f.title} (${f.file}:${f.line || '?'})\n   ${f.description}\n   scenario: ${f.failure_scenario}\n   evidence: ${f.evidence}`).join('\n')
    return agent(`${CONTEXT}\n\nAnother reviewer reported these defects in the '${d.key}' subsystem. Act as a skeptic: for EACH, try to REFUTE it by reading the cited code and its callers, and where cheap, reproduce it with a small snippet. A finding is real only if the failure scenario can actually occur in this codebase as used by the round-6 experiment (scripts/r6_final.sh arms on data/r6_bench). Default to real=false if you cannot substantiate it. Also judge whether it affects reported results.\n\n${list}`,
                 { label: `verify:${d.key}`, phase: 'Verify', schema: VERDICT, effort: 'high' })
      .then(v => ({ key: d.key, found, verdicts: v ? v.verdicts : [] }))
  },
)

const out = []
for (const r of results.filter(Boolean)) {
  const fs = (r.found && r.found.findings) || []
  fs.forEach((f, i) => {
    const v = r.verdicts[i] || r.verdicts.find(x => x.title === f.title) || null
    out.push({ dim: r.key, ...f, verdict: v })
  })
}
const confirmed = out.filter(f => f.verdict && f.verdict.real)
log(`${out.length} findings, ${confirmed.length} confirmed`)
return { confirmed, rejected: out.filter(f => !(f.verdict && f.verdict.real)).map(f => ({ dim: f.dim, title: f.title, why: f.verdict && f.verdict.reasoning })), checked_ok: results.filter(Boolean).map(r => ({ dim: r.key, ok: (r.found && r.found.checked_ok) || [] })) }

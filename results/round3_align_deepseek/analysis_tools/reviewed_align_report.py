"""Reviewed, transparent report over completed frozen results; no candidate selection."""
import csv,json,statistics as st
from collections import Counter
from pathlib import Path
B=Path('/media/lenovo/data2/netlist2schematic/r3/codex_20261015');P=B/'align_deepseek_v2'
rows=[json.loads(x) for x in (P/'results.jsonl').read_text().splitlines()]
a=json.loads((P/'ANALYSIS.json').read_text());m=json.loads((P/'manifest.json').read_text());by={(r['id'],r['method'],r['seed_block']):r for r in rows}
fields=['id','seed_block','method','verified','visible_full','exact_bound','exact_attr','issues','X','Lw','J','B','WL','area','wall_total','n_eval','n_computed_engine','n_eval_arr','n_eval_move','n_eval_label','arr_source','stage','label_moves','dir_mirrored','tie_fired','manifest_sha256','engine_sha256']
for filename,outfile in [('results.jsonl','comparison.csv'),('rule_default.jsonl','rule_default.csv'),('latency_results.jsonl','latency.csv')]:
 p=P/filename
 if not p.exists():continue
 rs=[json.loads(x) for x in p.read_text().splitlines()]
 with (P/outfile).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(sorted(rs,key=lambda r:(r['id'],r.get('seed_block',-1),r['method'])))
lines=['# Reviewed ALIGN / DeepSeek pilot results','',
'**This document and ANALYSIS.json qualify the frozen automatic REPORT.md.** The automatic report overstates soft-pair field consumption: a pre-deduplication defect discarded the only requested soft-edit plan before placement. Its runtime mean also conditions on verified rows; runtime below includes every executed row. Keep the original automatic report as execution evidence, not as the final interpretation.','',
'The fixed primary set contains 12 ALIGN examples at seed block 0. Four predefined development examples also use seed block 100. All five arms use the same 8 arrangement / 12 move / 8 label caps, two seeds per arrangement, gate and selection rules. Actual evaluations and unique candidates differ; these are equal-cap, not strictly equal-actual-count, primary comparisons. The controls use a fixed topology-based proposal mixture or a named single generator, not an exhaustive search of every valid LLM DSL arrangement.','',
'All examples are development-exposed ALIGN data. The eight acceptance examples are not claimed to be unseen. Repeated search seeds reuse the same per-circuit model response and do not measure model sampling variability.','',
'## Frozen primary result (seed block 0)','','Quality means use only the 11 jointly verified circuits. The failed twelfth circuit remains in the planned denominator; its metrics do not become a valid success. Time and evaluation means include all 12 executed circuits. W is geometric wirelength, not runtime.','',
'| Arm | Verified / 12 | Full visible / 12 | Mean X | Mean Lw | Mean J=X+Lw | Mean bends | Mean W | Mean area | Mean seconds, all 12 | Mean evals, all 12 |',
'|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for method in m['methods']:
 v=a['primary'][method]
 nums=[v[k]['mean'] for k in ['X','Lw','J','B','WL','area','wall_total','n_eval']]
 lines.append(f"| {method} | {v['verified']}/12 | {v['visible_full']}/12 | "+' | '.join(f'{v:.3f}' for v in nums)+' |')
lines+=['','| Circuit | DeepSeek J | Strong no-LLM twin J | DeepSeek eval / unique | Twin eval / unique |','|---|---:|---:|---:|---:|']
for item in m['items']:
 x=by[(item['id'],'anchor_v3',0)];y=by[(item['id'],'anchor_v3_twinE',0)]
 fmt=lambda r:str(r['J']) if r.get('verified') else 'failed'
 lines.append(f"| {item['id']} | {fmt(x)} | {fmt(y)} | {x['n_eval']} / {x['n_computed_engine']} | {y['n_eval']} / {y['n_computed_engine']} |")
deltas=[by[(e['id'],'anchor_v3',0)]['J']-by[(e['id'],'anchor_v3_twinE',0)]['J'] for e in m['items'] if by[(e['id'],'anchor_v3',0)].get('verified') and by[(e['id'],'anchor_v3_twinE',0)].get('verified')]
lines+=['',f"Against the fixed strong twin on the 11 jointly verified cases: DeepSeek win/tie/loss = {sum(d<0 for d in deltas)}/{sum(d==0 for d in deltas)}/{sum(d>0 for d in deltas)}, mean ΔJ = {st.mean(deltas):+.3f} (negative favors DeepSeek). The pilot does not establish a consistent DeepSeek advantage. It also does not support a general claim that LLMs cannot help: the frozen implementation contains a demonstrated candidate-filter defect.",'',
'## Complete verification and defect separation','',
'All five SC-filter searches in the frozen primary experiment rejected every candidate with CardMismatch for preserved OPTION context. The selected outputs retained correct port/topology binding. This was a context-comparison defect, not evidence of an LLM or circuit-size routing limit. Original failures, roughly 31–35 minutes per arm, remain unchanged. A separate repair replay overlays only extract.py and semantics.py, first rechecks the original five saved outputs, then reruns the same five arms, seed and plans. See ../round3_options_fix/filter_replay. Do not merge those outputs into the frozen primary mean.','',
'Verified does not imply every visible label is readable: visible_full is a separate contract result. Neither is a professional comprehension score. No human-reader or VLM preference claim is made.','',
'## Four predefined development repeats','',
'| Circuit | DeepSeek J s0 / s100 | Twin J s0 / s100 |','|---|---:|---:|']
for cid in m['dev_ids']:
 def vals(method):return ' / '.join(str(by[(cid,method,s)]['J']) for s in [0,100])
 lines.append(f'| {cid} | {vals("anchor_v3")} | {vals("anchor_v3_twinE")} |')
lines+=['','A separate count-only supplement retains actual pools and selects from each chronological prefix at N=min(unique counts) using the original semantic tie-break, direction normalization and verification. On DEV4×2 seeds: 133 unique candidates per arm, 16/16 verified, 8/16 fully visible; DeepSeek mean J=2.000 vs twin=2.125, win/tie/loss=1/6/1 across eight pairs. This post-freeze supplementary analysis does not replace the primary experiment. See ../round3_equal_candidates.','',
'## Plan proposal and actual consumption audit','','All 12 plans validated, each proposing three arrangements. Acceptance is not evidence of solver consumption. Candidate trace files retain stage/source, parent, placement hash, soft-pair fingerprint, requested edits, selected flag and gate result.','',
'| Circuit | Raw arrangements | Unique LLM-source evaluated candidates | Selected ancestry contains LLM | Duplicate refills | Candidates carrying soft edits |','|---|---:|---:|---|---:|---:|']
for q in a['proposal_audit']:
 lines.append(f"| {q['id']} | {q['raw_arrangement_count']} | {q['llm_source_unique_candidates']} | {q['selected_from_llm']} | {q['duplicate_refills']} | {q['candidates_with_pair_edits']} |")
lines+=['','Blocks/stages, order, top/bottom bands, mirror and validated satellites map into arrangement placement. signal_in/out may affect final orientation, and primary order may break ties. function, block.function and port_roles remain diagnostic text. A non-LLM selected ancestry therefore does not prove absence of all model influence.','',
'Only high_speed_comparator requested valid soft edits (two drops). The frozen arrangement-key pre-filter discarded the edited duplicate before placement: zero LLM candidates and zero effective edit-bearing candidates in that arm. In an independent frozen-runtime-plus-search.py repair replay, two edited LLM placements enter the solver and the final DeepSeek drawing descends from llm0; J changes 7→4, while twin remains 4. Both are verified and fully visible. This confirms a mechanism defect and its repair, not a new held-out win. See ../round3_search_fix/comparator_smoke.','',
'## Rules, latency allowance, model identity and cost','']
rules=[json.loads(x) for x in (P/'rule_default.jsonl').read_text().splitlines()]
lines+=[f"The one-shot default-rule diagnostic has {sum(r.get('verified') is True for r in rules)}/12 verified and {sum(r.get('visible_full') is True for r in rules)}/12 fully visible outputs. It uses one generation and is not an equal-search-budget control. See rule_default.csv.",'',
'The predefined latency-derived allowance uses original API service latency / median baseline evaluation time, floored and capped at 64 extra moves. It is an approximate extra-compute sensitivity check, not a guarantee of equal elapsed time.','',
'| Circuit | Seed | Extra moves | Twin J baseline | Twin J with allowance | Verified |','|---|---:|---:|---:|---:|---|']
for r in [json.loads(x) for x in (P/'latency_results.jsonl').read_text().splitlines()]:
 lines.append(f"| {r['id']} | {r['seed_block']} | {r['extra_moves']} | {by[(r['id'],'anchor_v3_twinE',r['seed_block'])]['J']} | {r.get('J')} | {r.get('verified')} |")
lines+=['',
'The common request alias was deepseek-chat on the official DeepSeek endpoint. Ten exact-prompt cache responses lack a saved provider model version and response ID; these cannot be recovered from the historical cache/ledger. Two fresh responses explicitly returned deepseek-flash. Do not label all twelve as one known provider version.','',
'Corrected v2 used two fresh calls (2,591 input + 898 output tokens) and ten exact-prompt cache reuses. Including the invalidated input-parser v1 run, the task made 14 actual API calls (17,402 input + 5,373 output tokens). Repeated seeds and all controls/replays made zero new calls. Cached usage is historical usage, not newly billed tokens.','',
'The two confirmed Flash calls have a current public price envelope of USD 0.000547–0.001855, spanning prompt-cache/off-peak through cache-miss/peak rates. This is not a billed invoice; old responses have unknown provider versions, so no invented all-task dollar total is given. Source: https://api-docs.deepseek.com/quick_start/pricing/ . The frozen automatic report separately retains its legacy configured-rate estimate, not a current price claim.','',
'## Reproduction and files','',
'Use RUN.md with the archived frozen_runtime.tar.gz, exact inputs, manifest and plans. Current main contains later reader/search/context repairs and must not masquerade as the frozen engine. runtime_environment.json records actual package versions; requirements_source.txt is preserved alongside the archived runtime source map. comparison.csv contains every case/seed/method row; ANALYSIS.json and candidate_count_audit.json retain detailed trace/count audit.','',
'The postfreeze_reader_replay.json rechecks saved primary/default/latency artifacts with only the reader patch; the independent final combined contract replay is separately versioned. The short-lived align_deepseek_v2_part acceleration attempt was stopped before merging when the main launcher entered its phase; its duplicate diagnostic work is excluded from every outcome and API count.']
(P/'REVIEWED_RESULTS.md').write_text('\n'.join(lines)+'\n')
print('reviewed report and CSVs written')

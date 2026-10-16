# Recorded repairs before the final R3b comparison

The original [preregistration](PREREGISTRATION.md) remains unchanged. The following
engineering defects required separate frozen trials. None of the interrupted
trial's layout rows is included in the final primary table.

| Trial | Frozen implementation | Reason for exclusion | Preserved work |
|---|---|---|---|
| `formal_v2` | `99038f71956eb29e177c11db8804dd8094e0a44a` | Post-selection direction reflection placed vertical R/C text over wires despite the selected candidate being visible. | 40 completed rows, three interrupted jobs, original 48 + 12 planned denominator; [record](INTERRUPTED_v2.json), [archive](interrupted_formal_v2.tar.gz). |
| `formal_v3` | `09ecbd112262ba71f3be5e59ef981737adf44cf6` | The model prompt did not enumerate attachment sides; `top/bottom` were silently interpreted as `R` and removed from independent bands. Five valid plans were affected, including selected current-mirror-OTA candidates. | 38 completed rows, three interrupted jobs, original 48 + 12 planned denominator; [record](INTERRUPTED_v3.json), [archive](interrupted_formal_v3.tar.gz). |
| `formal_v4` | `825cbc25dd5df3b630c17757b33f57cf19bdf862` | Final corrected interface; all 48 primary + 12 default + 6 latency jobs completed. | Twelve fresh requests and all layout rows executed under one frozen runtime; [reviewed final results](REVIEWED_RESULTS.md). |

The v3 trial reused all twelve v2 responses with identical request hashes and
made zero API calls. Its actual linear-equalizer seed-100 control drawing
confirmed that the mirror repair preserved the reflected layout and all
attributes with zero severe defects or warnings. That is engineering evidence,
not a replacement model-quality row.

The v4 repair changes only `probe/m3/agent.py` in the runtime. It explicitly
documents `L/R` (and `left/right`) in the host's local reference frame, distinguishes
independent top/bottom bands, rejects unknown attachment sides, and records
each block's requested and effective interpretation and precedence. The legal
layout grammar is unchanged. The model, endpoint, thinking mode, output limit,
timeouts, candidate budget, sampler, selection, cases and layout seeds are
unchanged; [the freeze check](REQUEST_CONTRACT_FREEZE_v4.json) verifies this.

All twelve v4 request hashes differ from v3, so v4 obtains twelve fresh responses.
The first two prespecified cases, 5T and linear equalizer, were checked with both
arms at seed 0 and eight unique outcomes per arm. Both responses were valid;
all eight saved raw/display files verified and were fully visible. Linear's
explicit `right` attachment and three independent bottom/top/main arrangements
were observed in the actual candidate stream; see the
[interface audit](INTERFACE_SMOKE_AUDIT_v4.json). These two exact responses count
once among the final twelve. The four small-budget layout rows remain separate
and are never reused as primary rows.

No response is selected by geometric outcome, and no truncated response is
silently replaced. The final comparison uses every newly frozen response under
the existing fallback policy, including failures. API costs retain the earlier
8192-token capacity diagnostic, the superseded 16384-token requests, and the new
v4 requests as separate phases. Two layout seeds sharing a response do not incur
or count as two model calls.

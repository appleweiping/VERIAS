# A115 observer precision — source-independent stored geometry and certified transport

Status: Astra ruling for root review/acceptance, external only. Root concurs with literal attached endpoints, no inverse6g reconstruction, and topology-preserving numeric transport. No repository edits, generation/routing/native invocation or archived experiment rerun occurred. This amendment refines the pure observer API; it does not enable A114/A115 shared-gate or native-writer integration before their scheduled reviews.

## Decision

Use exact rational interpretation of supported **stored geometry semantics**, including literal stencil constraint fractions and actual attached-edge endpoint overrides. Support straight segments with rational endpoints, including tiny oblique segments caused by serialization. Do not substitute LIB coordinates, infer intended thirds, use a pixel epsilon, or require every stored coordinate to be a fixed point of the native number formatter.

Keep stored and native-transport geometry separate. A native encoding may change numerical coordinates within its explicitly measured serialization error only when a source-independent transport certificate preserves all relevant connectivity/contact structure. Closing a real microgap or introducing/removing a contact is a precision-loss failure, never a repaired electrical connection. Raw source-net incidence has no role in this certificate.

## Inspected evidence

- `symbols.py:535–538` writes named stencil connection fractions with `.6g`. For local y20 in a height60 symbol the stored fraction is0.333333, and the exact product is19.99998, not20.
- `drawio.py:510–522` writes `entry/exitX/Y` with the same `.6g` and also writes redundant free sourcePoint/targetPoint coordinates with `_n`, which rounds nonintegers to0.001.
- `drawio.py:1109–1116` explicitly gives attached terminals precedence over free points; `_terminal_point` applies the stored entry/exit fractions and flips. The attachment must reference an actual existing object and a uniquely identified stored constraint/anchor. A nearby pin or a source-net claim is insufficient.
- `drawio.py:624–635` currently substitutes a matching LIB symbol when dimensions are within0.5 and every pin within0.6. The new independent observer must not use that substitution. `extract.py:TOL=1.5` and legacy contact tolerances also remain outside it.
- `eda/xschem.py:150–155` currently converts to binary64, emits an integer if within1e-6 of it, otherwise formats four decimal places. Wire coordinates, placement origins and local symbol pin-box bounds use this formatter. Composed actual pin coordinates therefore cannot be modeled as just one rounding of the original world coordinate.

Actual saved-byte example, read only: `tests/round7/fixtures/charge_pump_hierarchy.drawio`, SHA256 `16242136f57dadc2f387490bf1491d2710a548a63683ce4c2ee098b0782b5e14`. `dev_I0` has geometry x1100,y280,w80,h60, VIN1 constraint(0,0.333333). `w59` references source=dev_I0 with exit(0,0.333333), sourcePoint(1100,300), intermediate point(800,300). Its attached endpoint is exactly(1100,299.99998), equal to the actual stored pin. The redundant300 coordinate is not authoritative. The first leg is a genuine tiny oblique segment in stored semantics. VIN2 at0.666667 analogously gives320.00002; w79 carries the matching entry fraction. No guess of the pre-serialized20/40 is necessary.

This explains why literal exact observation need not break ordinary attached pin connections. A free endpoint at300 without a matching real attachment is a different case and must not be joined to299.99998 by tolerance. The example does not establish that every old artifact will pass the new observer or native transport.

## Stored-observation rules

1. Parse finite numeric lexemes exactly as rationals; apply supported parent translations, actual shape scaling and orthogonal flips/rotations algebraically. Unsupported transforms, malformed numbers or ambiguous attachment roles are explicit unsupported/error results. No implicit snap to an integer or route grid.
2. For a valid attached edge, compute its endpoint from the actual referenced object's connection semantics, using stored entry/exit fractions and permitted offsets. Verify the referenced constraint/anchor from that object's actual serialized content. Preserve redundant free-point lexemes as provenance, but do not use them as the endpoint or call their difference an electrical gap. If an attachment is absent, use the free endpoint literally. A nonexistent/ambiguous claimed attachment does not authorize nearest-pin repair.
3. Connection constraints are the stored electrical contacts; foreground stencil stroke endpoints are separately observed rendering geometry. A tiny difference between those representations is disclosed, not solved by replacing the constraint with a foreground or LIB point. Actual rendering does not imply that every visually touching black pixel is electrically joined.
4. Implement exact straight-segment predicates for arbitrary rational slopes, not only horizontal/vertical lines. Use exact orientation/cross products and collinear-overlap/point-on-segment tests. Retain the supported file's electrical junction semantics: proper crossing alone is not a join, while real terminal/anchor/end/dot contacts are handled explicitly. Unknown curves/perimeter attachment behavior remains unsupported until independently specified. No “almost horizontal” branch is allowed.
5. Preserve the physical-component partition before real same-name electrical-label union, actual terminal/anchor incidence and orphan wire components. Hidden wire-net metadata and expected source topology cannot create a contact or rename an observed component.

The claim is exactness with respect to these supported serialized rational geometry semantics. It is not exact recovery of the producer's pre-serialization real coordinates, arbitrary diagrams.net renderer behavior, or physical electron conduction. Current N2S SVG rendering uses binary64 and may read via LIB substitution; it is not an independent authority for replacing the stored observation. Unsupported browser/runtime semantics must remain labelled rather than guessed.

## Native numeric transport policy

Pure observation returns raw rational geometry and its contact evidence. A separate transport adapter supplies an explicit `CodecSpec` and a lineage map from raw observed entities to the emitted native entities. It must operate on that observed graph, not an expected Circuit. The certificate is checked against the exact coordinates decoded from **actual emitted native bytes** (including local symbol pin-box centers, placement origins and transforms), rather than a predicted Q(world-coordinate) shortcut. Later real native extraction remains independently required for N_strict.

The old formatter is a compatibility codec, not the observer's contact tolerance. Its nominal noninteger quantum is1e-4 coordinate unit. A single four-decimal formatting operation contributes at most5e-5 plus binary64 conversion/operation error; the integer branch contributes less than1e-6 plus that floating error. For `.6g`, a normalized value u has a nominal rounding half-unit0.5×10^(floor(log10(abs(u)))−5); multiply by actual dimension to express the local error. At u≈1/3,h60 the nominal half-unit is3e-5 and the literal observed error from20 is2e-5. These bounds describe serialization loss only. They NEVER define an allowed contact gap or justify inverse-rounding a stored coordinate.

Report actual per-coordinate displacement as an exact rational difference of raw versus decoded-native values. For local-symbol plus placement-origin paths, report the composed displacement, not the single-token bound. Where binary64 arithmetic/tie behavior cannot be certified by the adapter, use direct emitted-byte observation and fail an uncertifiable bound; do not assume arithmetic is exact. The native implementation's connection semantics must still be checked by future actual native validation; this read-only amendment claims no new tool result.

A source-independent transport certificate must verify all of the following:

- Every raw device terminal, real electrical label/anchor and wire component has complete emitted-entity lineage; no invented source-named label and no dropped orphan component.
- The raw physical component partition and decoded-native physical partition correspond under that lineage, BEFORE same-name joins. After real-label joins, their electrical partitions also correspond.
- Terminal/anchor attachment to wire components and to each other is unchanged. This includes isolated terminals and unused actual boundaries, without consulting expected source incidence.
- Exact geometric contact classifications are preserved for relevant entity pairs: end-on-segment, terminal/anchor-on-segment, collinear overlap, real dot contact and proper-crossing-versus-contact. A new T-contact or merged near-parallel wire is a failure even if expected source terminals already happened to belong to the same net. Comparing only source-known terminal classes is insufficient.
- Every dimensional/style change is allowed by the declared codec and bounded. A change in a source-required physical layout property remains subject to the separate layout observer, not waived by connectivity preservation.

A zero-length segment or collapsed tiny representational stub may be recorded as bounded format loss only if the explicit lineage quotient preserves all physical/electrical components, terminal/anchor attachment and contact classifications. It may not drop an orphan component, swallow a distinct isolated terminal/anchor or mask a crossing/contact change. If an isolated wire collapses geometrically, preserve its observed point/component record or reject transport; never silently delete it. Record each permitted collapse and its displacement. This narrowly avoids rejecting harmless nominal roundoff while preventing a blanket segment-removal exception.

If any certificate property fails, return `native_transport_precision_loss` with raw/emitted coordinates and changed incidence. Do not edit the raw graph, attach source labels, move another endpoint, or silently increase tolerance. The raw geometry observation remains available; native support for that artifact is blocked pending an explicitly improved codec. A source-circuit comparison occurs only AFTER observation/certification and cannot rescue transport.

## Microgap controls and honest limits

Future pure tests should cover these cases; this amendment ran none:

- Literal attached constraint0.333333 in h60 and the same literal exit fraction: exact contact at19.99998; redundant freepoint20 is not a gap.
- Change only redundant freepoint: electrical observation stays unchanged, with the ignored lexeme recorded. A byte mutation need not be an electrical mutation.
- Detach the edge and place its free endpoint20 against pin19.99998: raw gap2e-5 remains a gap. If four-decimal native transport merges them, the certificate fails; no N_strict pass.
- Change the actual attachment fraction or actual pin constraint alone: rational mismatch remains distinguishable at any nonzero representable decimal displacement. If a format-defined attachment still legitimately denotes the same pin, evaluate that semantics explicitly rather than pretending to test a gap.
- Gap20 versus20.00001, near T-junction, two orphan components, and tiny proper crossing changing into endpoint contact: raw observation retains each distinction; native collapse is rejected by source-free contact/component tests.
- Genuine harmless stub collapse and coordinate drift with unchanged contact/component structure: retain a bounded-loss record and permit transport, rather than demand `Q(x)==x`.

The stored observer has no fixed pixel tolerance: it distinguishes exact finite rational lexemes within its supported format. Native four-decimal transport is lossy; there is no universal promise that it preserves every gap below1e-4, and even a larger gap must be checked after composed transforms. There is likewise no single positive threshold below which all gaps are automatically merged. Exact raw-versus-native contact certification, not a guessed global epsilon, decides support. Binary64 range/resolution restrictions are explicit codec constraints.

## Writer alternatives and API/dependency boundary

Do not make a writer fraction-precision change a prerequisite for the pure observer. Increasing `.6g` to more digits may reduce visual/numeric error but cannot make an arbitrary rational such as1/3 a finite exact decimal; it must not become permission to infer the intended rational. A later writer/codec can use a documented exact attachment/offset representation or a more precise output format only after actual format semantics and native support are verified. Consistent producer serialization and transport certificates are preferable to reader-side repair. Such a change has its own source/config freeze and actual validation; no regeneration is authorized here.

Suggested pure API, independent of A114:

- `observe_saved(bytes, FormatSpec) -> RawObservedGeometry` with exact points, segment/constraint/attachment provenance, source-independent component IDs, real labels and unsupported findings.
- `decode_emitted_geometry(native_bytes, symbol_bytes, NativeFormatSpec) -> EmittedGeometry` with exact decoded local/world geometry and lineage checks.
- `certify_transport(raw, emitted, CodecSpec, lineage) -> TransportCertificate` carrying source-free component/contact comparisons, exact displacements, permitted collapses and precision-loss findings.

Neither pure function needs A114 source contracts, producer applied flags or expected net incidence. Later A114/A115 gates consume these observations/certificates and compare required layout/source contracts; integration remains scheduled after the reviewed hooks. Keep separate raw/stored/transport hashes and separate source-comparison results. Legacy reader behavior and historical evidence are not silently reclassified.

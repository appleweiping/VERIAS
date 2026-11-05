# A110 read-only clearance diagnosis

Scope: the two existing M8/M10 captions only. No source edit, proposed-offset
evaluation, new draw.io derivative, routing, placement or candidate search was
performed. Original actual SVG shapes were cropped/rendered and isolated to
measure ink. A107's failed derivative and its prior measurements remain unchanged.

## Original captions really intersect junction ink

The original presentation remains SHA256
`4b9ff54b90f2c39cc164ecf14f536a0d39581ed77b5601fe21d1e16d0ce9d3bf`.
Its unchanged SVG captions have baselines306.24/320.64/335.04 and anchors1238
(M8, end) or1402(M10, start). Their `wr=600n` ink intersects the actual radius3
junction at(1240,330) or(1400,330).

`ORIGINAL_INK.json` records separate unchanged-caption and unchanged-junction
mask intersections. Even at native1x and dark-core luminance<128 there are two
shared pixels per caption. At4x there are27 shared pixels for M8 and24 for M10.
The native/enlarged original region PNGs show M8's final `n` and M10's initial
`w` meeting their junctions. The nearby wire-only masks have zero intersections
at the recorded thresholds; the actual dot is the demonstrated original contact.

Thus changing whether a junction competes for G4 ownership cannot by itself
make the original captions readable. The ontology question and this physical
ink collision are separate.

The junctions are actual three-branch `net18` routing contacts,20px below the
actual source terminals at y310. M8's contact joins the source lead, the run
to(1400,330), and the branch through(1240,350) to(1080,350). M10's joins its
source lead, that same y330 run, and the branch through(1400,340) to the other
source at(1560,310). The original caption bottom is337.2, so its last line
occupies the branch-junction band. The diagnostic does not propose moving a dot.

## The current near-owner pocket has no robust positive reserved clearance

Let `t` be the whole caption's top, `H=43.2`, and `g>=0` its horizontal gap from
the owner's outward source-stroke boundary. Consider only the demonstrated
near-owner pocket: caption below the y280 bulk segment, above the junction, with
vertical overlap with its owner. This restriction matters.

The first-line box crosses the actual y280 bulk segment in this pocket. The
unchanged G5 one-pixel shrink therefore requires `t+1>280`, or `t>279`.
The owner distance is `g`. For `0<=g<=3`, the text and junction boxes overlap
horizontally, so the unchanged G4 condition is

```
327 - (t + 43.2) - g >= 4
t <= 279.8 - g
```

Combined with G5 this requires `g<0.8`. For `g>=3`, while the same below-gate
pocket assumptions still hold, the horizontal distance to the dot box is `g-3`:

```
327 - (t + 43.2) >= sqrt((g+4)^2 - (g-3)^2)
                      = sqrt(14*g + 7)
t <= 283.8 - sqrt(14*g+7)
```

Already at g3 the upper bound is276.8, incompatible with t>279.

The actual source symbol lead is centered exactly on its owner bbox boundary:
x1240(M8) or1400(M10), y292..310, followed by the vertical source wire to330.
Its1.6px stroke extends0.8px into the caption side. Reserving the entire caption
box at a strictly positive ink clearance `c` therefore needs `g>=0.8+c`, which
contradicts the pocket's `g<0.8` for every positive c.

This is a robust box-reservation conclusion, not an exact font-outline theorem.
For actual ink, let `b` be the smallest facing-side ink inset from the estimated
caption box. The necessary horizontal inequality becomes

```
g + b >= 0.8 + c
0.8 + c - b <= g < 0.8
```

A107's isolated4x measurements put M8's facing inset near0.15px and M10's
`wr=600n` inset near0px. Their measurement precision is about0.25px. A possible
M8 sliver for c<0.15px is smaller than this precision and is not verified visible
clearance. M10 has no measured positive inset to exploit. No new point was tested.
For any clearance at or above the0.25px measurement scale, neither caption has
a demonstrated feasible interval in this pocket.

In general the pocket requires
`dot.top - gate.y > H + 3 + g`; actual47px permits only g<0.8. This identifies
the missing vertical slack if a future design reserves positive horizontal
clearance. It does not authorize a route change or prescribe a new gap.

## Other regions have not been exhausted

The t>279 premise only holds when the first-line box intersects the relevant
y280 segment. It cannot be imposed globally. In particular, M8 has y280 spans
x1120..1210 and x1230..1240, with a20px gap. Its short first line has estimated
width14.4, while the attribute lines are lower and wider. A line-specific
configuration that uses that horizontal gap is analytically a different region;
it was not probed. M10's name is21.6px wide and its outward y280 segment runs
x1400..1420, so its geometry is different. Neighbor ownership also constrains
larger horizontal displacements. These observations are not accepted proposals.

Actual obstacles on each owner's other three sides include:

| Owner and side | Actual nearby obstacles |
|---|---|
| M8 right | M10 body(1360,250,1400,310), leaving an80px inter-body gap versus86.4px caption width; gate path(1280,280)-(1300,280)-(1300,250)-(1340,250), plus vertical x1320,y230..280 and its y280 run to1360. |
| M8 above | Source lead x1240,y230..250; dot21(1237,227,1243,233); y230 run x1240..1320; x1230,y210..280; overhead y220 run x1210..1240 and y210 run x1230..1310; dot23(1207,227,1213,233) and dot47(1227,207,1233,213). |
| M8 below | Source lead x1240,y310..350; dot16(1237,327,1243,333); y330 run x1240..1400 and y350 run x1080..1240. Below-dot G4 competition also remains relevant even outside actual ink contact. |
| M10 left | M8 body(1240,250,1280,310), again80px inter-body gap; gate path(1360,280)-(1320,280)-(1320,230), plus M8's x1300,y250..280 path and y250 run x1300..1340. |
| M10 above | Source lead x1400,y230..250; dot27(1397,227,1403,233); y230 run x1340..1510; overhead y220 run x1310..1570; x1420,y220..280; dot34(1417,217,1423,223). |
| M10 below | Source lead x1400,y310..340; dot15(1397,327,1403,333); y330 run x1240..1400 and y340 run x1400..1560. |

`OTHER_SIDE_OBSTACLES.json` contains the actual local body/segment listing, not
an optimized or complete feasible-region decomposition. Original A097/A107 finite
proposals and this near-owner inequality do not exhaust the whole owner-distance
<=40 neighborhood, corner regions, or line-specific inter-segment gaps. A global
caption-only impossibility claim is unsupported. The evidence establishes an
actual original dot collision and insufficient robust clearance in the attempted
near-owner pocket; the parent/Astra must choose the next bounded design.

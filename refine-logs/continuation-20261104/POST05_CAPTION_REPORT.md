# Post05 decorative OTA pin-caption correction

Fresh derived artifact from immutable SCbench pilot03. Original source, all14 actual saved page electrical attributes, physical pin coordinates/order, instance/body geometry, nontext primitives, wires, dots and boundary objects compare identically. No reroute, generation search or additional placement candidate was performed.

Only actual xi0 stencil text `vbiasn` changed its local anchor from(278.6,152) to(244.4,152), to the left of its existing terminal column. Adjacent `vbiasnd` stays at its original right-side anchor. Source pins/roles remain distinct; neither decorative text nor source metadata supplies connectivity. Actual page108 viewport was rerendered and visually inspected: the captions are separate.

The reusable producer correction is R3/recognizedOTA only, triggered by an estimated real same-row caption overlap. It requires the proposed opposite-side caption to stay inside the glyph and clear all other same-row captions. Nontrigger andR2 bytes remain unchanged. Six new tests cover actual collision,H/V serialized text/pins, idempotence and exact unchanged controls; combined targeted checks:64passed in12.89s. Snapshot, exact diff andJUnit are preserved here.

Fresh actual saved hierarchy and actualXschem descent both pass76devices/254ordered roles with full attributes and strict physical-symbol inventory. The complete derived bundle is `pages/hierarchy.drawio`; presentation assets are `pages/top.svg` and`pages/top.png`; actual native is `native/top.sch`. REPORT.json binds original/derived hashes and each unchanged electrical page. This does not add an original-model numerical simulation claim.

All48 distinct selected saved figures were scanned for this actual recognizedOTA caption pattern. Only this SCbench rootxi0 triggered; the other selected OTA figures remain untouched. Full scan paths/receipt:SELECTED_OTA_SCAN.json.

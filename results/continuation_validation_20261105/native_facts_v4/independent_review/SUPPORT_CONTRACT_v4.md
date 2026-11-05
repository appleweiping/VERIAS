# Native facts v4 support boundary

Pure text, map and actual-format descriptor observations only. No writer, source comparator, physical observer or native execution integration.

Node scalars are bounded to ASCII letters/digits and _./:!#%+-. Quoted, expression, bus and other spellings remain raw with native_node_scalar_unsupported. This is an explicit supported subset, not a claim to cover every SPICE dialect identifier.

Inline semicolon comments end at physical newline; quoted/braced semicolons are retained. Bare-parenthesis semicolons remain raw with native_ambiguous_parenthesized_semicolon because their native dialect interpretation is unverified. Interposed standalone comments/blank lines before + remain explicitly unsupported, with no silent pass.

RawToken.raw and ordinary positional/keyed field values are logical joined text with synthetic LF and removed continuation markers. RawNativeDeck.raw_bytes, original statement raw and physical token spans retain exact input syntax. NativeTail retains the original complete physical span. No numeric normalization, parameter default or source-incidence input is used.

All public record fields enforce their declared immutable types. Map import rejects unknown fields at every nested boundary instead of dropping them. This revision responds to independently frozen R1–R3 findings; passing the independent author's controls as an executor is not a fresh independent code-review verdict.

The first active `.end` outside an opaque control region terminates deck observations. All later statements remain in the exact raw ledger; meaningful trailing syntax is `inactive_after_end` with `native_statement_after_end` and cannot add active cards, globals, subcircuit definitions or transport interfaces. Blank and star/semicolon comment trailers are allowed. A transport-looking star comment after termination remains only a comment. `.end` with extra logical tokens still terminates and carries `native_invalid_end`. Inactive `.ends` cannot repair a previously unclosed subcircuit.

Control regions are opaque until the first `.endc`. Their internal `.end` is data; nested `.control` text is not interpreted as a stack, and this module does not execute or validate a control language. An extra `.endc` outside that region is diagnosed.

R4 is corrected in this staged revision. The independently authored 28 and 52 controls pass on executor replay; this does not constitute fresh independent review or promotion. No actual native/simulation/generation run or original repository source edit occurred.

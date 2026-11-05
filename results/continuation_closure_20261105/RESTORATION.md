# Source restoration and relocation limits

No network retrieval, native execution or relocated replay was performed for this
package. Use RESTORATION_INPUTS.json and the preserved CASE_LEDGER/FUTURE_DEV_INPUT_SCOPES
records to identify each exact repository commit and source-relative path.
Retrieve only the eight admitted records; this is not authorization to inspect
reserve/TEST material or select replacements. Preserve bytes and compare SHA256
against the recorded source hash before using any restored file.

For a licensed local checkout, the conceptual source operation is:

```text
git -C <licensed-checkout> show <recorded-commit>:<recorded-source-path>
```

Save into a new restoration directory and compare the recorded checksum; do not
overwrite the historical source evidence. Obtain required AG port lists, SG
source symbols and the original Mick ASC from the same pinned provenance. Their
complete required path/hash list is in the unchanged oracle EXPECTED_FREEZE.json.
The included coordinate-free Mick manifests and source goldens are not proof that
an original native application was executed.

The Mick audit also requires three original ASY files. Its official IV4.23l
package source URL, package hash, exact embedded asset names and asset hashes are
preserved in OFFICIAL_IV_STATIC_EXTRACTION_02.json. The package was originally
statically inspected without running the installer. Whole-software terms do not
establish permission to redistribute isolated assets, so the ASY files, model
library, executable and installer are excluded. Restore privately under applicable
terms, or leave that original-source dependency explicitly unavailable. Do not
replace it with present-day symbols/models and claim an unchanged source audit.

N2S_SOURCE_ORACLE_DIR selects the directory containing the unchanged frozen oracle
manifest. That manifest intentionally retains absolute historical source paths.
Using a new filesystem therefore needs either restoration of those paths or a
separately reviewed relocation layer that preserves all content hashes. No such
relocation layer was implemented or tested here. Existing source-only unit tests
and completed historical receipts keep their own narrower evidence scopes.

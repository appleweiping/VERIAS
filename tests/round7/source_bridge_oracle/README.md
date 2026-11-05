# Source bridge frozen regression inputs

These are byte-identical copies of the pre-implementation source/bridge goldens and the eight bounded producer fixtures required by the tests. Historical absolute paths inside JSON remain provenance identities; the test reader resolves their bytes under this directory and never falls back to the original temporary locations. No expected values, source fields or assertions are rewritten. The original freeze hashes remain mandatory.

The compact inputs include author-reentered Spectre source (AG), coordinate-free LT manifests (MICK), selected upstream SPICE sources (SG), and limited connection JSON (CI2N). Original images, model libraries and additional circuit data are not included. Upstream attribution and redistribution scopes are retained in LICENSE_SCOPES.json. This regression package is part of the user-authorized private repository checkpoint; it does not establish public image/model redistribution rights.

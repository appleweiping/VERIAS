"""Package a frozen 39-pair review run using an explicit evidence allowlist.

The output must be new. Original receipts are copied byte-for-byte, including
their absolute paths; ARCHIVE_INDEX.json explains the relocation and hashes all
payload entries. No installation, generation, test execution or publication occurs.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
INDEX_NAME = "ARCHIVE_INDEX.json"
SOURCE_SUFFIXES = {".py", ".sh", ".tcl", ".json", ".txt", ".md", ".yaml", ".yml", ".toml"}
BLOCKED_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", ".cache", "cache",
                ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".ssh", ".aws",
                ".config", ".local", "tool-home", "home", "sys", "proc", "dev",
                "eda", "eda-cache", "bootstrap", "pdk", "pdk-sources", "slide-assets"}
BLOCKED_SUFFIXES = {".pyc", ".pyo", ".so", ".a", ".o", ".dll", ".exe", ".bin", ".pyd",
                    ".dylib", ".class", ".conda", ".whl", ".zip", ".gz", ".bz2", ".xz", ".tar"}
PUBLIC_ENV_TEMPLATES = {ROOT / "scripts/cloud" / name for name in ("env.sh", "eda-env.sh", "pdk-env.sh")}

# Original attempts/candidates are retained, not just the final selected figures.
REQUIRED_CLOUD_DIRS = (
    "round5/input-preparation", "round5/run-01", "round5/run-02-repairs",
    "round5/run-03-filter-repair", "round5/run-05-vga-continuation",
    "round5/run-08-visual-repairs", "round5/run-09-tree-l1-filter",
    "round5/run-10-ground-semantics-filter", "round5/verified-regression",
    "round5/run-12-review-wired-filter", "round5/final-inputs",
    "round5/final-verification", "round5/final-verification-v2", "native-harness",
)
REQUIRED_CLOUD_FILES = (
    "round5/verified-regression/acceptance/acceptance.xml",
    "round5/verified-regression/acceptance/acceptance.log",
    "round5/verified-regression/driver.log",
    "round5/verified-regression/round45.xml",
    "round5/verified-regression/round45.log",
    "round5/final-verification/acceptance/acceptance.xml",
    "round5/final-verification/acceptance/acceptance.log",
    "round5/final-verification/driver.log",
    "round5/final-verification/round45.xml",
    "round5/final-verification/round45.log",
    "round5/final-verification-v2/acceptance/acceptance.xml",
    "round5/final-verification-v2/acceptance/acceptance.log",
    "round5/final-verification-v2/driver.log",
    "round5/final-verification-v2/round45.xml",
    "round5/final-verification-v2/round45.log",
)
OPTIONAL_CLOUD_DIRS = (
    "round5/run-04-vga-continuation", "round5/run-06-singleton-repair",
    "round5/run-06-singleton-repair-sc", "round5/run-07-singleton-rail-guard-sc",
    "round5/final-regression", "round5/post-readability-regression",
    "round5/native-regression-final", "round5/native-registry-replay",
    "round5/registry-runner-integration", "round5/vga4-card-repro",
    "CAMPAIGN_REVIEW_EVIDENCE", "REALIZATION_REVIEW_evidence",
    "registry-harness", "inferred-boundary-harness", "mos-pin-role-sc-target1",
    "visual-fallback-probe", "whole-deck-interface-probe", "ground-port-probe",
    "round5/tree-l1-regression", "round5/sc-binding-bounded-diagnostic",
    "round5/resolved-rail-names-native-fixture",
    "round5/extraction-alias-context", "round5/extraction-alias-namebound-replay",
    "round5/run-11-single-candidate-filter",
    "remaining-primitives-sources", "literature-refresh",
    "route-heuristic-probe", "route-heuristic-baseline",
    "round5/run-09-tree-l1-filter", "round5/tree-l1-regression",
)
OPTIONAL_CLOUD_FILES = (
    "CAMPAIGN_CODE_REVIEW.json", "F1_REVIEW.json", "F1_REVIEW_ROUND2.json",
    "F1_REVIEW_ROUND2_tests.xml", "F1_REVIEW_repro.py", "F1_REVIEW_repro_result.json",
    "F1_REVIEW_ngspice.log", "F1_REVIEW_partial_tran.raw",
    "REALIZATION_REVIEW.json", "REALIZATION_REVIEW_tests.xml", "REALIZATION_REVIEW_check.py",
    "FINAL_SLIDES_01_23_REVIEW.json", "FINAL_SLIDES_24_46_REVIEW.json",
    "FINAL_PRESENTATION_REVIEW.json", "FINAL_SLIDES_CASES_REVIEW.json", "FINAL_SLIDES_DETAILS_REVIEW.json",
    "SINGLETON_IMPLEMENTATION_REPORT.json", "VISUAL_READABILITY_DESIGN.md",
    "ROUTER_HEURISTIC_DESIGN.md", "tree-heuristic-tests.xml",
    "SC_GROUND_BINDING_DESIGN.md", "EXTRACTION_ALIAS_CONTEXT_DESIGN.md",
    "A042_BINDING_REPAIR_RECEIPT.json", "resolved-rail-names.diff",
    "A043_NAME_BOUND_FIX.md", "REVIEW_WIRED_SELECTION_DESIGN.md", "review-wired-selection.xml",
    "resolved-rail-names-focused.xml", "resolved-rail-native-fixture.xml", "resolved-rail-unit.xml",
    "FINAL_PRESENTATION_REVIEW.json", "FINAL_SLIDES_CASES_REVIEW.json", "FINAL_SLIDES_DETAILS_REVIEW.json",
    "round5/run-08-live-stack.txt", "round5/sc-old-normal-incidence.json",
    "round5/run-09-tree-l1-filter.log", "round5/run-10-ground-semantics-filter.log",
    "round5/run-11-single-candidate-filter.log", "round5/run-12-review-wired-filter.log",
    "round5/run-10-live-stack.txt",
    "GROUND_PORT_DESIGN.md", "WHOLE_DECK_INTERFACE_DESIGN.md", "REMAINING_PRIMITIVES_AUDIT.md",
    "DIRECTION.md", "LITERATURE_REFRESH.md", "aris-process-audit.md", "dataset-audit.md",
    "history-audit.md", "ngspice-audit.md", "mos-pin-role-diagnosis.md",
    "eda-packages-verified.json", "pdk-symbols-final.xml", "pdk-symbols-xschem.xml",
    "mos-pin-roles.xml", "mos-pin-role-engine-regression.xml", "singleton-focused.xml",
    "singleton-boundary-override.xml", "singleton-boundary-override.diff", "singleton-r2-baseline.json",
    "realization-provenance.xml", "realization-provenance-regression.xml",
    "realization-provenance-native-followup.xml", "f1-simcheck-completion.xml",
    "native-harness-controls.log", "native-harness-strict-tests.log", "native-harness-ground-tests.log",
    "native-harness-boundary-tests.log", "native-harness-structure-tests.log",
    "round5/final-new-regression.xml", "round5/native-registry-context.xml",
    "round5/native-registry-regression.xml", "round5/resume-reporting-regression.xml",
    "round5/netlabel-roundtrip-validation.json", "round5/cloud-helper-startup.log",
    "round5/run-01.log", "round5/run-02-repairs.log", "round5/run-03-filter-repair.log",
    "round5/run-04-vga-continuation.log", "round5/run-05-vga-continuation.log",
    "round5/run-06-singleton-repair.log", "round5/run-06-singleton-repair-sc.log",
    "round5/run-07-singleton-rail-guard-sc.log", "round5/run-08-visual-repairs.log",
    "round5/run-09-tree-l1-filter.log", "round5/run-08-live-stack.txt",
)


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def require_plain(path, boundary):
    """Required corpus/manifest paths must not traverse a symlink."""
    relative = path.relative_to(boundary)
    current = boundary
    if current.is_symlink():
        raise ValueError(f"Required root is a symlink: {current}")
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"Required input is a symlink: {current}")
    if not path.is_file():
        raise ValueError(f"Missing required file: {path}")


def load_corpus(repo):
    dataset = repo / "data/align_pairs"
    path = dataset / "manifest.json"
    require_plain(path, repo)
    manifest = json.loads(path.read_text(encoding="utf-8"))
    pairs = manifest["pairs"]
    ids = [row["id"] for row in pairs]
    if len(ids) != 39 or len(set(ids)) != 39:
        raise ValueError("Expected exactly 39 distinct original pair IDs")
    originals = {}
    for pair in pairs:
        for group in ("images", "netlists"):
            for row in pair[group]:
                relative = Path(pair["id"]) / row["file"]
                if relative.is_absolute() or ".." in relative.parts:
                    raise ValueError(f"Invalid manifest file path: {relative}")
                source = dataset / relative
                require_plain(source, dataset)
                if source in originals or digest(source) != row["sha256"]:
                    raise ValueError(f"Duplicate or changed original corpus file: {source}")
                originals[source] = {"id": pair["id"], "kind": group, "sha256": row["sha256"]}
    if len(originals) != 93:
        raise ValueError(f"Expected 93 original manifest files, found {len(originals)}")
    return path, manifest, ids, originals


class Selection:
    def __init__(self):
        self.files = {}
        self.skipped = []
        self.roots = []

    def add(self, source, archive, category, *, required=False, source_only=False):
        source, archive = Path(source), str(archive).replace(os.sep, "/")
        if archive.startswith("/") or ".." in Path(archive).parts:
            raise ValueError(f"Unsafe archive path: {archive}")
        if source.is_symlink():
            self.skipped.append({"source": str(source), "archive_path": archive, "reason": "symlink_not_followed"})
            if required:
                raise ValueError(f"Required evidence root is a symlink: {source}")
            return
        if not source.exists():
            self.roots.append({"source": str(source), "archive_path": archive, "category": category,
                               "status": "missing_optional", "required": required})
            if required:
                raise ValueError(f"Missing required evidence: {source}")
            return
        self.roots.append({"source": str(source), "archive_path": archive, "category": category,
                           "status": "selected", "required": required})
        self._walk(source, archive, category, source_only)

    def _walk(self, source, archive, category, source_only):
        reason = None
        name = source.name.lower()
        if source.is_symlink():
            reason = "symlink_not_followed"
        elif source.is_dir():
            if name in BLOCKED_DIRS:
                reason = "excluded_directory"
            else:
                for child in sorted(source.iterdir()):
                    self._walk(child, archive + "/" + child.name, category, source_only)
                return
        elif not source.is_file():
            reason = "non_regular_file"
        elif (name.startswith(".env") or name.endswith(".env")
              or name in {".netrc", ".npmrc", ".pypirc", "id_rsa", "id_ed25519"}
              or any(word in name for word in ("credential", "secret", "token"))):
            reason = "environment_or_credential_file"
        elif name.startswith("untracked_api_probe") and name.endswith(".py"):
            reason = "untracked_connectivity_probe"
        elif (name.endswith("env.sh") or name == "env.json") and source not in PUBLIC_ENV_TEMPLATES:
            reason = "runtime_environment_file"
        elif source.suffix.lower() in BLOCKED_SUFFIXES:
            reason = "binary_archive_or_cache_file"
        elif source_only and source.suffix.lower() not in SOURCE_SUFFIXES:
            reason = "outside_source_snapshot_extensions"
        else:
            with source.open("rb") as stream:
                magic = stream.read(4)
            if magic.startswith(b"\x7fELF") or magic.startswith(b"MZ"):
                reason = "native_executable"
        if reason:
            self.skipped.append({"source": str(source), "archive_path": archive, "reason": reason})
            return
        previous = self.files.get(archive)
        if previous is not None and previous["source"] != source:
            raise ValueError(f"Archive path collision: {archive}")
        if previous is None:
            self.files[archive] = {"source": source, "categories": {category}}
        else:
            previous["categories"].add(category)


def select_payload(repo, cloud, run, originals):
    selected = Selection()
    repo_archive = lambda path: "repository/" + path.relative_to(repo).as_posix()
    cloud_archive = lambda path: "cloud-evidence/" + path.relative_to(cloud).as_posix()
    for source in originals:
        selected.add(source, repo_archive(source), "original_corpus", required=True)
    for name in ("manifest.json", "inputs.json", "pair_check.json"):
        source = repo / "data/align_pairs" / name
        selected.add(source, repo_archive(source), "input_metadata", required=True)
    for relative in ("data/align_pairs/context", "data/raw/align_gold/LICENSE",
                     "data/raw/align_reference_schematics/LICENSE"):
        source = repo / relative
        selected.add(source, repo_archive(source), "source_context_and_licensing", required=True)
    for relative in ("src", "probe", "scripts"):
        selected.add(repo / relative, "repository/" + relative, "source_snapshot", required=True, source_only=True)
    for relative in ("implement-stage", "refine-logs/round5", ".aris/tools", ".aris/traces"):
        selected.add(repo / relative, "repository/" + relative, "stage_and_review")
    selected.add(repo / "tests/round5", "repository/tests/round5", "round5_regression_sources_and_fixtures", required=True)
    for relative in ("README.md", "CLAUDE.md", "AGENTS.md", "PROJECT_STATUS.md", "THIRD_PARTY.md",
                     "LICENSE", "LICENSE.md",
                     "requirements.txt", "requirements-review.txt", "docs/cloud-environment.md",
                     ".aris/aris-version.json", ".aris/reviewer.json",
                     ".aris/installed-skills-codex.txt", ".aris/skills-declined-codex.txt"):
        selected.add(repo / relative, "repository/" + relative, "configuration_and_pins")
    for name in ("ALIGN_39_Review.pptx", "ALIGN_39_Review.pdf", "SLIDE_MANIFEST.json", "README.md",
                 "SUMMARY.json", "SOURCE_PRESERVATION.json", "CASES.md"):
        relative = "results/round5_review/" + name
        selected.add(repo / relative, "repository/" + relative, "review_deliverable", required=True)
    for relative in ("results/round5_review/evidence", "results/round5_review/inputs",
                     "results/round5_review/ngspice-diagnostics", "results/round5_review/regression"):
        selected.add(repo / relative, "repository/" + relative, "portable_review_snapshot", required=True)
    selected.add(repo / "results/round3b_environment/tools", "repository/results/round3b_environment/tools",
                 "bootstrap_wrapper_sources", source_only=True)
    final_prefix = "cloud-evidence/round5/" + run.parent.name
    selected.add(run.parent, final_prefix, "final_run", required=True)
    for relative in REQUIRED_CLOUD_DIRS:
        selected.add(cloud / relative, cloud_archive(cloud / relative), "original_runs_and_native_evidence", required=True)
    for relative in REQUIRED_CLOUD_FILES:
        selected.add(cloud / relative, cloud_archive(cloud / relative), "verified_regression", required=True)
    for relative in OPTIONAL_CLOUD_DIRS:
        selected.add(cloud / relative, cloud_archive(cloud / relative), "review_and_regression_evidence")
    for relative in OPTIONAL_CLOUD_FILES:
        selected.add(cloud / relative, cloud_archive(cloud / relative), "review_and_regression_evidence")
    for name in ("env.sh", "eda-env.sh", "pdk-env.sh"):
        if (cloud / name).exists() or (cloud / name).is_symlink():
            selected.skipped.append({"source": str(cloud / name), "reason": "runtime_environment_not_allowlisted"})
    return selected, final_prefix


def verify_zip(path, index):
    """Independently reopen and rehash every payload entry, including generated notes."""
    with zipfile.ZipFile(path) as archive:
        expected = {entry["archive_path"] for entry in index["entries"]} | {INDEX_NAME}
        if len(archive.namelist()) != len(expected) or set(archive.namelist()) != expected:
            raise ValueError("Reopened ZIP has duplicate, missing or unexpected entries")
        if json.loads(archive.read(INDEX_NAME)) != index:
            raise ValueError("Reopened archive index differs from the generated index")
        for entry in index["entries"]:
            result, size = hashlib.sha256(), 0
            with archive.open(entry["archive_path"]) as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    result.update(block)
                    size += len(block)
            if size != entry["size"] or result.hexdigest() != entry["sha256"]:
                raise ValueError(f"Reopened ZIP hash mismatch: {entry['archive_path']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True, help="Final RUN_MANIFEST.json; all 39 pair records required")
    parser.add_argument("--cloud-root", type=Path, default=Path("/workspace/n2s-cloud"))
    parser.add_argument("--out", type=Path, default=ROOT / "results/round5_review/ALIGN_39_Evidence.zip")
    args = parser.parse_args()
    repo, cloud = ROOT, args.cloud_root.absolute()
    run, out = args.run.absolute(), args.out.absolute()
    # Do not allow an accidental broad archive of a checkout, home or system root.
    if run.parent.parent != cloud / "round5":
        raise ValueError("--run must be in a named direct child of --cloud-root/round5")
    require_plain(run, cloud)
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"Fresh output required; refusing to overwrite {out}")
    corpus_path, corpus, ids, originals = load_corpus(repo)
    manifest = json.loads(run.read_text(encoding="utf-8"))
    rows = manifest["pairs"]
    run_ids = [row["id"] for row in rows]
    if len(run_ids) != 39 or set(run_ids) != set(ids) or manifest.get("completed", 39) != 39:
        raise ValueError("Final run must contain exactly the original 39 IDs and be complete")
    requested = manifest.get("requested_ids", run_ids)
    if len(requested) != 39 or set(requested) != set(ids):
        raise ValueError("Final run requested_ids do not match the original 39 IDs")
    for pair_id in ids:
        record = run.parent / pair_id / "record.json"
        require_plain(record, cloud)
        if json.loads(record.read_text(encoding="utf-8")).get("id") != pair_id:
            raise ValueError(f"Wrong final record identity: {record}")
    selected, final_prefix = select_payload(repo, cloud, run, originals)
    mapping = [
        {"original_absolute_prefix": str(run.parent), "archive_relative_prefix": final_prefix},
        {"original_absolute_prefix": str(repo), "archive_relative_prefix": "repository"},
        {"original_absolute_prefix": str(cloud), "archive_relative_prefix": "cloud-evidence"},
    ]
    notes = ("# Evidence path mapping\n\nOriginal receipts are immutable byte copies; their absolute paths were not rewritten.\n"
             "Use the longest matching prefix below, then append the remaining relative path:\n\n"
             + "\n".join(f"- `{row['original_absolute_prefix']}` -> `{row['archive_relative_prefix']}`" for row in mapping)
             + "\n\nARCHIVE_INDEX.json records exact source-to-entry mappings, SHA256 and byte sizes.\n"
             "It is an evidence allowlist, not a claim that every absolute path in every receipt is bundled.\n"
             "Runtime environments, credentials, executable binaries, caches and symlink targets are excluded.\n"
             "The three public scripts/cloud/*env.sh templates are the explicit source-code exception.\n"
             "PPTX/PDF/images and simulator raw data are evidence payloads, not executable binaries.\n"
             "No foundry models, full PDK, Cadence installation or physical signoff is supplied.\n"
             "The index excludes its own hash to avoid circularity; its exact JSON and all payload hashes are checked on ZIP reopen.\n")
    index = {"schema": 1, "created_utc": datetime.now(timezone.utc).isoformat(),
             "path_mapping": mapping, "mapping_rule": "longest original prefix; receipts remain byte-for-byte unchanged",
             "original_corpus": {"manifest_archive_path": "repository/data/align_pairs/manifest.json",
                                 "manifest_sha256": digest(corpus_path), "source_commit": corpus["commit"],
                                 "source_repo": corpus["source_repo"], "pair_count": 39,
                                 "original_file_count": 93, "all_original_sha256_verified": True, "ids": ids},
             "final_run": {"source_manifest": str(run), "manifest_archive_path": final_prefix + "/" + run.name,
                           "manifest_sha256": digest(run), "code_commit": manifest.get("code_commit"),
                           "requested_ids": requested, "pair_count": 39, "summary": manifest.get("summary"),
                           "cases": []},
             "selected_roots": selected.roots, "skipped_entries": selected.skipped, "entries": [],
             "index_hash_scope": "Every payload entry; index itself excluded to avoid circularity"}
    out.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            created = True
            for archive_path, item in sorted(selected.files.items()):
                source = item["source"]
                require_plain(source, repo if source.is_relative_to(repo) else cloud)
                before = source.stat()
                result, size = hashlib.sha256(), 0
                with source.open("rb") as stream, archive.open(archive_path, "w", force_zip64=True) as target:
                    for block in iter(lambda: stream.read(1024 * 1024), b""):
                        target.write(block)
                        result.update(block)
                        size += len(block)
                after = source.stat()
                if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
                    raise ValueError(f"Evidence changed while packaging; freeze it first: {source}")
                if source in originals and result.hexdigest() != originals[source]["sha256"]:
                    raise ValueError(f"Original corpus changed during packaging: {source}")
                index["entries"].append({"archive_path": archive_path, "source_absolute_path": str(source),
                                         "size": size, "sha256": result.hexdigest(), "categories": sorted(item["categories"])})
            note_bytes = notes.encode("utf-8")
            archive.writestr("PATH_MAPPING.md", note_bytes)
            index["entries"].append({"archive_path": "PATH_MAPPING.md", "source_absolute_path": None,
                                     "size": len(note_bytes), "sha256": hashlib.sha256(note_bytes).hexdigest(),
                                     "categories": ["generated_mapping_notes"]})
            paths = {entry["archive_path"] for entry in index["entries"]}
            for row in rows:
                prefix = final_prefix + "/" + row["id"] + "/"
                record_path = prefix + "record.json"
                if record_path not in paths:
                    raise ValueError(f"Final record was not archived: {record_path}")
                index["final_run"]["cases"].append({"id": row["id"], "pipeline_status": row.get("pipeline_status"),
                                                   "record_archive_path": record_path,
                                                   "archived_final_case_files": sum(path.startswith(prefix) for path in paths)})
            entry_by_path = {entry["archive_path"]: entry for entry in index["entries"]}
            for source, original in originals.items():
                original_path = "repository/" + source.relative_to(repo).as_posix()
                if original_path not in entry_by_path or entry_by_path[original_path]["sha256"] != original["sha256"]:
                    raise ValueError(f"Original corpus file missing or changed in archive: {original_path}")
            for key, manifest_path in (("final_run", final_prefix + "/" + run.name),
                                       ("original_corpus", "repository/data/align_pairs/manifest.json")):
                if entry_by_path[manifest_path]["sha256"] != index[key]["manifest_sha256"]:
                    raise ValueError(f"Manifest changed during packaging: {manifest_path}")
            index["counts"] = {"payload_entries": len(index["entries"]),
                               "payload_bytes": sum(entry["size"] for entry in index["entries"]),
                               "by_category": dict(Counter(category for entry in index["entries"] for category in entry["categories"])),
                               "skipped_entries": len(selected.skipped),
                               "missing_optional_roots": sum(root["status"] == "missing_optional" for root in selected.roots)}
            archive.writestr(INDEX_NAME, json.dumps(index, indent=2, ensure_ascii=False) + "\n")
        verify_zip(out, index)
    except BaseException:
        if created:
            out.unlink(missing_ok=True)
        raise
    print(json.dumps({"archive": str(out), "bytes": out.stat().st_size, "sha256": digest(out),
                      "payload_entries": index["counts"]["payload_entries"], "pair_ids": 39,
                      "original_files_verified": 93, "zip_reopen_all_sha256": "passed",
                      "skipped_entries": len(selected.skipped)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

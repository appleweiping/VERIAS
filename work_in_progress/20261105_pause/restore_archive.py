"""Restore archived research files into a separate directory; never execute them."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    repository = here.parent.parent
    manifest = json.loads((here / "archive_manifest.json").read_text())
    archives = {}
    verified = set()
    try:
        for row in manifest["files"]:
            relative = Path(row["path"])
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError("Unsafe archive path")
            digest = row["sha256"]
            if args.verify_only and digest in verified:
                continue
            if "repository_path" in row:
                source = Path(row["repository_path"])
                if source.is_absolute() or ".." in source.parts:
                    raise ValueError("Unsafe repository path")
                data = (repository / source).read_bytes()
            else:
                name = row["archive"]
                if Path(name).name != name:
                    raise ValueError("Unsafe archive name")
                if name not in archives:
                    archives[name] = zipfile.ZipFile(here / name)
                data = archives[name].read("sha256/" + digest)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Checksum mismatch: " + row["path"])
            verified.add(digest)
            if not args.verify_only:
                target = args.destination.resolve() / relative
                if not target.resolve().is_relative_to(args.destination.resolve()):
                    raise ValueError("Destination escapes through a symlink")
                if target.exists():
                    if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                        raise FileExistsError(target)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        print(f"Verified {len(verified)} unique contents for {len(manifest['files'])} files.")
    finally:
        for archive in archives.values():
            archive.close()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Create external wrappers and sourceable entrypoints without changing the checkout."""
import argparse
import os
from pathlib import Path
import shlex


def main():
    scripts = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", type=Path, default=Path(os.environ.get("N2S_CLOUD_PREFIX", "/workspace/n2s-cloud")))
    parser.add_argument("--repo", type=Path, default=scripts.parents[1])
    args = parser.parse_args()
    base, repo = args.prefix.resolve(), args.repo.resolve()
    tool_dir = base / "tools"
    shim_dir = tool_dir / "eda_bin"
    shim_dir.mkdir(parents=True, exist_ok=True)
    for filename in ("xschem_netlist.sh", "netgen_lvs.sh"):
        text = (repo / "results/round3b_environment/tools" / filename).read_text()
        # Keep the checked-in, already validated wrapper logic; only relocate defaults.
        text = text.replace("N2S_ROOT=/media/lenovo/data2/netlist2schematic",
                            "N2S_ROOT=" + shlex.quote(str(base)))
        text = text.replace("$N2S_ROOT/envs/eda/", "$N2S_ROOT/eda/")
        destination = tool_dir / filename
        destination.write_text(text)
        destination.chmod(0o755)
    for name in ("xschem", "ngspice", "netgen", "magic"):
        destination = shim_dir / name
        if destination.is_symlink():
            destination.unlink()
        if destination.exists():
            raise SystemExit(f"Refusing to replace non-symlink tool: {destination}")
        destination.symlink_to(base / "eda/bin" / name)
    for filename in ("env.sh", "eda-env.sh", "pdk-env.sh"):
        (base / filename).write_text(
            "# Generated cloud entrypoint; source in Bash.\n"
            + "export N2S_CLOUD_PREFIX=" + shlex.quote(str(base)) + "\n"
            + "export N2S_REPO=" + shlex.quote(str(repo)) + "\n"
            + "source " + shlex.quote(str(repo / "scripts/cloud" / filename)) + "\n")
    print("Configured external EDA wrappers and environment entrypoints:", base)


if __name__ == "__main__":
    main()

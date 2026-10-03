"""Ablation switches for experiments: N2S_ABL=comma-separated subset of
nosym (no symmetry constraints), norrr (no rip-up & reroute), noblocks (ignore intent blocks/order),
noislands (single global placement), norails (ignore LLM rail roles), noflip (no gate-side local search)."""
import os


def on(flag: str) -> bool:
    return flag in {f.strip() for f in os.environ.get("N2S_ABL", "").split(",") if f.strip()}

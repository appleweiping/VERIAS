"""Command-line interface 'n2s' (WP-E; I7 §4.9).

  n2s reverify edited.drawio --against src.sp [--json r.json]   exit 0 verified, 1 not verified, 2 unreadable
  n2s renetlist edited.drawio -o new.sp [--against src.sp]      write_spice of the re-netlisted circuit + typed diff;
                                                                refuses files with VisibleTextMismatch / name conflicts
  n2s relabel edited.drawio                                     regenerate S from D
  n2s adopt-visible edited.drawio <cell>                        parse S into D, report the change
The same reverify runs on .sch with xschem as the re-netlister.

WP0 skeleton: signatures only.
"""
from __future__ import annotations

COMMANDS = ("reverify", "renetlist", "relabel", "adopt-visible")
EXIT_VERIFIED, EXIT_NOT_VERIFIED, EXIT_UNREADABLE = 0, 1, 2


def build_parser():
    """argparse parser with the COMMANDS sub-commands."""
    raise NotImplementedError("WP-E: cli.build_parser (I7 §4.9)")


def main(argv: list | None = None) -> int:
    """Entry point; returns the process exit code."""
    raise NotImplementedError("WP-E: cli.main (I7 §4.9)")


__all__ = ["COMMANDS", "EXIT_VERIFIED", "EXIT_NOT_VERIFIED", "EXIT_UNREADABLE", "build_parser", "main"]

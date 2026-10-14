"""Task ground truth for the VLM reader battery (WP-L; I4 §4.3; ROUND3_DECISIONS.md U2: answers are computed from the
netlist; no human study).

Imports: only n2s.netlist (enforced by tests/round3/test_I4_task_ground_truth*.py); never recognize or metrics.

Transfer graph: rails removed (no edge enters or leaves a rail); independent V/I sources not traversable; MOS g->d,
g->s control edges ('ctl'), d<->s pass edges ('pass'); BJT b->c, b->e 'ctl', c<->e 'pass'; R, C, L, diode both
directions; VCVS/VCCS cp, cn -> p, n; CCCS/CCVS controlling source nets -> p, n. model='sd'/'ds' direct the channel
(SPICE and swapped orientation) only so stable_answer can reject orientation-dependent answers.
Loops without enumeration: graph_loop_devices = transistors whose control edge lies on a directed cycle (no
simple_cycles / cycle_basis). T6 locate_error: fault_locations(ref, drawn) = devices for which one single-pin
re-assignment makes the drawing name-anchored and port-bound equivalent; t6_item_valid iff exactly one.

WP0 skeleton: records and signatures (the module deliberately imports nothing from n2s yet).
"""
from __future__ import annotations

from typing import NamedTuple

TASKS = ("T1", "T2", "T3", "T4", "T5", "T6")
CHANNEL_MODELS = ("free", "sd", "ds")


class Edge(NamedTuple):
    u: str
    v: str
    dev: str
    kind: str                     # 'ctl' | 'pass'


class PathAnswer(NamedTuple):
    length: int | None
    paths: list
    unique: bool


def transfer_edges(c, model: str = "free") -> list:
    raise NotImplementedError("WP-L: comprehension.transfer_edges (I4 §4.3)")


def same_net(c, a: tuple, b: tuple) -> bool:
    """(dev, pin) pairs on one net; bulk pins excluded."""
    raise NotImplementedError("WP-L: comprehension.same_net (I4 §4.3)")


def net_members(c, net: str) -> set:
    """{(dev, pin)} on a net, bulk pins excluded."""
    raise NotImplementedError("WP-L: comprehension.net_members (I4 §4.3)")


def channel_devices(c, net: str) -> set:
    """Devices whose d/s/c/e/passive terminal is on the net."""
    raise NotImplementedError("WP-L: comprehension.channel_devices (I4 §4.3)")


def reaches(c, src_net: str, targets) -> bool:
    """BFS on transfer_edges."""
    raise NotImplementedError("WP-L: comprehension.reaches (I4 §4.3)")


def has_feedback(c, out_net: str, in_nets) -> bool:
    """reaches(out_net, in_nets)."""
    raise NotImplementedError("WP-L: comprehension.has_feedback (I4 §4.3)")


def graph_loop_devices(c) -> set:
    """Candidate loops, polynomial: transistors whose control edge lies on a directed cycle."""
    raise NotImplementedError("WP-L: comprehension.graph_loop_devices (I4 §4.3)")


def signal_paths(c, src: str, dst: str, model: str = "free", max_paths: int = 50) -> PathAnswer:
    raise NotImplementedError("WP-L: comprehension.signal_paths (I4 §4.3)")


def signal_path(c, src: str, dst: str) -> list:
    """Unique free-model shortest path (devices), [] otherwise."""
    raise NotImplementedError("WP-L: comprehension.signal_path (I4 §4.3)")


def accepted_answers(c, task: str, *args) -> set:
    raise NotImplementedError("WP-L: comprehension.accepted_answers (I4 §4.3)")


def is_correct(c, task: str, args, response) -> bool:
    raise NotImplementedError("WP-L: comprehension.is_correct (I4 §4.3)")


def stable_answer(c, task: str, *args):
    """Answer identical under free / sd / ds channel models, else None."""
    raise NotImplementedError("WP-L: comprehension.stable_answer (I4 §4.3)")


def check_loop_annotation(c, annotation) -> list:
    """Each annotated loop with a graph_consistent flag."""
    raise NotImplementedError("WP-L: comprehension.check_loop_annotation (I4 §4.3)")


def feedback_items(c, annotation) -> list:
    """T4 items from annotation only; [] when annotation is None."""
    raise NotImplementedError("WP-L: comprehension.feedback_items (I4 §4.3)")


def fault_locations(ref, drawn) -> set:
    raise NotImplementedError("WP-L: comprehension.fault_locations (I4 §4.3 T6)")


def t6_item_valid(ref, drawn) -> bool:
    raise NotImplementedError("WP-L: comprehension.t6_item_valid (I4 §4.3 T6)")


__all__ = ["TASKS", "CHANNEL_MODELS", "Edge", "PathAnswer", "transfer_edges", "same_net", "net_members",
           "channel_devices", "reaches", "has_feedback", "graph_loop_devices", "signal_paths", "signal_path",
           "accepted_answers", "is_correct", "stable_answer", "check_loop_annotation", "feedback_items",
           "fault_locations", "t6_item_valid"]

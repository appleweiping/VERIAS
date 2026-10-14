"""Ablation switches for experiments: N2S_ABL=comma-separated tokens.

Round 3 (WP-F; I5 §5.3, METHOD_V3 §7.1): every token is mapped onto ONE engine configuration by
config.EngineConfig.from_env (config.ABL_FLAGS / config.M3_FLAGS; `field=value` tokens set a field directly), and
engine code obtains its switches through config.EngineConfig.active(cfg). `on(flag)` is kept for the round-2 call
sites that still read the raw token (place.py, agent.py) and for scripts; it means "the token is present", not
"the behaviour is off".

  token          field(s)                                   meaning
  noconv         conv.order/rail/gnd/port = 0              convention penalties of Eq. (1) off (stack kept)
  noorder        conv.order = 0                            current-flow order (METHOD_V3 M4a)
  norailrow      conv.rail = conv.gnd = 0                  rail rows (M4b)
  nostack        conv.stack = 0
  noportside     conv.port = 0
  nosym          symmetry = 'off'                          (M7)
  softsym        symmetry = 'soft'
  noflip         gate_side = 'none'                        no gate-side selection at all (I5 semantics, M5)
  noflipls       gate_side = 'heuristic'                   round-2 Table-IV 'noflip' arm: local flip search off
  mirroronly     gate_side = 'mirror_only'                 pairs mirrored, nothing else chosen
  norrr / rrr0   router.rrr_iters = 0                      no rip-up and reroute (M11)
  nocross        router.cross_cost = 0
  nojunction     router.junction_rules = False             crossing-axis and T-only join rules lifted
  norails        llm_rails = False                         legacy name of 'nollmrails' (LLM rail roles ignored)
  nollmrails     llm_rails = False
  routedrails    representation.rails = 'routed'           one routed glyph per rail net
  freerails      representation.rails = 'free'             glyph at the ring position, joined by the router
  labelports     representation.ports = 'label'
  noblocks       blocks = False                            LLM plan blocks / block order ignored
  noislands      islands = False                           (islands are gone under rule L1 in profile r3)
  nohint / nocap hints / caption = False                   planner prompt parts
  declports      declports = True
  m3_flat, m3_localrows, bulk4, onearr8, nozsslot, moves_reassign, labels_reassign, rung0, notie, tie_prelabel,
  nodir, nodecorate, satonly                               METHOD_V3 §3 rows M2-M17 (see config.M3_FLAGS)
  gate_side=none, llm_dir=zsrc, llm_pairs=off, llm_tie=zsrc, score=published   field assignments (M5, L2-L4, M13)
Unknown tokens become generic EngineConfig.flags."""
import os


def on(flag: str) -> bool:
    return flag in {f.strip() for f in os.environ.get("N2S_ABL", "").split(",") if f.strip()}


def config(env=None):
    """The engine configuration the current N2S_* environment describes (config.EngineConfig.from_env)."""
    from .config import EngineConfig
    return EngineConfig.from_env(env)

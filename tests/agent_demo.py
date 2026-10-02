import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n2s.agent import realize_intent, run_agent, score  # noqa: E402
from n2s.drawio import to_drawio  # noqa: E402
from n2s.netlist import load_analoggenie_jsonl, parse_netlist  # noqa: E402
from n2s.recognize import recognize  # noqa: E402
from n2s.render import to_png  # noqa: E402
from smoke_e2e import TWO_STAGE  # noqa: E402

model = sys.argv[1] if len(sys.argv) > 1 else "claude-sonnet-5"
out = Path(sys.argv[2] if len(sys.argv) > 2 else "/media/lenovo/data2/netlist2schematic/runs/agent_demo")
out.mkdir(parents=True, exist_ok=True)
cases = [("twostage", parse_netlist(TWO_STAGE, "twostage"), None)]
for i, cap, c in load_analoggenie_jsonl("/media/lenovo/data2/netlist2schematic/data/raw/analoggenie.jsonl"):
    if i in (777, 1):
        cases.append((c.name, c, cap))
keys = ["exact_strict", "crossings", "bends", "wirelength", "n_labels", "convention_score", "conv_symmetry", "conv_signal_flow",
        "llm_calls", "llm_in", "llm_out", "agent_time"]
for name, c, cap in cases:
    st = recognize(c)
    sch0, ev0 = realize_intent(c, st, {})
    (out / f"{name}_rules.png").write_bytes(to_png(sch0))
    print(name, "RULES", round(score(ev0), 2), {k: (round(ev0[k], 3) if isinstance(ev0.get(k), float) else ev0.get(k)) for k in keys if k in ev0})
    for visual, rounds in ((False, 0), (True, 2)):
        sch, ev, intent, log = run_agent(c, model, caption=cap, rounds=rounds, visual=visual, render_fn=to_png, tag=f"demo:{name}")
        tagn = f"{name}_{model}_{'vis' if visual else 'plan'}"
        (out / f"{tagn}.png").write_bytes(to_png(sch))
        (out / f"{tagn}.drawio").write_text(to_drawio(sch), encoding="utf-8")
        (out / f"{tagn}.intent.json").write_text(json.dumps({"intent": intent, "log": log}, indent=1))
        print(name, tagn, round(score(ev), 2), {k: (round(ev[k], 3) if isinstance(ev.get(k), float) else ev.get(k)) for k in keys if k in ev},
              "rounds", log["rounds"])

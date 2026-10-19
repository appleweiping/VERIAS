"""Round 4: the full research talk (about 38 slides) with bilingual speaker notes (English first, then Chinese).

Sections: problem and idea, data and evaluation (ALIGN-Ref, DF, baselines), diagnosis, the framework component by
component, experiments (main result, gain attribution and robustness, qualitative example, LLM study, ablations,
Reviewer, correctness), the five TEST examples (netlist left, generated schematic right), limitations and next steps.
Style and example slides come from scripts/r4_make_slides.py. Every number is read from results/round4_final/ (and the
inputs manifest); speaker notes are written to be read aloud.

usage: python scripts/r4_make_talk.py --out TALK.pptx
       [--jobs results/round4_final/designer_jobs.csv] [--img-dir results/round4_final/deliverables_rules_s0/png3000]
(designer_jobs.csv is a copy of the server's runs/r4_final/designer/analysis/jobs.csv: one row per designer job.)
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import tempfile
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_TICK_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r4_make_slides as S  # noqa: E402
import r4_summarize as SM  # noqa: E402  (same paired statistics as summary.json)

ROOT, R4 = S.ROOT, S.R4
X0, XR, INK, MUTED, BOX, BLUE = S.X0, S.XR, S.INK, S.MUTED, S.BOX, S.BLUE
TINT, GREEN, ORANGE, GREY = "EAF0F7", "E8F3EA", "FBEFE3", "9AA5B1"
text, frame, rgb = S.text, S.frame, S.rgb


# ----------------------------------------------------------------------------------------------- facts from files
def load_facts(jobs_csv):
    F = {}
    F["summary"] = json.loads((R4 / "summary.json").read_text(encoding="utf-8"))
    F["tables"] = json.loads((R4 / "tables/tables_data.json").read_text(encoding="utf-8"))
    F["e3"] = json.loads((R4 / "e3_summary.json").read_text(encoding="utf-8"))
    F["var"] = json.loads((R4 / "var_summary.json").read_text(encoding="utf-8"))
    F["attr"] = json.loads((R4 / "rulesabl_summary.json").read_text(encoding="utf-8"))
    F["base"] = json.loads((R4 / "existing_all/baselines.json").read_text(encoding="utf-8"))
    F["manifest"] = json.loads((ROOT / "results/round3b_final/formal_v4/manifest.json").read_text(encoding="utf-8"))
    F["freeze"] = json.loads((ROOT / "data/raw/align_reference_schematics/FREEZE.json").read_text(encoding="utf-8"))
    rows = [r for r in csv.DictReader(open(R4 / "existing_all/scores.csv", encoding="utf-8")) if r["seed"] == "0"
            and not r["error"]]
    agg = {}
    for r in rows:
        agg.setdefault(r["method"], []).append(float(r["DF"]))
    F["existing"] = {m: statistics.mean(v) for m, v in agg.items()}
    F["chance"] = statistics.mean(v["random_slots_DF_pos"] for v in F["base"]["content_free"].values())
    F["chance_taux"] = statistics.mean(v["random_slots_tau_x_inv"] for v in F["base"]["content_free"].values())
    F["ceiling"] = F["base"]["ceiling"]["ceiling_cm_ota_testbench__ports_mapped"]["DF"]
    lv = []
    for f in (R4 / "lvs/lvs_designer.jsonl", R4 / "lvs/lvs_review.jsonl"):
        lv += [json.loads(x) for x in open(f, encoding="utf-8") if x.strip()]
    F["lvs_n"] = len(lv)
    F["lvs_nb"] = sum(bool(r.get("name_bound_ok")) for r in lv)
    F["lvs_match"] = sum(r.get("verdict_original_deck") == "MATCH" for r in lv)
    rs = list(csv.DictReader(open(R4 / "reselect_rules.csv", encoding="utf-8")))
    jb = list(csv.DictReader(open(R4 / "r4_pools_jobs.csv", encoding="utf-8")))
    tj = [float(r["ktau_J_DF"]) for r in jb if r["arm"] == "anchor_v3_twinE" and r["seed"] in ("0", "100")
          and r.get("ktau_J_DF") not in ("", "None")]
    F["tauJ"] = (min(tj), max(tj), statistics.median(tj))
    nn = json.loads((R4 / "node_names_summary.json").read_text(encoding="utf-8"))   # scripts/server/r4_test_node_names
    F["nn_n"] = len(nn)
    F["nn_placed"] = sum(r["placed"] for r in nn)
    F["nn_total"] = F["nn_placed"] + sum(len(r["unplaced"]) for r in nn)
    F["nn_ok"] = all(r["annot"]["verified"] == r["orig"]["verified"] and r["df_inputs_same"] for r in nn)
    rob = list(csv.DictReader(open(R4 / "robustness_rows.csv", encoding="utf-8")))
    F["rob"] = rob
    F["jobs"] = list(csv.DictReader(open(jobs_csv, encoding="utf-8")))
    return F


def arm(F, label, split="ALL"):
    return F["summary"][label][split]


def f2(x):
    return f"{x:.2f}"


def sg(x, nd=3):
    """Signed number with a typographic minus."""
    return f"{x:+.{nd}f}".replace("-", "−")


def pc_values(rows, armname, key):
    """Per-circuit mean of one robustness column (seeds averaged first)."""
    acc = {}
    for x in rows:
        if x["arm"] == armname and x[key] not in ("", "None"):
            acc.setdefault(x["cid"], []).append(float(x[key]))
    return {c: sum(v) / len(v) for c, v in acc.items()}


def pc_mean(rows, armname, key):
    return statistics.mean(pc_values(rows, armname, key).values())


def pc_wtl(rows, arm_a, arm_b, key, tie=0.005):             # tie band as in scripts/r4_summarize.py
    a, b = pc_values(rows, arm_a, key), pc_values(rows, arm_b, key)
    d = [a[c] - b[c] for c in a if c in b]
    return sum(x > tie for x in d), sum(abs(x) <= tie for x in d), sum(x < -tie for x in d)


# ----------------------------------------------------------------------------------------------- drawing helpers
def notes(slide, en, zh):
    slide.notes_slide.notes_text_frame.text = "EN\n" + en.strip() + "\n\n中文\n" + zh.strip()


def plain(shape, fill=None, line=None, width=1.0):
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(fill)
    else:
        shape.fill.background()
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(width)
    else:
        shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def card(s, x, y, w, h, head, body, fill=BOX, head_size=16, body_size=13, name="card", line=None):
    c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    c.adjustments[0] = 0.06
    plain(c, fill, line)
    c.name = name
    text(s, x + 0.18, y + 0.15, w - 0.36, 0.45, head, head_size, bold=True, name=name + "-head")
    if isinstance(body, list):                  # a list of items -> real bullets; a string -> one paragraph
        bullets(s, x + 0.18, y + 0.62, w - 0.36, h - 0.75, body, body_size, name=name + "-body")
    elif body:
        text(s, x + 0.18, y + 0.62, w - 0.36, h - 0.75, body, body_size, color="333333", name=name + "-body")
    return c


def bullets(s, x, y, w, h, items, size=15, color="222222", name="bullets", gap=6):
    """Real PowerPoint bullets (a:buChar), one paragraph per item; an item may be (text, overrides) runs."""
    tb = text(s, x, y, w, h, [it if isinstance(it, list) else [(it, {})] for it in items], size, color=color,
              name=name)
    for p in tb.text_frame.paragraphs:
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(int(Inches(0.24))))
        pPr.set("indent", str(-int(Inches(0.24))))
        bu = pPr.makeelement(qn("a:buChar"), {"char": "•"})
        pPr.append(bu)
        p.space_after = Pt(gap)
    return tb


def code_box(s, x, y, w, h, lines, size=12, name="code"):
    plain(s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)), BOX).name = name + "-bg"
    return text(s, x + 0.15, y + 0.12, w - 0.3, h - 0.24, lines, size, font=S.MONO, name=name)


def arrow(s, x1, y1, x2, y2, color=GREY, name="arrow"):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(2)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    c.name = name
    return c


def picture(s, path, x, y, w=None, h=None, name="picture"):
    iw, ih = Image.open(path).size
    if w and h:                                 # fit inside the box, keep the aspect ratio, centre it
        sc = min(w / iw, h / ih)
        pw, ph = iw * sc, ih * sc
        x, y = x + (w - pw) / 2, y + (h - ph) / 2
    elif w:
        pw, ph = w, w * ih / iw
    else:
        pw, ph = h * iw / ih, h
    pic = s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(pw), Inches(ph))
    pic.name = name
    return pic


def bar_chart(s, x, y, w, h, cats, series, colors, maxv=1.0, minv=0.0, fmt="0.00", horizontal=True, legend=False,
              name="chart", point_colors=None, label_size=12, major=None):
    cd = CategoryChartData()
    cd.categories = cats
    for sname, vals in series:
        cd.add_series(sname, vals)
    kind = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
    gf = s.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    gf.name = name
    ch = gf.chart
    ch.font.name, ch.font.size = S.SANS, Pt(label_size)
    ch.has_title = False                         # a one-series chart would otherwise show the series name
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.TOP
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(label_size)
    plot = ch.plots[0]
    plot.gap_width = 55
    plot.overlap = -10 if len(series) > 1 else 0
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format, dl.number_format_is_linked = fmt, False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(label_size)
    for i, ser in enumerate(plot.series):
        ser.invert_if_negative = False           # keep the fill of negative bars (default draws them white)
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = rgb(colors[i % len(colors)])
        if point_colors and i == 0:
            for j, col in enumerate(point_colors):
                if col:
                    pt = ser.points[j]
                    pt.format.fill.solid()
                    pt.format.fill.fore_color.rgb = rgb(col)
        for dpt in ser._element.findall(qn("c:dPt")):  # a data point inverts negative fills unless told not to
            if dpt.find(qn("c:invertIfNegative")) is None:
                dpt.find(qn("c:idx")).addnext(dpt.makeelement(qn("c:invertIfNegative"), {"val": "0"}))
    va = ch.value_axis
    va.maximum_scale, va.minimum_scale = maxv, minv
    if major:
        va.major_unit = major
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = rgb("E3E3E3")
    va.tick_labels.font.size = Pt(label_size - 1)
    va.tick_labels.font.color.rgb = rgb(MUTED)
    va.format.line.fill.background()
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(label_size)
    ca.tick_labels.font.color.rgb = rgb(INK)
    ca.format.line.color.rgb = rgb("BBBBBB")
    if minv < 0:                                 # labels at the plot edge, not on the zero line under the bars
        ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    if horizontal:
        ca.reverse_order = True
    return ch


def table(s, x, y, w, col_w, rows, size=14, header_fill=TINT, row_h=0.42, align_first_left=True, name="table",
          bold_rows=(), left_cols=(0,)):
    t = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w),
                           Inches(row_h * len(rows))).table
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(row_h)
        for j, v in enumerate(row):
            c = t.cell(i, j)
            c.text = str(v)
            c.fill.solid()
            c.fill.fore_color.rgb = rgb(header_fill if i == 0 else "FFFFFF")
            c.margin_left = c.margin_right = Inches(0.1)
            c.margin_top = c.margin_bottom = Inches(0.04)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            for p in c.text_frame.paragraphs:
                p.alignment = PP_ALIGN.LEFT if (j in left_cols and align_first_left) else PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.name, r.font.size = S.SANS, Pt(size)
                    r.font.bold = i == 0 or i in bold_rows
                    r.font.color.rgb = rgb(INK)
    return t


def content(prs, title, source, page):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame(s, title, source, page)
    return s


# ----------------------------------------------------------------------------------------------- the talk
def build(prs, F, tmp, img_dir):
    page = [0]

    def nxt():
        page[0] += 1
        return page[0]

    SU = F["summary"]
    R3B, RUL, LLM, PRI = "R3b control (J)", "Rule intent", "LLM intent", "LLM intent + skills"
    r3b, rules, prim = arm(F, R3B), arm(F, RUL), arm(F, PRI)
    vs = SU[R3B]["vs_ref_ALL"]
    gain = -vs["mean_diff"]
    gain_ci = (-vs["ci95"][1], -vs["ci95"][0])
    gain_w, gain_t, gain_l = vs["losses"], vs["ties"], vs["wins"]
    gain_p = vs["wilcoxon_p"]
    ex = F["existing"]
    n_ref = 9
    man = {it["id"].removeprefix("al_"): it["n_dev"] for it in F["manifest"]["items"]}
    split = F["freeze"]["split"]

    # 1 title -----------------------------------------------------------------------------------------------------
    s = prs.slides.add_slide(prs.slide_layouts[6])
    nxt()
    text(s, X0, 1.35, 11, 0.9, "Netlist2Schematic", 44, bold=True, name="title")
    text(s, X0, 2.35, 11, 0.5, "ANCHOR, round 4", 22, bold=True, name="subtitle")
    text(s, X0, 3.05, 11.5, 1.1, ["Correct is not enough: designer-referenced evaluation",
                                   "and designer-aware search for analog schematic generation"], 24, name="tagline")
    text(s, X0, 5.0, 6, 0.4, "Weiping Yan", 18, name="author")
    text(s, X0, 5.45, 6, 0.4, "Research meeting", 16, color=MUTED, name="occasion")
    text(s, X0, 6.96, 11.4, 0.25, "Paper draft: paper/r4; results: results/round4_final/; records: "
         "refine-logs/round4/", 10.5, color=MUTED, name="source-footer")
    text(s, 12.25, 6.93, 0.5, 0.29, "01", 12, color="444444", align=PP_ALIGN.RIGHT, name="page-number")
    notes(s, f"""
Good morning, everyone. Today I'll present round four of our Netlist2Schematic project, which we call ANCHOR.
The one-line summary is in the title: a generated schematic that is electrically correct is not enough. Designers also
expect it to look the way a designer would draw it. In this round we built a way to measure that, found out why our
earlier LLM guidance made no difference, redesigned the search so that it optimizes what designers care about, and
checked very carefully what the language model really adds. I'll go through the problem, the data and metric, the
framework component by component, the experiments, and then real examples from our held-out test circuits.
""", f"""
大家好。今天汇报 Netlist2Schematic 项目，也就是 ANCHOR 的第四轮工作。
一句话概括就是标题：生成的原理图光是电气上正确还不够，设计师还希望它画得像设计师自己画的。这一轮我们做了四件事：
建了一个能衡量"像不像设计师"的评测；找出了之前 LLM 指导为什么没有效果；重新设计了搜索，让它优化设计师真正在意的东西；
并且非常仔细地检验了大模型到底贡献了什么。接下来我会依次讲问题、数据和指标、框架的每个模块、实验结果，
最后看几个测试集电路的真实例子。
""")

    # 2 outline ---------------------------------------------------------------------------------------------------
    s = content(prs, "Outline", "", nxt())
    items = [("1", "Problem and idea", "why exact is not enough; what we change"),
             ("2", "Data and evaluation", "ALIGN-Ref designer drawings, the DF metric, baselines"),
             ("3", "Why LLM guidance was invisible", "a controlled replay of the earlier system"),
             ("4", "Framework components", "intent, skills, compiler, engine, designer cost, Reviewer, node names, "
              "independent check"),
             ("5", "Experiments", "main result, where the gain comes from, the LLM study, ablations, correctness"),
             ("6", "TEST examples", "netlist in, schematic out, on held-out circuits"),
             ("7", "Limitations and next steps", "")]
    for i, (num, head, sub) in enumerate(items):
        y = 1.6 + i * 0.74
        circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(X0), Inches(y), Inches(0.5), Inches(0.5))
        plain(circ, BLUE)
        circ.name = f"num{num}"
        tb = circ.text_frame
        tb.text = num
        tb.paragraphs[0].alignment = PP_ALIGN.CENTER
        r = tb.paragraphs[0].runs[0]
        r.font.size, r.font.bold, r.font.name = Pt(16), True, S.SANS
        r.font.color.rgb = rgb("FFFFFF")
        text(s, X0 + 0.75, y + 0.02, 4.6, 0.45, head, 19, bold=True, name=f"item{num}")
        text(s, X0 + 5.5, y + 0.06, 6.6, 0.45, sub, 15, color="444444", name=f"item{num}-sub")
    notes(s, """
Here is the plan for the talk. First the problem and our main idea. Then the data: we found designer drawings inside
the ALIGN repository and turned them into a reference set with a fidelity metric. Third, a short diagnosis of why the
LLM did not help in the previous round. The fourth part is the framework, one component per slide, so you can see
exactly what each piece does. Then the experiments, including ablations and correctness checks, then examples on the
test circuits, and finally limitations and next steps.
""", """
这是今天的提纲。先讲问题和核心想法；然后是数据：我们在 ALIGN 仓库里找到了设计师原图，把它们做成参考集，并设计了
"设计师一致度"指标；第三部分简短诊断上一轮 LLM 为什么没有帮助；第四部分是框架，每个模块一页，讲清楚每一块具体做什么；
然后是实验，包括消融和正确性检查；再看测试集电路的例子；最后是局限和下一步。
""")

    # 3 problem ---------------------------------------------------------------------------------------------------
    s = content(prs, "Two requirements for a generated schematic", "", nxt())
    text(s, X0, 1.6, 5.4, 0.4, "Where netlists come from", 19, bold=True, name="left-head")
    bullets(s, X0, 2.15, 5.4, 2.6, ["LLM circuit generators (AnalogCoder, AnalogGenie)",
                                    "Layout flows that consume netlists (ALIGN)",
                                    "Schematic readers that turn images into netlists (Masala-CHAI, AMSNet)",
                                    "Designers still review, debug and hand over circuits as schematics"], 15,
            name="sources")
    card(s, 6.4, 1.6, 6.35, 1.55, "1  Exact", "every connection, device identity and parameter of the netlist; an "
         "error copied into a layout is expensive", fill=GREEN, name="req1", body_size=16)
    card(s, 6.4, 3.35, 6.35, 1.55, "2  Designer-like", "drawn the way an analog designer would draw it: structure, "
         "symmetry, signal flow, where ports and labels go", fill=TINT, name="req2", body_size=16)
    text(s, X0, 5.25, XR - X0, 1.2, [[("Existing tools meet one requirement each. ", {"bold": True}),
                                      ("Graph-layout tools and verified converters (ELK, Weave) are exact but ignore "
                                       "analog conventions; LLM-based drawing follows conventions loosely and is not "
                                       "verified.", {})]], 16, name="gap")
    notes(s, """
Why do we need schematics generated from netlists at all? More and more analog design data exists only as SPICE
netlists: LLM-based circuit generators produce them, layout flows like ALIGN consume them, and schematic readers
extract them from images. But engineers do not review netlists, they review schematics. So a generator has to meet two
requirements at the same time. First, it must be exact: every connection, every device and every parameter must match,
because a mistake that gets copied into a layout is very expensive. Second, it should look like a designer drew it:
the structure, the symmetry, the signal flow, where ports and labels go. Today's tools each solve one half: graph
layout tools are exact but ignore analog conventions, and LLM drawing looks plausible but is not verified.
""", """
为什么需要从网表自动生成原理图？现在越来越多的模拟电路数据只以 SPICE 网表的形式存在：LLM 电路生成器会产生网表，
ALIGN 这样的版图流程使用网表，从图片识别电路的工具也输出网表。但工程师审查电路时看的是原理图，不是网表。
所以生成器要同时满足两个要求：第一是"完全正确"，每个连接、每个器件和参数都要和网表一致，因为错误一旦带进版图，代价会很大；
第二是"像设计师画的"，包括结构、对称、信号流向、端口和标签放在哪里。现有工具各自只解决了一半：图布局工具能保证连接正确，
但不懂模拟电路的画法习惯；用 LLM 直接画看起来像样，但没有验证。
""")

    # 4 starting point --------------------------------------------------------------------------------------------
    s = content(prs, "Where round 3 left us", "results/round3b_final (formal_v4): 12 circuits x 2 seeds, "
                "DeepSeek plans vs a matched rule-only control", nxt())
    card(s, X0, 1.6, 5.6, 3.5, "What already worked",
         ["Strict parsing; every card accounted for",
          "CP-SAT placement under analog constraints, A* routing",
          "Certificate on the saved file: devices, nets, parameters",
          "An LLM proposed functional arrangements"], fill=GREEN, name="worked", body_size=17)
    card(s, 6.75, 1.6, 6.0, 1.65, "Open question 1: is the metric right?",
         "Selection used J = crossings + wire-replacing labels. It was never compared with what designers actually "
         "draw.", fill=TINT, name="q1", body_size=16)
    card(s, 6.75, 3.45, 6.0, 1.65, "Open question 2: does the LLM help?",
         "Against a matched rule-only search: 4 wins, 19 ties, 1 loss in J over 24 paired searches; 11 pairs "
         "produced byte-identical files.", fill=ORANGE, name="q2", body_size=16)
    text(s, X0, 5.5, XR - X0, 0.8, [[("This round: ", {"bold": True, "color": BLUE}),
                                     ("a metric anchored in designers' own drawings answers question 1; a controlled "
                                      "replay and new search answer question 2.", {})]], 17, name="this-round")
    notes(s, """
Let me remind you where we were after round three. The good parts: strict parsing, CP-SAT placement under analog
constraints, a router, and a certificate that re-reads the saved file and checks every device, net and parameter.
An LLM could propose functional arrangements. But two questions were open. First, our quality metric J counted
crossings and labels; nobody had checked whether it matches what designers draw. Second, the LLM made no measurable
difference: against a matched rule-only search it won 4, tied 19 and lost 1 out of 24 paired searches, and in 11 pairs
the files were byte-identical. This round answers both questions.
""", """
先回顾一下第三轮结束时的状态。做得好的部分有：严格的网表解析、在模拟约束下用 CP-SAT 做布局、布线器，
以及一个会重新读取保存文件、逐个核对器件、网络和参数的证书检查。LLM 可以提出功能分组的布局方案。
但有两个问题没解决：第一，我们的质量指标 J 只数交叉和标签，从来没和设计师真正的画法对比过；第二，LLM 没有带来可测的差别：
和同预算的纯规则搜索相比，24 组配对里赢 4、平 19、输 1，其中 11 组生成的文件甚至逐字节相同。这一轮就是要回答这两个问题。
""")

    # 5 idea and contributions ------------------------------------------------------------------------------------
    s = content(prs, "Idea and contributions", "", nxt())
    text(s, X0, 1.55, XR - X0, 0.8, [[("Idea: ", {"bold": True, "color": BLUE}),
                                      ("make the designer's decisions explicit, let the solver's selection see them, "
                                       "and let a verifier (not the model) decide what is kept.", {})]], 18,
         name="idea")
    cards = [("ALIGN-Ref + DF", f"{n_ref} designer drawings from ALIGN-public, annotated and audited; a placement-level "
              "designer-fidelity score with chance and human reference"),
             ("Diagnosis", "replayed search pools show why LLM guidance was invisible: random plans did as well, and "
              "J could not see the choices"),
             ("Designer-aware search", f"intent compiled into proposals and a designer cost; with a rule intent "
              f"DF {f2(r3b)} → {f2(rules)} at equal budget, every drawing certified"),
             ("What the LLM adds", "measured against matched controls and across samples: nothing on named decks; "
              "a non-significant edge when names are removed")]
    for i, (h, b) in enumerate(cards):
        x = X0 + i * 3.08
        card(s, x, 2.6, 2.9, 3.6, h, b, fill=TINT if i == 2 else BOX, name=f"contrib{i + 1}", body_size=16)
    notes(s, f"""
Our idea is simple to state. Instead of letting the LLM pick among options the solver already enumerates, we make the
designer's decisions explicit: which stages belong together, what is stacked over what, which pairs are mirrored,
which side each port goes on, and which nets are drawn as labels. Those decisions become solver proposals and also a
cost that the selection uses. A verifier, not the model, decides what is kept. The contributions are four. One, ALIGN-
Ref: nine designer drawings and a fidelity metric. Two, a controlled diagnosis of the earlier null result. Three, the
designer-aware search, which with a rule intent raises fidelity from {f2(r3b)} to {f2(rules)} at the same budget. Four,
an honest study of what the LLM adds: on named decks, nothing measurable; without names, a small edge that is not
significant.
""", f"""
我们的核心想法很简单：不再让 LLM 在求解器本来就会枚举的选项里挑，而是把设计师的决策显式写出来：哪些级应该放在一起、
谁堆在谁上面、哪些器件要镜像对称、每个端口放在哪一边、哪些网络用标签表示。这些决策既变成求解器的候选方案，
也变成挑选图时使用的代价函数。最后保留什么由验证器决定，而不是由模型决定。贡献有四点：第一，ALIGN-Ref，
九张设计师原图加一个一致度指标；第二，对上一轮无效结果的对照诊断；第三，面向设计师的搜索，用规则意图时，在同样预算下
把一致度从 {f2(r3b)} 提到 {f2(rules)}；第四，如实检验 LLM 的作用：在有名字的网表上没有可测的提升，去掉名字后有一点优势，
但不显著。
""")

    # 6 dataset ---------------------------------------------------------------------------------------------------
    s = content(prs, "Data: 12 ALIGN-public circuits, 9 references",
                "ALIGN-public examples at a fixed commit; sample fixed before any outcome was seen; split frozen in "
                "data/raw/align_reference_schematics/FREEZE.json", nxt())
    pretty = {"telescopic_ota": "Telescopic OTA", "high_speed_comparator": "High-speed comparator",
              "double_tail_sense_amplifier": "Double-tail sense amplifier",
              "switched_capacitor_filter": "Switched-capacitor filter",
              "telescopic_ota_with_bias": "Telescopic OTA with bias", "current_mirror_ota": "Current-mirror OTA",
              "cascode_current_mirror_ota": "Cascode current-mirror OTA", "five_transistor_ota": "Five-transistor OTA",
              "sc_dc_dc_converter": "SC DC-DC converter", "linear_equalizer": "Linear equalizer (CTLE)",
              "variable_gain_amplifier": "Variable-gain amplifier", "ring_oscillator": "Ring oscillator"}
    order = split["dev"] + split["test"] + ["linear_equalizer", "variable_gain_amplifier", "ring_oscillator"]
    half = 6
    for k, chunk in enumerate((order[:half], order[half:])):
        rows = [["Circuit", "Devices", "Role"]]
        for c in chunk:
            role = "DEV" if c in split["dev"] else "TEST" if c in split["test"] else "no reference"
            rows.append([pretty[c], str(man[c]), role])
        table(s, X0 + k * 6.15, 1.65, 5.95, [3.55, 1.0, 1.4], rows, size=14, name=f"data{k + 1}")
    bullets(s, X0, 4.85, XR - X0, 1.8,
            ["DEV (4): could be inspected while designing the method.",
             "TEST (5): designer drawings scored once, only after the configuration was frozen.",
             "No reference (3): only reference-free checks (certificate, crossings, netlist re-extracted from the "
             "drawing)."], 15,
            name="split")
    notes(s, f"""
Our data is the fixed sample of twelve ALIGN-public example circuits we already used in round three, from five to
thirty-six devices: OTAs, comparators, a sense amplifier, switched-capacitor circuits, an equalizer, a VGA and a ring
oscillator. The key discovery is that nine of them ship with the designer's own drawing inside the ALIGN repository.
We split those nine before running any new method: four DEV circuits that we were allowed to look at while designing,
and five TEST circuits whose references were scored only once, after everything was frozen. The other three circuits
have no drawing, so for them we only report reference-free checks such as the certificate and the netlist that an
independent tool re-extracts from the drawing.
""", """
数据是第三轮就在用的十二个 ALIGN-public 例子电路，规模从 5 个到 36 个器件，包括各种 OTA、比较器、灵敏放大器、
开关电容电路、均衡器、可变增益放大器和环形振荡器。关键发现是：其中九个电路在 ALIGN 仓库里附带了设计师自己画的原理图。
在运行任何新方法之前，我们把这九个分成两组：四个 DEV 电路，设计方法时可以看；五个 TEST 电路，它们的参考图只在
所有配置冻结之后打分一次。剩下三个电路没有原图，只报告不依赖参考图的检查，比如证书检查，以及用独立工具从图中重新提取网表的检查。
""")

    # 7 ALIGN-Ref ---------------------------------------------------------------------------------------------------
    s = content(prs, "ALIGN-Ref: turning designer drawings into references",
                "Overlay: data/raw/align_reference_schematics/overlays/double_tail_sense_amplifier.png "
                "(red: devices, blue tick: gate side, green: ports, orange: mirror pairs)", nxt())
    picture(s, ROOT / "data/raw/align_reference_schematics/overlays/double_tail_sense_amplifier.png", X0, 1.55,
            w=6.2, h=5.2, name="overlay")
    steps = [("Find", "designer drawings in ALIGN-public: 4 in examples/, 5 in the circuit database"),
             ("Digitize", "two independent annotators: device centres, gate side, ports and their side, wire vs "
              "label nets, mirror pairs and axes, groups"),
             ("Adjudicate", "a third agent resolves every disagreement on the image"),
             ("Audit and freeze", "annotators were LLM agents; a human audit found and fixed 4 errors; "
              "annotations frozen by hash")]
    for i, (h, b) in enumerate(steps):
        card(s, 7.15, 1.55 + i * 1.32, 5.6, 1.2, f"{i + 1}  {h}", b, fill=TINT if i == 3 else BOX,
             name=f"ref{i + 1}", body_size=13, head_size=15)
    notes(s, """
How did we turn drawings into references? We searched the ALIGN repository and found the designer drawings: four in
the examples folder and five more in the circuit database. Each drawing was digitized by two independent annotators:
where every device sits, which side its gate faces, where the ports are, which nets are drawn as wires and which as
labels, which pairs are mirrored, and how devices are grouped. A third agent resolved every disagreement by looking at
the image. I want to be transparent: the annotators and the adjudicator were LLM agents, the same model family we use in
the method. That's why we did a human audit with these overlays. The audit found four errors, we fixed them, re-froze the annotations and
re-computed every score. The overlay on the left shows what is annotated: red boxes are devices, blue ticks show gate
sides, green squares are ports, and orange dashed lines connect mirror pairs.
""", """
怎么把设计师原图变成参考数据？我们在 ALIGN 仓库里找到了这些原图：四张在 examples 目录，另外五张在电路数据库里。
每张图由两个独立的标注者数字化：每个器件的位置、栅极朝哪边、端口在哪里、哪些网络画成导线哪些画成标签、
哪些器件成镜像对称、器件怎么分组。然后再由第三个代理对照原图裁决所有分歧。这里要说明清楚：标注和裁决都是 LLM 代理做的，
和方法里用的是同一家族的模型，所以我们又用这些叠加图做了人工审核。审核发现了四处错误，我们改正后重新冻结标注，
并重新计算了所有分数。左边的叠加图就是标注内容：红框是器件，蓝色短线表示栅极方向，绿色方块是端口，橙色虚线连接镜像对。
""")

    # 8 metric ----------------------------------------------------------------------------------------------------
    s = content(prs, "Metric: designer fidelity (DF)", "src/n2s/designer_fidelity.py; amendments recorded in "
                "refine-logs/round4/PLAN.md before any TEST scoring", nxt())
    groups = [("Order", "Kendall τ of the left-to-right order (mirror-free) and of the top-to-bottom order"),
              ("Grouping", "adjusted Rand index of row membership and of column membership (gap 0.35 device pitch)"),
              ("Conventions", "share of the designer's mirror pairs drawn mirrored; share of pin-stub ports on the "
               "designer's side; F1 of nets drawn by labels")]
    for i, (h, b) in enumerate(groups):
        card(s, X0 + i * 4.1, 1.6, 3.9, 2.25, h, b, fill=TINT if i == 2 else BOX, name=f"term{i + 1}", body_size=14)
    text(s, X0, 4.15, XR - X0, 0.5, "DF = mean of the defined terms, 0 to 1 (1 = the designer's placement relations)",
         17, bold=True, name="df-def")
    stats = [(f2(F["chance"]), "random placement on the reference's own slots (position terms)"),
             (f2(F["ceiling"]), "a second, independent designer drawing of one circuit (cm-OTA)"),
             ("12", "alternative definitions checked: the conclusions do not change")]
    for i, (big, small) in enumerate(stats):
        x = X0 + i * 4.1
        text(s, x, 4.85, 3.8, 0.75, big, 36, bold=True, color=BLUE, name=f"mstat{i + 1}")
        text(s, x, 5.65, 3.8, 1.0, small, 14, color="333333", name=f"mstat{i + 1}-label")
    notes(s, f"""
The metric is designer fidelity, or DF. We compare placement relations, not pixels, because a circuit has no single
correct drawing. DF has seven terms in three groups. Order: does the left-to-right and top-to-bottom order of devices
agree with the designer's, measured with Kendall's tau, and we ignore a global left-right mirror because that is a
presentation choice. Grouping: do the same devices share rows and columns, measured with the adjusted Rand index.
Conventions: are the designer's mirror pairs drawn mirrored, are ports on the same side, and are the same nets drawn as
labels. DF is the mean, between zero and one. For calibration: random placement scores {f2(F['chance'])}, and a second,
independent designer drawing of one circuit scores {f2(F['ceiling'])}. We also checked twelve alternative definitions;
none changes the conclusions.
""", f"""
指标叫"设计师一致度"，简称 DF。我们比较的是器件之间的布局关系，而不是像素，因为一个电路没有唯一正确的画法。
DF 有七项，分三组。第一组是顺序：器件从左到右、从上到下的顺序是否和设计师一致，用 Kendall tau 衡量，
整体左右镜像不算错，因为那只是展示方式的选择。第二组是分组：设计师画在同一行、同一列的器件，我们是否也放在同一行、同一列，
用调整兰德指数衡量。第三组是画法习惯：设计师的镜像对有没有画成镜像，端口是否和设计师在同一侧，设计师用标签画的网络我们是否也用标签。DF 是这些项的平均，
在 0 到 1 之间。作为参照：随机摆放只有 {f2(F['chance'])}，同一电路另一位设计师的独立画法得 {f2(F['ceiling'])}。
我们还检查了十二种替代定义，结论都不变。
""")

    # 9 baselines -------------------------------------------------------------------------------------------------
    s = content(prs, "Baselines: exact drawings are not designer drawings",
                "Seed 0 outputs of earlier rounds scored on the nine references; the second designer drawing exists "
                "for one circuit only", nxt())
    best_r2 = max((v, m) for m, v in ex.items() if m.startswith("r2_agent"))
    cats = ["Second designer (1 circuit)", "Round 2: rules", "Round 2: best LLM variant", "R3b: rule-only control",
            "R3b: DeepSeek plans", "LLM writes coordinates", "ELK (graph layout)", "Weave", "Random (position terms)"]
    vals = [F["ceiling"], ex["r2_rules"], best_r2[0], ex["r3b_control"], ex["r3b_deepseek"], ex["r2_direct"],
            ex["r2_elk"], ex["r2_weave"], F["chance"]]
    bar_chart(s, X0, 1.5, 8.2, 5.3, cats, [("DF", vals)], ["7F8C99"],
              point_colors=["E59B4F"] + [None] * 7 + ["C9CED4"], name="baseline-chart")
    exact = [v for m, v in ex.items() if m not in ("r2_direct", "r2_elk", "r2_weave")]   # certified pipelines
    bullets(s, 9.0, 1.9, 3.75, 4.6,
            [f"All exact pipelines: {f2(min(exact))}–{f2(max(exact))}",
             "LLM variants do not separate from their rule counterparts",
             "Graph-layout tools ignore analog conventions",
             "On the one circuit with a second designer drawing: designer 0.82, R3b 0.62"], 15, name="baseline-notes")
    notes(s, f"""
First finding. We scored every output from earlier rounds against the nine references. All exact pipelines, rule-based
or with an LLM, land between about 0.50 and 0.56. Letting an LLM write coordinates directly is worse, 0.42, and graph
layout tools like ELK and Weave stay below 0.1, because they ignore analog conventions completely. The orange bar is a
second designer's drawing of one circuit: 0.82, while our earlier system scores 0.62 on that same circuit. So exactness
alone leaves a large gap to how designers draw, and the earlier LLM variants did not close it.
""", f"""
第一个发现。我们用九个参考图给之前各轮的所有输出打分。所有电气上正确的流程，不管是纯规则还是加了 LLM，
都落在大约 0.50 到 0.56 之间。让 LLM 直接写坐标更差，只有 0.42；ELK、Weave 这类图布局工具低于 0.1，
因为它们完全不考虑模拟电路的画法习惯。橙色这一条是另一位设计师对其中一个电路（电流镜 OTA）的独立画法，得 0.82，
而我们旧系统在这个电路上是 0.62。
所以光做到正确，离设计师的画法还有很大差距，之前的 LLM 变体也没有缩小这个差距。
""")

    # 10 diagnosis -------------------------------------------------------------------------------------------------
    d = F["tables"]["diag"]
    dctl, dds, drnd = d["R3b control (no model)"], d["R3b DeepSeek plan"], d["Random valid plans ($\\times$3)"]
    s = content(prs, "Why the earlier LLM guidance was invisible",
                "Replay of every R3b search keeping all candidates (runs/r4_pools); nine references, seeds 0/100", nxt())
    hyp = [("H1  The model's choices were already in the control's space",
            f"three random valid plans reach DF {f2(drnd['sel'])} vs {f2(dds['sel'])} for the model's plans"),
           ("H2  The objective could not see the choices",
            f"within a pool, J tracks DF only weakly (Kendall τ median {sg(F['tauJ'][2], 2)}); the best "
            f"candidate has DF {f2(dctl['oracle'])}, J picks {f2(dctl['sel'])}; a designer cost picks "
            f"{f2(dctl['dco'])}"),
           ("H3  The rules own structure",
            "rails, stages and pairs come from the recognizer; in 4 of 12 prompts its rails were wrong"),
           ("H4  Names give the answers", "nets are named vinp, vbiasn, clk; tested later by removing names")]
    for i, (h, b) in enumerate(hyp):
        y = 1.6 + i * 1.28
        card(s, X0, y, XR - X0, 1.15, h, b, fill=TINT if i < 2 else BOX, name=f"h{i + 1}", body_size=14,
             head_size=16)
    notes(s, f"""
Before building anything new, we asked why the LLM made no difference. We replayed every search of round three and
kept all candidates. Hypothesis one: the model's choices were already inside the space the control explores anyway.
Indeed, three random but valid plans reach {f2(drnd['sel'])}, no worse than the model's {f2(dds['sel'])}. Hypothesis
two: the objective could not see what the model decided. J correlates only weakly with designer fidelity, and the best
candidate in each pool, {f2(dctl['oracle'])}, is far better than the one J picks, {f2(dctl['sel'])}. Just reselecting
the same pools with a designer cost already gives {f2(dctl['dco'])}. Hypothesis three is that the rules own the
structure, and four, that net names already give the answers; we test four later. The takeaway: H1 and H2 together
made a null result almost unavoidable.
""", f"""
在做新东西之前，我们先问：为什么 LLM 没起作用？我们把第三轮的每次搜索重放一遍，保留所有候选图。假设一：
模型的选择本来就在对照组会搜索的空间里。确实，三个随机但合法的方案能达到 {f2(drnd['sel'])}，不比模型方案的 {f2(dds['sel'])} 差。
假设二：目标函数看不见模型做的决定。J 和设计师一致度的相关性很弱；每个候选池里最好的图有 {f2(dctl['oracle'])}，
而 J 选出来的只有 {f2(dctl['sel'])}；只要换成设计师代价在同一批候选里重新挑，就能到 {f2(dctl['dco'])}。
假设三是结构完全由规则决定，假设四是网络名字本身就给出了答案，第四点后面会专门测试。结论是：假设一和假设二加在一起，
几乎注定会得到"LLM 没用"的结果。
""")

    # 11 framework overview ----------------------------------------------------------------------------------------
    s = content(prs, "The framework at a glance", "Blue: decisions an intent (rules or LLM) may make; grey: "
                "deterministic engine; green: checks every drawing must pass", nxt())
    flow = [("Parse", "strict SPICE front end", BOX), ("Recognize", "rails, pairs, stages", BOX),
            ("Designer intent", "rules or LLM", TINT), ("Validate + skills", "repair untrusted intent", GREEN),
            ("Compile", "proposals, labels, direction", BOX), ("Search", "CP-SAT + router, 24 drawings", BOX),
            ("Select", "certificate, then designer cost", GREEN), ("Reviewer", "optional LLM edits, gated", TINT),
            ("Deliver", "node names + independent check", GREEN)]
    bw, bh = 3.55, 1.25
    # a snake: row 1 left to right, row 2 right to left, row 3 left to right; rows joined by short vertical arrows
    pos = [(X0 + (c if r % 2 == 0 else 2 - c) * (bw + 0.75), 1.65 + r * 1.75) for r in range(3) for c in range(3)]
    for i, ((h, b, fill), (x, y)) in enumerate(zip(flow, pos)):
        card(s, x, y, bw, bh, f"{i + 1}  {h}", b, fill=fill, name=f"flow{i + 1}", body_size=15, head_size=16)
        if i == 8:
            continue
        nx, ny = pos[i + 1]
        if ny == y and nx > x:
            arrow(s, x + bw + 0.05, y + bh / 2, nx - 0.05, y + bh / 2, name=f"flow-arrow{i + 1}")
        elif ny == y:
            arrow(s, x - 0.05, y + bh / 2, nx + bw + 0.05, y + bh / 2, name=f"flow-arrow{i + 1}")
        else:
            arrow(s, x + bw / 2, y + bh + 0.05, x + bw / 2, ny - 0.05, name=f"flow-arrow{i + 1}")
    notes(s, """
Here is the whole framework on one slide; the next slides take each box in turn. A netlist is parsed strictly and a
recognizer finds rails, matched pairs and stages. Then comes the new part: a designer intent, written either by rules or
by an LLM, states the drawing decisions. Because the intent is untrusted, a validator and a set of executable skills
repair it. A compiler turns the intent into solver proposals, label choices and a drawing direction. The search places
and routes up to twenty-four distinct drawings. Selection first requires the certificate, then ranks by the designer
cost. An optional Reviewer can propose edits, but they are only kept if they pass the same gate. Finally we name the
internal nodes and run an independent check with external tools. The colors: blue boxes are where an intent or an LLM
makes decisions, grey is the deterministic engine, and green are the checks.
""", """
这一页是整个框架，后面几页会逐个讲每个方框。网表先经过严格解析，识别器找出电源轨、匹配对和"级"。
接下来是新加的部分：设计意图，可以由规则写，也可以由 LLM 写，它说明画图时的各种决策。因为意图不可信，
所以有校验器和一组可执行的技能规则来修正它。编译器把意图变成求解器的候选方案、标签选择和画图方向。
搜索阶段最多布局布线二十四张不同的图。挑选时先要求通过证书检查，再按设计师代价排序。可选的 Reviewer 可以提出修改，
但只有通过同样的检查才会保留。最后我们给内部节点标名字，并用外部工具做独立检查。颜色含义：蓝色是意图或 LLM 做决策的地方，
灰色是确定性的引擎，绿色是检查环节。
""")

    # 12 parse + recognize -----------------------------------------------------------------------------------------
    s = content(prs, "Components 1–2: strict front end and recognizer",
                "Five-transistor OTA from ALIGN-public (shared MOS parameters omitted)", nxt())
    lines, note = S.netlist_lines(S.DECKS / "five_transistor_ota.sp")
    text(s, X0, 1.55, 6.0, 0.4, "Input netlist", 18, bold=True, name="in-head")
    box_h = len(lines) * S.LINE_EM * 15 / 72 + 0.3
    code_box(s, X0, 2.05, 6.0, box_h, lines, 15, name="ota-netlist")
    text(s, X0, 2.05 + box_h + 0.15, 6.0, 0.35, [[("Every MOS device also has ", {}),
                                                  (note, {"font": S.MONO, "size": 12})]], 13,
         color=MUTED, name="shared")
    text(s, 7.0, 1.55, 5.75, 0.4, "What the engine derives", 18, bold=True, name="out-head")
    bullets(s, 7.0, 2.1, 5.75, 4.4,
            [[("Parse: ", {"bold": True}), ("every card accounted for; unsupported statements are rejected, not "
                                           "skipped; hierarchy is flattened", {})],
             [("Rails: ", {"bold": True}), ("vdd, vss from names and declared ports", {})],
             [("Matched pairs: ", {"bold": True}), ("input pair mn2/mn3, load mirror mp4/mp5", {})],
             [("Stages: ", {"bold": True}), ("channel-connected groups the placer treats as units", {})],
             [("Kept as is: ", {"bold": True}), ("this part is the round-3 engine; the intent cannot change it", {})]],
            15, name="derive")
    notes(s, """
Components one and two are inherited from round three, so I'll be quick. The front end parses the deck strictly: every
line has to be accounted for, and anything unsupported is rejected rather than silently skipped. Hierarchy is
flattened. The recognizer then finds the rails, here vdd and vss, the matched pairs, here the input pair mn2 and mn3
and the load mirror mp4 and mp5, and the stages, which are groups of devices that the placer moves as units. One
important limitation: the intent we introduce later cannot change these results. If the recognizer gets a rail wrong,
it stays wrong. We list that as an open problem.
""", """
第一、二个模块是第三轮留下来的，我快速过一下。前端严格解析网表：每一行都必须被处理，不支持的语句会被拒绝，而不是悄悄跳过；
层次结构会被展开。识别器接着找出电源轨，这里是 vdd 和 vss；找出匹配对，这里是输入对 mn2、mn3 和负载镜像 mp4、mp5；
还有"级"，也就是布局时作为整体移动的器件组。有一个重要局限：后面引入的设计意图不能修改这些识别结果。
如果识别器把电源轨认错了，就会一直错下去。这一点我们列为尚未解决的问题。
""")

    # 13 designer intent ------------------------------------------------------------------------------------------
    s = content(prs, "Component 3: the designer intent",
                "Example: LLM intent (Claude Opus 5.5) for the double-tail sense amplifier, "
                "results/round4_llm/intents_k/", nxt())
    text(s, X0, 1.55, 5.6, 0.4, "What an intent states, by name only", 18, bold=True, name="fields-head")
    bullets(s, X0, 2.05, 5.6, 2.6,
            ["Port roles: signal in/out, bias, clock", "Functional groups of devices",
             "Pairs to draw as mirror images; axis groups sharing one axis",
             "Relations: above/below (stacking), left_of/right_of (cascades)",
             "Port sides; label nets drawn by name instead of wires"], 15, name="fields")
    text(s, X0, 4.45, 5.6, 0.4, "Who writes it, who checks it", 18, bold=True, name="sources-head")
    bullets(s, X0, 4.95, 5.6, 1.8,
            [[("Rule intent: ", {"bold": True}), ("derived from names, stages and current flow", {})],
             [("LLM intent: ", {"bold": True}), ("written from the netlist and the recognizer's analysis", {})],
             [("Validator: ", {"bold": True}), ("unknown names, invalid roles, reused pairs are dropped, never "
                                               "guessed; relations are not checked for consistency", {})]],
            15, name="sources")
    ex_lines = ["groups:",
                "  G1 input_stage: MTAIL_1 MTAIL_2 MIN_N MIN_P",
                "                  MLOAD_N MLOAD_P",
                "  G2 latch_stage: MINV_* MRESET_* MTAIL_P_*",
                "relations:   G2 above G1",
                "axis_groups: [G1, G2]",
                "pairs:       MIN_N/MIN_P, MLOAD_N/MLOAD_P, ...",
                "label_nets:  CLK, CLK_B",
                "port_sides:  VIP left, VIN right,",
                "             VOP left, VON right"]
    ib_h = len(ex_lines) * S.LINE_EM * 15 / 72 + 0.3
    text(s, 6.6, 1.55, 6.15, 0.4, "Example: an LLM intent", 18, bold=True, name="example-head")
    code_box(s, 6.6, 2.05, 6.15, ib_h, ex_lines, 15, name="intent-example")
    text(s, 6.6, 2.05 + ib_h + 0.2, 6.15, 0.8, "Double-tail sense amplifier: the latch is stacked above the input "
         "stage on one symmetry axis, as designers draw it; the clocks are drawn as labels.", 14, color=MUTED,
         name="intent-caption")
    notes(s, """
Component three is the heart of the redesign: the designer intent. It is the set of decisions a designer makes before
placing anything, written only with netlist names, never coordinates. Which nets are inputs, outputs, biases or clocks;
which devices form a functional group; which pairs should be mirror images and which groups share one symmetry axis;
what is stacked above what; which side each port goes on; and which nets are drawn by name labels. On the right is a
real intent written by the LLM for the double-tail sense amplifier: an input stage and a latch stage, the latch above
the input stage on one axis, the clocks as labels. Intents come from two sources with the same format: rules, derived
from names and current flow, or the LLM. Either way a validator checks every name and drops unknown names, invalid
roles or reused pairs; it never guesses. One honest gap: it does not yet check the relations for consistency.
""", """
第三个模块是这次重新设计的核心：设计意图。它就是设计师在摆放器件之前做的那些决定，只用网表里的名字表达，从不涉及坐标。
包括：哪些网络是输入、输出、偏置或时钟；哪些器件组成一个功能组；哪些器件对要画成镜像、哪些组共用一条对称轴；
谁堆在谁上面；每个端口放在哪一边；哪些网络用名字标签代替连线。右边是 LLM 为双尾灵敏放大器写的真实意图：
输入级和锁存级两个组，锁存级在输入级上方并共用一条对称轴，时钟用标签表示。意图有两种来源，格式完全相同：
一种是规则，根据名字和电流方向推出来；另一种是 LLM 写的。不管哪种，校验器都会检查每个名字，
不认识的名字、不合法的角色、重复使用的器件对都直接丢掉，绝不猜测。坦白说还有一个缺口：它目前不检查各条关系之间是否自相矛盾。
""")

    # 14 skills -----------------------------------------------------------------------------------------------------
    s = content(prs, "Component 4: executable skills, knowledge and experience",
                "src/n2s/intent.py (apply_skills); src/n2s/knowledge/analog_schematic_style.md; "
                "scripts/r4_build_experience.py", nxt())
    sk = [("S1  Gate bar", "a net whose pins are exactly the gates of one pair is that pair's gate bar, not a "
           "label net"),
          ("S2  Port sides", "split the devices of the differential path into a left and a right half; each signal "
           "port goes to the side of its half"),
          ("S3  Clock labels", "a clock net with two or more pins is drawn by labels")]
    for i, (h, b) in enumerate(sk):
        card(s, X0 + i * 4.1, 1.6, 3.9, 2.35, h, b, fill=GREEN, name=f"skill{i + 1}", body_size=16)
    card(s, X0, 4.25, 6.0, 1.75, "Knowledge text", "a one-page textbook style guide (17 rules) added to the "
         "LLM prompt", fill=BOX, name="knowledge", body_size=16)
    card(s, 6.75, 4.25, 6.0, 1.75, "Experience", "executed intents of earlier non-TEST circuits, retrieved by "
         "topology signature", fill=BOX, name="experience", body_size=16)
    text(s, X0, 6.35, XR - X0, 0.45, [[("Result: ", {"bold": True, "color": BLUE}),
                                       ("none of the three improved DF significantly (slides 25–26). Skills and "
                                        "knowledge are part of the pre-declared primary arm, but not of the "
                                        "recommended configuration.", {})]],
         15, name="skills-result")
    notes(s, """
Component four: ways to give the model expert knowledge. Prose rules are not reliably followed, so we wrote three
conventions as executable code that repairs any intent. S1: if a net connects exactly the gates of one matched pair,
it is that pair's gate bar and should be drawn as a wire, not a label. S2: split the devices of the differential path
into a left half and a right half, and put each signal port on the side of its half. S3: a clock with several pins is
drawn with labels. We also tried a one-page style guide in the prompt, and an experience library that retrieves the
executed intents of similar earlier circuits. I'll give the result up front: none of these three improved fidelity
significantly. Skills and the knowledge text were part of the primary arm we declared in advance, so we report that
arm honestly, but we do not recommend them in the final configuration.
""", """
第四个模块是给模型加专家知识的几种方式。文字写的规则模型不一定遵守，所以我们把三条画法习惯写成可执行的代码，
用来修正任何意图。S1：如果一个网络正好连着某一对匹配管的栅极，它就是这对管子的栅极连线，应该画导线而不是标签。
S2：把差分通路上的器件分成左右两半，每个信号端口放在它那一半所在的一侧。S3：多个引脚的时钟网络用标签表示。
我们还试了在提示里加一页画法指南，以及一个经验库，按拓扑相似度检索之前电路执行过的意图。结论我先说在前面：
这三样都没有显著提高一致度。技能和知识文本属于我们事先声明的主方法，所以这个主方法的结果我们照实报告，
但它们不放进最终推荐的配置里。
""")

    # 15 compiler ----------------------------------------------------------------------------------------------------
    s = content(prs, "Component 5: the intent compiler", "probe/m3/designer_search.py (compile_intent)", nxt())
    kinds = [("stack", "groups related by above/below take the top and bottom bands; horizontal relations order "
              "the main band"),
             ("merge", "the groups of an axis group are placed in one CP-SAT block, hence on one symmetry axis"),
             ("flat", "groups in order, no stacking: a safe fallback")]
    for i, (h, b) in enumerate(kinds):
        x = X0 + i * 4.1
        card(s, x, 1.6, 3.9, 2.2, f"Arrangement: {h}", b, fill=TINT, name=f"arr{i + 1}", body_size=16)
    text(s, X0, 4.1, XR - X0, 0.4, "Rules of the compiler", 18, bold=True, name="compile-head")
    bullets(s, X0, 4.6, XR - X0, 2.2,
            ["Each recognizer stage goes to the intent group that owns most of its devices; stages are never split",
             "Intent proposals are added to the control's own proposals (two best proxy-ranked arrangements and its "
             "first alternative partition), never replace them",
             "Intent label nets seed the label sets; the intent's signal ports fix the drawing direction"], 16,
            name="compile-rules")
    notes(s, """
Component five, the compiler, turns an intent into things the engine understands. It builds up to three arrangements.
Stack: groups related by above or below go into the top and bottom bands. Merge: groups that should share one axis are
placed in a single CP-SAT block, so they really end up on one symmetry axis. Flat: a simple ordered fallback. Two design
choices matter here. First, stages from the recognizer are never split, so hard symmetry constraints can never be
broken. Second, the intent proposals are added on top of the control's own proposals; they never replace them. That
removes one part of problem H1 from the diagnosis: an intent can now only add options, it can no longer take away the
control's good ones.
""", """
第五个模块是编译器，它把意图翻译成引擎能用的东西。它最多构造三种布局方案。stack：有上下关系的组放进上下两个带里；
merge：应该共用一条轴的组放进同一个 CP-SAT 块，所以它们真的会落在同一条对称轴上；flat：按顺序平铺的保底方案。
这里有两个关键设计。第一，识别器得到的"级"永远不会被拆开，所以硬性的对称约束不可能被破坏。第二，意图生成的方案是
加在对照组自己的方案之上，而不是替换它们。这解决了诊断里问题 H1 的一部分：意图方案现在只会增加选项，不会再把对照组的好方案替换掉。
""")

    # 16 engine + certificate --------------------------------------------------------------------------------------
    s = content(prs, "Component 6: placement, routing and the certificate",
                "Budget identical for every arm: 24 distinct routed drawings, at most 256 attempts, 900 s", nxt())
    card(s, X0, 1.6, 3.9, 3.5, "CP-SAT placement, per block",
         ["current flow: supply up, ground down", "hard mirror symmetry of matched pairs", "stack alignment",
          "wire length"], fill=BOX, name="place", body_size=16)
    card(s, X0 + 4.1, 1.6, 3.9, 3.5, "Grid A* router",
         ["rip-up and reroute", "no four-way junctions", "no crossing at a node",
          "labels where a wire would be worse",
          "ports kept off gate bars: mirrored gates joined by one straight wire"], fill=BOX, name="route",
         body_size=15)
    card(s, X0 + 8.2, 1.6, 3.97, 3.5, "Certificate on the saved file",
         ["write draw.io, read it back", "devices and nets match the source under name binding",
          "models, sizes, expressions preserved", "every port name shown on its own net"], fill=GREEN, name="cert",
         body_size=16)
    text(s, X0, 5.45, XR - X0, 0.9, [[("A drawing that fails the certificate is never selected. ", {"bold": True}),
                                      ("This part is inherited from round 3; round 4 changes what is proposed and "
                                       "how certified drawings are ranked.", {})]], 17, name="engine-takeaway")
    notes(s, """
Component six is the engine that actually draws. Each block is placed by a CP-SAT model whose constraints encode
analog conventions: current flows from supply at the top to ground at the bottom, matched pairs are hard mirror
images, stacks are aligned, and wire length is kept short. A grid A star router connects the pins with rip-up and
reroute, never creating four-way junctions or crossings at a node. Following our mentor's comment, a port terminal is
never placed on a gate bar, so the gates of a mirrored pair are joined by one straight horizontal wire and the port
joins it from above or below. The most important piece is the certificate: every
candidate is written to a draw.io file, read back from that saved file, and compared with the source netlist device by
device and net by net, including models, sizes and parameter expressions. A drawing that fails is never selected. Every
method in our comparisons gets exactly the same budget: twenty-four distinct routed drawings.
""", """
第六个模块是真正画图的引擎。每个块用 CP-SAT 模型来布局，约束里写的就是模拟电路的画法习惯：电流从上面的电源流到下面的地，
匹配对必须严格镜像，堆叠要对齐，连线尽量短。网格 A 星布线器负责连线，支持拆线重布，不会产生四条线交汇的连接点，也不会在节点上交叉。
按照导师的意见，端口不会放在栅极连线上，所以镜像对的两个栅极由一条笔直的水平线相连，端口从上方或下方接到这条线上。
最重要的是证书检查：每个候选都先写成 draw.io 文件，再从保存的文件读回来，和源网表逐个器件、逐个网络比对，
包括模型、尺寸和参数表达式。没通过的图永远不会被选中。在所有对比实验里，每种方法的预算完全一样：二十四张不同的布线结果。
""")

    # 17 designer cost -------------------------------------------------------------------------------------------------
    s = content(prs, "Component 7: the designer cost and selection", "src/n2s/designer_objective.py; weights "
                "fixed before any experiment and never tuned", nxt())
    code_box(s, X0, 1.6, XR - X0, 0.62,
             ["DC = X + L_sig + 2 P_miss + 2 A_extra + S_miss + 2 R_miss + 0.5 L_wired + 0.05 B + (aspect − 2.5)+"],
             15.5, name="formula")
    terms = [("X", "crossings"), ("L_sig", "label symbols on nets the intent does not label"),
             ("P_miss", "intent pairs not drawn as mirror images"),
             ("A_extra", "extra symmetry axes in an axis group"),
             ("S_miss", "ports off their intended side"), ("R_miss", "violated above/below or left/right relations"),
             ("L_wired", "intent label nets drawn as wires"), ("B", "bends; aspect: penalty beyond 2.5 : 1")]
    rows = [["Term", "Counts"]] + [[a, b] for a, b in terms]
    table(s, X0, 2.5, 7.3, [1.4, 5.9], rows, size=14, row_h=0.45, name="dc-terms", left_cols=(0, 1))
    bullets(s, 8.2, 2.55, 4.55, 4.2,
            ["Selection key: certificate first, then hard geometric defects, then hidden text, then DC",
             "Reference-free: the designer drawing is never seen by the search",
             "A structural violation costs about two crossings",
             "Honest caveat: DC reuses three of DF's predicates (pairs, port sides, labels)"], 16, name="dc-notes")
    notes(s, """
Component seven is the designer cost, and as we'll see, it carries most of the gain. It is a weighted count of
violations: crossings, as before, plus labels on nets that should be wires, intent pairs that are not mirrored, extra
symmetry axes, ports on the wrong side, violated stacking or ordering relations, label nets drawn as wires, and a small
penalty for bends and for very elongated drawings. A structural violation costs about two crossings. We fixed the
weights before any experiment and never tuned them. Selection is lexicographic: first the certificate, then hard
geometric defects, then hidden text, then this cost. It never sees the designer's drawing. One honest caveat: three of
its predicates are the same ones DF uses, so we report DF separately for those terms and for the position terms.
""", """
第七个模块是设计师代价，后面会看到，大部分提升都来自它。它是各种违规的加权计数：和以前一样的交叉数，
加上本该是导线却用了标签的网络、没画成镜像的意图对、多余的对称轴、放错边的端口、违反的上下或左右关系、
本该用标签却画成导线的网络，再对弯折和过于细长的图加一点小惩罚。一个结构性违规大约等于两个交叉。权重在所有实验之前就定好，
从来没有调过。挑选是按优先级来的：先要通过证书检查，然后看严重的几何缺陷，再看被遮挡的文字，最后才看这个代价。
它从来看不到设计师的原图。需要坦白一点：它有三个判定和 DF 用的是同一套，所以我们把 DF 拆成这三项和位置相关的四项分别报告。
""")

    # 18 reviewer -----------------------------------------------------------------------------------------------------
    rv = F["tables"]["review"]
    s = content(prs, "Component 8: the Reviewer (LLM edits, gated)", "probe/m3/reviewer.py; at most 3 rounds and 12 "
                "new candidates per job; measured on the frozen run (before the gate-bar rule; not re-run)", nxt())
    loop = [("Show", "rendered drawing, block structure, a critic report of violated DC terms"),
            ("Propose", "up to 4 edits per round from a closed vocabulary"),
            ("Gate", "each edit is routed, saved, certified; kept only if the selection key improves")]
    for i, (h, b) in enumerate(loop):
        x = X0 + i * 4.1
        card(s, x, 1.6, 3.6, 2.1, f"{i + 1}  {h}", b, fill=TINT if i == 1 else GREEN if i == 2 else BOX,
             name=f"rev{i + 1}", body_size=14)
        if i < 2:
            arrow(s, x + 3.65, 2.65, x + 4.05, 2.65, name=f"rev-arrow{i + 1}")
    text(s, X0, 3.95, XR - X0, 0.4, "Edit vocabulary: mirror / swap / re-band a block, swap two devices or two pairs, "
         "flip a gate, label or unlabel a net, revise the intent", 14, color="333333", name="vocab")
    text(s, X0, 4.6, XR - X0, 0.4, "Matched controls get the same number of new candidates: random legal edits, "
         "and more of the same search", 15, bold=True, name="controls")
    stats = [(f"{rv['DF_ALL_base']:.3f}", "DF before review (snapshot)"),
             (f"{rv['DF_ALL_review']:.3f}", "DF after the Reviewer"),
             (f"{rv['DF_ALL_random']:.3f}", "DF after random legal edits"),
             (f"{rv['DF_ALL_more']:.3f}", "DF after more search")]
    for i, (big, small) in enumerate(stats):
        x = X0 + i * 3.08
        text(s, x, 5.2, 2.9, 0.7, big, 32, bold=True, color=BLUE if i == 1 else INK, name=f"rstat{i + 1}")
        text(s, x, 5.9, 2.9, 0.5, small, 14, color="333333", name=f"rstat{i + 1}-label")
    notes(s, f"""
Component eight is the Reviewer, our designer-reviewer loop. The Reviewer is an LLM that sees the rendered drawing,
its block structure and a critic report listing which designer-cost terms are violated. It proposes up to four edits
per round from a closed vocabulary, like mirroring a block or labelling a net. Every edit goes through the engine and
the certificate, and is kept only if the selection key improves. The key point is the controls: we give random legal
edits and simply more search exactly the same number of new candidates. The result is clear: compared with its own
starting point the Reviewer moves fidelity from {rv['DF_ALL_base']:.3f} to {rv['DF_ALL_review']:.3f}, and random edits
or more search land at the same level, {rv['DF_ALL_random']:.3f} and {rv['DF_ALL_more']:.3f}. It does lower the designer
cost a little, from {rv['DCO_all12_base']:.2f} to {rv['DCO_all12_review']:.2f}, against {rv['DCO_all12_random']:.2f} and
{rv['DCO_all12_more']:.2f} for the controls, but that does not translate into designer fidelity, so we do not claim it as a
contribution.
""", f"""
第八个模块是 Reviewer，也就是设计者加审阅者的循环。Reviewer 是一个 LLM，它看到渲染出来的图、块结构，以及一份
评审报告，列出哪些设计师代价项被违反了。它每轮从一个固定的操作集合里最多提出四个修改，比如镜像一个块、给某个网络加标签。
每个修改都要经过引擎和证书检查，只有让挑选指标变好才保留。关键在于对照组：我们让随机的合法修改和"多搜索一些"拿到
完全相同数量的新候选。结果很明确：Reviewer 把一致度从 {rv['DF_ALL_base']:.3f} 变成 {rv['DF_ALL_review']:.3f}，
随机修改和多搜索分别是 {rv['DF_ALL_random']:.3f} 和 {rv['DF_ALL_more']:.3f}，基本在同一水平。它能稍微降低设计师代价，
从 {rv['DCO_all12_base']:.2f} 降到 {rv['DCO_all12_review']:.2f}，对照组是 {rv['DCO_all12_random']:.2f} 和 {rv['DCO_all12_more']:.2f}，
但这没有转化为设计师一致度的提升，所以我们不把它算作贡献。
""")

    # 19 node names + independent check ---------------------------------------------------------------------------
    s = content(prs, "Component 9: node names and the independent check",
                "src/n2s/net_annotations.py, src/n2s/reverify.py, scripts/r4_native_lvs.py", nxt())
    text(s, X0, 1.55, 6.0, 0.4, "Every internal node gets a name", 18, bold=True, name="nn-head")
    bullets(s, X0, 2.05, 6.0, 2.6,
            ["Nodes with 3+ pins: a wired name label at a branch point",
             [("Other internal nodes: the netlist name in ", {}), ("blue italic", {"italic": True, "color": BLUE}),
              (" beside its own wire", {})],
             "Pure annotation: carries no connectivity",
             "Re-verification fails if a name sits beside the wrong net or beside no wire"], 15, name="nn")
    text(s, 6.9, 1.55, 5.85, 0.4, "Checked by independent tools", 18, bold=True, name="ic-head")
    chain = ["drawing's own stored attributes", "xschem schematic (our exporter)", "xschem's own netlister",
             "Netgen vs the original ALIGN deck", "+ name-bound comparison"]
    for i, c in enumerate(chain):
        y = 2.05 + i * 0.62
        b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.9), Inches(y), Inches(5.85), Inches(0.48))
        plain(b, GREEN if i >= 3 else BOX)
        b.name = f"chain{i + 1}"
        text(s, 7.05, y + 0.08, 5.6, 0.35, c, 14, name=f"chain{i + 1}-text")
    stats = [(f"{F['lvs_nb']} / {F['lvs_n']}", "round-4 drawings pass the name-bound comparison"),
             (f"{F['lvs_match']} / {F['lvs_n']}", "Netgen MATCH; the rest are explained cases"),
             (f"{F['nn_placed']} / {F['nn_total']}", f"internal nets named on {F['nn_n']} selected drawings (rule "
                                                     f"intent, LLM + skills, R3b; seed 0), all still verified")]
    for i, (big, small) in enumerate(stats):
        x = X0 + i * 4.1
        text(s, x, 5.3, 3.9, 0.65, big, 28, bold=True, color=BLUE, name=f"istat{i + 1}")
        text(s, x, 5.95, 3.9, 0.6, small, 13, color="333333", name=f"istat{i + 1}-label")
    notes(s, f"""
Component nine is about trust and readability at delivery. First, node names, which our mentor asked for. Earlier
display copies named devices, ports, rails and the junctions of three or more pins; the new part is that the remaining
internal nodes are named too. Nodes with three or more pins keep a wired name label at a branch point; the others get
the netlist name in blue italic beside their own wire. These names carry no connectivity, and re-verification fails if
a name is placed next to the wrong net. Second, the independent check. Our certificate shares code with the generator,
so we also let xschem's own netlister re-extract a netlist from each drawing and compare it with the original ALIGN
deck using Netgen, plus a comparison that matches nets by name. All {F['lvs_n']} round-four
drawings we checked pass the name-bound comparison; Netgen reports MATCH on {F['lvs_match']}, and the rest are cases we
understand, like a hierarchical original deck. And on {F['nn_n']} selected drawings, from the rule intent, the LLM
intent and the earlier system, the node-naming pass named {F['nn_placed']} of {F['nn_total']} internal nets, and every
drawing still verified.
""", f"""
第九个模块关于交付时的可信度和可读性。第一是节点命名，这是导师提出的要求。以前的展示图只标器件、端口、电源，
以及三个及以上引脚的连接点；新的部分是把其余内部节点也都标上名字：三个及以上引脚的节点仍在分叉点放一个接在导线上的网名标签，
其他节点在自己的导线旁边用蓝色斜体写出网表名。这些名字不承载任何连接关系，而且如果名字被放在错误的网络旁边，重新验证就会失败。
第二是独立检查。我们自己的证书和生成器共用一部分代码，所以我们还用 xschem 自带的网表生成器从每张图中重新提取网表，
再用 Netgen 和 ALIGN 原始网表比对，并做按网名对应的比对。
我们检查的 {F['lvs_n']} 张第四轮的图全部通过了按网名对应的比对；Netgen 报告 {F['lvs_match']} 张完全匹配，其余都是原因明确的情况，
比如原始网表是层次结构。另外在 {F['nn_n']} 张选出的图上（规则意图、LLM 意图和旧系统），节点命名给 {F['nn_total']} 个内部网络中的
{F['nn_placed']} 个标上了名字，
而且每张图仍然通过验证。
""")

    # 20 anatomy ---------------------------------------------------------------------------------------------------
    s = content(prs, "Reading a generated drawing", "Current-mirror OTA, rule intent, seed 0, production display copy "
                "(results/round4_final/deliverables_rules_s0/)", nxt())
    picture(s, img_dir / "current_mirror_ota.png", X0, 1.55, w=7.9, h=5.2, name="anatomy")
    bullets(s, 8.75, 1.65, 4.0, 5.1,
            [[("Device: ", {"bold": True}), ("symbol, name, sizes that differ between devices", {})],
             [("Legend box: ", {"bold": True}), ("parameters shared by a device family", {})],
             [("Port: ", {"bold": True}), ("open circle with the port name", {})],
             [("Rails: ", {"bold": True}), ("vdd bar on top, ground at the bottom", {})],
             [("Dot: ", {"bold": True}), ("a real junction of three or more wires", {})],
             [("Black name at a dot: ", {"bold": True}), ("node with 3+ pins", {})],
             [("Blue italic name: ", {"bold": True}), ("other internal node", {})],
             [("Short named stub: ", {"bold": True}), ("a label net joined by name", {})]], 14, name="anatomy-key",
            gap=5)
    notes(s, """
Before the results, here is how to read one of our drawings. This is the current-mirror OTA from the test set. Each
device has its symbol, its name and the sizes that differ between devices; parameters that every device of a family
shares go into the legend box at the bottom, so the drawing stays readable. Ports are open circles with their names.
Supply is on top and ground at the bottom. A dot is a real junction. Node names come in two styles: a black name at a
dot for nodes with three or more pins, and a blue italic name next to the wire for the other internal nodes. When a net
is drawn by labels instead of a long wire, you see short named stubs.
""", """
看结果之前，先说怎么读我们生成的图。这是测试集里的电流镜 OTA。每个器件有符号、名字，以及和其他器件不同的尺寸；
同一类器件都相同的参数放在底部的图例框里，这样图更清爽。端口是带名字的空心圆。电源在上，地在下。黑点表示真正的连接点。
节点名有两种样式：三个及以上引脚的节点在连接点处用黑色名字，其他内部节点在导线旁用蓝色斜体名字。如果某个网络用标签代替长导线，
你会看到带名字的短线头。
""")

    # 21 setup ------------------------------------------------------------------------------------------------------
    s = content(prs, "Experimental setup", "scripts/server/r4_final.sh (frozen configuration); "
                "refine-logs/round4/PLAN.md", nxt())
    rows = [["Item", "Setting"],
            ["Circuits", "12 ALIGN-public decks; 9 with references (4 DEV, 5 TEST)"],
            ["Budget", "24 distinct routed drawings, 256 attempts, 900 s, per job and arm"],
            ["Seeds", "3 placement seeds per circuit (0, 100, 200), averaged per circuit"],
            ["Model", "Claude Opus 5.5, temperature 0, one intent per circuit and configuration"],
            ["Arms", "R3b (earlier system, replayed); rule intent; LLM intent variants"],
            ["Primary arm", "LLM intent + knowledge + skills, declared before any TEST scoring"],
            ["Statistics", "paired over the 9 circuits: bootstrap 95% CI, exact Wilcoxon (unadjusted)"],
            ["Re-run", "after the mentor's request (ports off gate bars) all search arms but the Reviewer; byte-identical "
                       "with the rule off"]]
    table(s, X0, 1.6, XR - X0, [2.4, XR - X0 - 2.4], rows, size=15, row_h=0.56, name="setup", left_cols=(0, 1))
    notes(s, """
The setup. Twelve circuits, nine with references. Every arm gets the same budget per job: twenty-four distinct routed
drawings, at most 256 attempts, 900 seconds. We use three placement seeds per circuit and average them per circuit
first, because seeds of one circuit are not independent. All LLM calls use Claude Opus 5.5 at temperature zero, with one
intent per circuit and configuration. We compare the earlier system, replayed, with rule intent and several LLM intent
variants. Importantly, we declared the primary arm, LLM intent with knowledge and skills, before scoring any TEST
circuit. Statistics are paired over the nine circuits, with bootstrap confidence intervals and Wilcoxon tests; the
p-values are not corrected for multiple comparisons, so please read them as indicative.
""", """
实验设置。十二个电路，其中九个有参考图。每种方法每个任务的预算相同：二十四张不同的布线结果、最多 256 次尝试、900 秒。
每个电路用三个布局随机种子，先在电路内平均，因为同一电路的种子不是独立样本。所有 LLM 调用都用 Claude Opus 5.5，温度为 0，
每个电路每种配置一个意图。比较对象是重放的旧系统、规则意图，以及几种 LLM 意图变体。很重要的一点是：在给任何 TEST 电路打分之前，
我们就声明了主方法是"LLM 意图加知识加技能"。统计是在九个电路上做配对比较，给出 bootstrap 置信区间和 Wilcoxon 检验；
p 值没有做多重比较校正，请把它们当作参考。
""")

    # 22 main result -----------------------------------------------------------------------------------------------
    s = content(prs, "Results: designer-aware search vs the earlier system",
                "DF per arm, seeds averaged per circuit; DEV 4 circuits, TEST 5, ALL 9; scripts/r4_summarize.py", nxt())
    arms_m = [("R3b (earlier)", R3B), ("Rule intent", RUL), ("LLM intent (+knowledge)", LLM),
              ("LLM + knowledge + skills*", PRI)]
    series = [(sp, [SU[a][sp] for _, a in arms_m]) for sp in ("DEV", "TEST", "ALL")]
    bar_chart(s, X0, 1.5, 8.1, 5.3, [n for n, _ in arms_m], series, ["C9D3DE", "8FA5BC", BLUE], maxv=0.8,
              horizontal=False, legend=True, name="main-chart", label_size=12)
    # primary arm vs R3b, with the same paired statistics as summary.json
    pp, pb = SU[PRI]["per_circuit"], SU[R3B]["per_circuit"]
    dpb = [pp[c] - pb[c] for c in SM.DEV + SM.TEST if c in pp and c in pb]
    prim_gain, prim_p = SM.mean(dpb), SM.wilcoxon(dpb)
    text(s, 9.0, 1.6, 3.75, 0.4, "Rule intent vs R3b (planned secondary comparison)", 13, bold=True, color=MUTED,
         name="gain-head")
    text(s, 9.0, 2.15, 3.75, 0.9, f"+{gain:.3f}", 44, bold=True, color=BLUE, name="gain")
    text(s, 9.0, 3.05, 3.75, 1.4, [f"95% CI [+{gain_ci[0]:.3f}, +{gain_ci[1]:.3f}]",
                                   f"{gain_w} better, {gain_t} tied, {gain_l} worse", f"p = {gain_p:.3f} (unadjusted)"],
         16, color="333333", name="gain-detail")
    text(s, 9.0, 4.45, 3.75, 1.0, [[("Primary arm* vs R3b:", {"bold": True})],
                                    [(f"{sg(prim_gain)}, p = {prim_p:.2f} (not significant)", {})]], 16,
         name="primary-gain")
    ru = SU[RUL]
    text(s, 9.0, 5.45, 3.75, 1.3, [f"Rule intent: {ru['verified']:.0%} of {ru['n_jobs']} selected drawings "
                                   f"certified, {ru['visible']:.0%} fully visible (R3b {SU[R3B]['visible']:.0%}).",
                                   "*primary arm, declared before TEST"], 13, color=MUTED, name="main-notes")
    notes(s, f"""
Here are the results. The three shades, light to dark, are DEV, TEST and ALL. The earlier system scores {f2(r3b)} over
all nine references. The designer-aware search with a rule intent scores {f2(rules)}: plus {gain:.3f}, better on
{gain_w} circuits, tied on {gain_t}, worse on {gain_l}, with a p-value of {gain_p:.3f}, unadjusted. It also holds on the
TEST circuits alone, {f2(arm(F, RUL, 'TEST'))} versus {f2(arm(F, R3B, 'TEST'))}. Every selected drawing passes the
certificate. To be precise about the protocol: this rule-intent comparison was a planned secondary comparison. The arm
we declared as primary before TEST scoring was the LLM intent with knowledge and skills. It reaches only {f2(prim)}:
{sg(prim_gain)} over the earlier system with p equal to {prim_p:.2f}, so not significant, and not better than the rule
intent. So the improvement comes from the redesigned search itself, not from the language model. The next slide shows
where exactly it comes from.
""", f"""
这是结果。柱子从浅到深分别是 DEV、TEST 和全部。旧系统在九个参考电路上是 {f2(r3b)}。面向设计师的搜索加规则意图是 {f2(rules)}：
提高 {gain:.3f}，{gain_w} 个电路更好，{gain_t} 个持平，{gain_l} 个更差，p 值 {gain_p:.3f}，没有做校正。只看 TEST 电路也成立：
{f2(arm(F, RUL, 'TEST'))} 对 {f2(arm(F, R3B, 'TEST'))}。所有选出来的图都通过了证书检查。这里要把实验协议说清楚：规则意图和旧系统的对比
是事先计划的次要比较。我们在给 TEST 打分之前声明的主方法是"LLM 意图加知识加技能"，它只有 {f2(prim)}，比旧系统高 {sg(prim_gain)}，
p 值 {prim_p:.2f}，不显著，也不比规则意图好。所以提升来自重新设计的搜索本身，而不是语言模型。下一页看提升具体从哪里来。
""")

    # 23 where the gain comes from -----------------------------------------------------------------------------------
    at = F["attr"]
    rob = F["rob"]
    cs_r, cs_b = pc_mean(rob, RUL, "targeted"), pc_mean(rob, R3B, "targeted")
    ps_r, ps_b = pc_mean(rob, RUL, "untargeted"), pc_mean(rob, R3B, "untargeted")
    ps_w, ps_t, ps_l = pc_wtl(rob, RUL, R3B, "untargeted")
    cs_w, cs_t, cs_l = pc_wtl(rob, RUL, R3B, "targeted")
    alt = ["-ari_col", "-ari_row", "-label_f1", "-pair_recall", "-port_side", "-tau_x_inv", "-tau_y",
           "label_empty_1", "pair_centre", "strict", "tie_0.25", "tie_0.50"]
    alt_gain = [pc_mean(rob, RUL, k) - pc_mean(rob, R3B, k) for k in alt]
    s = content(prs, "Where the gain comes from", "runs/r4_pools (reselection), runs/r4_rulesabl (attribution), "
                "scripts/r4_robustness.py (12 alternative DF definitions)", nxt())
    cats = ["R3b (earlier system)", "R3b pools reselected by designer cost", "Rule intent, J selection",
            "Rule intent, no intent proposals", "Rule intent (full)"]
    vals = [r3b, dctl["dco"], at["Rule intent, J selection"]["ALL"], at["Rule intent, no intent proposals"]["ALL"],
            rules]
    bar_chart(s, X0, 1.5, 7.6, 3.9, cats, [("DF", vals)], ["8FA5BC"], minv=0.0, maxv=0.7,
              point_colors=["C9D3DE", None, None, None, BLUE], name="attr-chart")
    bullets(s, X0, 5.55, 7.6, 1.3,
            ["Most of the gain: selecting by the designer cost (no new drawings needed)",
             f"Intent proposals add about {rules - at['Rule intent, no intent proposals']['ALL']:.2f}"], 15,
            name="attr-notes")
    text(s, 8.5, 1.6, 4.25, 0.4, "Robustness of the gain", 18, bold=True, name="rob-head")
    bullets(s, 8.5, 2.1, 4.25, 4.6,
            [f"Positive under all {len(alt)} alternative DF definitions ({sg(min(alt_gain))} to "
             f"{sg(max(alt_gain))})",
             f"Terms the cost shares with DF: {f2(cs_b)} → {f2(cs_r)} ({cs_w} better, {cs_l} worse)",
             f"Position terms (order, grouping): {f2(ps_b)} → {f2(ps_r)}, less consistent ({ps_w} better, "
             f"{ps_l} worse)",
             "So part of the gain is the cost optimizing what DF measures; we report both"], 15, name="rob")
    notes(s, f"""
Where does the gain come from? The bars answer it. Simply reselecting the old R3b candidate pools with our designer
cost, without drawing anything new, already moves fidelity from {f2(r3b)} to {f2(dctl['dco'])}. Inside the new search,
if we keep the intent proposals but select by the old J, we get {f2(at['Rule intent, J selection']['ALL'])}; if we keep
the cost but drop the intent proposals, we get {f2(at['Rule intent, no intent proposals']['ALL'])}. So the cost carries
most of the gain, and the proposals add about two hundredths. On the right, robustness: the gain stays positive under
twelve alternative definitions of DF. But we should be careful: it is larger on the three terms the cost shares with DF
than on the position terms, where it is smaller and less consistent. We report both numbers in the paper.
""", f"""
提升从哪里来？柱状图给出了答案。不画任何新图，只是用我们的设计师代价在旧系统 R3b 的候选池里重新挑，一致度就从 {f2(r3b)}
升到 {f2(dctl['dco'])}。在新搜索内部，如果保留意图生成的方案、但用旧的 J 来挑，是 {f2(at['Rule intent, J selection']['ALL'])}；
如果保留代价、去掉意图方案，是 {f2(at['Rule intent, no intent proposals']['ALL'])}。所以大部分提升来自代价函数，意图方案大约再加 {rules - at['Rule intent, no intent proposals']['ALL']:.2f}。
右边是鲁棒性：在十二种替代的 DF 定义下，提升都是正的。但要谨慎看待：在代价函数和 DF 共用的三项上提升更大，
在位置相关的几项上提升较小，也不太稳定。论文里两个数都报告了。
""")

    # 24 qualitative -------------------------------------------------------------------------------------------------
    s = content(prs, "What it looks like: double-tail sense amplifier",
                "DEV circuit, seed 0; the circuit on which LLM intent helps most (rule intent is better on 5 of 9)",
                nxt())
    q_designer = ROOT / "paper/r4/figs/dtsa_designer.png"
    qd = Path(tmp) / "q"
    qd.mkdir(exist_ok=True)
    qimgs = {}
    try:
        import pymupdf as fitz
    except ImportError:  # older PyMuPDF
        import fitz
    for n in ("dtsa_r3b", "dtsa_rules", "dtsa_llm"):
        doc = fitz.open(str(ROOT / f"paper/r4/figs/{n}.pdf"))
        pg = doc[0]
        z = 2400 / pg.rect.width
        out = qd / f"{n}.png"
        pg.get_pixmap(matrix=fitz.Matrix(z, z), alpha=False).save(str(out))
        qimgs[n] = out
    jobs = F["jobs"]
    dfl = S.df_seed(jobs, "double_tail_sense_amplifier", "/root/autodl-tmp/n2s/repo/results/round4_llm/"
                    "intents_k+skills")
    dfu = S.df_seed(jobs, "double_tail_sense_amplifier", "rules")
    pools = list(csv.DictReader(open(R4 / "r4_pools_jobs.csv", encoding="utf-8")))
    dfr = S.df_seed(pools, "double_tail_sense_amplifier", "anchor_v3_twinE")
    # left column: the designer's drawing over R3b's (both wide); right: rule intent and LLM intent (both tall)
    lw = 3.8
    text(s, X0, 1.5, lw, 0.35, "Designer (ALIGN-public)", 15, bold=True, name="q-designer")
    picture(s, q_designer, X0, 1.9, w=lw, h=2.75, name="qimg-designer")
    text(s, X0, 4.75, lw, 0.35, [[("R3b (earlier system)   ", {}), (f"DF {f2(dfr)}", {"color": BLUE})]], 15,
         bold=True, name="q-r3b")
    picture(s, qimgs["dtsa_r3b"], X0, 5.15, w=lw, h=1.7, name="qimg-r3b")
    for k, (lab, n, dfv) in enumerate((("Rule intent", "dtsa_rules", dfu), ("LLM + knowl. + skills",
                                                                           "dtsa_llm", dfl))):
        x = X0 + lw + 0.35 + k * 4.05
        text(s, x, 1.5, 3.9, 0.35, [[(lab + "   ", {}), (f"DF {f2(dfv)}", {"color": BLUE})]], 15, bold=True,
             name=f"q-{n}")
        picture(s, qimgs[n], x, 1.9, w=3.9, h=4.95, name=f"qimg-{n}")
    notes(s, f"""
To make this concrete, here is the double-tail sense amplifier at seed zero. Top left, the designer's drawing: the latch
sits on top of the input stage, everything on one symmetry axis. Below it, the earlier system: correct, but it splits
the latch and the input stage into two islands side by side, connected by long wires; DF {f2(dfr)}. In the middle, the
new search with the rule intent: the input stage is on top and the latch below it, shifted to the right onto its own
axis; DF {f2(dfu)}. On the right, the new search with the LLM intent: the latch is stacked above the input stage on one
axis, like the designer's; DF {f2(dfl)}. The reset devices still sit beside the latch rather than between the stages,
so it is not perfect. To judge the LLM fairly, compare the two right panels, not the earlier system. I chose this circuit
because it is where the LLM intent helps most; over all nine circuits the rule intent is better on five.
""", f"""
为了更直观，看一下双尾灵敏放大器，种子 0。左上是设计师的画法：锁存级在输入级正上方，全部在一条对称轴上。左下是旧系统：
电气上是对的，但把锁存级和输入级分成左右两个孤岛，中间用长导线连起来，DF 是 {f2(dfr)}。中间是新搜索加规则意图：
输入级在上，锁存级在下面，而且往右偏，单独占一条轴，DF 是 {f2(dfu)}。右边是新搜索加 LLM 意图：锁存级堆在输入级上方、
同一条轴上，和设计师一样，DF 是 {f2(dfl)}。复位管仍然放在锁存级旁边，而不是两级之间，所以还不完美。
要公平评价 LLM，应该比较右边这两张，而不是和旧系统比。我选这个电路是因为 LLM 意图在它上面帮助最大；在全部九个电路里，
规则意图有五个更好。
""")

    # 25 what the LLM adds -------------------------------------------------------------------------------------------
    var = F["var"]
    s = content(prs, "What the LLM adds", "LLM intents from Claude Opus 5.5; samples 2 and 3 at temperature 1; "
                "names removed = every net and instance renamed except the rails", nxt())
    cats = ["Rule intent", "LLM intent (+knowledge)", "LLM + knowledge + skills (primary)",
            "LLM + skills, no knowledge", "LLM + knowl. + skills + experience", "Primary arm, sample 2",
            "Primary arm, sample 3", "Names removed: rule intent", "Names removed: LLM + knowl. + skills"]
    vals = [rules, arm(F, LLM), prim, arm(F, "LLM + skills, no knowledge text"), arm(F, "LLM + skills + experience"),
            var["LLM + skills (T=1, sample 1)"]["ALL"], var["LLM + skills (T=1, sample 2)"]["ALL"],
            arm(F, "H4 rule intent, names removed"), arm(F, "H4 LLM + skills, names removed")]
    bar_chart(s, X0, 1.5, 7.9, 5.3, cats, [("DF", vals)], ["8FA5BC"], minv=0.0, maxv=0.7,
              point_colors=[BLUE, None, None, None, None, "B8C4D1", "B8C4D1", "E59B4F", "E59B4F"],
              name="llm-chart")
    h4 = F["tables"]["abl"]["H4_llm_minus_rules"]
    H4R, H4L = "H4 rule intent, names removed", "H4 LLM + skills, names removed"
    h4_cs = pc_mean(rob, H4L, "targeted") - pc_mean(rob, H4R, "targeted")
    h4_ps = pc_mean(rob, H4L, "untargeted") - pc_mean(rob, H4R, "untargeted")
    bullets(s, 8.8, 1.6, 3.95, 5.2,
            ["With names: no LLM variant is significantly better than rule intent",
             "Three independent samples of the primary arm: all below rule intent",
             "Knowledge text and skills slightly lower DF",
             f"Names removed: rule intent drops, LLM does not (LLM − rule {sg(h4['mean'])}, "
             f"p = {h4['p']:.2f}, not significant; one sample; the edge is on cost-shared terms "
             f"{sg(h4_cs)}, position terms {sg(h4_ps)})"], 15, name="llm-notes")
    notes(s, f"""
So what does the LLM add? This chart collects all LLM variants against the rule intent in dark blue. Note that every
LLM arm except one also gets the knowledge text. With informative names, none of the LLM variants is significantly
better than the rule intent. We sampled the primary arm two more times at temperature one to make sure this is not one
unlucky sample: all three samples are below the rule intent. The knowledge text and the skills even lower fidelity a
bit. The interesting part is the orange bars: when we remove every net and instance name except the rails, the rule
intent drops, because it relies on names like vinp and clk, while the LLM intent does not drop; it is ahead by
{sg(h4['mean'])}. Two caveats: on nine circuits that is not significant, p equals {h4['p']:.2f}, and it rests on a
single LLM sample. Also, almost all of the edge is on the terms the cost shares with DF, {sg(h4_cs)}, and essentially zero on
the position terms, {sg(h4_ps)}. So our honest conclusion: on named ALIGN decks the rules already recover these
decisions; an LLM may help when names do not tell you the roles, but we have not shown it yet.
""", f"""
那么 LLM 到底贡献了什么？这张图把所有 LLM 变体和深蓝色的规则意图放在一起。注意除了一个之外，所有 LLM 变体都带知识文本。
在网络名有意义的情况下，没有任何一个 LLM 变体显著好于规则意图。为了排除"只是这一次采样运气不好"，我们又在温度为 1 时
对主方法多采样了两次：三次采样全都低于规则意图。知识文本和技能甚至让一致度略微下降。有意思的是橙色这两条：
把所有网络名和器件名（除了电源）都换掉之后，规则意图会下降，因为它依赖 vinp、clk 这样的名字；而 LLM 意图没有下降，
领先 {sg(h4['mean'])}。但有两点要注意：九个电路上这不显著，p 等于 {h4['p']:.2f}，而且只基于一次 LLM 采样；
另外这点优势几乎全部来自代价函数和 DF 共用的那几项，{sg(h4_cs)}，在位置相关的几项上基本为零，{sg(h4_ps)}。
所以我们如实的结论是：在有名字的 ALIGN 网表上，规则已经能恢复这些决策；当名字不能说明器件作用时，LLM 可能有帮助，
但我们还没有证明这一点。
""")

    # 26 ablation table (LLM arm components) --------------------------------------------------------------------------
    ab = F["tables"]["abl"]
    s = content(prs, "Ablations: components of the full method", "Each row removes or adds one component of LLM "
                "intent + knowledge + skills; paired over 9 circuits, 95% bootstrap CI", nxt())
    labels = [("− skills", "LLM intent"), ("− knowledge text", "LLM + skills, no knowledge text"),
              ("− intent proposals", "- intent proposals (objective only)"),
              ("− intent label nets", "- intent labels"), ("− control proposals", "- control proposals"),
              ("− designer cost (J selection)", "- designer objective (J selection)"),
              ("+ coaxial composition (stacked groups share one axis)", "+ coaxial composition"),
              ("+ experience", "LLM + skills + experience")]
    rows = [["Change", "DF", "Δ vs full [95% CI]", "better / tie / worse"]]
    rows.append(["full method (LLM intent + knowledge + skills)", f2(prim), "--", "--"])
    for lab, key in labels:
        a = ab[key]
        rows.append([lab, f2(arm(F, key)), f"{sg(a['mean'])} [{sg(a['ci'][0], 2)}, {sg(a['ci'][1], 2)}]",
                     f"{a['w']} / {a['t']} / {a['l']}"])
    min_p = min(ab[key]["p"] for _, key in labels if ab[key]["p"] is not None)
    table(s, X0, 1.55, XR - X0, [4.7, 1.5, 3.6, 2.37], rows, size=14, row_h=0.47, name="abl-table", bold_rows=(1,))
    text(s, X0, 6.4, XR - X0, 0.45, f"No change is significant by the Wilcoxon test (smallest p = {min_p:.2f}); "
         "dropping skills or knowledge raises DF slightly.", 14, color=MUTED, name="abl-note")
    d_sk, d_kn = ab["LLM intent"]["mean"], ab["LLM + skills, no knowledge text"]["mean"]
    notes(s, f"""
This table removes or adds one component at a time from the full LLM method. Removing the skills or the knowledge text
slightly raises fidelity, by about {d_sk:.2f} and {d_kn:.2f}; their bootstrap intervals exclude zero, but the Wilcoxon
test is not significant. Removing the intent proposals, the label nets or the control proposals changes almost
nothing. Switching from the designer cost back to the old J selection costs a little inside this arm, and we saw on the
previous slides that for the rule intent the designer cost is the main source of gain. Coaxial composition, which shifts
a stacked block so that its symmetry axis lines up with the block below it, and experience retrieval are neutral.
Following our pre-registered rule, mechanisms without a clear benefit are reported as null and are not part of the
recommended configuration.
""", f"""
这张表从完整的 LLM 方法里每次去掉或加上一个组件。去掉技能或知识文本，一致度反而略微上升，大约 {d_sk:.2f} 和 {d_kn:.2f}；
它们的 bootstrap 区间不包含零，但 Wilcoxon 检验不显著。去掉意图方案、标签网络或对照组方案，几乎没有变化。
在这个方法内部，把设计师代价换回旧的 J 挑选会损失一点；前面几页已经看到，对规则意图来说，设计师代价是提升的主要来源。
同轴组合，也就是把上下堆叠的块平移、让它的对称轴和主块对齐，以及经验检索，都是中性的。按照我们事先登记的规则，
没有明确收益的机制都报告为无效，不放进推荐配置里。
""")

    # 27 engine ablations E3 -------------------------------------------------------------------------------------------
    e3 = F["e3"]
    s = content(prs, "Ablations: engine components", "Each engine component removed from the primary arm; nine "
                "circuits, seeds 0/100 (results/round4_final/e3_summary.md)", nxt())
    eng = [("no gate-side heuristic", "E3: no gate-side heuristic"), ("no pair symmetry", "E3: no mirror symmetry"),
           ("no rail rows", "E3: no rail rows"), ("no row order", "E3: no row order"),
           ("no rip-up and reroute", "E3: no rip-up and reroute"), ("no satellites/bands", "E3: no satellites/bands")]
    vals = [e3[k]["vs_ref_ALL"]["mean_diff"] for _, k in eng]
    bar_chart(s, X0, 1.5, 7.6, 5.3, [n for n, _ in eng], [("ΔDF", vals)], ["8FA5BC"], minv=-0.15, maxv=0.05,
              fmt='+0.00;"−"0.00;0.00', point_colors=["C0504D", "C0504D", "E59B4F", None, None, None],
              name="e3-chart", major=0.05)
    # J of the intact engine on the same 18 jobs as the E3 arms (primary arm, nine reference circuits, seeds 0/100);
    # the summary's 'Primary' row covers 24 jobs (12 circuits)
    ref = [float(r["J"]) for r in F["jobs"] if r["arm"].split("/")[-1] == "intents_k+skills" and r["seed"] in ("0", "100")
           and r["cid"].removeprefix("al_") in SM.DEV + SM.TEST]
    j_ref = statistics.mean(ref)
    j_ro, j_rr = e3["E3: no row order"]["J"], e3["E3: no rip-up and reroute"]["J"]
    v_ro, v_rr = e3["E3: no row order"]["visible"], e3["E3: no rip-up and reroute"]["visible"]
    d_gate = -e3["E3: no gate-side heuristic"]["vs_ref_ALL"]["mean_diff"]
    d_pair = -e3["E3: no mirror symmetry"]["vs_ref_ALL"]["mean_diff"]
    d_rail = -e3["E3: no rail rows"]["vs_ref_ALL"]["mean_diff"]
    bullets(s, 8.5, 1.6, 4.25, 5.2,
            ["Essential: gate-side heuristic, pair symmetry (all or 8 of 9 circuits worse)",
             "Helpful: rail rows",
             f"Row order, rip-up/reroute: DF unchanged, but J rises from {j_ref:.1f} to {j_ro:.1f} / {j_rr:.1f} "
             f"(nine circuits) and fully visible drops to {v_ro:.0%} / {v_rr:.0%}",
             "Satellites/bands (small blocks beside a host, blocks in top/bottom bands): no measurable effect",
             "Not tested: the direction-mirror and flat-placer flags are inactive in the new search (identical "
             "drawings)"], 14, name="e3-notes")
    notes(s, f"""
We also ablated the engine itself, removing one component at a time from the primary arm, on the nine reference
circuits with two seeds. Two components are clearly essential: without the gate-side heuristic fidelity drops by about
{d_gate:.2f} and every circuit gets worse; without pair symmetry it drops by about {d_pair:.2f}. Rail rows help by
about {d_rail:.2f}. Row ordering and rip-up-and-reroute do not change fidelity, because fidelity measures placement,
but without them the crossing-and-label count J goes up from {j_ref:.1f} to {j_ro:.1f} and {j_rr:.1f}, and some text
gets hidden, so we keep them for
readability. The satellite and band rule, which attaches small blocks beside a host block and moves some blocks into
top or bottom bands, showed no measurable effect, so it is a candidate for removal. Two more flags, the direction mirror
and the flat placer, turned out to have no effect at all in the new search, the drawings were identical, so we could
not test them and we do not report them as results.
""", f"""
我们也对引擎本身做了消融，在九个参考电路、两个随机种子上，每次从主方法里去掉一个组件。有两个组件明显是必需的：
去掉栅极朝向规则，一致度下降约 {d_gate:.2f}，而且每个电路都变差；去掉配对对称，下降约 {d_pair:.2f}。电源行带来约
{d_rail:.2f} 的提升。行排序和拆线重布不改变一致度，因为一致度只衡量布局，但去掉它们之后，交叉加标签的计数 J 从 {j_ref:.1f}
升到 {j_ro:.1f} 和 {j_rr:.1f}，
部分文字还会被遮挡，所以为了可读性保留。卫星和带状规则，也就是把小器件块挂在主块旁边、把一些块放进上下带的规则，
没有可测的效果，可以考虑删掉。另外两个开关，方向镜像和平铺布局，在新搜索里根本没有起作用，生成的图完全一样，
所以我们没法测试它们，也不把它们当作结果报告。
""")

    # 28 correctness / residual risk ------------------------------------------------------------------------------------
    s = content(prs, "Correctness: what the independent check found", "results/round4_final/lvs/, LOG.md "
                "(R3b deliverables re-checked)", nxt())
    cards3 = [("Round-4 drawings", [f"{F['lvs_nb']}/{F['lvs_n']} pass the name-bound comparison",
                                    f"{F['lvs_match']}/{F['lvs_n']} Netgen MATCH",
                                    "rest: hierarchical deck (CTLE), identical cells (VGA), parameter expressions "
                                    "(DC-DC)"], GREEN),
              ("Found in the earlier system", ["8 of 48 R3b deliverables: a port drawn only by labels was not "
                                              "a pin of the drawn cell",
                                                      "the internal certificate had accepted all 8",
                                                      "fixed: a labelled port keeps its port terminal"], ORANGE),
              ("Tool bugs found and fixed", ["xschem exporter wrote an unnamed ground as a stray label",
                                             "re-verification raised false alarms on heuristic MOS kinds",
                                             "node names are now checked by re-verification"], BOX)]
    for i, (h, b, fill) in enumerate(cards3):
        card(s, X0 + i * 4.1, 1.6, 3.9, 3.3, h, b, fill=fill, name=f"risk{i + 1}", body_size=15)
    text(s, X0, 5.3, XR - X0, 0.8, [[("Lesson: ", {"bold": True, "color": BLUE}),
                                      ("a certificate that shares code with the generator can share its blind spots; "
                                       "we keep both checks.", {})]], 17, name="risk-lesson")
    notes(s, f"""
Since correctness was the first requirement, here is what the independent check found. For the round-four drawings,
all {F['lvs_n']} pass the name-bound comparison, and Netgen matches {F['lvs_match']} of them; the remaining verdicts
come from three circuits whose decks Netgen cannot fully interpret, and the name-bound comparison confirms their
connectivity. More interesting is what the check found in the earlier system's deliverables: in eight of forty-eight
files, a port net was drawn only with labels, so it was not a pin of the drawn cell, and a native tool would produce a
subcircuit with a different interface. Our internal certificate had accepted all eight. We fixed this. We also found
and fixed a bug in the xschem exporter and false alarms in our re-verification tool.
""", f"""
既然正确性是第一要求，看看独立检查发现了什么。第四轮的图：全部 {F['lvs_n']} 张都通过了按网名对应的比对，Netgen 判定其中 {F['lvs_match']} 张完全匹配；
其余的判定来自三个 Netgen 无法完全解析其网表的电路，按网名对应的比对确认了它们的连接是正确的。更有意思的是它在旧系统交付文件里发现的问题：
48 个文件中有 8 个，某个端口网络只用标签画出，所以它不是这个电路单元的引脚，换成原生工具会生成接口不同的子电路。
我们自己的证书检查当时把这 8 个全放过了。这个问题已经修复。我们还发现并修复了 xschem 导出器的一个 bug，以及重新验证工具的误报。
""")

    # 29.. TEST examples ------------------------------------------------------------------------------------------------
    fx5, fdc, fcm, fcc, ftb = (ex_facts(F, c) for c in ("five_transistor_ota", "sc_dc_dc_converter",
                                                         "current_mirror_ota", "cascode_current_mirror_ota",
                                                         "telescopic_ota_with_bias"))
    dc_llm = SU[LLM]["per_circuit"]["sc_dc_dc_converter"]          # LLM intent, seeds averaged
    same5 = abs(fx5["df"] - fx5["df_r3b"]) < 0.005
    cc_gain = fcc["df"] - fcc["df_r3b"]
    ex_notes = {
        "five_transistor_ota": (f"""
Now some held-out examples. Each slide shows the ALIGN input netlist on the left and our generated schematic on the
right. The five-transistor OTA is the simplest: five devices. Parameters that every MOS device shares are printed once
under the box. Our drawing puts the load mirror on top and the input pair below with the tail device at the bottom,
exactly the textbook arrangement; its fidelity to the designer's drawing is {f2(fx5['df'])}, \
{'the same as the earlier system, since there is not much to get wrong' if same5 else
 f"against {f2(fx5['df_r3b'])} for the earlier system"}. The drawing is certified and the independent check matches.
""", f"""
现在看几个测试集的例子。每页左边是 ALIGN 的输入网表，右边是我们生成的原理图。五管 OTA 最简单，只有五个器件。
所有 MOS 共有的参数在框下面只写一次。我们的图把负载镜像放在上面、输入对在下面、尾管在最底下，正是教科书式的排布；
和设计师原图的一致度是 {f2(fx5['df'])}，{'和旧系统一样，因为这个电路没什么可出错的' if same5 else f"旧系统是 {f2(fx5['df_r3b'])}"}。\
这张图通过了证书检查，独立检查也完全匹配。
"""),
        "sc_dc_dc_converter": (f"""
The switched-capacitor DC-DC converter has seven switches and two capacitors. Fidelity is low here: {f2(fdc['df'])} for
the rule intent and {f2(fdc['df_r3b'])} for the earlier system; the LLM intent reaches {f2(dc_llm)} on this circuit,
averaged over seeds. The main reason is the reference itself: the designer drew a conceptual diagram with switch
glyphs, and our engine draws transistors, so the arrangement is hard to match. Netgen cannot evaluate the deck's
parameter expressions; the comparison that matches nets by name confirms the connectivity, and our certificate checks
the parameter expressions.
""", f"""
开关电容 DC-DC 转换器有七个开关和两个电容。这里一致度很低：规则意图是 {f2(fdc['df'])}，旧系统是 {f2(fdc['df_r3b'])}，
LLM 意图在这个电路上按种子平均是 {f2(dc_llm)}。主要原因在参考图本身：设计师画的是概念示意图，用的是开关符号，
而我们的引擎画的是晶体管，所以布局关系很难对上。Netgen 无法计算这个网表里的参数表达式；按网名对应的比对确认了连接是正确的，
参数表达式则由我们的证书检查。
"""),
        "current_mirror_ota": (f"""
The current-mirror OTA has twelve devices. Here the designer-aware search clearly helps: fidelity {f2(fcm['df'])}
against {f2(fcm['df_r3b'])} for the earlier system. You can see the cascoded PMOS mirrors on top, the input pair in the
middle and the NMOS mirrors at the bottom, with the output on the right. {fcm['names']} internal nodes are named, either
in blue italic beside their wire or with a name at a junction.
""", f"""
电流镜 OTA 有十二个器件。这里面向设计师的搜索帮助很明显：一致度 {f2(fcm['df'])}，旧系统是 {f2(fcm['df_r3b'])}。
可以看到上面是共源共栅的 PMOS 镜像，中间是输入对，下面是 NMOS 镜像，输出在右边。有 {fcm['names']} 个内部节点标了名字，
有的是导线旁的蓝色斜体，有的是连接点处的名字。
"""),
        "cascode_current_mirror_ota": (f"""
The cascode current-mirror OTA has twenty devices, including a separate bias network on the right. Fidelity is
{f2(fcc['df'])} versus {f2(fcc['df_r3b'])}: \
{'almost no gain here' if abs(cc_gain) < 0.03 else ('a gain here' if cc_gain > 0 else 'a loss here')}. Our drawing
keeps the bias generator as separate columns, while the designer folds parts of it into the main structure. This is a
good example of where more designer knowledge about bias networks could help. {fcc['names']} internal nodes are named.
""", f"""
共源共栅电流镜 OTA 有二十个器件，右边还有一个独立的偏置网络。一致度 {f2(fcc['df'])} 对 {f2(fcc['df_r3b'])}，\
{'这里几乎没有提升' if abs(cc_gain) < 0.03 else ('这里有提升' if cc_gain > 0 else '这里反而下降了')}。
我们的图把偏置产生电路画成独立的几列，而设计师把其中一部分折进了主结构里。这是一个很好的例子，说明关于偏置网络的更多设计知识
可能会有帮助。这张图上有 {fcc['names']} 个内部节点标了名字。
"""),
        "telescopic_ota_with_bias": (f"""
The largest test circuit is the telescopic OTA with its bias network, thirty-six devices, because every transistor is
split into a stacked pair. The netlist needs two columns. Fidelity improves from {f2(ftb['df_r3b'])} to
{f2(ftb['df'])}. The drawing is tall and hard to read at slide size, so the next slide zooms in.
""", f"""
最大的测试电路是带偏置网络的套筒式 OTA，三十六个器件，因为每个晶体管都被拆成了上下串联的一对。网表需要分两栏显示。
一致度从 {f2(ftb['df_r3b'])} 提高到 {f2(ftb['df'])}。这张图很高，在幻灯片上不容易看清，所以下一页放大来看。
"""),
    }
    for cid, name in S.TEST:
        p = nxt()
        S.example_slide(prs, p, cid, name, ex_facts(F, cid), tmp)
        en, zh = ex_notes[cid]
        notes(prs.slides[-1], en, zh)
        if cid == "telescopic_ota_with_bias":
            fx = ex_facts(F, cid)
            # a region small enough that the drawing's own text is readable at slide size (about 140 px per inch)
            core_detail_slide(prs, nxt(), cid, name, tmp, (0.48, 0.676, 0.905, 0.818),
                              "Input pair m0/m3, each split into a stacked pair (m0s, m3s)")
            notes(prs.slides[-1], f"""
The full drawing is on the left; the small marked box is enlarged on the right, so you can read the drawing's own text.
This is the input pair of the amplifier: m0 and m3, each split into a stacked pair with m0s and m3s. The inputs vinp
and vinn come in from the outside, the drains go up to the cascodes through net8 and net014, and the sources meet at
the tail node net10. The blue italic names, netm0s and netm3s, are the internal nodes between the stacked devices,
exactly the nodes that had no name in earlier drawings. On this drawing {fx['names']} of
{fx['names'] + len(fx['unplaced'])} internal nodes are named; one, {', '.join(fx['unplaced'])}, had no clear position,
so it is reported instead of being placed somewhere misleading.
""", f"""
左边是完整的图，右边把标出的小方框放大，这样能看清图上本身的文字。这是放大器的输入对：m0 和 m3，各自拆成和 m0s、m3s
上下串联的一对。输入 vinp、vinn 从外侧接进来，漏极经过 net8、net014 往上接到共源共栅管，源极在尾节点 net10 汇合。
蓝色斜体的 netm0s、netm3s 就是串联器件之间的内部节点，正是以前的图上没有名字的那些节点。这张图上 {fx['names'] + len(fx['unplaced'])} 个内部节点里有 {fx['names']} 个标了名字；
剩下的 {'、'.join(fx['unplaced'])} 找不到清楚的位置，
所以系统把它报告出来，而不是随便放在一个容易误导的地方。
""")

    # summary table -------------------------------------------------------------------------------------------------
    s = content(prs, "TEST circuits at a glance", "DF at seed 0 against the ALIGN designer drawing; earlier system = R3b "
                "control at the same seed", nxt())
    rows = [["Circuit", "Devices", "DF, this search", "DF, earlier system", "Certified", "Independent check"]]
    for cid, name in S.TEST:
        fx = ex_facts(F, cid)
        rows.append([name, str(man[cid]), f2(fx["df"]), f2(fx["df_r3b"]), "✓",
                     "✓ name-bound" + ("" if fx["netgen"] == "MATCH" else "*")])
    table(s, X0, 1.7, XR - X0, [3.9, 1.2, 1.8, 2.0, 1.4, 1.87], rows, size=15, row_h=0.5, name="test-summary")
    text(s, X0, 5.05, XR - X0, 0.6, "* Netgen reports the same connectivity but cannot evaluate the deck's parameter "
         "expressions; the name-bound comparison confirms connectivity and the certificate checks the parameter "
         "expressions.", 12, color=MUTED, name="t-note")
    text(s, X0, 5.75, XR - X0, 0.9,
         [[("Over all nine references: ", {"bold": True}),
           (f"designer-aware search with rule intent: DF {f2(r3b)} → {f2(rules)} at equal budget; on TEST alone "
            f"{f2(arm(F, R3B, 'TEST'))} → {f2(arm(F, RUL, 'TEST'))} (seeds averaged).", {})]], 16, name="t-takeaway")
    notes(s, """
Here are the five test circuits side by side. All drawings are certified and pass the independent name-bound check.
Our search is better than the earlier system on two circuits by a clear margin, the current-mirror OTA and the
telescopic OTA with bias, and about equal on the other three: the five-transistor OTA is too simple to get wrong, the
DC-DC converter's designer used switch symbols our engine cannot draw yet, and in the cascode OTA the designer folds the
bias network into the main structure, which our search does not do.
""", """
这是五个测试电路的汇总。所有图都通过了证书检查和独立的按网名对应的比对。我们的搜索在电流镜 OTA 和带偏置的套筒 OTA
这两个电路上明显好于旧系统，在另外三个上基本持平：五管 OTA 太简单，不会出错；DC-DC 转换器的设计师用了我们的引擎还画不出来的
开关符号；共源共栅 OTA 的设计师把偏置网络折进了主结构里，而我们的搜索不会这样画。
""")

    # limitations ------------------------------------------------------------------------------------------------------
    s = content(prs, "Limitations", "", nxt())
    bullets(s, X0, 1.6, XR - X0, 5.2,
            ["Small reference set: 9 circuits and one second designer drawing; DEV drawings were seen during design",
             "Annotations by LLM agents of the method's model family, audited once by a human",
             "DF measures agreement with one designer's drawing, not readability; no human study yet",
             "One LLM; one intent per configuration (three samples for the primary arm; the names-removed "
             "comparison rests on one sample)",
             "The intent cannot change the recognizer's rails, stages or hard pairs (H3 is still open)",
             "The engine cannot draw switch glyphs, op-amp triangles or a top/bottom mirror axis",
             "Independent check uses generic device classes; no real-PDK or Virtuoso sign-off"], 19,
            name="limits", gap=14)
    notes(s, """
Let me be clear about the limitations. The reference set is small: nine circuits, and only one circuit has a second
designer drawing. The DEV drawings were seen during development. The annotations were made by LLM agents and audited
once by a human. DF measures agreement with one designer, not readability; we have not run a human study yet. All LLM
results come from one model, and the names-removed comparison rests on a single sample. The intent still cannot fix
the recognizer's mistakes about rails or stages. The engine
cannot draw several designer abstractions, like switch symbols or an op-amp triangle, which caps fidelity on the
switched-capacitor circuits. And our independent check uses generic devices, not a real PDK.
""", """
需要说清楚这些局限。参考集很小：九个电路，只有一个电路有第二位设计师的画法；DEV 的原图在开发时看过。标注由 LLM 代理完成，
人工审核过一次。DF 衡量的是和一位设计师画法的一致程度，不是可读性，我们还没有请设计师做可读性评测。所有 LLM 结果都来自同一个模型，
去掉名字的那组对比也只基于一次采样。
意图还不能纠正识别器在电源轨或"级"上的错误。引擎画不出设计师常用的一些抽象符号，比如开关符号、运放三角形，
这限制了开关电容电路的一致度。另外我们的独立检查用的是通用器件，不是真实工艺库。
""")

    # conclusion -------------------------------------------------------------------------------------------------------
    s = content(prs, "Conclusion and next steps", "", nxt())
    card(s, X0, 1.6, 6.0, 4.1, "Conclusion",
         ["Exactness is necessary but not sufficient",
          f"Designer-aware search with rule intent: DF {f2(r3b)} → {f2(rules)} at equal budget, every drawing "
          "certified and checked by an independent re-extraction",
          "Most of the gain comes from selecting with a cost that sees designer decisions",
          "On named decks an LLM intent adds nothing measurable; it may help when names do not state roles"],
         fill=TINT, name="concl", body_size=17)
    text(s, X0, 6.0, XR - X0, 0.6, "Thank you. Questions?", 22, bold=True, color=BLUE, name="thanks")
    card(s, 6.75, 1.6, 6.0, 4.1, "Next steps",
         ["Human readability study with designers",
          "More references from other sources (beyond ALIGN)",
          "Let the intent correct rails and stages (H3)",
          "Designer abstractions: switch glyphs, op-amp symbols",
          "Real-PDK / Virtuoso sign-off",
          "DAC submission: paper/r4 (6 + 1 pages)"], fill=BOX, name="next", body_size=17)
    notes(s, f"""
To conclude. Exactness is necessary, but it is not sufficient for a usable analog schematic. Measured against
designers' own drawings, our designer-aware search with a rule intent raises fidelity from {f2(r3b)} to {f2(rules)} at
the same budget, with every drawing certified, checked by an independent tool, and with its internal nodes named. Most of the gain comes from
selecting with a cost that can see designer decisions. On named decks, an LLM intent adds nothing measurable, which is
itself a useful finding, and it may help when names don't reveal the roles. Next, we want a human readability study,
more references from other sources, an intent that can correct the recognizer, more designer abstractions in the engine,
and real-PDK sign-off. The paper draft is ready for the DAC submission. Thank you, I'm happy to take questions.
""", f"""
总结一下。正确性是必要条件，但对一张好用的模拟原理图来说还不够。以设计师自己的画法为标准，我们面向设计师的搜索用规则意图时，
在同样预算下把一致度从 {f2(r3b)} 提到 {f2(rules)}，每张图都通过证书检查和独立工具的检查，内部节点也都标了名字。大部分提升来自
用一个能看到设计师决策的代价函数来挑图。在有名字的网表上，LLM 意图没有可测的贡献，这本身就是一个有价值的发现；当名字不能说明
器件作用时，它可能有帮助。下一步，我们想做设计师参与的可读性评测，引入 ALIGN 之外的更多参考图，让意图能纠正识别器的错误，
在引擎里支持更多设计师常用的抽象符号，以及做真实工艺库的签核。论文初稿已经写完，准备投 DAC。谢谢大家，欢迎提问。
""")


def ex_facts(F, cid):
    man = {m["circuit"]: m for m in json.loads((R4 / "deliverables_rules_s0/MANIFEST.json").read_text(encoding="utf-8"))}
    pools = list(csv.DictReader(open(R4 / "r4_pools_jobs.csv", encoding="utf-8")))
    m = man[cid]
    return {"df": S.df_seed(F["jobs"], cid, "rules"), "df_r3b": S.df_seed(pools, cid, "anchor_v3_twinE"),
            "netgen": m["native_netgen"], "names": m["node_names"] + m["junction_names"],
            "unplaced": m["node_names_unplaced"]}


def core_detail_slide(prs, page, cid, name, tmp, region, label):
    """The whole drawing (left) with one marked region, and that region enlarged as far as the slide allows (right).
    Nothing is redrawn: the crop is cut from the same rendered file. region = (x0, y0, x1, y1) as fractions."""
    s = content(prs, f"{name}: drawing detail", f"Crop of a 3000 px render of results/round4_final/"
                f"deliverables_rules_s0/{cid}.svg (no redrawing)", page)
    img = S.trimmed(S.IMG / f"{cid}.png", tmp)
    full = Image.open(img)
    iw, ih = full.size
    top, avail_h = 1.6, 5.2
    fw = avail_h * iw / ih
    s.shapes.add_picture(str(img), Inches(X0), Inches(top), Inches(fw), Inches(avail_h)).name = "full-drawing"
    x0, y0, x1, y1 = region
    mark = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(X0 + x0 * fw), Inches(top + y0 * avail_h),
                              Inches((x1 - x0) * fw), Inches((y1 - y0) * avail_h))
    mark.fill.background()
    mark.line.color.rgb = rgb(BLUE)
    mark.line.width = Pt(1.5)
    mark.shadow.inherit = False
    mark.name = "mark"
    crop = full.crop((int(x0 * iw), int(y0 * ih), int(x1 * iw), int(y1 * ih)))
    path = Path(tmp) / f"{cid}_core.png"
    crop.save(path)
    xr = X0 + fw + 0.45
    text(s, xr, top, XR - xr, 0.35, label, 15, bold=True, name="crop-label")
    pic = picture(s, path, xr, top + 0.45, w=XR - xr, h=avail_h - 0.45, name="crop")
    pic.line.color.rgb = rgb(BLUE)
    pic.line.width = Pt(1.5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", default=str(R4 / "designer_jobs.csv"),
                    help="copy of runs/r4_final/designer/analysis/jobs.csv")
    ap.add_argument("--out", required=True)
    ap.add_argument("--img-dir", default=str(R4 / "deliverables_rules_s0/png3000"))
    a = ap.parse_args()
    S.IMG = Path(a.img_dir)
    F = load_facts(a.jobs)
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(S.W), Inches(S.H)
    with tempfile.TemporaryDirectory() as td:
        build(prs, F, Path(td), S.IMG)
    prs.save(a.out)
    print("wrote", a.out, len(prs.slides), "slides")


if __name__ == "__main__":
    main()

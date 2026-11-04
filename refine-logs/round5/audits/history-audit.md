# Netlist2Schematic 历史、架构与交付审计

审计日期：2026-11-04。只读审计；没有修改仓库应用代码、数据或测试，也没有启动新生成实验。基准 checkout：`3e9bdd5`（Round 5 handoff）。下文区分历史记录、当前磁盘证据与代码审计发现。

## 1. 当前真正任务与覆盖边界

Round 5 的用户要求优先于所有旧研究计划：仅用 ALIGN，按官方图对核对与修复框架，每个电路一页朴素三栏 PPT（网表 | 框架生成图 | 官方图），每项修复都不能令其他电路退步，交给用户人工比对后继续迭代。不新增 baseline，不写论文，不复用旧演讲作为新交付。

`CLAUDE.md` 明确将当前入口指向 `refine-logs/round5/HANDOFF.md`。`PROJECT_STATUS.md` 顶部主要仍是 Round 4 研究状态，不能作为 Round 5 已完成状态。Round 4 的 DEV/TEST 分割与论文实验冻结是历史研究约束；当前用户明确要求逐图查看、修复全部 ALIGN 图对。

当前目录内 Round 5 的完成项只有：

- `data/align_pairs/`：39 对官方原图与网表，ALIGN-public 固定 commit `8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`，BSD-3-Clause。
- `data/align_pairs/manifest.json`：官方来源、原始 blob/sha256、primary_netlist 与选取理由。
- `scripts/align_pairs_build.py`、`scripts/align_pairs_parse.py`。
- `refine-logs/round5/HANDOFF.md`。

不存在 `refine-logs/round5/pair_check.json`、`data/align_pairs/inputs.json`、`REVIEW_*.md`、Round 5 输出目录或已跟踪 PPT。handoff 中提到的四位 checker 只写了“启动，结果待回收”，无法据此声称图网表已人工/代理核对。

## 2. 当前云环境的实际可用状态

Round 4/5 handoff 的 AutoDL/Windows 命令是历史环境；目前已有云 onboarding 记录，应优先使用 `/workspace/n2s-cloud/START.md`、`env.sh` 与 `REPORT.md`：

```bash
cd /workspace/Netlist2Schematic
source /workspace/n2s-cloud/env.sh
```

- Python 3.11.17、仓库 `.venv`；十个直接依赖按 `requirements.txt` 固定版本，包含 OR-Tools 9.15.6755。
- 已有五管 OTA rules smoke：24 unique 候选，selected verified，展示图/visibility/reverify/PNG 均通过。
- onboarding curated offline 验收：980 passed、26 skipped、1 XPASS；Round 4 tests：24 passed。
- 26 skipped 包括 19 个需要 xschem 的 native 测试、5 个可选 Node baseline、2 个旧 skeleton/legacy。不能称为 native EDA 通过。
- 此环境初始没有 xschem、EDA Netgen、ngspice。是否后续安装要看执行者当前记录；本审计未安装。
- 当前 onboarding 仅见约五 CPU，建议 1–2 个搜索进程、每个两 CP-SAT worker，不能照旧 AutoDL 的六并发。
- `OPENAI_OFFLINE=1` 只是旧导出变量，不是 HTTP 网络隔离开关。rules 路径本身不调用模型。
- `scripts/server/verify_round3b.sh` 无条件设置旧 xschem 路径；onboarding 的仓库外 `verify-offline.sh` 仅移除此失效 export，保留原始测试目标/断言。

云环境 strict primary parse 已做，证据 `/workspace/n2s-cloud/align-pairs-parse.jsonl`：18/39 通过、21/39 拒绝。这覆盖了 handoff 中“parse 尚未跑”的旧状态，但不意味着18个输入已与图片核对。

## 3. 真实活跃框架与数据流

最重要的架构事实：生产入口在 `src/n2s/search.py`，但搜索/识别/分块主要委托给 `probe/m3/`。同文件保留的早期 `CandidateEvaluator`、label-set API 等 `NotImplementedError` 是退休 skeleton，不能拿它们判断当前框架未实现，也不应盲目补齐。

推荐无 LLM 路径：

1. `scripts/run_align_deepseek.load_item(path)` → `n2s.netlist.parse_top(... profile='r3', title=False)`。严格 parser 保留输入 ledger、器件属性、模型、卡片与层次参数，flat 路径展开子电路。电路 title 被哈希名取代，器件/网络名仍保留。
2. `n2s.search.arrangement_context(item)` → `probe/m3/context.build_ctx`。canonical 排序；`rolemap` 与 `structures` 识别电源、差分/镜像/栈；建立 hard/soft pairs、stage hierarchy、全局行层级、source-derived ZS 初始方案及 leaf cache。
3. `n2s.intent.rule_intent(ctx)` 生成规则意图。可选 LLM 意图经过 `validate`，但默认 rules 无 API。
4. `probe/m3/designer_search.compile_intent` 把意图编译为最多三个 stack/merge/flat 布局提案、候选范围内的 soft pairs、label nets 和方向；不能修改 recognizer 已定的 rails、atomic stages 或 hard pairs。
5. `run_designer_method` 运行两 seed ZS、意图提案和 control 提案，再共享 arrangement/move/label refill。`UniqueBudget` 计算不同 routed outcomes，而非重复输入；历史正式预算 target 24、attempt cap 256、admission 900s、process 1020s（从 formal_v4 manifest 读取）。
6. per-block CP-SAT 布局 → realize → A* routing → r3 `pipeline.evaluate` saved-file 合约验证。`DesignerPool.key` 优先 verified、hard defects、severe visual defects，再最小化 designer cost DCO 与 S。
7. `scripts/r4_run_designer.py --arms rules` 保存 `row.json`、`candidates.json`、`cand_*.drawio`。默认 `label_port='keep'` 与 `port_bar=True`，保留端口并避开面对面 gate bar。
8. `scripts/r4_export_deliverables.py` 取 selected 候选 → `junctions.write_presentation`（已验证的 common-source bus 清理、junction dots、junction names、其余内部节点名）→ `reverify` → SVG/PNG → `r4_native_lvs.check`。

对新扩展输入可用 `r4_run_designer.py --inputs INPUT_DIR --ids ... --seeds 0 --workers 1 --arms rules`；runner 将 id 加 `al_`，文件读取为去掉该前缀后的 `<id>.sp`。exporter 也接受 `--inputs`。这些脚本仍依赖 formal_v4 manifest 的 budget，扩展 harness 应显式记录这个事实与输入映射。

层次路径单独存在：`n2s.design_hierarchy` 保留 definitions/instances/scopes，`n2s.hierarchy_render` 为每个 cell 输出可编辑页，并通过 `verify_hierarchy_drawio` 检查。flat 搜索不能自动复现官方图里的 NOR、inverter、OTA 等宏符号。

## 4. 需要严格分开的验证

| 名称 | 实际含义 | 关键限制 |
|---|---|---|
| `pipeline.evaluate`、`verified` | 项目自己的 r3 电路/器件名/属性/接口/卡片/语义文本合约 | 与生成器共享 parser、stencil、rail/bulk 规则；不是仿真 |
| `n2s.reverify` | 从保存的 draw.io 再读与 source 比较；含节点名位置校验 | 仍是项目验证栈 |
| xschem + Netgen | 从图属性及实际几何生成 xschem，并用其原生 netlister 与原 deck LVS | 原 deck 语法、层次、符号表达式影响 Netgen verdict |
| `r4_native_lvs.name_bound` | xschem 网表与 parse 后 source 器件名绑定、单一网络双射、端口、部分尺寸比较 | MOS D/S 可互换；无源值与未解表达式依赖 certificate；仅字段双方都存在时比尺寸 |
| ngspice conformance | ngspice expanded listing / RCL value 与 parser 展开比较 | parser 合规，不是生成图仿真 |
| `simcheck.sim_agree` | 原 source 与真实 xschem 网表共享模型与测试激励后比较 op/ac/tran | 默认会补 surrogate 模型；需有效激励/模型/向量，不能全零或空回路冒充功能正确 |

`r4_export_deliverables.py` 的最终成功计数仅要求 presentation_ok + reverify_verified + native_name_bound，不要求 `native_netgen == MATCH`。因此“12/12独立name-bound”不等于12/12原网表Netgen MATCH，更不等于12/12 ngspice。

ngspice 模块 `src/n2s/simcheck.py` 已实现 `conformance` 与 `sim_agree`，默认容差 rel 1e-6、abs 1e-9，支持 op/ac/tran 和 node rename。当前新增验证应使用真实 xschem-netlisted deck，而不是项目自己 writer 写出的自我回读；显式模型要记录是否为 generic、PDK 或 surrogate，并检查比较的数值个数与激励确实生效。

## 5. 已完成且可复用的结果

### Round 4 主结果

`results/round4_final/` 是 2026-10-19 port_bar 修复后重新实验的当前结果。`pre_portbar/` 与 `pre_audit/` 是旧结果，不可混用。

- 当前推荐 rule-intent designer search，研究 DF 0.626；旧 R3b control 0.550。LLM primary 0.588，与 rules 无显著提升；没有必要恢复 LLM 调用来执行本轮任务。
- `results/round4_final/deliverables_rules_s0/`：12 个 draw.io/SVG/PNG/JSON，含 `png3000/`。
- 12/12 presentation、visible_full、reverify、name_bound 均为 true。
- 原 deck Netgen：9 MATCH；linear_equalizer 与 variable_gain_amplifier 为 MISMATCH（层次/重复单元）；sc_dc_dc_converter 为 MATCH_PROPERTY_ERRORS（表达式）。
- telescopic_ota_with_bias 的 `node_names_unplaced=['netm11s']`，所以不得称内部节点全部已标。
- Round 4 记录全部504个 selected/reviewer输出 name_bound；378 Netgen MATCH。8640候选 gate-bar 检查无端口侵占。该统计是历史固定实验，不能套到新39图对。

### 旧简单示例

`results/round4_extra/inputs_manifest.json` 明确写“no designer reference, no DF”：17个简单 ALIGN 输入；`deliverables_rules_s0/MANIFEST.json` 有17条但仅15张交付图。

| 案例 | 器件数 | 当前记录 |
|---|---:|---|
| powertrain | 1 | 全验证通过，Netgen MATCH |
| inverter_v1, common_source | 2 | 全验证通过，Netgen MATCH |
| inverter_v3, block_spacing_bug | 3 | 全验证通过，Netgen MATCH |
| buffer, vga_stage | 4 | 全验证通过，Netgen MATCH |
| five_transistor_ota_Bulk | 5 | 全验证通过，Netgen MATCH |
| five_transistor_ota_high_frequency | 6 | 全验证通过，Netgen MATCH |
| inverter_current_starved | 7 | 全验证通过，Netgen MATCH |
| single_to_differential_converter | 8 | name_bound通过，原deck Netgen MISMATCH |
| adder | 9 | name_bound通过，原deck Netgen MISMATCH |
| telescopic_ota_multi_connection | 10 | 全验证通过，Netgen MATCH |
| telescopic_ota_guard_ring | 10 | name_bound通过，Netgen MATCH_PROPERTY_ERRORS |
| powertrain_thermo | 16 | certificate/reverify通过；bracket端口转义导致 name_bound失败/PIN_MISMATCH |
| fixed_height | 5 | selected未verified，没有可交付图 |
| VCO_type2_65 | 32 | selected未verified，没有可交付图 |

这些图可作回归与展示起点，但若用户要求官方三栏图对，必须另找该确切网表对应的官方原图，不能用类似拓扑或自己画的参考冒充。

### PPT

- 仓库未存 `.pptx` 文件；历史 deck 在 Windows `E:\\DAC_ANCHOR\\slides\\`，当前环境不能直接交付那些路径。
- `scripts/r4_make_slides.py` 可重建旧26页 TEST + extra deck，实际是网表/生成图两栏，含 divider/summary/detail；不满足新三栏每pair一页。
- `scripts/r4_make_talk.py` 是37页研究演讲，已被本轮用户排除。
- 可复用 `r4_make_slides.py` 的图像裁边、图片等比放置、字体测量和PPT写入方法；新脚本需以输入/输出 manifest 驱动，单独加入官方图列和真实验证状态。
- `requirements.txt` 不包含 python-pptx，执行PPT生成前需确认或安装。

## 6. 输入障碍与未完成工作

39 primaries 中18通过 parser；其中多份 actually 是 testbench（ports为空、含电源/电流源/负载），不能直接认为对应官方 DUT：

- cascode_current_mirror_ota 27 devices、current_mirror_ota 17、five_transistor_v2 11、five_transistor_stacked 17、SC filter 76、SC-CMFB telescopic 53、stacked telescopic 42，均 ports=[]。
- DUT提取需要准确记录 top、保留器件、参数与外部激励边界，不能为缩小问题随意丢卡片。

21拒绝包括 Spectre `subckt/ends`、`global 0`、`parameters`、不支持 `.PSS`、X形式 primitive nmos/pmos/moscap 无定义、2s OTA 电容 `c0` 既非参数亦非模型、三/四端物理电感与二端 primitive registry 冲突、TIA `N`（OSDI/Verilog-A）等。应按原因分类修前端或生成可追溯 normalized DUT 输入，不能 allow_blackbox 后把未解析的电路称为全器件verified。

pair handoff 还要求逐项解决：

- adder 两份非testbench网表与官方图匹配哪份；gate_driver_dldo 两张官方图分别表达什么。
- SC filter 官方图存在重标注复制关系，不能据图片外观判断引脚对应。
- double_tail 两个来源不能假设电路完全相同：examples primary parse 14 devices，CDB primary parse 12 devices。
- comparator_clocked 官方用两NOR，flat/hierarchy表现方式需明确。
- RF图可能含宏模型、PDK primitive、多端电感、block drawing，先核实是否能完整还原而不是盲目生成。

新一轮尚需完成：pair/image审核与inputs决策 → 全39 baseline生成/导出 → per-pair findings → 按框架原因修复 → 全对回归 + 有标注DF回归 → 新三栏PPT → 用户人工审阅迭代。

## 7. 遗留 bugs / 风险，按优先级

1. **当前阻塞：Spectre/模型/primitive/testbench输入处理**，见上节；18 parsed不代表18正确图对。
2. **代码审计发现：最终左右镜像未保存进导出候选。** `run_designer_method` 末尾 `normalize` 返回可能镜像的 `sch` 并由 `_row` 记录；但 `r4_run_designer.job` 保存的是每个 `c.ev.sch` 的原候选，`r4_export_deliverables` 读该 selected cand，没有应用 `dir_mirrored`。因此最终交付方向可能与row/方向归一化指标不同。需用 `dir_mirrored=True` 的真实案例回归验证后按通用原因修复。
3. **Name-bound检查不等同参数完整检查。** `name_bound` 对MOS尺寸只在双方字段均存在时比较；passive value与未解表达式交给certificate。新增ngspice/native验收要覆盖这些界限。
4. **bracket端口丢原名**，例如 powertrain_thermo `on_d[7] -> on_d_7_`，旧handoff明确未修。
5. **Recognizer仍控制语义瓶颈**：rail误识别、hard false pairs、atomic stage无法拆分；LLM无法纠正。SYNTHESIS记录过 `vps` missed、`vctl`误当供电、`vout`/VGA输出误供电、SC false pairs、CTLE pairs missed。部分Round4已有缓解，但必须以新39实际结果判定，不能把旧诊断全部说成现存或已修。
6. **重复实现/不同识别器**：generation走probe/proto_I6，部分evaluation走n2s.recognize，可能产生概念不一致；不宜本轮无证据大重构。
7. **Intent关系环未拒绝**，compile `_topo` 按节点顺序断开循环；rail label nets会丢。默认rules路径影响较小，但不能称意图完全一致性校验。
8. **输出脚本退出状态不严**：designer runner单个job exception写error但总体仍可退出0；align_pairs_parse有reject仍退出0；exporter可输出失败manifest然后退出0。自动harness必须读行级结果并显式assert完整覆盖/无失败。
9. **原始候选与展示图不同**：绘图验证、节点名、junction dots、wire cleanup应对实际PPT引用的文件检查；不能拿selected candidate证书替展示图签字。
10. **整体legacy测试红不代表本轮回归**：Round4有144失败全为历史/旧skeleton，与冻结版相同。保留基线失败集，跑curated acceptance + round4 + 新针对性回归；不要通过删/跳断言制造绿色。

## 8. 可复用路径索引

| 目的 | 路径 |
|---|---|
| 当前用户原始要求、39pair计划 | `refine-logs/round5/HANDOFF.md` |
| 历史跨模块理解 | `refine-logs/round4/understand/SYNTHESIS.md` 及同目录9份报告 |
| Round4后续修复事实 | `refine-logs/round4/HANDOFF.md` §5/§7/§8，`LOG.md` |
| strict parser、输入ledger | `src/n2s/netlist.py`, `src/n2s/spice/*` |
| 生产search入口 | `src/n2s/search.py` |
| 活跃designer搜索/布局 | `probe/m3/designer_search.py`, `context.py`, `place.py`, `unique_search.py` |
| 意图与无参考designer cost | `src/n2s/intent.py`, `designer_objective.py` |
| 生成与导出 | `scripts/r4_run_designer.py`, `scripts/r4_export_deliverables.py` |
| 保存文件验证与展示 | `src/n2s/reverify.py`, `junctions.py`, `net_annotations.py` |
| native LVS | `scripts/r4_native_lvs.py`, `src/n2s/eda/xschem.py`, `scripts/oracles/netgen_lvs.py` |
| ngspice | `src/n2s/simcheck.py`, `scripts/i1_oracle.py` |
| native smoke流程 | `scripts/run_native_smoke.py`, `scripts/run_hierarchy_native_smoke.py` |
| 官方图及源网表 | `data/align_pairs/manifest.json` 与39个pair子目录 |
| DF参考标注 | `data/raw/align_reference_schematics/annotations/`：9 primary + 2 ceiling JSON |
| DF实现 | `src/n2s/designer_fidelity.py` |
| Round4已验收12例 | `results/round4_final/deliverables_rules_s0/` |
| 旧简单17例输入与15图 | `results/round4_extra/{inputs,inputs_manifest.json,deliverables_rules_s0}` |
| curated历史验收证据 | `results/round3b_acceptance/README.md`、`scripts/server/verify_round3b.sh` |
| 云环境已跑证据 | `/workspace/n2s-cloud/{REPORT.md,START.md,align-pairs-parse.jsonl,offline-acceptance,round4,deliverables}` |

本报告未宣称重新运行历史全部测试或独立核对39幅图；它是后续修复的可信起点与证据索引。

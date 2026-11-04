# 本轮修复与验证路线的有界文献 / novelty 刷新

日期：2026-11-04。范围：已有 Netlist2Schematic / R4 研究接续，仅检查官方 ALIGN 图对评价、保存交付物验证、LLM 对专业原理图表达的可测作用这三条路线的最近邻；不启动新 idea 搜索，不写论文，不扩大 benchmark。

当前结论：**继续本轮有依据的修复与小规模验证；fresh same-family provisional review 已完成，PROCEED WITH CAUTION，5/10。** “LLM + 可编辑 schematic + round-trip verifier + ngspice” 已有近邻，不能作为首次组合的贡献。可保留的研究差异应是固定模拟网表下、相对于真实设计师图的具体结构表达差距、某项可消费机制及其 matched-budget 效果；这些仍须本项目实际结果支撑。完整跨来源查新和科学结论验收并未因此通过。

## 范围、来源及 gate 状态

执行者已完整读取 `/workspace/refs/ARIS` 固定 commit `f76ec8d6b77792e2242cca049e08d0cbb7d54e19` 的 Codex `research-lit`、`novelty-check` 与共享 evidence/trace/acceptance 契约，并按下表记录实际完成与未满足项；这不等于所有要求已完整通过。优先复用仓库 R4 的 `survey/netlist_to_schematic.md`、`survey/gt_and_metrics.md`、`survey/POSITIONING.md` 及 `PLAN.md`，但旧笔记的 `[V]` 不等于本次重新验证。旧综述中的全局 “only/first/nobody” 结论本轮不承接为已证实结论。fresh reviewer 审查了所列论文证据与定位，未独立审计全部历史执行、工具调用或网络策略声明。

| 环节 | 本次实际状态 |
|---|---|
| 本地论文库 | WARN：`papers/`、`literature/` 未找到 PDF，也未发现配置的 Paper Library；仓库综述笔记已复用，笔记不是原论文 |
| Zotero / Obsidian | 当前工具未提供，用户未指定，不要求用户配置 |
| OpenAlex | 9 个具体查询成功，每查询最多 8 条，日期 2024-01-01—2026-11-04；保存原始响应 |
| arXiv | 9 个查询成功，固定 recent 窗口 2026-05-04—2026-11-04，每查询最多 8 条；保存原始 Atom |
| Semantic Scholar | 一次公开接口返回 HTTP 429，未原样重试、未索要 key；该来源未贡献证据 |
| WebSearch / Google Scholar | 宿主无专用工具，未声称覆盖；公开结构化 API 是本次有界替代 |
| 机械汇总 | 去重候选 83 个；冻结选择 5 个最近邻，其余 78 个明确未选、不声称已读；无检索分派子任务 |
| 存在性验证 | 实际运行 ARIS `verify_papers.py`，5 个固定 arXiv ID 均 verified，输出 PASS；仅表示论文 ID 存在 |
| 可读证据 | 4 篇 primary HTML 可读；第 5 篇只有真实 abstract，HTML 404，不推断正文细节 |
| 新鲜 novelty review | fresh context、请求 sol/xhigh，已完成；5/10、PROCEED WITH CAUTION、same-family provisional。宿主未暴露实际 model/effort 身份，保留 requested-only；不能升格 cross-family accepted |

最初未升级的网络调用在本地 sandbox 报 `EPERM`；随后使用受审查的 `require_escalated` 公开检索命令成功，保留 inherited proxy 与 TLS 验证。没有绕过代理、读取凭证值或请求新服务授权。当前 managed runtime 显示 unrestricted/enforced，与 executor 启动时 policy snapshot 的 restricted 列表不同；本次以实际受审查请求的响应和当前 runtime 状态记实。

原始证据目录：[literature-refresh](/workspace/n2s-cloud/literature-refresh)。关键文件：`query-plan.json`、每次请求的 `*.meta.json` / `*.response`、`candidate-union.json`、`coverage-receipt.json`、`verified-papers.json`。选中论文的只读 JSON 位于 `.aris/verify-papers/research-lit-evidence/`，包含 title、verification、abstract、source excerpt、原始响应来源和 primary HTML/text 路径。本次未下载 PDF。

检索仅对已列查询的 capped results 负责，**不是系统综述或 exhaustive novelty certification**；近六个月查询已实际执行，但上限 8 条可能截断大量相关结果。S2、通用网页搜索、paywalled 正文及未选候选仍是不满足或未覆盖的范围，不能把“没检出”写成“无人做过”。

## 三个工作假说与查询覆盖

以下是待验证的定位候选，不是已实现/已证实的论文主张。每个主张使用三种不同表述，OpenAlex 与 arXiv 的实际语法分别保存于 query-plan；表中为可读概括。

| ID | 具体问题 / 可辨别差异 | 三种检索表述 | 最近邻与本轮边界 |
|---|---|---|---|
| C1 | 电气连接正确仍可远离设计师结构表达；可用真实对应图衡量具体差距 | Schemato netlist schematic；schematic generation aesthetic evaluation；designer reference schematic layout | Schemato 已有 human-reference MSSIM；EEschematic 已明确区分 correctness/aesthetics 并展示 “correct but not aesthetic”；Weave 未报告 crossing/bend/visual-similarity metrics，但定性讨论 aesthetics。本轮只能验证具体关系指标/失败机制，不能声称首次比较 human drawings |
| C2 | 检查真正保存的交付物，并将拓扑/参数验证与模型限定的行为验证分层 | verified netlist schematic round trip；schematic synthesis ngspice verification；netlist schematic electrical equivalence | Weave 已有 round-trip partition verification；2026-10-28 新工作已有 native KiCad round-trip + ngspice。修 bug、补仿真本身不足以支持新颖性 |
| C3 | 专业知识/LLM 提示只有被确定性实现消费并在匹配预算下改变结构表达，才有实证价值 | analog schematic generation reinforcement learning；multimodal LLM schematic generation analog；schematic synthesis feedback loop | EEschematic 已有六类 motif few-shot + visual refinement；layout-repair 有 bounded operators / tool checks 近邻。差异必须落到本项目的具体 action、消费链和消融效果 |

本轮实验应坚持：原始网表固定、保存图可编辑且回读；官方图只作评价参考且遵守 DEV/TEST；基线与方法候选/选择预算匹配。文献不支持为了 novelty 自动增加 agent、记忆库或无限反馈循环。

## 五个最近邻：实际阅读范围与路线影响

| 论文 | 状态 / 本次读到什么 | 已有机制或评价 | 与当前任务的边界 |
|---|---|---|---|
| **Schemato – An LLM for Netlist-to-Schematic Conversion**, Matsuo et al.；arXiv [2411.13899](https://arxiv.org/abs/2411.13899)，DOI [10.1109/MLCAD65511.2025.11189059](https://doi.org/10.1109/MLCAD65511.2025.11189059) | OpenAlex 的 MLCAD 2025 发表记录；读取 primary v2 的 abstract、Introduction/相关研究、方法、数据处理及全部 performance-metric 段落（text 1–270 行） | Fine-tuned LLM 输出 LTspice `.asc`；从生成 `.asc` 用 LTspice 重新导出 netlist 算 GED；与原始 human schematic 截图算 MSSIM，另报 compile/BLEU | 已排除“首次人类参考比较”“首次 native editable output”这类表述。MSSIM 与关系结构/专业性不等同；本文 benchmark 与 ALIGN 不相同，本次不复现实验数值 |
| **EEschematic: Multimodal-LLM Based AI Agent for Schematic Generation of Analog Circuit**, Liu & Chitnis；arXiv [2510.17002](https://arxiv.org/abs/2510.17002)，DOI [10.1109/ISCAS66217.2026.11562002](https://doi.org/10.1109/ISCAS66217.2026.11562002) | OpenAlex ISCAS 2026 元数据；读取 primary v1 abstract、Introduction、全部方法、Results、Discussion/Conclusion | 六种 analog substructure examples；LLM 生成坐标/方向 JSON，定制 wiring，VCoT 反复看图与 JSON；3 类小电路、每类 10 次，aesthetics 主观评估；作者承认残余连接错误 | “专业 motif + LLM + 看图修正”已有直接 analog schematic 近邻。我们的价值若存在，应是硬门槛下的具体机制及独立/参考评价，不是循环这个名词 |
| **Weave: Verified Netlist-to-Schematic Conversion via Layered Graph Layout**, Gulgonul；arXiv [2607.03835](https://arxiv.org/abs/2607.03835) | 已验证 arXiv preprint，未发现足以确认 peer-reviewed venue 的证据；读取 primary v1 abstract、完整 related work/method、setup、results/discussion（text 1–220 行） | deterministic elkjs layered placement、net classification、patterns、LTspice symbol table；生成 `.asc` 几何回读、net partition 相等检查；safe-mode ladder；正文明确未报告 crossing/bend/visual similarity | 直接排除“首次 round-trip connectivity certificate”。其正文 guarantee 是作者机制主张，不作为我们已经独立复核其无误的证据；参数/模型、bulk 细节和独立 native 检查不能仅由 partition 声明推出 |
| **From Natural Language to Real Schematics: An Automated Workflow for Power Electronics Schematic Synthesis**, Su et al.；arXiv [2610.38201](https://arxiv.org/abs/2610.38201) | **新近邻，2026-10-28 v1 preprint**；读取 primary abstract、Introduction、完整 related work、workflow 方法（含 Stage 6）、实现细节、Discussion/Limitations（text 1–305、457–464 行；非逐项复核全部结果表） | 自然语言规格→power-stage graph，元件证据/合同选择，bounded feedback，ngspice transient/stress，shared IR→editable KiCad，native netlist read-back；明确行为模型/外部调制功率级与 controller hardware scope 分离 | 其任务是 board-level power electronics 的拓扑/选型/参数合成；当前任务是固定 transistor-level netlist 的 schematic 表达。组合栈已有，设计师图关系 fidelity 及固定网表约束仍可作可验证差异；不能照搬其性能数字或保证措辞 |
| **Who Plans, Who Edits? Verified, Cost-Aware Division of Labor for LLM-Driven Analog Layout Repair**, Dai & Mohammadi；arXiv [2610.24234](https://arxiv.org/abs/2610.24234) | 真实 arXiv 元数据和 abstract，存在性 verified；**HTML 404，related-work / 方法正文未读，限制为 abstract-only** | Abstract 声明 bounded layout operators、每次 edit 后 tool contract checks、planner/editor 角色及成本比较 | 邻近的是物理 layout repair，不是 schematic 绘图。只据 abstract 标记角色分工与 verified edit 的近邻；不能据此采纳其成本结论/架构实现，更不能把 sol/astra 路由当成本文新增研究贡献 |

### 对本轮修复与仿真的具体影响

第一，**保存交付物优先于中间对象**的路线合理，但已有先例。Schemato 的 metric pipeline 也会把 `.asc` 重新编译成 netlist；Weave 更直接把生成几何回读作为接受门槛。因此本项目的 selected/presentation/export 不一致，应按实际 artifact failure 修好并回归，而不把修复本身叙述成新的科学算法。参数一致、bulk、层级、native tool independence 的额外范围，要逐项有证据才陈述。

第二，**ngspice 与图的设计师专业性是不同证据轴**。新 power-electronics preprint 的正文也区分 behavioral/reference power-stage simulation 与更完整 hardware/full-loop claims。本轮应固定模型、testbench、分析条件及容差，验证确实从所交付保存图回导的电路，检查 requested analysis 是否完整完成；成功返回码、存在有限 raw rows 或局部收敛本身不能证明完整仿真通过。仿真不替代 graph equivalence，也不替代官方设计师图的布局/分组/端口表达评价。

第三，**LLM 的有效性必须定位到被消费的决策**。EEschematic 已经提供 motif 语境和 visual loop，且实际消费 LLM 生成的坐标、方向及空间关系，不能把“加入专家 prompt”或“字段被消费”本身当作足够差异。后者是本项目实证所需的必要证据，研究差异仍在特定决策、受控诊断、评价或实际效果。若本轮只修 exporter 与仿真 fail-open，交付其可靠性证据就足够，不强加新一轮 LLM 机制。如果修改 arrangement/role/pair/stage 提示，需给出输入字段→实际生效代码/约束→最终保存图的链，并与规则、随机合法计划或相同预算重采样作对照；不在同一用户可见三栏中用不同预算制造增益。

第四，**official pair 能支持 fidelity，未必支持唯一正确或人类偏好**。Schemato 的 human-reference MSSIM 说明这不是空白方向；ALIGN publication-style 图与 native EDA 风格可能不同。所补小中案例必须核实图网表相符、图完整性、器件映射与来源版本。对某图更接近可作为 reference agreement，不能无人工/校准证据就上升为普遍“更可读”或“达到设计师水平”。

## 有界 novelty 结论（fresh review 完成）

- **C1：可继续，差异尚待验证。** 本次选定最近邻没有显示与本项目相同的 ALIGN relational fidelity + matched intervention 结果；这仅是已读范围内观察，不足以说 first。已有 Schemato human-reference comparison 和 EEschematic correctness-versus-aesthetics 区分必须承认；该概念区分本身不能承载贡献。
- **C2：组件层面已存在近邻；本轮定位为可靠性补强。** Weave 和 2610.38201 已有相关机制。不能以“round-trip + ngspice”宣布 novelty，也不能据这些近邻放弃必要 bugfix。
- **C3：PROCEED WITH CAUTION。** 专业 few-shot / visual loop 本身已有；若要形成研究差异，薄弱处在于尚无本轮具体 consumption-linked mechanism 及 matched causal evidence。仍可形成可复核的负面发现，不要求强行变成正增益。

fresh reviewer 总体 **5/10、PROCEED WITH CAUTION、same-family provisional**：分数只按 ARIS 的“已有明确邻居、可做可辨别 pilot”锚点，非投稿 readiness。当前不具备“某篇已发表论文已包含本项目待验证完整结果”的证据，故不满足 ABANDON 的资格；也不具备完整新颖性通过证据。新鲜审查支持本轮继续，未证实潜在科学贡献。

建议一句定位：**在固定 ALIGN 模拟网表上，以实际保存且独立回读的可编辑原理图为交付物，把电气/仿真可靠性与真实设计师图关系一致性分别验证，并用预算匹配的对照判断特定专业决策是否真正改变最终表达。** 这是一项本轮可执行的证据路线，不是已经成立的贡献声明。

fresh reviewer 已先读原始项目目标、冻结证据及论文段落，再读本报告，提出的 overlap/措辞修正已应用。完整原始 request/response/meta 位于 [/workspace/n2s-cloud/.aris/traces/novelty-check/2026-11-04_run01](/workspace/n2s-cloud/.aris/traces/novelty-check/2026-11-04_run01)，raw response 保留审查当时的旧行号与 pending 状态评论，不回改 reviewer 原文。由于 requested sol/astra 同属 GPT family，且实际模型身份未独立暴露，本次保持 conservative provisional；不是 cross-family accepted。此刷新不能替代后续实验完整性 audit、实际结果到主张映射或更广的投稿前查新。

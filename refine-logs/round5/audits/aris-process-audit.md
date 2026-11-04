# ARIS 实际流程审计与本轮执行契约

日期：2026-11-04。ARIS 源码：`/workspace/refs/ARIS`，已核对的版本为 `f76ec8d6b77792e2242cca049e08d0cbb7d54e19`。项目：`/workspace/Netlist2Schematic`。

本报告来自完整阅读实际文档及适用技能，不是根据 README 的关键词推断。它是流程审计与执行建议，**不代表已经完成文献检索、独立审查、代码修改或实验**。本流程审计成稿时，本分支未执行安装、联网检索或外发审查，也未修改项目源码；其后主执行者授权的公开文献刷新另见 `/workspace/n2s-cloud/LITERATURE_REFRESH.md` 及原始轨迹，不以本审计替代。成稿时主执行者已回报项目内安装及实现契约完成，见下文；这些不是本审计分支独立验收的结果。只读环境状态显示当前网络模式为 unrestricted/enforced，未配置 managed secrets 绑定；这不证明既有应用凭证不存在，也不构成重新索要 API Key 的理由。

## 1. 本轮应从现有研究接续，而非重启整条 pipeline

当前有效上下文是已有 R4 研究：官方 ALIGN 网表—设计师图对、现有框架与既有结果，补充小中型代表性案例，修复有证据的问题并防回归，加入 ngspice 验证，交付用户指定三栏对比 PPT。`refine-logs/round4/GOAL.md` 明确限制为 ALIGN examples、代表性小规模实验、一轮有针对性的改进，不要求重新扩大 benchmark。历史 GOAL 的全 Opus、论文、三方同步等记录需保存；本次 executor/reviewer 常规 sol、重大研究方向 astra、当前不写论文等最新约束应在新 run 的配置/决策记录中明确覆盖，不能静默沿用历史默认。

ARIS 是可组合的 Markdown 工作流。`AGENT_GUIDE.md` 是路由索引，发生冲突以实际 `SKILL.md` 和共享契约为准。SETUP_GUIDE 中 macOS、Claude executor、Codex MCP reviewer、远程 GPU 的组合是示例环境，不是当前 Codex/Linux/CPU 任务的硬性依赖。

推荐本轮入口和边界：

| 当前需要 | 实际 Codex 技能 | 本轮执行要求 |
|---|---|---|
| 恢复问题、已冻结方案、已做实验 | `research-pipeline` 的 resumed/existing-work 路径 | 先读 R4 GOAL、PLAN、现有 tracker/results 和实际代码，列出已证实/待证实/失败；不重做 idea-discovery |
| 对本轮具体机制和评价更新近邻文献 | `research-lit` → `novelty-check` | 有界补查，证据可追溯；不把“可能相关标题”当作已读论文或已核实 novelty |
| 只在技术方向仍不明确时调整路线 | `research-refine` | 固定原始 problem anchor，重大方向交 astra；现有 R4 计划具体时无需强行重跑五轮 refine |
| 冻结本轮小实验与判据 | `experiment-plan` | 以现有方案为底稿，仅写本轮 amendment；保留 DEV/TEST 边界、主 arm 和失败解释 |
| 修复框架已有功能 | `research-implement-feature` | 真实入口→实际交付物 walking spine、逐级验收及前级回归；不另起一个平行框架 |
| 接入并执行实验 | `experiment-bridge` → `run-experiment` | 先 M0、再对照/方法/关键消融；使用实际 CPU/工具环境，保留原始数据和日志 |
| 结果完整性和研究判断 | `experiment-audit`、`research-review`、`result-to-claim`；必要时 `auto-review-loop` | 实际 artifacts 的新鲜审查、原始轨迹、同族 reviewer 的 provisional 标记；不能用执行者自述替代 |
| 三栏实验材料 | `paper-slides` 的用户定制交付适配 | 从实验 artifacts 生成 PPT，不要求先有论文；渲染并逐页看像素。只有满足输入契约才称运行了 `slides-polish` |

`research-pipeline` 当前默认 `AUTO_PROCEED=true`、`HUMAN_CHECKPOINT=false`、`AUTO_WRITE=false`。所以信息性 checkpoint 不要求反复确认；当前研究可以做到 Stage 4 的 narrative/summary handoff，跳过 paper-writing，且研究 Stages 1–4 不需要先询问投稿 venue。可关闭非必要 HTML 展示。默认可恢复状态位于 `.aris/runs/`，不能因重启会话把已完成实验当成新结果。

## 2. 实际技能位置与已完整阅读范围

使用的是完整 Codex 适配包，而非 Claude 原技能直接复制：

`/workspace/refs/ARIS/skills/skills-codex/`

该包当前包含 87 个技能。以下主技能已逐段完整阅读：

- `research-pipeline/SKILL.md`、`research-lit/SKILL.md`、`novelty-check/SKILL.md`、`research-refine/SKILL.md`、`experiment-plan/SKILL.md`。
- `research-implement-feature/SKILL.md`、`experiment-bridge/SKILL.md`、`run-experiment/SKILL.md`。
- `research-review/SKILL.md`、`experiment-audit/SKILL.md`、`auto-review-loop/SKILL.md`、`result-to-claim/SKILL.md`。
- `analyze-results/SKILL.md`、`training-check/SKILL.md`、`monitor-experiment/SKILL.md`。
- `paper-slides/SKILL.md`、`slides-polish/SKILL.md`。

已完整阅读的公共契约包括 `shared-references/` 下的 `reviewer-independence.md`、`acceptance-gate.md`、`review-tracing.md`、`review-scope-limits.md`、`experiment-integrity.md`、`reviewer-backends.md`、`reviewer-routing.md`、`output-language.md`、`output-manifest.md`、`output-versioning.md`、`evidence-precheck.md`、`compute-env-contract.md`、`integration-contract.md`、`fan-out-pattern.md`。还完整阅读了仓库 README（1819 行）、SETUP_GUIDE（279 行）、AGENT_GUIDE（275 行）、Codex 包 README（182 行）及实际 `tools/install_aris_codex.sh`（1033 行）。

项目侧已读 `RESEARCH_BRIEF.md`、`refine-logs/EXPERIMENT_PLAN.md`、`refine-logs/round4/GOAL.md`、`refine-logs/round4/PLAN.md`、环境验收记录 `/workspace/n2s-cloud/REPORT.md`。这些历史文件不被本审计重新改写。

## 3. 在当前 Codex 环境的真实安装适配

初始检查时项目没有 `.agents/skills/` 和 `.aris/installed-skills-codex.txt`。成稿时主执行者回报已在固定版本上项目内安装 13 个相关 Codex skills，使用 `--no-doc` 保留既有项目指令，并已建立 implement-stage SPEC/ledger/BUILD_NOTE。此处区分初始检查与并发执行进度；安装完整性以其实际 manifest/dry-run 输出为证。项目已有 `.aris/tools` 普通目录，**不要将其删除或替换为指向 ARIS tools 的链接**。

实际安装器支持 `--all`、`--skills`、`--groups`、`--exclude`、`--reconcile`、`--no-doc`、`--quiet`、`--dry-run`；**不支持 `--no-agent-profiles`**，后者属于另一安装器的选项。可由主执行者先审查 dry run，再进行项目内安装：

```bash
bash /workspace/refs/ARIS/tools/install_aris_codex.sh /workspace/Netlist2Schematic --all --dry-run
bash /workspace/refs/ARIS/tools/install_aris_codex.sh /workspace/Netlist2Schematic --all --quiet
```

安装全部技能只是注册完整技能包，不会自动进入论文写作。也可以用 `--skills` 选本轮技能并接受安装器计算的硬依赖；不要手工截取部分 SKILL，遗漏 shared references。安装器会创建项目 `.agents/skills/<skill>` 扁平链接、共享支持链接、`.aris/installed-skills-codex.txt` 以及 AGENTS 中的受管理说明块；遇到真实目录冲突需看 dry-run，不覆盖用户目录。链接源受 ARIS 固定 commit 控制，不应直接修改链接内 SKILL 来“修补”项目。

安装器还会 best-effort 写 `$HOME/.aris/repo` 全局指针。当前 HOME 不在可写范围，这不是必须升级权限的阻塞：保留项目安装清单，并在实际调用工具时显式设置 `ARIS_REPO=/workspace/refs/ARIS` 即可。不得改写 HOME 来规避沙箱。若实际安装器因此终止，记录输出，使用项目内等价配置；不为全局便利指针单独请求用户权限。安装后重新阅读项目 AGENTS；现会话可按完整路径读取技能，新会话自动发现与否另行如实记录。

原生 Codex 工具已提供 fresh agent/continuation 能力。无需安装 Claude CLI、重新登录 Codex、配置 Codex MCP 服务或索取 API Key。旧 `codex mcp-server` 在新版 CLI 中已移除；仅当确实从非 Codex host 调用外部 Codex 时才考虑 ARIS 自带 `mcp-servers/codex-exec/server.py`，本任务无需这条桥接路线。

Goal Pulse 只对宿主真实启动/恢复的 Goal 主代理生效，普通聊天执行技能不应自行启动定时器；也不应推断 thread ID 或为此安装无关插件。

## 4. 文献与 novelty：有界、可证据化，不重复索要凭证

`research-lit` 的来源顺序是 Zotero、Obsidian、本地 PDF、可用网络来源，再到明确选择的 Semantic Scholar/deepxiv/exa/gemini/openalex。`all` 不包含后五个显式 opt-in 来源。未显式要求、未配置的 Zotero/Obsidian 可以跳过；没有本地 PDF 需记录 WARN 后使用其余来源。用户要求“按 ARIS 流程”不等于要求配置所有外部服务。

本轮应围绕明确问题补查：netlist-to-schematic 的权威图对、设计师表达/布局评价、专业知识注入对 schematic 的作用与可验证反馈。复用已有综述证据并补最近六个月；新引用必须保存实际 abstract、摘录或可读全文路径，不能只记录标题和 URL 后由模型补出方法细节。

检索如需分片，最多 8 shards、最多 4 并行，无递归、失败 shard 最多一次串行 fallback，保留覆盖 receipt。提取前冻结 `.aris/verify-papers/research-lit-evidence/` 的 paper ID、title、verification status、abstract/source excerpt、本地 PDF/note 路径与 evidence status。只有 URL/标题而无可读证据的条目应为 `UNPROCESSABLE_NO_LOCAL_EVIDENCE` / `UNPROCESSED`。实际 citation verification 使用仓库 helper 或等价真实检索，不能将模型生成书目当成验证通过。`research-lit` 的额外 synthesis reviewer 是可选项，不应因为没有外部 reviewer API 而阻止已有可用检索与证据整理。

`novelty-check` 提取 3–5 个核心主张，每项至少 3 种查询表述，列近邻与具体 delta，并包含新鲜 reviewer 判断。verdict 应遵守技能的原文限界：仅“题目相近”不能 ABANDON；只有具体已发表结果覆盖核心结果才足以放弃，拥挤方向的可验证 delta 仍可 PROCEED，薄弱 delta 为 CAUTION，并发竞争需呈现实际证据。不得为了“新颖”增加无实验必要的多 LLM/component。

联网前主执行者应按 cloud runtime 技能核查当前网络策略与可用连接；该动作与索取凭证不同。优先复用会话、现有接口和可用公开来源。可选服务缺少 key 就记录 source unavailable、继续可用来源；用户明确指定不可替代来源且确实不可用时才报告真实阻塞。不要因为 managed secrets 列表为空重问全部 API Key，不把历史 `OPENAI_OFFLINE` 变量误当成客户端网络防护的证明。

## 5. 本轮 pre-experiment 必须冻结的内容

沿用 R4 已有研究问题：旧 objective 可能不能刻画官方设计师表达，LLM-intent 字段可能未被消费，规则与 LLM 大量相同。已有正式 DEV/TEST、主 arm、指标 amend 和失败证据不应抹去。

本轮 amendment 至少写明：

1. 至多两个主张，建议一个主张加一个支持主张；相应 anti-claim、最小证据、成功/失败含义。
2. 新增小中型案例的选择依据、官方源 commit、网表与原图对应证据、完整/局部图、原生方言与解析准入、DEV/TEST/diagnostic 身份。不能把新补案例暗中并入原冻结 TEST 来调参。
3. 正确性与绘图专业性分开记录。保存图电气连接/器件/参数一致是硬门槛；独立设计师图评价是另一维度，不能用本框架自己的 placement objective 自证质量。
4. 沿用已冻结主 arm；基线和方法匹配候选数量、选择器、seed 和预算。不要在看到测试结果后挑最好的 variant 作为“预先指定主方法”。
5. 一张主故事线、至多五个紧凑实验块、至多三个必要基线家族。优先 sanity→基线→主方法→决定性消融；随机实验按预算与既有计划安排 seed，不机械扩大到大型 campaign。
6. 若 R4 五个 TEST 仍是 n=5，不能用不可能达到阈值的精确检验伪装显著性；报告逐电路方向和效应，保留失败/持平例子。

若必须改技术方向，`research-refine` 要原样维护问题锚点（bottom line、bottleneck、non-goals、constraints、success），一个主机制、可选一个支持主张及 1–3 验证块；不得把“评审轮数”变成无边界重构目标。现有 R4 PLAN 已足够具体的部分直接复用。

## 6. 实现与实验：walking spine、零隐形假设、逐级防回归

`research-implement-feature` 在依赖实现前要求 `implement-stage/SPEC.md`（基准 commit、输入输出/模式、成功判据、范围，正文小于 200 words）、`ASSUMPTIONS.md`、`BUILD_NOTE.md` 和 `SILENT_ASSUMPTION_SWEEP.json`。用项目实际入口生成一个真实案例到最终文件，建立 F0 walking spine；每一级功能验收后重跑之前所有 MUST 检查，发生回归先修复再进下一 rung。默认 balanced 上限为 5 rungs、每 rung 5 fixes、2 sweeps，避免无限循环。默认 ASK=never 的可逆实现选择可直接记录并执行，不为每个普通设计选择再问用户。

本项目 spine 应涵盖实际网表准入→器件/网络抽取→规则或 LLM 可控输出→真实保存的可编辑图→独立从保存产物回读→参数及拓扑校验→可视化产物。若只验证中间内存对象，不能宣称保存图正确。修复应针对真实 failure，保留既有层级、bulk、bus、drawio 等已有 MUST 验收，不新建第二条“演示专用”路径。

`experiment-bridge` 默认 code review 与 sanity-first。先审阅实验代码，记录 `EXPERIMENT_CODE_REVIEW.md` 并修阻塞项；fresh reviewer 读原始 diff/代码，不能只读执行者摘要。若宿主确无独立委派能力，此技能允许标注 `[local-only]` 的 checklist，但不能把它当独立科学验收。本环境已有 native fresh agent 能力，不需要外部付费接口补齐此环节。

M0 通过后才执行本轮 compact plan，保留命令、环境、seed、候选预算、原始 JSON/CSV、stdout/stderr、实际耗时、结果 tracker。任务不足十个且无复杂依赖可直接 `run-experiment`；队列/调度不是 CPU schematic 任务的必需品。没有训练就不启动 W&B、GPU/SSH/租卡配置和 training-check。监控先读日志；不得原样重试失败命令。经历一两次失败补丁后，从计划与接口重新检查/干净重实现自己的失败代码，仍保留计划、数据与结果；再失败应归因环境/方案，不继续堆补丁。

现有 `/workspace/n2s-cloud/REPORT.md` 是历史离线环境证据：其中的 980 passed、R4 24 passed、规则 OTA 保存图/渲染验收等只能按原始命令和范围复用；26 skipped 和 1 XPASS 需保留原含义。报告当时 ngspice/xschem/netgen/live LLM 不存在，不能从该历史证据推断这些当前已可用。真正新增的工具须有真实 witness，而不是仅 `--version`/import。

ngspice 是 `simulation_only` 证据：它可以验证特定解析后电路/测试台/模型/激励下的电气行为，不能替代官方设计师 schematic GT，也不能证明绘图布局专业性。应记录设备模型、测试台、原网表/保存图回导网表、仿真命令、收敛与输出量、比较容差和失配例子。若把输入 SPICE 原样送进仿真而未经过保存图回导，只能声称输入网表可仿真。没有实际 PDK/器件模型时不假称 foundry/真实硅级验证，也不因此启动无关 PDK 凭证申请。

## 7. sol/astra 的 fresh review 与 accepted/provisional 边界

按用户最新路由：常规执行/审查使用宿主支持的 sol，重大研究路线选择才用 astra。当前工具列出的可用名称包括 `gpt-6.1-sol`、`gpt-6-astra`；实际调用必须记录请求 model 与宿主报告身份，不把“已请求”复制为“已报告”。研究 reviewer 使用技能要求的足够 reasoning effort（一般 xhigh，真正 deep review 按技能 ultra），不能为了便宜降到 low。原生调用与模型接口均以真实宿主能力为准。

路由优先级为调用显式 override > `.aris/reviewer.json` > host 默认。可用仓库 `reviewer_route.py` 检查路由，它本身是解析器，不代表发起外部审查。native fresh reviewer 使用不继承 executor 对话的 context（工具对应 `fork_turns="none"`）、原始 artifact 路径和任务/检查表；后续轮次继续同一 reviewer session 保留记忆。当前 host 的 continuation 对应实际 `followup_task`，不硬抄另一宿主的工具名。不能将 executor narrative 作为 reviewer 唯一输入。

**sol 和 astra 都属于 OpenAI/GPT 模型族。** 同族不同模型、不同 reasoning effort、不同 session 能提高分工和新鲜性，但按 ARIS shared acceptance contract，科学/语义 Type-B review 的独立性仍只能标记 `provisional`，不能写 `cross-family accepted`。没有不同家族可用时继续完成实现、实验、负面证据和明确标记的 provisional 审查；无需为“刷 accepted”而索取用户未要求的另一家 API Key。

Type-A 的确定性验收（例如实际保存图的指定字段检查或已运行 regression）可以在被检查的精确范围成立；它不自动证明整项科学主张或总体设计师质量。独立的 `experiment-audit` 需逐行读实际 evaluation 脚本，检查 GT provenance、归一化/分母、文件/数值/tracker、活跃指标函数、声明范围和 evidence type（`real_gt` / `synthetic_proxy` / `self_supervised_proxy` / `simulation_only` / `human_eval`）。官方设计师图和模拟结果分别标记，不混为同一种 GT。

每次审查需保存 `.aris/traces/<skill>/<date>_runNN/` 的 run meta、原始 request、完整 response 和调用 meta，包含实际 model/session、完成状态、scope limits、independence/acceptance。仓库 helper 不可用时用等价 inline 写入，不能省略 trace。审查不可用就是 `REVIEW_UNAVAILABLE`/BLOCKED/ERROR；不得执行者自评 PASS。对超时、鉴权、限流、网络或 context 失败不能擅自换后端/降低 effort 重试；先核实 raw trace 和执行状态，避免重复已派发请求或付费。

如进入 `auto-review-loop`，默认最多四轮，停止条件必须同时满足 score≥6、verdict 精确等于 ready/almost、完成规定范围，不能将 “not ready” 匹配成 ready。固定 run_id，持久化 `review-stage/REVIEW_STATE.json`；`ACQUITTAL_LOG.jsonl` 仅追加真实轨迹，保留 reviewer memory、待运行任务及未解决 blocker。达到上限就如实交付，不无限重试或换评审找好评。

`result-to-claim` 先用 `evidence_check.py` 或实际等价检查核实路径/值，再做语义判断。文件存在不等于主张正确，sanity 不能冒充主结果；yes/partial/no 不得向上舍入。审查失败/不可用不妨碍继续收集证据，但主张要保持相应限制。

## 8. 三栏 PPT 的合规适配

`paper-slides` 默认面向已编译论文的 talk，`AUTO_PROCEED=false`。用户本次已明确三栏研究对比 PPT 且不写论文，应以真实实验材料替换论文输入、按指定三栏定义制作，不为此制造论文或重复申请 outline 批准。不要把未执行的对照或失败样本从 PPT 中隐去。每行三栏必须对应同一 circuit/source，明确方法、版本/seed/预算、GT 完整性和数据身份；官方图保留源与裁剪说明，不能重画后仍称官方原图。

优先大图、清晰标注，图占页面主要区域；正文不要靠缩小网表字符硬塞，必要时补局部放大页。原始专业图与生成结果应使用能辨认的比例和留白。可用现有 `python-pptx` 制作编辑文本/标签与嵌入图，不强迫先搭 LaTeX 论文链。

交付前实际 PPTX→PDF→PNG 渲染，逐页看像素并修复遮挡、裁切、字太小、对齐和图像失真；仅检查 PPTX XML 或文字提取不算视觉验收。保留可编辑 PPTX、预览 PDF、必要 source manifest 与 notes。`slides-polish` 对既有 deck 的要求更严格：不改内容/顺序、保留 pre-polish 与 polished 版本、需要明确参考 PDF 并做像素检查。没有这类参考时可以进行普通渲染校对，但不能宣称完整运行了该技能，也无需为一个非必要技能再向用户索要参考文件。

## 9. 最小可审计完成标准

本轮结束时，应能从一份结果索引追到：固定的 ARIS/项目版本；实际采用的技能与用户 override；小中案例源和官方图配对；计划 amendment 与 frozen split；修复前失败、修复后真实 artifacts 及所有 MUST 回归；matched baseline/method 的原始运行记录；ngspice 的真实电气 witness 与局限；新鲜 reviewer 的原始轨迹和 provisional 状态；逐项 yes/partial/no 的主张；三栏 PPT 与实际渲染预览。

已经完成的旧验收可引用原始路径及适用版本，变化涉及到的部分要重验；无新变化和未解决疑点时无需重复大规模测试。负面结果、未覆盖方言、缺模型、未做真实 Virtuoso/PDK 等限制按实际范围陈述。不得将这份流程审计当成上述执行阶段已经完成的证据。

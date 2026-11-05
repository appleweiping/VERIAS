# 多来源通用性协议：小型 DEV、冻结配置、一次性评测 — FROZEN v1

状态：FROZEN_v1，父任务已逐行审读原135行草案并批准本技术协议及F0元数据工作，批准记录见 APPROVAL_RECEIPT_v1.json。冻结时间：2026-11-04T23:41:01.178675+00:00。本次只允许F0 metadata-only队列/暴露身份核对；DEV内容读取仍须父任务审核具体FRAME_RECEIPT后明确解封，不需要重复询问用户。F1方法配置、F2评测case尚未冻结。当前无新个体 source/netlist/image/golden 被本设计打开，无抽样运行、无campaign、无新合格case数声明。论文写作暂停。

## 1. 问题锚点与边界

**锚点：把原网表转成可复用、实际电气保真且便于同官方图对照的原理图；在不同真实作者/元件/图风格上测量同一框架，按真实原因修复；交付朴素 netlist/generated/official PPT，完整保留原39。**

主要问题是生产者在终端角色、源边界、参数、功能分组、补偿链与文字实际墨迹上的缺陷，不是收集更多数据集名称。最小证据分三块：(B0) 已暴露 ALIGN/NSX 回归与既定修复；(B1) 最多6个跨源完整结构 DEV + 最多2个有限结构 DEV；(B2) 冻结后条件性最多12个一次性保留评测。B2 是小型迁移试验，不是 DAC 广泛泛化或发表准备完成。

本轮不新增 baseline/训练/LLM 调用。统一规则生产者沿用 LLM-free seed0。元数据 catalogue 不是系统综述；本设计没有执行 novelty review，也不宣称新的科学贡献已经成立。当前需要证明的可检验机制是：source-derived、统一启用的保守结构识别可跨作者保留真实引脚/属性并改善可读组织；数据集独立性和完整原模型证据分别约束这个结论。

保留 a0e93d9b 的143页交付、所有旧预算和原39/93文件；不得改 main/Claude。NSX sample2 的49例在 c5f16e717589a442f25e8db7b54a2301d68be798 上的 reconstruction 是已暴露旧实验，绝不 reset/unseal/relabel 为新盲测。已有 NSX 剩余锁定 cell 不属于本协议，去重只能用现存身份/暴露索引，不打开其内容。

## 2. 发布权威、许可和来源家族

固定输入 catalogue：`/workspace/n2s-cloud/continuation/benchmark-catalog-project-history-01/`，读取了 CATALOG、SOURCE_FAMILIES、作者 README 和下列主证据。固定 SHA 的 raw 文档/树/HTTP receipts 是发布快照，不读取浮动 main。作者发布、会议关联、原作者图、完整电路真值、可分发许可是五个不同字段。

| 家族/精确发布 | 主证据与最强可用 oracle | 暴露/许可/决定 |
|---|---|---|
| ALIGN `8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18` | 官方 SPICE/Spectre + 已裁定图映射；DAC2019/D&T2021 工程来源 | 全55 DEV；55记录并非55独立拓扑；BSD3与 Website 无许可材料分开；保留原39 |
| AnalogGenie `efc25358939c6bedd247f28d3df61066964f3a90` | [作者分类](https://github.com/xz-group/AnalogGenie/blob/efc25358939c6bedd247f28d3df61066964f3a90/Dataset/data_categorization.md) 明确 `.cir`、Book、Cadence、Port、Pagenumber；[ICLR2025作者声明](https://github.com/xz-group/AnalogGenie/blob/efc25358939c6bedd247f28d3df61066964f3a90/README.md) | 2945严格文件名三元组仅 metadata；AG-dev/test/Masala 已暴露，整个家族本轮 DEV；Book 与 Cadence 重录视图不重复计数。MIT 明称 framework，第三方原图不能直接按 MIT 重发；OpenReview API403 未独立复核接受页 |
| mick LTspice `e370cfeae334b4dc58bf9dfce31c14ed003f0f33` | [原作者 README](https://github.com/mick001/Circuits-LTSpice/blob/e370cfeae334b4dc58bf9dfce31c14ed003f0f33/README.md) 说明亲自用 LTSpiceIV 绘制/仿真；真实 ASC | Schemato117与该家族同源，MLCAD2025 DOI `10.1109/MLCAD65511.2025.11189059` 不是另一数据集。全家族 DEV；无 LICENSE，公共可读不是可分发授权；缺外部 gain module 明示 |
| SGAnalog `ebd7e694b79cbe8475c42bd41cf4620c5d537a0f` | [作者 README](https://github.com/Li-Yueting/SGAnalog/blob/ebd7e694b79cbe8475c42bd41cf4620c5d537a0f/README.md)、同 commit ATTRIBUTION 144上游项目；[arXiv2610.03934](https://arxiv.org/abs/2610.03934) | NeurIPS2026 AI for Chip Design **workshop**，不是主会。Apache2声明须对入选项目检查实际固定 LICENSE/NOTICE；和 NSX/TT/fork/P0 去重。作者190/412收敛、D/S与电阻端子交换评分不可承接成本项目 pass |
| Image2Net/CI2N `2ffd41b2255726eb1be215fa7ba1d9808c80c808` | [官方 README](https://github.com/LAD021/ci2n_datasets/blob/2ffd41b2255726eb1be215fa7ba1d9808c80c808/README.md)、validation README、[arXiv2508.13157v2](https://arxiv.org/abs/2508.13157) | 论文104对、当前122 JSON/PNG的差别保留；仅已提供的有序结构 oracle，不保证 bulk/模型/尺寸/bench。Root Apache2与第三方书图来源权利分别记录；AG/AMS图页族去重；未新确认顶会主会 |
| 储备 | JKU `6075ea0ebcf08f5c7f6033a84e9dd3c91450f5e1` 是 Apache2课程/P0；AMS `8dccd9adee9a04961e00a255d3a3d82124a2737e` README指向待清理1.0 zip；Netlistify `87e191d55b00365df9574c321e7cc88a7083c094` 明确 synthetic；SchGen `0707520c587984651cd32908acfd9b117876e93b` / HF `32d4cd7488e76ea7988c57912f9d87b78a6bbcbf` 卡为 GPT5草拟+人工修正 | 不用储备补本轮不足。AMS archives继续不开；Netlistify gated未申请/绕过；SchGen不当原设计师布局真值；JKU仅现有 DEV控制，不新增独立家族 |

每例记录 `license_code/source/image/model`、出处、原文许可路径、允许 local evaluation / delivery / redistribution 的依据和未决项。 **父任务批准澄清：本地只读审阅/源准入与公开再分发分别判定；无LICENSE本身不是电气或source-oracle拒绝理由，许可未知不可标成电气失败。来源/许可备注不创建一概额外用户审批流程，不妨碍现有授权范围内的元数据、本地审查或电气工作。公开附件的许可范围单独如实处理。**不确定分发权的源/图不进公开附件，保留 URL+出处+本地核验 receipt；本地可访问不升级成许可已解决。缺真正可使用图时，该槽不满足完整三栏交付，不以模型重画替代。无需为了无许可资料先发邮件；先完成其余已授权来源工作。

## 3. 先登记暴露/重复，再分组；curator 与执行分离

本轮使用四种暴露状态：`DEV_EXPOSED`、`CURATOR_ONLY`、`METHOD_UNEXPOSED_AT_FREEZE`、`UNKNOWN_EXPOSURE`。这是本项目开发暴露，不声称 LLM 预训练未见。AG/Mick 全族 DEV；既有 ALIGN、NSX样本/DEV、JKU P0及其作者项目fork族全部污染 new TEST。只看某电路另一幅图不恢复未知状态。

独立单位按 original author/project/fork/DUT variant 与 book/paper figure family；不按仓库、paper或视图计。保留三层：发布家族、上游项目/出版物簇、角色标记 topology cluster。curator 检查已有 exact文件身份、相同图页/近图、保留有序 terminal 的网络同构及去参数的拓扑近似；去参数/可交换粗匹配只能 flag 重复，不能用作严格电气 pass。所有衍生/镜像/裁剪、同 bench/DUT、同源不同格式置同一 split。不能证实独立的候选放 DEV/UNKNOWN，不能给新 TEST分母。无须为此建立大型新去重框架；先使用现有索引和小队列人工裁定。

角色：

1. **Protocol owner / parent**：本设计冻结规则、目录版本、读权限和预算；接受具体既有修复；不靠 test结果调整阈值。
2. **Source curator（新上下文）**：可在授权阶段读取小队列 source/reference/模型以裁定 oracle、上下游和 scope；不运行 N2S、不看生成输出、不改 producer。不把图坐标/布局提示/答案发送给生产者。
3. **Executor / repair developer**：DEV可读完整证据；TEST仅在方法冻结后获得 input source及必需符号/模型/层级上下文，不获得官方图、布局注释、数据集ID用于分支选择。actual native source在执行输入中尽量只给 netlist/已审核接口，原 `.sch` 坐标由 curator 保管。
4. **Fresh reviewer**：输出选择保存后才收到 exact source、官方图、final saved/native、原始日志和指标路径；不接 executor 的优选结论，检查真实文件/像素。curator与 reviewer可同一角色，但不得同时开发/选择 generator；reviewer无调参回路。

共享文件系统上的隔离是工作流承诺而非安全隔离。保存实际访问清单/交接；任一开发者意外看到 heldout图或case-specific提示，则该条记录 `EXPOSED_DURING_ROUND`，保留原结果且不计未知性。没有跨模型能力时保持 same-family provisional，实际model未知填null，不把请求名当实际身份。

## 4. 三个冻结点与有界第一批

**F0 规则/元数据冻结**：父任务接受本稿，写具体 `FRAME_RECEIPT`：catalogue pins、已有 exposure/source-family mapping、候选元数据路径、队列排序、下列槽位/上限/排除规则、各角色。现在不计算case抽样。采用已有可重复 SHA排序约定，固定 `SHA256('n2s-multibench-v2|' + release_commit + '|' + canonical_origin_key)`，不试seed。先按上游作者项目/出版物簇分组；SG每簇最多1例；未知书图出处的 CI2N先只进 DEV，直到出处判定可分组。使用现有hash记录/排序，不另建安全绑定系统。

**DEV source admission**：AG、Mick、SG各最多12个 source-only candidates，按F0次序；每家最多2个 DEV：一个small（1–14 leaf），一个medium（15–49 leaf）。优先槽也固定：Mick medium可为≤49 leaf多组件（BJT/diode/RLC/K/controlled source）即使不足15；SG medium可为≤49 leaf的真实多页hierarchy（至少2 distinct nontrivial child）；AG依据公开分类先single-stage/mirror与opamp/comparator类。候选真实size与type由curator读取后确定；选该槽首个达到源/oracle条件者，不按易画/易收敛/参考漂亮选择。最多检查12，不足即空缺；重型/RF>49列 unsupported/out-of-first-tranche，不偷偷替换。

**CI2N可选但前置的 adapter DEV**：若本轮拟做有限结构 heldout，先在F0登记最多12个 source-only候选和最多2个 DEV（small/medium，定义同上），用于证明有限字段输入不会补bulk/参数。不同book/paper族划分在看生成前完成；无法确定出处或没有可在DEV形成的完整 adapter，则本轮 CI2N TEST 不启动。这样避免冻结之后用TEST开发reader。这个上限不能被解释成已有2个合格例。

B1最多8次首轮生成，优先完成已有 A105–A111等针对性工作，再顺序 AG→Mick→SG→CI2N；不为凑多来源推迟已有可修问题。Source authority/ref mapping满足但缺完整数值模型的例仍可进入结构 DEV；缺 source引脚/值的例不得伪装full，CI2N只进入具名limited轨。模型不收敛不能作为剔除/替换理由。

**F1 方法冻结（DEV修复完成后）**：冻结单一 `supported-v1`配置的实际commit/已跟踪diff、reader/producer/selector/exporter/scorer、native及sim工具与PDK版本、源解释规则、唯一命令与预算；冻结DEV清单与相关正负控制、现有回归 gate结果。接受的修复统一进入该配置，失败/未审改动不混入。这个配置不能是“本例开启A105、另例关A106”；必须根据相同 source proof决定触发，禁止数据集名/路径/ID/图片坐标/官方参数缺口驱动开关。曾经 exact-source/image-bound supplements只保留为历史特殊轨，不成为通用support依据。

旧API defaults、已固定 R2与旧命令输出不变；新配置有明确版本名，注册所有被接受sourceguard，不强迫一个大规模默认切换。R2 byte/行为控制、nontrigger control和有序引脚变异必须在F1实际通过。若新通用配置未实现/未通过，F1不能写成完成。

**F2 有限保留队列**：F1完成后才由curator打开事先分配为reserve的 SG/CI2N队列，各最多12候选，各最多6评测例（3small、3medium；一上游簇最多1；不足不fill）。DEV与reserve在F0按簇的固定排序交替分配，DEV和reserve不能共簇；CI2N未知簇不能先分TEST再补证据。所有留给reserve的新内容只在F1之后curator查看；raw队列/排除保留。case-level exact/near去重在curator内完成，开发者无新参考图访问。确定实际IDs/范围后冻结F2 receipt，再给executor源，运行一次。数量与可用性此时才成为事实。

SG有DEV后，只能称“同一发布内，未暴露上游作者/项目簇的迁移”；CI2N有DEV后同理为未暴露出版物簇。只有一个完整source-family完全未用于开发且完成去重才可称 family-heldout，本稿不预许该条件成立。CI2N有限结构和SG full native的分母绝不相加成12 full-circuit passes。

## 5. 真实支持范围与拒绝条件

curator每例固定 `leaf_count, instance_count, hierarchy_depth, typed_terminal_count`，不能拿SG transistor count代替混合电路leaf count。无source decomposition就不猜叶数。size tiers：small1–14、medium15–49、large50–149、very_large≥150，后两层本轮仅登记。另记录 analog_function、hierarchy、crossing/label style、model class、components，不把小规模自动叫简单：耦合/反馈/多相/受控源/多bulk是额外难度tag。

| 类别 | 获准必须提供的 source/native事实 | 不足的结论 |
|---|---|---|
| MOS / PDK X | 有序D/G/S/B或原始explicit3pin合同，真实model/master、W/L/nf/m及端子面积/周长原表达式和scope；PDK wrapper是其真实接口 | 不猜bulk、不作nfin→W、不以通用 MOS替原master |
| R/C/L、model passives、K | 真实引脚数（含第三/第四体端）、值/模型/几何，K有序coil引用与系数、真实L实例 | 不以model token充数值，不丢体端/coil关系 |
| Diode/BJT | A/K及C/B/E/[S]有序角色、模型、area等原属性；原3/4pin分别审 | 5pin thermal等未有生产支持则明确 UNSUPPORTED，无删pin |
| V/I与E/F/G/H/behavioral | 独立源waveform/AC/DC属性，四端或control branch/表达式、polarity及scope；对应actual symbol→native路径需positive和mutant | 某类parser能读不等于producer/native支持；不得默认源值/控制端 |
| 子电路/IC宏/数字功能块 | 原定义/orderedformals/每实例param覆写、hierarchy闭包、真实symbol interface；每页实际保存/提取 | 缺定义保持block；不能按图画宏块后丢其余源器件 |
| TL/RF/特殊多端 | 精确原master pin schema +真实supported native extraction | 本轮未证明支持就拒绝；不靠旧NSX宽松alias冒充strict支持 |
| CI2N limited | 仅JSON真实给出的device types、namedports、connectivity；明确列unknownfields | 不生成伪完整SPICE去数值比较，不把缺字段当忽略后full pass |

冻结 support matrix 的每格为 `SUPPORTED_WITH_RECEIPT / STRUCTURAL_ONLY / UNSUPPORTED / UNKNOWN`。首轮没有命中某类不是支持该类；保留空格。元件、PDK或工具的差别通过可证明的source接口选择已冻结adapter，不准按图/数据集选参数。

## 6. 每例独立验收轴与固定判断

`S` source/oracle、`P` actual physical saved、`N` native、`L` functional layout/readability、`Q` original-model numerics分别出结果；不得用总green隐去一项。

**S**：原source language/case/ground alias、完整语句accounting、formals（declared versus whole-deck undeclared）、hierarchy/includes/models/parameter scope均留原文。官方图标明 original designer / dataset re-entry / crop / abstracted core / synthesized；建立精确device及block映射，记录source-only、image-only、abstracted对象。Book和Cadence各自有映射/矛盾，不自动选更易匹配者；主图选择依据来源精确同scope，tie依Book优先（人原图目标）、Cadence为次视图。图片不能补未提供的不可见角色/数值。core-only允许单独范围评测，不能冒充full-DUT图通过。

**P**：最终保存字节重新读取真实physical symbols、world pins、wire/junction geometry、可见net annotations和typed boundaries；严格named ordered role→net、不允许D/S自动交换来提高率；真实model/category/全部属性/表达式/引用/formals一致。参数可证明等价须保留原文本/单位/scope和明确推导，禁止默认回填。要证明bulk/substrate实际可见连接或源允许的显式隐式约定；不能只有metadata写有B。caption、网名和singleton关系必须真实保留。

**N**：从同一最终保存文件经已审export产生真实native文件，再由xschem/LTspice等真实工具生成netlist并严格比较。禁止贴source element cards作为native symbol证据；符号format必须引用实际pin并逐元件accounting。保存native LVS与simulation两种实际输出，不能互替。无法得到真实LTspice oracle时，Mick是有限reader结构诊断或tool-blocked，不称original-native validated；ngspice不是LTspice完全替代。whole-deck无declaredformals时报告NOT_DECLARED且验证实际saved/native边界，不伪造接口。

**L**：curator只用source/official图提前记录可识别功能约束（差分/镜像配对、stack方向、输入—主级—输出、compensation C/RC顺序及实际连接、反馈路径、context边界、shared rails）；声明允许的镜像/旋转/分层视图等价，不要求像素一样。选定后按exact mapping计算满足/违反/不可观察约束数，保留每条依据，不能由generated结果倒造oracle。全部适用关键关系满足且零严重视觉问题，才能该轴PASS；缺可判定映射为UNKNOWN/PARTIAL。

实际像素检查overview+覆盖每端点/每caption的细节图；严重问题含缺失或误接可见端点、两symbol重叠、wire穿symbol、读不清或语义歧义的文字覆盖/裁剪、错junction、无法辨认的局部补偿/反馈连接。auto G1–G6=0只是诊断，A107 box0但真实ink失败说明它不充分。每条严重问题定位图像区域；另记录minor长绕线/密度/局部label代短线。所有signal都label化的inventory不满足functional wired-layout gate。合法label可用于远距离共享网及source明确命名join；准确、可追踪且关键局部链有线可读即可，无“必须全部连线”新要求。

DF仅在完整可靠mapped scope运行固定定义，报告raw terms、coverage、median/mean/低分个数；不按自身max归一化，不用平均值遮单例错。旧NSX的DF阈值与0.457等历史统计只留历史。本新异质小样本不设伪跨源可比DF总阈值；“source-convention/readability pass”由上述逐条规则判定，不称designer-quality/population superiority。

**Q**：先复现原source的native model/testbench closure，再比较source与actual saved/native。记录工具准确版本、PDK release/open_pdks build、library/corner、温度、scale/units、include闭包、刺激/负载/IC、分析范围、observables与source出处。只重定位明确同一文件路径可算include repair；换模型/值/solver使它运行属于新dev/porting分支，不是原始验证。

source和saved使用同一环境/bench；每个请求 OP、AC、TRAN分别非空、完整点数/频率/时间覆盖、全部raw vectors有限、退出码与收敛日志合格。分析缺失、source-only成功、空文件、只有OP而TRAN中止均失败相应轴。已冻结默认比较：`abs(actual-reference) <= 1e-9 + 1e-6*max(abs(actual),abs(reference))`，数值在各vector原生单位，复数用模差；沿用`src/n2s/simcheck.py`的对称比较常数/有限性原则，而不是r6默认尺寸/通用模型路径。注意当前`sim_agree`自带固定AC/TRAN命令且缺models会启用surrogate，不能原样调用后声称原bench复现；真正original-bench runner必须先在DEV验证原分析命令和完整models输入，禁止surrogate路径，冻结后才能用于Q。compare vector集合/单位/对应完全固定；原bench若需要不同物理metric threshold必须在DEV source-only阶段由原spec规定并写F1，不准看TEST差异放宽。

默认比较全部可对应节点/支路；wrapper导致内名不同仅可依A060已经冻结的外部observable合同，仍检查所有raw vectors有限并报告较窄比较。TRAN不同adaptive时间网格必须用已冻结比较规则和共同覆盖证明，不能事后手选稀疏点。多稳态需原bench明确IC/刺激，无法原样重现则 `BASELINE_NONCONVERGENCE/STATE_AMBIGUOUS`，不加私有IC救分。

原bench未请求AC或TRAN的记录 `NOT_IN_ORIGINAL_BENCH`，该例最多 original-bench-scope numeric pass；必须三个分析都适用且都过才叫OP/AC/TRAN完整证据。新诊断bench、generic model或technology port单列 `simulation_only`，不能升级original-model Q。本来不能数值审的CI2N列 `NOT_PROVIDED`，不伪计数值pass。

## 7. 实际变异、预算、失败和round管理

所有新增组件/接口路径须在DEV至少一个真实positive，及实际saved/native变异阴性：错orderedterminal、删除bulk/substrate、改值/模型/invocationcategory、删formal、移错visible annotation、hardcoded/code替代physicalsymbol等适用类别。每例至少terminal/value或model/formal这三类中适用的3个定点mutant（不足列NA理由），上限6；不修改source golden。数值可观测性先在DEV固定：structurally wrong必须被P/N拒绝，不要求每个无敏感激励的变异都改变波形；具备灵敏度的预先登记numeric mutant必须Q拒绝。保持正确无改动native positive和合法source语义变换positive；严格role合同下D/S交换不是应过的电气阴性例。

每个首轮DEV/TEST input：seed0，target4 unique、最多64 realization attempts、软180s search，固定selector/fallback/routing，不追加“review”搜索。外层generation hard600s含最后正在执行的candidate；超时保留partial，不能将未终结artifact升pass。每个native extraction hard120s；每一 source/saved simulation invocation hard300s（最多OP/AC/TRAN各1，即每例≤6次主体调用），no hidden retry/solver tuning。mutant仿真仅已登记的numeric-sensitive类别、最多3项且各300s；结构mutant执行开销独立记录。每例一个硬结束状态；报告真实effective attempts、unique、rung、label数、超时/elapsed，不声称软180s绝不超。

首轮8个DEV最大生成预算80min硬上限，最多12个TEST最大120min；实际通常远低。包含每例至多两次native extraction和数值最多约8小时DEV/12小时TEST顺序上限（每例最坏600s生成+240s native+9×300s仿真=3540s；具体receipt还须记录curation/review开销，禁止将此估计当已耗时）。不启动大队列或新基础设施；保留current环境，SG作者45.2 versus本地41差别在DEV解析，无法复现就阻塞Q不冒nativefull。

每个明确开发缺陷先冻结cause、修改范围和新的DEV runid/有限预算。新修复只能统一source rule，不能case template/name table。旧4/64/180已经耗完就已耗完；新设计/新版本的新预算要明示，旧失败首轮继续显示。保留已有A105等独立预算，不从本协议借额度。

TEST一旦开始，整个已选批次用F1同一版本完成，失败继续记完剩余case；真实环境整体不可用可暂停剩余未run而标NOT_RUN，不能先修再伪称同一批。看到TEST失败后：该round结果封存→受影响case变exposed DEV→cause-level修复/回归→新method-v2→新的事先冻结round。不会自动授权新的heldout样本/重复预算；后续round需要独立技术登记，原用户继续目标仍授权常规工程推进。重新执行旧TEST是after-fix engineering，不是新的blind test。唯一允许同round continuation是已明确未开始generator的进程/调度故障恢复，保留原记录；started/ambiguous均计预算，不盲重试。

## 8. 分母、成功门与交付

保存一个小型case ledger即可，建议字段：`release_id, origin_cluster, topology_cluster, exposure, queue_rank, dev_or_test, source_scope, reference_scope, license_scopes, component_tags, size, model_closure, status_S/P/N/L/Q, reason, first_run_id, method_version, actual_paths, candidate_budget, review_status`。每个已打开候选一行；每个正式selected case必有终态。

分别报告 `metadata_queued -> content_opened -> oracle_admitted -> selected -> attempted -> produced -> P/N/L/Q pass`，每步理由；不仅报admitted子集。正式selection后missingtool/malformed/nativefail/nooutput/timeout都保留在selected分母。某一轴不适用不算PASS：显示pass/applicable以及pass/selected与NOT_APPLICABLE/UNKNOWN各数。source-only筛除也报告条数和原因，说明条件化支持域。输出source-family和origin-cluster层计数，重复视图不增加独立N；小样本报告精确计数/逐例，禁止无依据统计显著性或平均跨轴总分。

B1推进门：F1统一配置真正在每个声称supported新路径有positive+适用negative；已接纳修复目标和相关nontrigger/R2回归通过；每个DEV失败有明确类型/是否在supported范围。不能把unsupported一划全清后宣称普适。待修的supported source/layout flaw继续先修；真实source/model/tool缺口允许在限定轨诚实冻结后继续其他轨。

B2验收：所有selected条目都有真实状态；每个full成功条目要求S/P/N/L同时PASS，Q依实际原bench单列；任何P/N错误或严重L缺陷说明该有限批次未达“全通过”。未知/缺模型不妨碍报告结构结果，但阻止整例fulloriginalnumeric claim。无输出在L总体成功率中计失败，不能只看成功渲染者。新评测无全局“大部分过所以框架足够好”替代逐例义务。

独立review分两个实用slot：fresh source/admission audit（首轮运行前）和fresh final physical/native/visual/integrity audit（输出后）；routine sol，重大方法争议Astra。按ARIS resolver选route；保存request/rawresponse/session/requested及actualmodel/effort/completion/scope。必须实际开图才能visual verdict；失败/不可用为REVIEW_UNAVAILABLE，不能executor自审冒充独立。只有known不同model-family且完成in-scope正审才可cross-family accepted；当前GPT only或identityunknown始终provisional。机械检查仅接纳自己实际检查的性质。

PPT：原143页发布包不覆写，生成新的versioned plain deck。原39的ID、source、官方图、顺序和对应记录完整保留；已有13primitive和3alternate保留其真实范围/重复属性。新页每例 netlist | actual final generated | exact official（附出处/裁剪/重录说明），需要时source continuation和endpoint-complete detail页；simple/medium依据实际leaf/功能说明，不能用裁剪冒充新DUT。失败/unsupported有状态页或清晰标失败图，绝不消失。分发权限未决的官方列写准确链接/受限状态，不能将缺图页称完整三栏对照。任何新图必须来自已验证最终saved artifact；最后PPT渲染还需检查字/端点可读与截断。

当前可支持的结论：目录证明多个官方作者来源与不同oracle能力；后续B1成功支持小规模已暴露跨源DEV复用；B2成功支持其冻结支持域内、列明项目/出版物簇上的一次性有限迁移。不能支持多独立顶会全基准、广泛未知family泛化、工业全部组件、原ALIGN foundry-model恢复、所有OP/AC/TRAN、普遍designer-quality、LLM收益或DAC录用/准备完成。所有具体新N、pass率、模型闭包数量目前均unknown。

## 9. 下一次父任务交接的最小材料

父任务已read/freeze本技术协议；按 F0_METADATA_CURATOR_TASK.md 执行元数据阶段，不直接创建run。F0 curator只获 catalogue与现有exposure身份路径、固定队列规则，产出metadata frame和具体读范围后再按阶段打开指定source。生产者开发任务只在已接受修复后接DEV receipt；F1只有实际统一配置/controls过后才能签。F2在此之前不读新test内容。每个阶段写fresh external dir和小JSON/MD receipt，父任务统一更新SPEC/ASSUMPTIONS；本设计不编辑其共有文件。

ARIS pinned `f76ec8d6b77792e2242cca049e08d0cbb7d54e19`；采用真实GT/代理分离、完整失败分母、最小claim-driven实验、实际artifact和独立review约束。paper-writing相关流程均暂停。设计请求model为Astra；host未返回可验证actualmodel，身份为unknown/requested-only，本文是父任务技术冻结，不是一个已完成的独立review verdict。

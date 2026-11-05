# 多来源原理图验证：分层 oracle 与内容解封协议 v1

2026-11-04，Astra 设计；GPT 同 family / provisional。状态：协议提案，尚未抽取、打开或生成新的个体案例。用户已授权当前修复后继续多个官方/顶会关联来源的组件、布局、电气验证；本协议不重置已完成或锁定的 NSX，也不重跑已完成全回归。DAC 写作仍暂停。A105–A109 的实际失败/修复独立推进，不因新目录改变原预算。

## 问题与可以作出的结论

目的不是给已有55换几个数据集名字，而是检查当前producer/reader/native验证在不同原始作者、组件、层级、语言和画法下的真实失效，并以源证据修复。三个维度必须分开：

1. **原始结构/属性**：提供的源是否完整、可精确定义每个器件和有序端点；实际保存文件是否独立提取出同一个设计。
2. **官方图对应/可读性**：官方图和源展示的范围是否相同，宏单元/bench是否省略；实际生成图中结构分组、信号流、线/文字、密度是否便于逐项对照。没有一个交叉数或DF能单独证明这点。
3. **数值**：只有原始模型、版本/corner、参数语义、testbench和仿真器兼容性实际齐备，才运行具名原模型对照。generic/ported/synthetic witnesses另列，不补缺W/批量把nfin变W，不以它们升级原始电路。

ARIS evaluation type 按轴记录：dataset/source provided oracle 为 `real_gt`（仍保留完整性/范围局限）；人工 authored 电路控制为 `synthetic_proxy`；ngspice结果为 `simulation_only`；GPT像素复审是 `same_family_provisional_visual_review`，不能称人类实验或独立跨family review。新数据没有解封不等于模型预训练未见，最多称“本次producer开发未查看”。

## 固定来源与独立性单元

权威目录：`continuation/benchmark-catalog-project-history-01/CATALOG.{md,json}` 与 `SOURCE_FAMILIES.json`，本协议同目录JSON记录其哈希。以其 pinned commits 为准，禁止追踪浮动main后静默换分母。

| 家族/版本 | 当前用途 | 不能混淆的范围 |
|---|---|---|
| F_ALIGN / 8d3cc2e9… / 已有55 | 已暴露的回归与development；保留全部失败/图源范围 | 三个来源子名和13primitive裁剪不等于新增独立benchmark；不全55重生成 |
| F_AG / efc2535893… | ICLR2025作者的原图/重录图/网表对，先作DEV | 2945 metadata同ID三元组尚非2945认证图对；Book与Cadence是同源两个视图。已用AG/Masala/HF拓扑均视为暴露 |
| F_LTSPICE_MICK / e370cfeae3… | 已暴露native组件多样性DEV；Schemato MLCAD2025关联 | Schemato117是同一上游子集，不另计独立来源。当前131ASC不是已验证131套模型/图 |
| native-author projects / SGAnalog ebd7e694… | 先独立项目去重，再有限DEV；未暴露项目可考虑后续TEST | NeurIPS2026 workshop，非主会；NSX/TT/forks/JKU重复按上游项目合并；不能承接作者宽松D/S评分或190/412仿真率 |
| CI2N / 2ffd41b225… | 后续official human-verified image/structural limited-oracle轨 | 当前122与论文104分开；模型/尺寸/bulk不全时不是完整netlist/native/numeric基准；AG/AMS书图去重 |
| 其余 | 元数据储备 | AMS2权威release未核；Netlistify synthetic/gated；SchGen agentic重录；不作为当前human-layout主分母 |

独立性按上游作者/项目fork族、同DUT变体和书/论文的原始figure/page-family建立，不按下载站/论文标题数。必须有 exact source/image哈希、规范化保留角色的结构签名和来源标识；图像近似或器件重命名图同构只用于人工/curator复核重复，不用宽松D/S交换替代正确性检查。确认重复合并；不确定的重复组保守放同侧或标unknown，不能进入“独立heldout”分母。

现有 NSX 的整个已知上游项目/fork族列为暴露/排除新TEST，未解封锁定cell继续锁定；不得为去重打开它们的电路内容。仅读取现有项目身份/暴露清单。AG/Mick全家族先全部DEV，避免把未看过的截图当作未见电路。第三方Book图的来源和可分发权限单列：可做本地实际对照，但代码仓库MIT不自动授权重发原书图；交付包按实际已有许可保存或指向原始来源。

## 内容打开前的两次冻结

**Frame freeze（现在下一步）**：固定当前source/engine/checker版本、已有暴露清单和上游项目映射、所有candidate metadata路径/commit、以下顺序/规则/上限；产生一个不可覆写的frame receipt。此时不看新电路/图/CSV个体行来挑结果。排序key固定为SHA256(`n2s-multibench-v1|family|pinned_commit|canonical_upstream_path`)，不尝试不同seed。

**Run freeze（每个阶段首次生成前）**：source-only curator按下面固定队列打开指定内容，记录权威映射/去重/缺失角色/模型/大小和stratum，但不运行producer、不先看生成结果。选择规则输出实际IDs/bytes与所有被拒项，然后冻结registry、adapter、source interpretations、budget及验收；implementation/reviewer收到明确DEV源。TEST的curator和producer内容隔离，并在方法冻结后才让producer读取源；官方TEST图只由独立review路径在输出保存/选择完成后解封，不反馈坐标。

缺来源/未知书页组的候选先按整个库或保守共同family冻结；后续发现与已有训练/DEV重复则标exposed/inadmissible并保留，不偷偷换一个更好案例。不能承诺所有122/1448均独立未知。

## 第一轮：最多6个新的已暴露/指定DEV图对

不是广泛campaign。F_AG、F_LTSPICE_MICK、非锁定/非重复的SGAnalog各最多2个，ALIGN继续已有针对性修复/回归不加重生成数。SG不足或native工具不可用时报告实际数量，不用另一个数据集别名顶数。

每family的source-only curator队列最多12个metadata候选，按冻结hash序。全部打开与拒绝原因可追踪。第一次选择两个优先类别：

- 一个小规模1–14个实际leaf器件、源/官方范围相符的完整结构对；
- 一个15–49个leaf或明确多组件类别的完整结构对。对Mick的第二槽优先含BJT/diode、controlledsource或RLC/K之一；对SG优先包含真实native PDK X/subckt/明确body-role或显式hierarchy。

类别和tie-break在现在固定。找不到则该槽空缺；不打开第13个寻找易成功数据。候选admission仅依source/oracle/tool能力，不能按生成成功率或布局观感筛选。超过49leaf、大层级/复杂传输线等进入后续待处理清单，不被称全组件覆盖。第一轮curation与运行均保存包括unsupported在内的原分母。

每个入选DEV源一次 **seed0、target4 unique /64 attempts /180 seconds**，同机器/工具receipt与明确review profile。A105/A106/A108/A109等已完成且通过的显式sourceguard选项可在run profile中统一启用，不根据图像为单case手动选开关；未完成/失败的选项不得冒充已稳定默认。routing heuristic和fallback配置预先固定；记录effective rung/labels、每次evaluation时间与budget超时（现有soft预算可能单次超时，不伪称硬180秒）。不把“4个候选”称best-of24。

需要真实native读取：ASC只通过实际LTspice原生导出/受审的有限解析能力进入full source轨；缺工具/外部macro保持blocker，不重建一份“近似SPICE”充原输入。Xschem必须按actual symbol pins/format和include closure检查，不用source期望字段填实际符号。每个新组件修复须先在DEV实际反例上记录原因、有限修改和正负控制，再重验那个受影响的源，独立新run链接失败；不重复整个campaign来清除历史失败。

## 后续TEST：条件性，不预称样本数或独立性

仅在第一轮DEV修复、必要回归/实际artifact review和方法snapshot冻结之后启动。使用同一frame中未给producer的SG项目族以及整库暂未开发的CI2N候选，分别至多6例。保守按项目/fork/作者簇或书页族抽取；一组最多一例，保持hash排序与small/medium strata。没有足够admissible不同组就报告短缺，不补成6。SG完整结构/模型轨与CI2N有限图结构轨分开计数，绝不合成12例full-native分母。

TEST前冻结具体源/图/registry、scorer、budget、feature flags、模型/bench适用轴与unsupported状态；curator可见、producer开发未见的程度写明。TEST仅一次相同4/64/180输入预算；method/test failure不得触发隐形重采样。任何看到TEST失败后的新修复属于exposed engineering follow-up，另runid/版本并同时呈现第一次结果，不能回写首轮盲测。当前冻结NSX样本与再现campaign保持完全独立。

## 每例admission与验收轴

权威优先级：作者native工程与其实际导出 > 官方明确源网表/模型接口 > 官方人工核验结构JSON；图片可有限补充可见角色，但要单独具名supplement，不能推断看不见的bulk、模型数值或库绑定。\.model/subckt名称相同并不证明同版本；保存source language/case、ground alias authority、formals与wholedeck not_declared区别。

每例至少记录并分别判定：

- original/source/crop/derived图身份与范围：whole-DUT、core-only、macro-view、bench，原图/作者重录分开；显式sourcehierarchy可同时提供top+完整child与flatview，不凭参考图省略器件。
- declared roles/types/models/full parameters、invocation categories、ordered boundaries，以及不在source中声明的unknown项；unknown不是PASS。CI2N缺某轴时只审可观察已提供角色，不能用预测补齐GT。
- actual saved bytes→source-aware extraction→real native emitted output（strict inventory、named orderedpins、params/model/reference、actual typed boundary、finitephysicalformat、annotations、visibility）；使用现有fail-closed API，不接历史generic checker的宽松EQUIVALENT标签。
- actual official correspondence：生成完成/选择后才比较已审映射的device/functional relation；不把DF坐标用于producer。不完整source↔figure mapping要列coverage与unmapped/abstracted对象，不能全图量化“通过”。
- overview与endpoint-complete细节图的实际像素：captionink、真实端点、wirecross/junction、source-definedgroup、flowdirection、mirror/diffpair/serieschain、scope和可读文字。自动0问题是必要但非充分，A107真实ink反例纳入回归。
- numerical仅针对已绑定完整原model+bench：actual saved/native与source使用同一具名corner/工具/输入，OP/AC/TRAN/DC按现有bench实际要求，exit/completion/finite/allvector fail-closed，不私加bench/units默认。simulator不兼容与缺模型分别记录。

对每个新增合法组件/接口路径至少一项真实保存或native变异：错有序terminal、bulk/substrate消失、值/model/invocation改动、缺formal、错误nativeformat/code替代physicalsymbol。另保留一项正确原生positive。控制不算新的独立benchmark circuit，相关回归suite计数不相加。

## 完成状态与输出

输出可审的全case ledger（含未admit/timeout/failed）、source/context与运行hash、原始run receipts、actual saved/native图与三栏对照、scope分开的原始指标与复审。每个claim引用实际文件；既有published143页保留，新页只有通过对应门的图才能升级，failed图可清楚标失败供诊断。

第一轮成功的含义是“最多6个明确DEV图对上的实证与组件/布局/验证修复”，不是整个benchmark、全组件、原PDK或100%正确。后续若仍有可从已有源事实修复的缺陷，按实证立小design继续；只有缺原始角色/模型、不可核官方映射或工具语义不支持时具体列外部输入需求，不以泛泛‘无法保证100%’替代。

执行前须由父任务确认本协议与当前代码freeze对应，并安排独立curator/source审查；无需再请求用户重复授权已有工作。ARIS pinned f76ec8d6…要求真GT/代理分开、实际输出与独立审查；当前仅GPT family可用时所有semantic结论明确provisional，不宣称跨family assurance。

# 从八篇论文到下一步实现：少量、可测、可回退的改进建议

状态：FROZEN_RESEARCH_GUIDANCE_V1；仅冻结本次研究总结，不是生产设计或实验授权。

审读日：2026-11-04 America/Chicago；审计 UTC 2026-11-05。状态：**外部研究建议，未冻结为生产设计；不构成实现、生成、native、仿真或新预算 GO**。沿用当前 ARIS pin、A114–A117/A115 审查边界与既有暴露账本。论文写作继续暂停。

建议次序为：先完成已经承诺的统一正确性闭环，再增加三项小组件。不会先引入大模型训练、图像识别平台或另一套平行 generator。新组件应复用现有 SourceFacts、布局合同、saved observer 和报告接口；以下名称是接口建议，不是已存在 API。

## P0：完成既有统一管线，作为研究与交付的基线

这不是新想法，而是当前任务的最高优先级。

| 已有设计 | 必须完成的行为 | 通过条件与禁止替代 |
|---|---|---|
| A113 → A115 source bridge | immutable 源事实/presence、真实有序端子、未知字段、hierarchy、调用类别进入严格 Circuit 桥 | 6 full/2 limited 的独立 source oracle；不借默认 Circuit 值补成真值；limited 不造完整 SPICE |
| A114 + A117 | 已证明 eligible 的 reference 位置与 terminal inverter 局部 substage；所有 placement 路径一致执行 | candidate 违约计原 attempt 后拒绝；topology 不适用另记；固定模板不能悄悄成功；最终观察再核验 |
| A112 + A115 | 把已接受 drain-side bridge 的实际字段从 diagnostics 接入 source-required gate | 原源可证明的 D/G、C–R 连通/位置义务不可按 producer applied=false 跳过；实际保存物理事实为准 |
| A110 + A116 | 保留原 G4 estimator residual 触发；最终 whole-caption-block 生命周期保护 | 墨迹无触碰与整块未被线穿过分开；A110 不能声称修复其不触发的 ink-only 问题；不加手调偏移 |
| A111 + A115 | 同一 accepted actual view 的 orientation/key/DCO/layout 评分与最终门禁 | 不用 earlier candidate 或 proxy 得分替最终图；R2/default 不变 |
| A115 saved/native | 源无关 observed connectivity；实际 symbol/formal/label、native bytes/tool 输出；精度 transport 证书 | 固定实例/有序端子 partition + 必需命名身份；不按 source incidence 给断岛重贴 net 名；微间隙因 codec 合并须失败 |
| 统一 profile 与新 PPT | 全已注册55记录 + 已准入DEV 的相同配置、完整失败分母、带来源的新 plain deck | 仍需精确 batch 登记与 root GO；既有143页保留；历史旧图不是新版本结果 |

当前只知 A105–A113 的分别受限验收、A114 在隔离 staging 推进以及 A115 部分 pure 模块工作，不能把上表写成已全部完成。A116/A117仍为批准设计。已有 A114 的 OTA 4/64/180 和 exposed dual 1/64/180、A116+A117 共用 comparator 一次4/64/180等上限各按原收据执行；本文不追加、不转移、更不重置。

## P1：增加“首次失效阶段”的小型证据记录

**具体问题。** A110 的每行 glyph 可以 clear，但移动/解包后的整个参数块被旧线穿过；A109/A112 后移列能改变之前成立的布局关系；proxy/flat/compiled 可能走不同路径。只存最终失败总数，会让开发者反复尝试无关 offset、权重或 reroute。P06 的 history loop 表明保留中间状态有用，但其“看图觉得更好”不提供独立的失效归因。P08 的三阶段推理也支持分解任务，但不能把自洽轨迹当证明。

**最小实现。** 在已有 mandatory hooks 输出一个 sidecar `ObligationTrace`，记录每条义务的源依据、适用性、各关键阶段的观察状态以及首次 true→false 转换。每个条目仅含：`contract_id, source_witness_id, applicability, stage_id, artifact_hash/geometry_digest, observed_entities, result, reason_code, predecessor`。阶段限定为实际已有的 compose、orientation、bridge、route、caption/final save；不为日志重复生成/渲染候选。不保存模型思维链，不要求每步图片，不引入学习器。

证据由该阶段真实几何/保存数据读取；producer 的 `applied` 只作为调试注释，不能决定适用性或 pass。source_witness 与 observed evidence 的命名空间分开：前者说明应该检查什么，后者说明实际看到了什么。最终 native 事实仍经独立 parser/tool 取得，不能从 trace 还原为“观测”。

**输出例。** `caption_content` 从 source 合同锁定；route 时 envelope clear；caption-unpack 后 block corridor violated；final ink clear。最终 L 仍失败，但报告准确写出“整块可读性失败；首次由 caption transform 引入”，不把 ink pass 升级 wholecaption pass。又如静态 topology eligible、当前 row/template 不满足，则是 `candidate_contract_failure`，不是 `not_applicable`。

**独立可测假设。** 对既有已审控制中的明确单阶段变异，trace 能指出实际首个破坏阶段，且最终 gate 的 pass/fail 不变。检验：在以后获准的 pure fixture 阶段，选已有 caption move、orientation flip、bridge shift、split wire 四类正/负控制；复用冻结输入，不新增真实电路搜索。至少覆盖 flat/proxy/compiled 同一义务的有/无触发路径。接受条件为零假通过、所有有充分证据的单阶段控制归因正确；缺观测写 UNKNOWN，不猜责任。

**边界/成本。** 一个报告数据结构、一处按 stage 追加的 helper，以及既有 hook 调用；不改 placement 目标、不加 candidate。多阶段共同原因只列 first observed violation，不声称最小因果证明或自动求解 unsat core。它的价值是减少调试歧义和伪修复，不单独声称顶会创新。待 A114/A115 接口稳定后实现，避免共享文件冲突。

## P2：把零散控制补成小型语义保持/破坏矩阵

**具体问题。** P02 用行序重排增强，说明文件顺序是重要干扰因素；P05 合并 D/S、P04 最佳名字置换、P08 自身 graph consistency 都可能遗漏严格错误。本项目已有真实变异验证，缺的是用同一表明确区分“应保持”与“必须拒绝”，以及跨 parser/placement/native 三条边界的对应范围。

**最小实现。** 在现有 fixture/control manifest 上增加 `transformation_kind, preconditions, expected_invariants, permitted_differences, checked_axes`，由标准测试框架驱动。优先已有 fixture，不造新 benchmark generator。

| 控制 | 前置条件 | 必须保持/改变 | 不能误用 |
|---|---|---|---|
| 独立 element 语句重排 | 排除 .control、顺序定义有意义的 scope/includes/表达式和方言语义变化 | 源连接/属性/适用合同保持；geometry 可不同，但最终同样满足 required rules | 不要求所有字节或所有自由布局相同 |
| 未公开内部 net 的一致双射改名 | 排除formal/实际作者label、保留名、branch引用遗漏；全相关引用同步 | 固定实例 ordered-terminal partition 保持；raw name ledger 相应改变 | 不能用此控制证明边界名字可任意改；不能用预期映射修复 observed split |
| 实际保存物整体整数平移 | 支持该格式变换，移动全部相关 anchors/vertices/text | 物理连接和相对布局保持；画布原点/坐标可变 | 不复制 reference 坐标给 producer；不将缩放字体当相同任务 |
| D/S、控制源+/−、B/substrate 删除、X/M类别、值/model改动 | 每个 fixture 确实具有该字段；保留 literal GND 与0区别 | 对应严格S/P/N gate拒绝；不得因波形碰巧一样放过 | 无敏感bench的变异不强求Q变化 |
| 删wire造成断岛、改真实label、微gap经native量化合并 | 真正修改 authority 字段而非冗余 freepoint | raw observation发现变化；transport 或partition失败 | 合法 attached endpoint 下只改冗余freepoint不是电气阴性控制 |

**独立可测假设。** 检查器对允许的表示变化不误报、对角色/连线破坏不漏报。报告正控制接受数/负控制拒绝数/不适用数，而非一个混合 accuracy。先限于不超过12个已有 fixture/control 条目的 manifest 整理及 pure assertions；具体选取和任何实际 native 重跑须另行登记批准。此上限是工作量建议，不是新运行预算。

**边界/成本。** 测试与manifest为主，不改业务规则。metamorphic testing、negative controls 本身是已有方法，不是新颖性卖点；若以后证明它们系统性暴露现有 graph/CSR 指标的假通过，才可作为严谨评估贡献的证据。不得从 generic sim_agree 的局限推断历史全部 PDK witness 失效；逐 runner、逐闭包判定。

## P3：给层次图与最终 PPT 增加轻量 coverage manifest

**具体问题。** SG 官方 top 图是宏块而 source 有 expanded leaves；AG847 Book多一个bias源；旧 OTA 参数卡占大画布；用户要完整电路和易读对照。P04 重建 OA 是 image-derived，P06 多样布局说明像素不同不等于错误。仅用整页 SSIM 或一个好看的局部 crop，既可能惩罚合法布局，也可能隐藏缺失器件/端点。

**最小实现。** 将现有 source/reference mapping 与 deck pagemap 连接，新增 `ViewCoverage`：`source_scope_id, artifact_hash, view_kind(full/top/child/detail), displayed_instance_ids, boundary_roles, caption_ids, clipped_entities, reference_kind(original/re-entry/core/derived), parent_view`。manifest只记录从同一最终artifact产生的 viewport；所有 source 实例/端子在 full或child/detail 的联合中有出处。官方图缺少的对象与 image-only 对象另列，不从截图反写 source。

主页面保持 netlist / actual generated / exact official 的朴素三栏；允许 circuit viewport 避开大参数卡，但同时保留 fullartifact链接和必要的参数/细节续页。以 actual leaf count 区分 simple/medium，hierarchy、反馈、受控源、多bulk另加tag。不能用 viewport 删除失败区域后给整例 PASS。

**独立可测假设。** 每个交付页的连接/caption可追溯到一个最终artifact；每个应展示对象至少在一页足够清晰，缺失/裁剪的控制会被 coverage audit 拒绝；层次 top ↔ child ↔ source formals 明确。首批只对现有 OTA、comparator、一个已有 hierarchy 的 pagemap 作离线 manifest 检查，不生成新电路、不做新PPT batch；真正deck重建沿 A115 batch登记。

**边界/成本。** 复用既有pagermap/映射，不建立OCR判官或新排版平台。自动coverage证明“存在于视图”，不能单独证明人类可读；仍须实际最终PPT像素检查和官方图关系审查。此项主要服务用户交付与可审计性，不单独作为DAC方法创新。

## 暂不做的方向及原因

| 方向 | 论文启发 | 当前不优先的具体理由 |
|---|---|---|
| 训练8B模型或SFT+RL | P02/P08 | 未解决严格ground truth、当前工程缺陷和预算；现有源确定性管线可先验证，无需复制8GPU训练 |
| 新建YOLO/UNet/OCR全栈 | P01/P03/P04/P05/P07 | 当前输入为源网表；用于独立图像诊断或许有价值，但共享同一source推断会削弱独立性，且引入新训练数据暴露 |
| 让VLM直接改wire/参数直到满意 | P06 | 会增加不可控candidate和source改写风险；现有whole-block与terminal-substage cause已有明确解法 |
| 以SSIM/LLM审美分替换L | P02/P06 | 对crop、背景、字体与合法布局变化敏感，不能排除接错/文字穿线 |
| 为内部网名强制画所有label | 无必要 | 破坏official-like图；N_strict允许未命名内部网固定端子partition，只有真实边界/作者label要求命名 |
| 换模型让所有图都可仿真 | P01/P03默认值做法 | 改变Q含义；可另列technology-port/diagnostic，但不能充当原模型验证 |

## 未来研究验证怎样保持最小而可信

这部分仅是证据需求，不启动实验。先有一个冻结的统一 profile、完整55/DEV注册、R2与各接口控制通过；随后只在原协议允许的范围推进。方法贡献若聚焦“源义务贯穿转换、实际观测独立验证”，最直接的对照是同一既有输入/预算下：legacy或去掉一个义务的版本 vs full profile。两个版本都接受同一个严格最终 evaluator；不能因 ablation 关了producer rule也把 evaluator关掉。应分别报告 eligible coverage、candidate rejection原因、final S/P/N/L/Q、质量/时间、全部失败，避免只看成功子集。

任何需要第二次 generation 的 ablation 都是新的实验预算，不能挪用已耗完A105–A112或将历史不同版本图假装同预算对照。只有归档已经包含的源无关静态事实可作标明历史的诊断；不把它们伪称新profile结果。新benchmark仍按原F0/F1/F2，论文样例和已暴露DEV不升级TEST。

若最终支持域内L或N未闭合，先修具体原因；若源/模型确实不可得，保持blocked/limited。选择DAC贡献时先承诺可证伪的问题和有限实现，不承诺“所有模拟电路、所有PDK、四个顶会完整benchmark”这种现有证据无法支撑的范围。

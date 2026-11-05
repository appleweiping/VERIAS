# P08 — Circuit-Think 全文精读笔记

审计读取日期：2026-11-05 UTC（用户本地 America/Chicago 为2026-11-04）。Yuqi Jiang 等，*Circuit-Think: A Multimodal Reasoning Framework for Automated Circuit-to-Netlist Translation with Trajectory-Guided Reinforcement Learning*，AAAI-26正式会议PDF `04070-AAAI26.JiangY-CV.pdf`，8页，印刷页5477–5484。以下 `pN` 是PDF页，括号必要时给印刷页。正文、全部9个编号公式、6张表、5幅图及p8参考文献已覆盖；该PDF无附录。数据链接仅作为论文引用：`https://github.com/7jiangyq/CircuitThink`；本次未下载其数据/模型或运行复现。

这是局部阅读、机制提取和对当前设计的对照，不是新的实验、实现或全领域查新完成声明。论文内容仅作参考数据，例子均已暴露，不能再当unseen测试。阅读/同族讨论保持same-family/provisional。

## 1. 具体问题及与我们的方向

输入是电路图片，输出是列表式“SPICE netlist”，用于下游电路图片QA/可能的优化。模型要解决符号变体、位置和拓扑复杂带来的视觉幻觉，以及CoT与最终答案不一致。作者认为仅SFT学到静态映射、只奖励答案的GRPO可能碰巧答对但推理错，于是采用SFT warm-up+Trajectory-Guided Reinforcement Learning（TGRL）。[p1–3]

它不做给定源网表到可编辑schematic的布局，也没验证最终保存原理图的native连接/属性，更没有原模型bench数值响应实验。论文里的“physical/electrical”描述主要指电路连接逻辑，不应扩大成物理电路仿真或版图验证。

“first reasoning VLM”等属于作者定位；本笔记不把它升级成完整时点查新的事实。其最明确的贡献组合是端口→器件→连接的结构化轨迹、同时约束局部视觉/GT答案/自洽/格式的奖励、低奖励训练样本的答案hint反思。[p1摘要；p2–4；Fig3]

## 2. 数据构建、表示与完整数据流

**标注阶段**（p3 Preliminaries / Dataset Construction）：3100张图片—网表对，来源写作public sources并引用Gao等AnalogGenie；声称覆盖analog/digital/mixed-signal与不同复杂度。先标设备、训练YOLO11自动检测bbox，再由人类专家依据电气原则建立正确连接并生成网表，标准JSON含三个推理步骤。YOLO11在文中是标注流程；不能假定推理时必定另跑YOLO前端，Fig3实际推理主体是VLM。

**训练/推理表示**（p2 Fig2；p3 Fig3；p4 Fig4）：

- Port/Device字段都是 `name (type) [[bbox]]`，含身份/类型/坐标。
- Connection为 `node<ID>: [device_name.port, ...]` 的等电位组。Fig4例为node1=[VDD,M2.S]、node2=[M2.G,Vb]、node3=[M2.D,Vout,M1.D]、node4=[M1.G,Vin]、node5=[M1.S,GND]。
- `<think>`中含`<Port>、<Device>、<Connection>`；`<answer>`内是每行一个list式网表，例如 `[M1 node4 node3 node5 NMOS]`、`[VDD node1 0]`。示例是三端MOS的G/D/S式排列，不是原生SPICE M卡D/G/S/B+model的直接证明；图中外部port也作为特殊list行。
- 同一电路可以有多个布局，匿名node编号可重命名；以端口/器件关系和graph adjacency比较连接。图中“SPICE”统一表示省去了大量完整原始电路字段：未展示B、原始模型定义/参数存在性/全层次等。

**Stage1**：从Qwen2.5-VL-7B做2个epoch全参数SFT，1000个训练子集有CoT，得initial policy。[p3 Fig3；p5 Implementation Details / Datasets]

**Stage2**：在2500个训练对上TGRL；old policy对query采样一组候选，计算stepwise reasoning、netlist accuracy、reasoning-answer graph consistency、format四项奖励；低奖励样本加入GT answer hint促使更好轨迹，调整reward；相对组内优势和clip policy objective更新policy，KL参考model约束偏移。[p3 Fig3；p4–5 Eqs1–9]

**推理输出**：VLM从图给出上述结构化轨迹与网表；下游QA实验把 *Circuit-Think预测网表* 加入原图输入给各大模型。论文未说测试时可拿GT answer hint，不能把training reflection写成test oracle advantage。[p5–7；Table3脚注]

## 3. 奖励、公式和训练机制逐项

### 3.1 逐步推理与门控（Eq1，p4）

`State_t = g(Σ_{i=1}^{t−1} State_i)`；`R_think(t)=f_think(t)(State_t)`当上一阶段奖励`>τ1`，否则（原式写`<τ1`）为0。τ1随训练从0.5升到0.8；作者意图是前步错误时不给后步奖励，避免错误轨迹继续获利。原式对恰等于阈值没有分支、初始状态/初步奖励未定义，完整schedule也没给，不应据简式实现时自行填缺后声称忠实复现。

端口/器件阶段：语义name(type)匹配0.5分，归一化bbox mIoU≥0.5再得0.5分；连接阶段把组内device.port当list，长度及元素对齐匹配得1分，各步0–1。[p4 Stepwise Reasoning Reward]

### 3.2 四项总奖（Eq2，p4）

`R_total=0.2 R_think+0.4 R_answer+0.2 R_logic+0.2 R_format`。

论文描述了三个推理步，但未明确给R_think汇总三个step reward的精确代码；图5画Circuit-Think Avg，仅可记作训练图中的平均，不能替其填完实现规格。

### 3.3 答案与GT的连接集合匹配（Eq3，p4）

把最终list网表规范化为连接集合C；`R_answer=2|C_gt∩C_pred|/(|C_gt|+|C_pred|)`。这是Dice/F1式set overlap，**不是Jaccard**。文章评测部分又把Answer Accuracy称为Jaccard（p5–6），两者须分别引用；不能将奖励值直接认成Table2的指标或whole-circuit exact match。

图3举R1/R2/M4转换到node-set，图中文字把node2和node5都写成M4.D，而list本来是M4 node4 node2 node5；疑似示意图role标注错误。这个矛盾只证明图文需核对，不能推定release代码有同样bug、也不能作为我们的source pin schema。[p3 Fig3，已看PDF]

### 3.4 推理与答案的一致性（Eq4，p5）

用DFS提取推理connection graph G和答案graph Ghat，以相同节点类型/连接模式消除node编号差别，再比边重合。印刷式为：

`R_logic = [Σ_i^n Σ_j^m I(G_ei=Ghat_ej)] / [Σ_i^n Σ_j^m (I(equal)+I(not equal))]`。

若按原式字面遍历所有边对，每对恰一项为1，分母nm；对含k条互异边的完全相同图，匹配数k，得1/k，**不等于常规Jaccard或一般期望的perfect=1**。p5–6评测描述“Jaccard similarity”、p6 Fig5逻辑reward接近0.86，与这个字面式需解释对应关系。应记录为印刷公式/文字或匹配域未充分交代，不能静默修成union分母，也不能未审代码就断言训练代码错误。

更根本的边界：R_logic比较的是 **同一模型输出的推理与答案**。两者可以共同连接错误且高度自洽；它没有读取实际保存文件，没有独立native工具，也不等同GT。必须与R_answer区分，更不能代替source→saved→native的独立强验证。[p4–5]

### 3.5 格式（Eq5，p5）

R_format正确为1，否则0。要求think/answer包裹并有port/device/connection标签。正文这一段标签用小写、图3/4用大写，是否case-insensitive未说明；本地笔记不为作者指定parser策略。严格格式提升的是可解析与轨迹约束，不单凭标签证明真实连线。[p3–5]

### 3.6 训练中的反思（Eq6，p5）

若R_total>τ2则不变；低分时：`Rhat_total = R_total + λ_ref max(0,R_total,hint−R_total)/(1−R_total+ε)`，λ_ref=0.6、τ2=0.7、ε=1e−6。

文中前句说“all reward values”低于阈值才触发，式子则按单个R_total分支；组内或样本级精确触发未交代。文字还说无正向改善时会引入relative penalty，但式中max(0,Δ)至多不给额外bonus，**不会显式减分**。不能把文字罚项补进公式。GT hint只在训练数据/已知答案调试语境成立，不能用于未见评测或把已看GT的重试算首遍泛化。

### 3.7 整体优化（Eq7–9，p5）

对old policy采样N个输出；最大化组平均clipped objective减`β D_KL(πθ||πref)`：

`L_i=min(ratio_i A_i, clip(ratio_i,1−ε,1+ε) A_i)`；`A_i=(Rhat_i−group_mean)/group_std`。

本质是group-relative PPO/GRPO式优化中换入电路轨迹/反思后的reward；并未提出从电气native验证器反传或符号求解保证。clip ε、KL β与Eq2的β/稳定ε重名，具体值未给；std=0处理未给。不能把公式写成完整可复现实验配置。

## 4. 数据split、训练配置与泛化范围

[p5 Experiments / Experimental Settings]

- 自建3100=2500 train+600 test；SFT仅1000个train子集，TGRL全部2500。
- 基座Qwen2.5-VL-7B；2epoch full-parameter SFT+200 TGRL steps；batch size16，文中另写每training step 8 samples；initial LR1e−6，weight decay0.01；8张NVIDIA A100。8 samples是否对应每prompt group及batch/token/accumulation细节未完全说明。
- 答案测试在自建600及AMSNet；下游QA在AMSBench。文中未给AMSNet评测样本数/筛选规则，未明确跨自建/AMSNet/AMSBench的原始源图、同拓扑和书籍级去重，没有family/复杂度holdout或多seed置信区间。
- 作者说public sources并引用AnalogGenie，但这不是本次独立查证其每个case源版权/模型闭包或训练集独立性。不能把自建test/外部数据自动说成严格未见来源泛化；也没有证据可直接断言泄漏。
- Fig1右上难度示意以device count标1、2、3、4、…13、14，没有可读取的全部精确计数，不能凭画图重建3100的每桶样本量或推定最大器件数14。
- 当前项目四来源/八已admitted DEV及本文Fig1/2/3/4示例均属可见材料，不可升级unseen TEST；本次不触碰新corpus或reserve。

## 5. 真实表格、图与消融

以下值按PDF表格逐项记录，单位为表内百分数。论文的“Accuracy”有set-similarity定义，**不是600个电路中完全正确电路的比例**。[p5–6 Evaluation Metrics]

### Table1：不同调优方法（p5 /5481）

| 方法 | 50steps |100|150|200（括号原表相对SFT200） |
|---|---:|---:|---:|---:|
| SFT |37.13|36.85|36.01|34.78 (+0.00%)|
| DPO |35.30|36.72|39.58|42.15 (+21.19%)|
| PPO |35.16|37.14|38.63|40.09 (+15.27%)|
| GRPO |35.94|37.02|38.81|40.23 (+15.67%)|
| TGRL |38.73|47.51|54.36|60.17 (+73.00%)|

TGRL200−SFT200=25.39百分点、−GRPO200=19.94百分点；Table1括号73.00%是相对34.78的相对提升，而正文常把差值写百分比，引用时要分清。

### Table2：模型比较（p6 /5482）

| 模型 | 参数（原表） | Thinking | Our dataset | AMSNet |
|---|---|---|---:|---:|
| GPT-4o |200B|×|39.08|53.83|
| Qwen2.5-VL |72B|×|35.05|47.15|
| QVQ-Preview |72B|✓|43.41|25.40|
| Deepseek-V2 |27B|✓|33.56|33.75|
| GLM-4.1V |9B|✓|31.92|38.44|
| Qwen2.5-VL |7B|×|37.13|25.04|
| AMSNet |—|×|27.14|—|
| Auto-SPICE |—|×|29.48|58.90|
| Circuit-Think |7B|✓|73.27|69.32|

脚注说AMSNet数据由AMSNet构建故其自身理论100%，所以该行AMSNet列是“—”，不是实测100%；AMSNet用YOLOv8+预设规则生成pseudocode，Auto-SPICE用YOLOv8注图+GPT-4o。GPT-4o 200B等参数只是原表记载，不是本次查证的闭源模型大小。正文p6称GPT-4o有reasoning capabilities，但Thinking列为×，引用以表列为准并不替作者统一。

73.27−39.08=34.19、69.32−53.83=15.49；相对Auto-SPICE分别43.79和10.42 **百分点**。这不是相对百分比，也不是严格native pass数。Table1同样声称200步TGRL在our dataset为60.17，而Table2及全部full消融为73.27，论文未交代二者配置/评价子集/阶段差异；不能挑最大值当已澄清的单一复现结果。

### Table3：给QA模型加入预测网表（p7 /5483）

列序：Element Classification / Connection Identification / Connection Judgment / Function / Total Counting / Type-wise Counting。

| 模型/输入 | EC | CI | CJ | Function | Total |Type-wise|
|---|---:|---:|---:|---:|---:|---:|
| GPT-4o Image |87.01|64.36|70.78|81.50|57.73|56.49|
| GPT-4o +Netlist |94.33|68.70|77.78|92.86|59.51|75.93|
| Gemini-2.5-pro Image |92.99|67.09|79.17|91.72|58.59|76.13|
| Gemini-2.5-pro +Netlist |93.80|78.06|87.18|93.50|54.35|78.95|
| Claude-4-Sonnet Image |91.67|61.80|64.67|78.89|52.72|71.32|
| Claude-4-Sonnet +Netlist |93.75|67.45|73.05|89.80|59.30|79.03|
| Qwen2.5-VL-72B Image |86.49|57.38|74.83|81.58|33.77|54.33|
| Qwen2.5-VL-72B +Netlist |88.86|66.58|78.57|89.00|47.73|67.12|

Gemini CI提升10.97、Qwen CI9.20百分点；GPT-4o typewise提升19.44百分点，是贡献段19.44的可见来源。不是所有模型/所有任务平均提高19.44；Gemini Total Counting反而58.59→54.35，下降4.24。Netlist在此来自Circuit-Think预测，不是GT提示。QA收益是下游辅助证据，不能反推生成网表完全电气正确。

### Tables4–6：消融（p7 /5483）

| Table4格式约束 | Answer | Logic |
|---|---:|---:|
| w/o |39.21|—|
| Soft（think+answer）|52.69|65.83|
| Strict（再约束port/device/connection）|73.27|85.76|

| Table5 Port / Device / Connection奖励 |Answer|Logic|
|---|---:|---:|
|×/×/×|45.76|41.45|
|✓/×/×|45.93|59.39|
|✓/✓/×|48.13|63.82|
|✓/✓/✓|73.27|85.76|

| Table6独立去除操作 |Answer|Logic|
|---|---:|---:|
| Full |73.27|85.76|
| w/o port/device type |47.13|59.21|
| w/o port/device bbox |49.91|63.92|
| w/o Step-by-Step |35.38|—|
| w/o R_logic |63.25|—|
| w/o Reflective Learning |65.76|70.10|

从表看：仅端口/器件奖励对Answer小幅改善，加入Connection才有48.13→73.27的25.14百分点跳升；type/bbox对轨迹均重要；反思的额外Answer7.51、Logic15.66百分点；去logic损失Answer10.02。消融是作者现有训练配置下的实测关联，不给我们正向布局任务同等收益保证。各消融均无seed/方差和额外训练预算/采样开销对齐的完整细节，不能推统计显著。

Fig5（p6）已看四个实际曲线panel：port/device阶段reward最高且更早上升、connection较慢；完整模型在answer/logic曲线高于无reflection；两者format最终都接近/达到1，故格式掌握不足以解释全部差距。图没有逐步原始点表，不报肉眼猜的精确score/误差条；该图是batch训练reward，不是独立holdout泛化轨迹。

## 6. 论文内可追溯问题与外推限制

1. Eq3奖励Dice/F1、评测文字Jaccard；要区分，不能合并成一种“accuracy”。
2. Eq4全边对的字面比值与Jaccard不等，需要release/实现解释；不擅自修改公式或判实现错。
3. Eq6文字有relative penalty，公式只有非负bonus；触发组/样本口径未完全明。
4. Table1 TGRL60.17 vs Table2/消融73.27未解释；两者都保存，不能消失其中一个。
5. Fig3两端M4.D、Fig1右侧示例Device M2(PMOS)但answer行写M2 … NMOS（p2），是图内可见矛盾；仅指出示意不可靠，不由它们推出实验整体无效。
6. 基准prompt、sampling、token预算、成本/延迟、多seed以及source/topology去重未充分报告；外部AMSNet大小未给。强泛化是作者主张，其精确强度受这些报告范围限制。
7. p1相关工作把Zhang等2022“AMS-net”用于电路CV引用，p8参考文献实际题为image compressive sensing；Chen2024是LLM accelerator、Jin2025是lithography。若将这些当电路识别前作需另核对，不能直接复用这段引用链。这不影响直接读取的主表数字，但影响其related-work归属可信度。
8. 没有hierarchy、source-field presence、full-model/bench、native extraction、实际saved artifact、negative electrical mutations或仿真波形验证。所谓logic85.76是模型内部两种表示相似，不是独立电气通过率。

## 7. 能迁移到Netlist2Schematic的具体组件与已有重叠

项目对照是当前AGENTS、SPEC/BUILD_NOTE以及A115全设计。55个reference、六full/两limited DEV依然有不同source/native/Q范围；A113是source-only接受，A115尚是架构冻结，不能把计划写成实现。

**可迁移的机制想法**（未实现、未授权跑实验）：

- **可检查的中间决策，而非自由CoT**：把source事实/静态stage proof、约束布局关系、候选实际几何、保存后observed terminal classes作为结构化状态。价值在于每一步有外部可比较对象和错误位置；不需要照搬VLM/RL，更不需要保存或评价自由自然语言推理。项目已有A113/A115 SourceFacts/LayoutContract/observer边界，单有结构化轨迹不构成新颖性。[p4；A115 §§2–5]
- **前置失败不由后置高分赎回**：从Eq1借用依赖门槛概念，先source schema/presence/有序角色，再候选geometry，再actual saved，再native；source信息不足时下层是blocked/not_applicable，不能给0后平均成总体高分。A115已写强制合同和分轴，这里是对设计合理性的相关机制，不是新增代码效果。
- **多粒度诊断**：借type/bbox/connection分奖的归因方法，把symbol/port transformation、短接/断线、functional-stage relation、caption ink分别记录。电气hard gate不能改成0.2/0.4软加权；面积/线长/外观的soft score只在所有必需电气/布局合同过关后排序。[p4–7；A115 §§4–7]
- **一致性三角应有独立角**：论文只有reasoning↔answer，正向生成应比较原始SourceFacts→独立实际saved观察、saved→真实native、source→native。至少observer/native不能借expected incidence补岛/改名。A115 §5已要求固定device/ordered-role partition、源字段存在性、必需label身份及独立观察，这比内部图自洽更强，但仍是待集成设计，不能说已经完成。
- **把自洽当辅助排错，不作真值**：planner意图和serializer结果一致可发现管线分歧；二者都错时还需独立source/geometry/native证据。即使未来加模型生成或评分器，也不能用模型同意模型替native oracle。
- **训练期有答案的修复只算开发证据**：paper reflection提示先正确网表再补推理，类似已暴露失败的原因分析；可以帮助设计纯source rule或离线训练的反例，但所有看过GT/official图后修复的case必须归DEV。不能在新benchmark用GT给下一次生成加hint，也不能将修复后结果标未见首遍。[p5；当前GENERALITY原则]
- **消融单位应对准可解释组件**：未来如果授权验证，应对“静态source eligibility”“actual glyph role gate”“final caption block gate”等已有确定机制分别保留失败证据；无需为了凑RL四项奖另训练一个奖励网络。本文表格提示真正连接约束比仅格式重要，但不会自动提供我们布局增益数字。

## 8. 新颖性重叠与DAC实用判断

| 候选说法 | 本文已做的邻近部分 | 本项目可辩护的不同点/待证 |
|---|---|---|
| 多阶段端口/器件/连接推理 | 明确已做，并有reward ablations | 正向生成的阶段合同可利用此思路；“多阶段”单独不能当新贡献 |
| 图/集合保证电气 | 已做GT overlap和内部graph consistency，仍为软相似度 | 固定身份ordered-role partition+独立actual saved/native+presence是不同验证对象；须真实完成及mutations证明 |
| self-reflection/verification loop | 训练时GT hint与reward修正已做 | 有界失败诊断可借鉴；“带反思的电路agent”宽泛说法重叠大 |
| 电气约束+可读布局共优化 | 未做正向schematic布局与actual-file观察 | 本项目严格源保持与可读性分轴有空间；但现有A115设计自身不能当已实现结果 |
| 泛化 | 600自建test、AMSNet及AMSBench QA | 四个权威来源需统一冻结配置、明确source能力与原始Q缺失、已暴露与reserve隔离；不可把本文图例或现有8 DEV称新blind |

对DAC目标的实际帮助是给出一个清楚参照：**不能把模型推理自洽或一个连续相似度写成电气正确**，也不能只卖“graph+reasoning+feedback”。可研究的差异是源字段和物理端口角色严格保持的正向生成，最终保存文件经独立观察/真实native后仍一致，并把reference-layout/可读性与原模型数值验证分开。这个差异是可检验研究方向；仍要靠当前hold结束后合法冻结的共同配置、已注册有限预算和新泛化证据支撑。本次不提出实施GO，不重开先前候选，不碰写作或新benchmark。

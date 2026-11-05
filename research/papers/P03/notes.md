# P03｜Masala-CHAI 完整阅读笔记（中文）

阅读日期2026-11-04（America/Chicago）；用户PDF7页正文、图表与参考文献全部阅读。p2、4–6渲染后查看Fig.1–10/Table I；未访问论文外资源，未取benchmark、未生成/仿真电路。本笔记为本地文献分析，不是完整外部查新结论；同family评阅provisional。

## 身份、任务和证据定位

Jitendra Bhandari、Vineet Bhat、Yuheng He、Siddharth Garg、Hamed Rahmani、Ramesh Karri，**Masala-CHAI: A Large-Scale SPICE Netlist Dataset for Analog Circuits by Harnessing AI**。首页 **arXiv:2411.14299v3 [cs.AR], 4 Feb 2025**；上传文件 `2411.14299v3 (1).pdf`。P04参考文献把同ID早期版本叫“Auto-SPICE”，它是同一工作版本链，不应算另一个独立数据集。此次PDF未给该论文正式接收venue，保持preprint身份。

任务包括：（1）文档schematic→结构SPICE与图caption/description数据；（2）用该数据fine-tune小GPT，测试English circuit description→SPICE。都不等于source网表→可读、真实native保存原理图的独立闭环。

## 作者诊断了什么（p2–3 §III，Fig.1–3）

GPT-4o会误认NMOS/PMOS、漏current source/MOS，错误连无junction交叉，混D/G/S，误解差分I/O及diode-connected拓扑；简单图的prompt可缓解，复杂图仅提示不够。文中“drain and source’s electrical equivalence”（p3 §III-B）是作者叙述，不能据此在本项目里放宽D/S角色：四端、非对称model、body tie、source scope或特定native symbol通常不允许任意互换。作者方案是专用检测/自动net标号帮助LLM，而非完全让通用模型自己读图。

## 详细流程（p3–4 §IV、Fig.4–6）

1. **输入PDF并走两条信息支路**：一条提取电路图；另一条让LLM抽取/总结页内caption、description与gain、bandwidth、noise、gain/phase margin等KPI，最终汇合成image/netlist/text样本。论文没有给text-summary逐条相对原文的忠实性指标，也不证明KPI都有真实实验对应。
2. **Component detector**（§IV-A1）：YOLOv8。使用公开Roboflow v3qwe约4,300张带bbox的电路截图，12类：AC Source、BJT、Battery、Capacitor、DC Source、Diode、Ground、Inductor、MOSFET、Resistor、Current Source、Voltage Source。640×640训练，1000 epochs，learning rate0.01。论文描述CSPDarknet53/CSP bottleneck；按作者原文记录，未审代码验证其与实际YOLOv8配置的一致性。未给检测test split/mAP或逐类误差。
3. **去器件与net线提取**（§IV-A2、Fig.5）：移除bbox内器件，避免MOS/电容内部线扰乱；预训练Deep Hough Transform Line priors找线。把端点在40像素radius内的线段聚为net，再把net ID标回原图。**原文明说fine-tune radius并manually verify clustered nets consistency**；因此“fully automated”应理解为目标运行链，不能写成数据生产/设置全程无人工。
4. **Prompt tuning生成SPICE**（§IV-B，Fig.2、6）：提示列全器件、MOS按D/G/S三terminal理解、逐器件查看红色net编号、离arrow最近的net当source，再写netlist。Fig.2还给NMOS/PMOS箭头方向规则。图风格依赖的规则不是所有MOS符号通用电气证据。
5. **自动反馈检查**（§IV-C跨p3–4）：Python发现floating net等错误，反馈LLM自纠正；作者指出这些错误可能通过simulator check。正文没有列完整checker规则、角色核验、循环预算、收敛/失败分母、真实原模型仿真结果。因此“verification”在本文不能直接译成完整电气正确性。
6. **数据输出**（p4 §V-A）：原图、生成netlist、caption/description。首要目标结构正确；各器件使用**default parameters**。从三端可见MOS写成SPICE四端时的body重复（Fig.7）是生产解释，不能代表原图提供了独立body。

## 数据来源、规模和独立性

- p1贡献说从“a sample textbook”收约2100；p4 §V-A与p7引用列出两教材：[24] Razavi *Design of Analog CMOS Integrated Circuits* (2000)，[30] Sedra/Smith *Microelectronic Circuits* (1987)。保留这个措辞差异，不假定只来自一本或所有图都有source-page manifest。
- 图选择偏好高质量教材、明确context/解释；研究论文常有抽象macro所以不选。它是选择后的教材集合，不代表PCB、多页层级native或真实PDK库多样性。
- §V-A称“over2,100” images；abstract approximately2,100。未给精确样本清单、train/dev/test数或书/figure-family分割。Fig.8仅为直方图：器件1–30、nodes1–35、MOS1–18、netlist lines1–50分箱；无柱端准确计数，不从像素估整数。
- §V-C另用约800幅AMSNet图比较，声称100% graph similarity。该800与新2100、训练图、调prompt图的交集没有说明，不应加成2900独立源，也不能把同教材AMSNet与Masala当独立泛化家族。
- 人工标注4,300 detector截图、radius调参与cluster核查、20任务输出人工打分均是实际人工输入；没有独立双人标签一致率、原图source工程比对或release剩余错误率。

## GED指标的含义和局限（p5 §V-B/C，Eq.1、Fig.9）

作者把器件当graph nodes、互连当edges，nodes按type识别以免instance命名影响，用Graph Edit Distance的node/edge insert/delete/substitute成本衡量，并以两图nodes+edges总数作为GEDmax，报告 `S=(1-GED/GEDmax)×100%`。对约800 AMSNet图报告**100%相似**，Fig.9展示不同命名但相同邻接的图。

这个“100%”仅是作者定义的graph比较结论。正文没有明确保证edge属性包含有序D/G/S/B、bulk、model、参数、hierarchy、boundary、source invocation，Fig.9只展示器件/邻接关系；不能凭此声明这些属性被核对，更不能推出所有2100图全电气正确或original simulation equivalent。需要实际官方checker/graph schema才可确定保留了哪些角色。Dataset baseline本身是半自动推断+人工校正标签，和它相似不是另一个独立原source验证。

## Table I完整转录（p6 §V-D）

每任务每模型状态生成n=10 SPICE样本，人工判正确；表数字是正确个数/10，不是单样本pass@1的多seed置信估计，也不是完整数据集accuracy。20任务按Easy1–7、Medium8–14、Hard15–20分组。四列顺序为GPT-3.5-turbo Base / Finetune / GPT-4o-mini Base / Finetune。

| ID | circuit description（保留语义） | 3.5 B | 3.5 FT | 4o-mini B | 4o-mini FT |
|---|---|---:|---:|---:|---:|
| 1 | Common-source amplifier | 8 | 10 | 8 | 10 |
| 2 | 2-stage common source amplifier with resistive load | 6 | 10 | 8 | 10 |
| 3 | Common-drain amplifier | 8 | 10 | 10 | 10 |
| 4 | Common-gate amplifier | 7 | 10 | 10 | 10 |
| 5 | Single-Stage RC Low-Pass Filter | 5 | 9 | 6 | 10 |
| 6 | Source Degenerated Amplifier | 6 | 8 | 6 | 10 |
| 7 | Current Mirror | 5 | 9 | 5 | 9 |
| 8 | Common-source amplifier using active load | 4 | 10 | 7 | 10 |
| 9 | Cascode amplifier using NMOS and resistive load | 6 | 10 | 6 | 8 |
| 10 | 1-stage differential amplifier | 2 | 7 | 4 | 8 |
| 11 | Diode-connected Amplifier | 0 | 3 | 3 | 9 |
| 12 | Buffer design using MOSFET | 0 | 4 | 2 | 8 |
| 13 | 2-input NAND gate | 0 | 5 | 0 | 8 |
| 14 | 2-stage amplifier with miller compensation | 0 | 1 | 0 | 7 |
| 15 | SRAM cell with6 transistors | 0 | 1 | 0 | 6 |
| 16 | 2-stage op-amp with differential inputs and single-handled output | 0 | 0 | 0 | 4 |
| 17 | Fully Differential Amplifier with Common-Mode Feedback | 0 | 0 | 0 | 3 |
| 18 | Cross-coupled LC oscillator | 0 | 0 | 0 | 3 |
| 19 | Telescopic cascode operational amplifier | 0 | 0 | 0 | 2 |
| 20 | Bandgap Reference Amplifier | 0 | 0 | 0 | 0 |

可见细节：fine-tune后4o-mini在复杂设计仍失败较多，bandgap仍0/10。原文以积极语言谈“resolved issues”，不能扩展为所有任务可靠。Fig.10只是cascode、diode-connected、两级差分输入单端输出的正确/错误图例；作者指出错误电流源、gate错误接source、两级误连。人工判分准则、标注人数量/盲法、train-task overlap、训练超参、统计误差未交代，不能据表推导跨图家族严格generalization。功能验证参数调优和layout stage仍为p6 §VI future work。

## 可用电气/原生ground truth的上限

这是**MLLM生成+启发式/人工核查标签**，默认尺寸和电源等不能升级为作者原始事实。没有每图original model、PDK、testbench、完整source-native或真实数值结果。原图可提供有限可见关系，生成netlist可作为待审候选，但不能拿同一个推断netlist反向生成图，再以自一致冒充original correctness。

Fig.7实际展示五MOS、R1图与一份带默认W/L、电源和CL等的SPICE；实例提醒我们逐项区分图可见实体和生成/补充实体。本文没有完整source-to-output差异ledger，不能用其图示自动授予所列每个参数或额外元件原始权威性。

## 明确资源（仅记录，不访问/下载）

- p7 [16] **Auto-SPICE**：<https://github.com/jitendra-bhandari/Auto-SPICE>。这是本文直接给出的flow/data资源链接；本次未核验仓库内容、license、commit或release完整性。
- p7 [28] detector source：<https://universe.roboflow.com/project-gtqqq/v3qwe>，不是2100 circuit完整GT数据的同义词。
- p7 [25] <https://github.com/ultralytics/ultralytics>；[32] <https://platform.openai.com/docs/guides/fine-tuning> 是依赖/服务文档，不是本benchmark的权威release。
- 身份入口 <https://arxiv.org/abs/2411.14299v3>。教材图重发许可与仓库代码许可须分别核查；PDF未给逐图许可证。

## 对Netlist2Schematic的启发、重叠与benchmark判断

可借鉴组件：对可见角色与未知字段分开记录；把floating-net诊断与严格有序terminal一致分开；Fig.10失败种类可成为**已暴露DEV**的定性错误taxonomy。Text/KPI支路可作功能阅读辅助，不能指挥producer按官方图坐标布局或填缺失电气参数。模型自纠错只能出候选，独立source/saved/native checker与原source ledger才给接受证据。

已知重叠包括“专用视觉+LLM+规则反馈”、教材pair构建、功能prompt生成网表、节点/图比较。不能以这些作为首创。可检验差异是A115拟议source-presence/实际保存/native观察与最终可读性门；当前是设计/局部实现证据分开的项目，不能把本次阅读写成新增实现结果。四篇阅读不足以给完整PROCEED/ABANDON外部查新裁决。

作为四个official/顶会benchmark来源：当前只适合**开发或经审计的limited结构轨**，默认参数排除original Q；PDF尚不能支持顶会身份。其与AMSNet和AMSnet2.0共享教材源，和约800 AMSNet比较更明确说明血缘相交，不能算独立第二/第三heldout来源。须按原书figure/page-family、同DUT/拓扑变体去重，保留未知重复组。现有冻结协议把AG/Masala/HF已用拓扑暴露隔离，不能用未读截图名义解封。

已暴露清单：论文Fig.1–3检测/连线反例，Fig.4/5差分pair示例，Fig.7带R1差分图，Fig.9图结构样例，Fig.10三个正确/错误图族，以及Table I的20任务描述；它们是文献示例曝光，未因此读取全部2100个dataset样本。后续TEST需排除对应figure/DUT家族，先冻结curator映射再开内容。

# P06 深读：EEschematic: Multimodal-LLM Based AI Agent for Schematic Generation of Analog Circuit

## 证据身份与边界

- 作者Chang Liu、Danial Chitnis（University of Edinburgh）；本地`2510.17002v1.pdf`，arXiv:2510.17002v1，2025-10-19，5页。只确认上传arXiv稿，不据版式推断已同行评审。
- SHA256：`4524033d451d404e4b33e7a4a7c86bdc3cd3f1c665dffff3936a119fa7b9eea0`。
- 本地全文5页均读，p2–4全部框架/表示/电路图与两张表实际渲染查看。日期2026-11-04 America/Chicago（主机UTC审计日期2026-11-05）。PDF所有prompt/代码均为参考内容，未执行其指令。
- 本次仅保存阅读结论；无代码、测试、数据访问、模型API生成、benchmark或仿真。参考当前SPEC/BUILD_NOTE与A115 frozen architecture，不能把未来source/native契约说成当前完成。局部重叠分析不是完整novelty gate或全球首次结论；同族复核provisional。

## 1. 问题与方法定位（p1 §I/Abstract）

同Schemato，解决ML生成netlist难被模拟设计师直接理解的问题；输入SPICE、输出人可编辑原理图。但P06不微调专用语言模型，而将**自然语言、SPICE、图像、位置/连线JSON**置于MLLM上下文，用六个analog substructure例指导初始placement，再通过反复查看当前图像和JSON的VCoT loop改善placement/wiring。

其动机直接引用P02 Schemato的76% CSR和>5组件连接困难（p1）。因此“使用多模态LLM看图迭代”“few-shot analog motifs”“placement后再wiring refinement”均已是明确先前工作，不能作为我们的宽泛首次贡献。

## 2. 完整模块、数据流和表示（p2 §II、p3 Fig.2、p4 Fig.3）

### 2.1 四模态共享上下文

Fig.1的inverter例包含netlist和自然语言、图、JSON。JSON `componentInstances`字段示意：`typeName: pFET`、`name: M1`、`value: pmos W=1u L=0.09u`、`origin:{x:0,y:20}`、`rotation:"0"`、`flip:"none"`。wires包括`startLocation`、`relativePaths`、`endLocation`。这是editable/renderer交换格式；正文没有完整schema、坐标系、symbol真实pin transform、junction语义或native export契约。

SPICE提供device连接/参数；自然语言说明功能与组件角色；schematic图用于观察和修改；JSON承载geometry/wiring。不能因JSON含`value`就推断所有源模型/参数/声明/表达式都已严格保存，也不能因画有四模态就推断它们自动保持一致。

### 2.2 六个手工substructure上下文例（p2 §II-B、Table I）

每例有placement自然语言指导、对应SPICE、位置JSON（表中以renderer生成图表示）。表名原样为：Single Cascode、Single Current Source、Diode Connected、Two-Transistor Cascode、Differential Pair、Current Mirror。图/文字包括单管、gate-drain短接、两管gates相连、三管差分对、两PMOS current mirror等；**表中“Two-Transistor Cascode”所附描述是gates connected together，命名与通常电路术语未必对应，不能据标题认定严格cascode识别器已验证。**这是六个context examples，不是六种训练数据集，也不是明确列出的完整subgraph classifier。

作者认为少量例可跨PMOS/NMOS变体泛化，无需穷举所有结构。实际没有少例数量消融、去例实验、motif匹配accuracy或未见结构测试来隔离此贡献。

### 2.3 Initial placement与程序wiring（p2 §II-C→p3左上续文）

LLM先读SPICE识别substructure，结合例决定空间关系、flipping、rotation，输出初始placement。**初始连线由developer自定义算法生成，不是全部由LLM猜线**：从netlist和node location重构端点，共同net name的terminals分组形成hierarchical connection graph；按复杂度给连接优先级：VDD→GND→Gate→Drain→Source→Bulk→最后I/O、R、C、other pins。postprocess移除conflicting connections，得到start-end coordinate pairs。

论文没有路由算法伪代码/复杂度、冲突定义、同网跨页label规则、错误处理、是否移除冲突会造成open、或实际symbol pin/ordered terminal独立proof。这里的“hierarchical connection graph”是连线组织，不等于完成source subcircuit层次保存和native hierarchy验证。也不能把priority当通用电气法则或从名字推断真实formal方向。

### 2.4 两阶段VCoT修正（p3 §II-D、Fig.2）

Placement optimization之后才是wiring optimization，两阶段用类似VCoT方法。每轮两步API交互：

1. MLLM看当前schematic image，与context的good/bad placement例比较，决定是否需改。
2. 若suboptimal，生成必要修改理由，结合历史结果（图像+JSON）产出new JSON；renderer渲染new schematic；新图/JSON进history后再判断。

Fig.2显式区分LLM输出、developer定义examples、result history与外部renderer；“Good”判断可导向final。它是基于MLLM自评的迭代图形优化loop，**不是基于固定端点等价/真实ink约束的证明式修复**。Wiring阶段正文只说similar VCoT methodology，缺少同等细节。

没有额外训练、LoRA、监督loss、RL reward或数学目标函数；这是few-shot/in-context prompt优化。论文没有给完整prompt模板、采样temperature、API精确snapshot、每轮token/成本/延时、重试/提前停的形式化规则。不能补称它是确定性可复现的constraint solver。

## 3. 评价设计与全部数值（p3 §III、Table II）

模型为**Gemini 2.0 Flash**。三个拓扑：CMOS inverter、5T-OTA、telescopic cascode amplifier。每个10 trials；placement最多10轮、wiring最多20轮。30 trials是同三种拓扑的随机/运行重复，不是30种独立电路。没有公开大规模划分/train-test评估、对照组、跨电路族blind测试或统计置信区间。

| 电路 | Correctness | Aesthetics | 平均placement轮 | 平均wiring轮 |
|---|---:|---:|---:|---:|
| Inverter | 9/10 | 9/10 | 3 | 3 |
| 5T-OTA | 9/10 | 8/10 | 3 | 4 |
| Telescope cascode（原表用名） | 9/10 | 5/10 | 4 | 6 |

论文定义correctness为device connectivity正确且components/wiring无overlap；aesthetics是人工主观评估symmetry、alignment、wire compactness、overall clarity。没有明确自动oracle、native回编译、source字段对照、judge人数/盲法/一致性、二值阈值细则或逐次日志。表内aesthetics也是trial count，不是9.0/10的连续评分。

三种各9/10，合计27/30=90% correctness；aesthetic为22/30≈73.3%（由表计算，不是论文另报平均）。这不是“90%原电气语义及数值正确”。结论p4称“within an average of10 iterations”；表中placement+wiring分别约6/7/10，等权平均约7.67轮。可写“各电路平均合计约6–10轮”，不把结论中的10理解成每例固定平均10，更不能把每轮两次API交互计作一次API call。

Fig.3单个5T-OTA展示3 placement+3 wiring rounds，与表中的全trial平均wiring4不同，无矛盾。论文没有报baseline Schemato或text-only MLLM在同三电路同预算上的对照，因而不能由90%与P02 76%直接计算相对提升；两文分母、任务、correctness定义和source信息完全不同。

## 4. 读图与文字结论的对应（p2–4）

- **p2 Fig.1**：inverter多模态表示；原netlist有电源/输入source，而图中sources和transistor stack可分别布置。只是一幅表示例，不是source全字段/整体layout一致性proof。
- **p2 Table I**：实际看六种小motif的orientation和wire示意；其图不包含可直接复用的完整source schema，不能从缩略图猜缺失bulk等。
- **p3 Fig.2**：loop展示5T OTA current/new/final图、历史和examples；是模型相似性判断与renderer反馈，不含自动真值检查器节点。
- **p4 Fig.3**：红框标出placement、供电/偏置、wire/junction等改动。最后“Junction”小阶段清理连接点/导线，再给final。接点视觉调整是独立失效源，正说明每轮图“好看”并不自动接对。图并未展示回编译或terminal contact逐项报告。
- **p4 Fig.4(a–d)**：十次telescopic trial中的best、worst、aesthetic、correct四个例；最差含错误/不对称连接，correct但不aesthetic仍可能明显不对齐、不紧凑。该图很好地区分结构和外观，也公开展示模型方差；不能从best图推全部可靠。

## 5. 作者主张、已展示结果和缺口

| 主张 | 论文实际支持 | 尚不能据此认定 |
|---|---|---|
| 少量motif可指导LLM | 6 examples背景下3电路30trial结果 | 六例是必要/足够/最优；跨任意未知电路族泛化 |
| 多模态VCoT改善图形 | 迭代可视例及最终二值评价 | 因果提升幅度；去视觉/去history/去VCoT消融 |
| 90% correctness | 3拓扑各9/10，人工定义含connectivity/overlap | source字段/ordered role/native/model/Q严格90% |
| human-editable | JSON geometry/wiring与renderer | 标准EDA native可编辑/实际保存文件电气再提取成功 |
| genuine reasoning而非fixed templates（p4结论） | 结果存在多种布局 | “多样性证明真正推理”的因果命题；替代解释未排除 |
| scalable到更复杂analog/mixed-signal | 讨论/未来潜力 | 多stage、混合信号、大图、hierarchy的验证结果 |

作者自己承认（p3 §IV→p4）：只研究基本单block；复杂多级/混合信号待做；美学主观有人类bias，需quantitative/expert benchmark；多轮后仍有结构/连接错误，未来需constraint-guided refinement。**硬约束防错是future work，不是当前实现保证。**

论文无方程，无量化wirelength/crossings/area/ink clearance/source field fidelity，也无模型尺寸/原bench numerical验证。p2称SPICE例作为simulation-driven reasoning文本基础，不等于实际运行仿真。不能因论文写“functionally valid”就补成SPICE数值等效。

## 6. 可迁移的组件级思路

1. **让候选/修正器读实际最终渲染和结构JSON**。可帮助发现alignment、caption block、wire绕行等纯文本score漏检；但视觉建议必须只是proposal，独立saved observer和真实native门禁仍是authority，source字段不可由模型改写。其loop已经是现有先前技术；我们可改进的是实际proof boundary，不是“第一次让模型看图”。
2. **例子应同时说明正确连接与空间关系，并保留bad case**。对source-proved motif生成自然语言layout intent有启发，尤其差分对、mirror、cascode、local gain stage；不能把识别结果当source事实，不能从reference picture捏造formals/电气pin。当前A105–A117的source topology proof比“看起来像例子”更强。
3. **placement与wiring分阶段、历史可审计**。先固定functional stage/physical pin relation，再做routing，保留修改前后实际文件hash和失败，不让later visual pass覆盖earlier electrical fail；与A115 candidate/accepted/final mandatory contract相接。其LLM自评stop不能替代我们的硬gate。
4. **单独报告correct-but-ugly与wrong-but-neat**。P06 Fig.4可作为评价设计先例。我们的S/P/N/L/Q还应细分实际ink、布局组织和numerical unknown，不能把aesthetic count合并成总正确。
5. **程序化初始wiring**。保留source-known net grouping、typed pin几何和规则router，比让LLM重写connection更易保源；但“删除conflicting connections”必须在我们系统变成明确失败/候选拒绝，不能消线后谎称完整。VDD/GND次序只可作route策略，不得合并GND与0或推断unknown body。

这些只是未来组件建议。本次没有开启新的LLM pipeline、修改冻结配置、增加candidate预算或使用official图作为生成输入。

## 7. collision、connection与official-layout评价陷阱

- **visual correctness不等于contact truth**：一条线在MOS pin附近、与symbol/label相碰、从body中穿过、dot偏移，都需要真实transform/stroke/contact检查。P06没给pin schema和native extractor，因此其“no overlaps”无法映射成我们A110/A116实际glyph或whole-caption block门禁。
- **wire-crossing不是自动short**：crossing与junction、touch、overlap必须按保存格式的真实语义区分；same-net分组是source intent，不能拿expected incidence去修复观察到的split。postprocess不能靠删“冲突线”隐藏open。
- **caption block会被线穿过但字符未碰线**：仅对可见glyph逐像素不够；P06关注整体clarity但无这类硬定义。我们的实际caption/functional gates有不同scope，必须披露仍未完成的部分。
- **循环自评与评价泄漏**：同MLLM既提出图又判断good，可能偏向自洽；须独立source oracle。若用official reference或同一case好图作context，必须列明reference-assisted信息；P06没有清晰到逐case的context/参考图可见性清单，不能自行认定blind。
- **原图layout不是唯一合法图**：对称/紧凑是启发，source-known结构、required layout与official whole-layout应分开。P06无正式official matching，而我们的SG hierarchical-top vs flat-source等scope不能用“看起来近”越界。
- **终止状态与预算**：max10 placement+20wiring不意味着保证收敛；历史失败不能只呈best。不同trial计重复拓扑，不能膨胀独立样本分母。
- **human-editable格式不等于source fidelity**：JSON名字、value string、wires可编辑不保证omitted W/L/model、四端body、source scope、X/M调用和boundary order保持；未知必须保留unknown，不能用习惯接法填充。

## 8. novelty精确重叠与可辩护delta

**P06直接占据的范围**：multimodal agent做netlist→schematic；少量analog substructures few-shot placement；自然语言+SPICE+JSON+image共享上下文；自动初始wiring；placement/wiring分开迭代；visual reasoning/history反馈；correctness与aesthetic分开测；展示worst/best图。不能用这些组成词拼接出我们的首次贡献。

**P06未展示的具体机制**：不可变source事实/presence；full与limited schema分流；固定device/ordered-role分区的实际保存/native独立比较；观察侧不依赖expected incidence；模型/参数/调用/边界身份；source-proved mandatory functional layout贯穿candidate、transform、final；实际ink/whole-caption continuous clearance；有限unique candidate预算与全失败/blocked公开分母；闭合原始模型和bench的独立Q。论文讨论“constraint-guided”只是未来方向，不能算已完成我们的具体机制，也不能反过来把任何加入constraint的做法都当首次。

对研究定位最有用的一句：**在已有多模态迭代绘图之外，将源语义证据、独立实际观测和必须满足的功能布局契约绑定到同一最终可编辑产物，并公开未知/失败的可测覆盖边界。**这只是待真实实现/验证的候选delta，不是本文阅读得出的新实验结果或可发表性裁决；还须与其余六篇、已有经典方法及完整新近文献核对。

## 9. 阅读ledger

全文p1–5：p1 Abstract/§I（动机、相关工作、声明）；p2 §II-A/B/C、Fig.1、Table I（四模态、六motif、初始wiring）；p3 §II-C续文、§II-D、Fig.2、Table II、§III、§IV开头（loop、预算、全结果、评价定义）；p4 Fig.3、Fig.4、§IV续文、§V/acknowledgment（迭代实例、失败、限制、结论）；p5全部10篇references（P02为[4]、building-block/RL为[9]、VCoT为[10]）。没有附录/额外supplement在本PDF内。

实际查看`../../rendered_reading/P06/page-2.png`、`page-3.png`、`page-4.png`，覆盖全部Figs.1–4和Tables I–II。p1/p5读取逐页文本，未另称视觉检查。渲染目录在paper_library外，PDF保持本地未push。没有访问作者GitHub或读新benchmark/corpus。

# 八篇论文的综合结论：怎样把当前框架做得更可靠，并形成可检验的 DAC 贡献

状态：FROZEN_RESEARCH_GUIDANCE_V1；仅冻结本次研究总结，不是生产设计或实验授权。

审读日：2026-11-04 America/Chicago；审计文件时间 UTC 2026-11-05。本文针对用户提供的八篇、共54页PDF，结合各篇完整阅读记录、重点原文/图表复核，以及项目已冻结设计和实际验收历史。**这是技术研究综合，不是论文正文、全领域查新结论、实现验收或新增实验许可。** 当前写作暂停；不读取reserve、不扩展语料、不生成电路、不运行native或仿真、不修改生产代码。

最值得继续做的方向是：把原网表中的确定事实与未知字段保留下来，从确定事实推导少量必须满足的功能布局关系，并在**同一最终保存产物**上独立验证实际连线、端子角色、字段、布局与可读性。八篇论文已经覆盖自动转换、可编辑表示、模块先验、多模态反馈、图匹配和数据建设；我们的可能增量必须落到更具体的机制和证据，不能仅以“LLM + 电路 + 原理图”或“多阶段闭环”命名。

详细可执行建议见 [IMPROVEMENT_PROPOSALS.md](IMPROVEMENT_PROPOSALS.md)，来源与重叠见 [BENCHMARK_PROVENANCE_MATRIX.md](BENCHMARK_PROVENANCE_MATRIX.md)。各论文的事实和局限分别链接到 [P01](P01/notes.md)、[P02](P02/notes.md)、[P03](P03/notes.md)、[P04](P04/notes.md)、[P05](P05/notes.md)、[P06](P06/notes.md)、[P07](P07/notes.md)、[P08](P08/notes.md)；具体阅读范围以各目录 READING_LEDGER.json 为准。

## 1. 八篇实际解决的是三个相邻任务

| 类别 | 论文与主要机制 | 对当前任务最有价值的部分 | 不应混为我们的目标 |
|---|---|---|---|
| netlist→schematic | P02 Schemato：netlist到ASC的监督微调；P06 EEschematic：少量analog motifs、程序初始连线、图像/JSON迭代 | 原生可编辑输出、真实工具回编译、模块布局先验、结构与外观分开 | 生成可编译文件不等于原模型/参数/端子/布局完全保真；VLM自评不等于独立验证 |
| image→结构及数据集 | P01 AMSNet：检测+像素连线+人工修正；P03 Masala：检测/线聚类+LLM+反馈；P04 AMSnet2：人工逐线标注+分割+OA重建；P05 Image2Net：图纸crossing约定+端口图；P07 PCBnet：原工程数据、检测/OCR/线网、多路文本修正 | 图纸约定、实际端口角色、连通分量、来源/标注血缘、困难局部的错误分类 | 从图推断的网表及默认尺寸不等于原作者完整源；同一识别结果的反向重建不是独立真值 |
| image→推理轨迹→结构 | P08 Circuit-Think：port/device/connection分解，SFT+TGRL，结构/答案/一致性奖励 | 分阶段显式中间表示、把格式正确与拓扑质量分开 | reasoning与answer互相一致仍可能共同看错图；高reward不是原生电气签核 |

这三个任务互补。当前项目的输入主要是已有源网表，输出是可编辑原理图和可核验的native文件；并不需要先训练一个图像识别器才能完成。官方图是设计者布局与scope的参考，不应被偷偷作为生成端的坐标答案，也不能补源文件没有提供的模型、bulk或激励。

## 2. 最重要的五条方法启示

### 2.1 可编辑表示和native回读很重要，但要把“编译成功”再向前推进

P02使用LTspice `.asc`，把生成图再由LTspice编译为网表，强于只看一张漂亮PNG。但其p3明确删除`.lib/.model/.backanno`，修改SpiceModel/ModelFile相关字段，删除TEXT等注释，任务范围主动收缩为可视化。P02 p5最优综合模型报告CSR76.07%、平均GED score0.35、MSSIM0.22；CSR只是能编译，不是76.07%的原电路严格正确。相同表中有Prompt5更高CSR77.78%，因此“最优”是综合选择，不是全部指标逐项最优。

我们的推进点应为：源事实保留 → 实际保存图重读 → native物理符号导出 → 真实工具提取 → 固定实例/有序角色、模型/参数/边界比较。每一步要绑定同一artifact hash，不能用前一候选代替最终图，不能把源element cards直接贴到native code symbol当物理提取。A113/A115正是这一方向，仍须完成统一集成和实际验收。

**精度也属于这个闭环。** 序列化的`.6g` attachment可能产生19.99998，而冗余freepoint写20；依保存格式的attachment语义，前者才是实际endpoint。观察器不能用LIB靠近替换、1.5px吸附或反猜1/3。native四位小数transport允许有界数值变化，但必须独立证明物理连通分量、真实anchor/terminal附着、孤立wire与crossing/contact没有改变。不能为名义roundoff制造假失败，也不能把真microgap悄悄合并。此项已有独立外部精度amendment，不是本次新发明的训练机制。

### 2.2 模块先验应该变成有前提的布局义务，而不是按电路名字套模板

P06的六个substructure例、P01功能macro讨论、P03的差分/diode-connected提示表明，模拟电路的功能组织不是任意图布局。P06已展示以motif指导placement，故“识别差分对/镜像并按功能画图”不能作为宽泛首次主张。

当前更具体的方案是：从原源有序端子与连接关系证明适用性，再生成小而明确的layout obligation。A114 reference必须满足特定外部bias服务关系；A117 terminal inverter必须有唯一合格D-only输出、同D/G互补管与特定上游关系，不能从Vout字符串或“所有非rail formal”推断方向。静态source不适用、当前candidate的row/orientation不合法、最终转换破坏义务，必须是三个不同状态。eligible却不满足的candidate不能靠低权重或producer applied=false混进成功结果。

这比增加一个“美观奖励项”更可解释，但它仍是受限支持域中的方法，不能证明所有bias应在左、所有互补管应相邻、所有回路都能同一种摆法。真实4pin、GND与0、模型调用X/M和source scope必须原样保护。flat/proxy/compiled及后续移列、朝向、caption转换都要服从同一最终义务。

### 2.3 图匹配有用，但必须讲清楚哪些身份被允许丢弃

P05的NED比不含端口的器件邻接图更细，但Table I明确把MOS Drain/Source合并为D_S，Source正负端（voltage_lines除外）和Passive正负端合并。P03的图以器件类型和邻接为主，未说明覆盖完整有序端子；P04取元件/网名置换下最佳F1；P08的Rlogic比较自身推理图和自身答案图。它们各自回答的都不是“原源所有有序角色及模型属性是否忠实”。

本项目应保留如下区分：

- **实例身份固定**，不允许用另一个相似器件替换以改善图同构分数；每个真实ordered terminal必须对应。
- **未命名内部网允许按固定端子partition等价**，而不强求原字符串`net23`出现在图上。SourceFacts仍完整保存原字符串；internal-name observation缺失单独记录。formal和实际作者可见label有词面身份要求。
- **观察侧的连通分量必须从实际几何、符号端点与真实label产生**。不能按预期pin-incidence解码、不能给每个断岛补同一个source net label使它电气重连。只有已保存在实际artifact中的电气anchor才是命名连接证据。
- 模型/值/表达式/存在性、bulk、调用类别、declared vs NOT_DECLARED不是partition能替代的字段，需并行比较。

无需为了严格验证每条内部网名而把所有网都画上label；那会降低官方风格忠实性。可选单物理anchor能力只在明确要求名字可观察时启用，并进入实际保存物，不能在导出时给断岛补名。

### 2.4 “看得清”至少有三层，不能用一个SSIM或零碰撞数替代

P02的MSSIM受参考sheet extent、背景、缩放、font和crop影响。P02 pp2–3明确把参考图sheet尺寸提供给Prompt3/5，p6将MSSIM收益归于该信息；这是reference-assisted条件，不能当成仅从netlist推导布局的收益。P06把correctness与aesthetics分开，Fig.4实际展示正确但不美观、以及错误布局，值得借鉴；其人工评价范围和样本量仍有限。

当前至少需要三层L：①文字/符号/端点的真实墨迹与裁剪；②caption作为一个完整语义块未被wire穿过、重要局部连接可追踪；③来源匹配范围内的功能阶段、reference/core、补偿/反馈与层次关系。A110实际图就是反例：M8横线在`lr=120n`和`nr=1`之间，未碰glyph却打断参数块阅读。A112解决了局部水平C–R和drain-side桥，却未自动解决M4/M5相对官方图的布局差异。局部修复成功不能升级整个case完美。

因此A116的whole-caption lifecycle与A117局部输出substage值得优先完成，不能因A110的bounded ink pass停止。交付层允许从同一最终图做明确标注的circuit viewport和endpoint-complete detail，避免巨大参数卡使PPT电路缩小，但必须保留fullartifact/所有字段与覆盖映射，不能通过crop藏错误。

### 2.5 数据越多不代表独立真值越多；默认补全会改变问题

P01、P03从同两本教材取图且使用默认参数。P04的OA是图像重建结果，不是原作者工程；P07反而明确从原KiCad/EasyEDA工程渲染并导出网表，血缘上更强，但当前PDF未提供可核验工程清单、release或模型闭包。P08数据构造引用AnalogGenie，不能计成AG之外全新的独立corpus。Mick与Schemato测试更是明确同源。

可借鉴的不是继续堆论文名称，而是让每个输入有类型明确的source contract：有啥保留啥，unknown继续unknown，full/limited分轨。原图多一个bias源、top图只有宏块、模型文件缺失、原始formal未声明，均应有明确状态而不是在预处理时“修好”。这也是当前6 full structural +2 limited DEV不能加成8个full original-model验证的原因。

## 3. 八篇论文结果应该怎样读

| 论文 | 作者报告的代表结果 | 正确解释 | 不能从中推出 |
|---|---|---|---|
| P01 | 器件检测97.1%、net labeling96.7%；人工纠错；Fig.5称894图 | 作者人工评估的步骤准确率/数据构建状态 | 整图严格电气96.7%；原始数值模型可用；无人工流程 |
| P02 | 117测试；选定Schemato CSR76.07%、GED0.35/MSSIM0.22，scaled0.27/0.17 | 真实LTspice编译及条件平均；failed赋零的scaled指标另报 | 89个严格正确原电路；无reference几何信息；完整盲选最终holdout |
| P03 | 约800 AMSNet图100%定义下graph similarity；20描述任务×每模型10样本人工判分 | 与既有结构标签相似、指定任务的生成结果 | 约2100全部原模型正确；AMSNet独立外部真值；复杂任务全解决 |
| P04 | Easy/Medium/Hard F1 90.19/84.17/80.39；OA示例 | 图像生成网表的最佳命名匹配F1及重建展示 | 原作者native验证；固定实例全部角色/参数一致；任何复杂度均此成功率 |
| P05 | 主表NED0.116、84/104=80.77%零编辑 | 合并部分端口类型的图定义；crossing策略消融有效 | D/S严格不变；与完整原版AMSNet/CHAI系统公平复现排名；数值等价 |
| P06 | 3拓扑×10 trials，各9/10 correctness；aesthetic9/8/5 | 人工视觉连接/overlap、主观外观，重复运行有方差 | 30种独立电路；90%native/原模型全字段正确；比P02直接高14个百分点 |
| P07 | detection94.54mAP、wire93.70IoU、connectivity84.47、OCR ACC98.57 | 检测/分割/局部连接或字符指标分别计算 | 84.47%整工程全对；所有SPICE模型和层次闭合 |
| P08 | 自建数据73.27、AMSNet69.32的answer accuracy；训练表TGRL60.17 | 其集合/图度量与训练设置下结果，内部表格口径仍待澄清 | 73.27%全SPICE可仿真；自洽=外部正确；数字可直接与NED/CSR对比 |

P02原文在test set上画跨epoch曲线并据之选择prompt/epoch；未交代额外不参与选择的final holdout。不能悄悄替作者补一个盲测设计，也不因此否认其展示的工具编译结果。P05主表比较是在自身pipeline中替换jumper策略，不等于整套他人系统复现。P08训练Ranswer公式为Dice/F1式集合得分，evaluation正文为Jaccard；Rlogic的双重求和公式和通常边集Jaccard含义也不同。读者不能把所有“accuracy/consistency”当同一种严格正确率。

必须保存论文内部不一致，不能挑一个数字就当已复现事实：P01 Fig.5标题894与柱数合计992；P05 NED主表0.116与正文0.657/0.659、设备总数48930与表/分布43914；P08训练表60.17与主结果73.27的对应关系未充分说明，正文关于负向reflective penalty与含max(0,·)公式也需区分。跨论文描述也可能不一致：P05说AMSNet未确保人工检查，P01 p3却明确记载人工验证和纠错；应保留两者原话范围，不能用后文评价覆盖前文原始声明。它们是复现/解释边界，不是我们已证明代码有错。完整定位和其余细节留在各篇notes，避免主综合被抄表淹没。

## 4. 已有、计划与新增建议必须分清

| 层次 | 当前状态 | 本次阅读后的判断 |
|---|---|---|
| 已有原始框架与历史证据 | source/native/PDK witness、55记录对照、143页交付和历史失败均有独立包；不是所有原PDK验证 | 保留真实范围，不能因发现generic sim_agree缺陷一笔否定实际已闭包witness，也不能将technology-port当原foundry |
| A105–A109 | comparator/OTA结构与布局、2MOS保留、C–R桥等曾实现/检查；A106/A109当时布局不满足；A107 box0而ink失败 | 说明语义意图、评分、实际图之间存在落差；历史失败不可删，不能全部标成accepted improvement |
| A110 | 一次实际两caption修复有bounded ink/native pass；M8 block仍被线分隔，22 crossings及长路仍在 | 是局部有效修复，不是整个caption/整个comparator无问题 |
| A111 | accepted actual view评分框架的归档4图检查通过；旧4图每图6个caption问题仍在 | 证明评分frame实现/重算范围，不是新生成结果改善；495 bound=485 source+10inputs |
| A112 | 实际OTA局部桥accepted，X0和水平C→R、真实D/G侧通过；M4/M5官方相对布局gap保留 | 局部机制有实际证据；不能代替A114 reference布局义务 |
| A113 | 纯source阶段接受，6full/2limited事实/独立oracle覆盖 | 不等于DEV生成/native/Q完成 |
| A114–A117/A115 | A114隔离实现进行；A115 pure bridge/native/observer work在推进；A116/117设计接受 | 属于计划/未完成集成，不写成实验结果；统一profile的实际源合同门禁是下一主线 |
| 本次新增小建议 | 首次失效阶段trace、语义变换控制矩阵、view coverage manifest | 不改主架构、不增加模型、不扩benchmark；待单独实施审查 |

表内状态采用本次root消息与已读收据，不以可能稍旧的SPEC顶部快照覆盖新进度。未来若实现完成，必须用新的实际收据更新，不能仅修改形容词。

## 5. 对 DAC 定位：可辩护的候选贡献与不足

**候选研究问题：** 在带缺失字段、不同方言/真实符号/层次的网表上，能否用统一的、源证明适用的局部布局义务，使生成的可编辑图在保留电气语义的同时满足可审查的功能布局，并保证最后一次几何/文字变换之后的产物仍被独立观察验证？

这可以组织成三个相互支持的技术点，但现在只是待检验候选：

1. **源事实驱动的有前提布局合同。** 有序角色、真实边界、hierarchy与presence为依据；固定的eligible判定产生hard postcondition，贯穿不同placement路径和后变换。创新焦点是这些精确定义和组合后的可验证行为，不是“第一次用模拟知识”。
2. **源无关的最终产物观察与严格比较。** 真实保存symbol/attachment/wire/label→物理component→native extraction，明确precision loss和fixed-terminal partition，防止expected source回填掩盖断线。创新焦点是端到端组合怎样堵住假通过，以及可测错误覆盖，不是“第一次LVS/graph比较”。
3. **在同一支持域内同时报告保真、布局和缺失。** full/limited与原模型Q分离，官方图按scope核验，全部失败与原始budget公开；检验在真实不同源上收益/代价。协议本身可提高可信度，但不能单凭完整日志就当算法创新。

八篇中没有展示上述全部具体合同和独立链条，但**没有展示不等于全球不存在**。P02 p1已经明确讨论对称结构placement、降低交叉的routing、subblock识别与building-block compliance reward的RL先前工作；P06 p1也承接这些方法。它们本身提醒我们，“电路知识+约束+美观”不是空白领域，本次只读到这些工作的引用/相关工作描述，不能冒充已审其完整实现。已知 pinned ARIS 只是流程约束，既有项目中的graph layout、motif、native/LVS、开放PDK验证也都属于必须承认的基础。若恢复论文写作前做完整查新，还需覆盖经典知识驱动原理图生成、约束图布局、EDA语义保存/形式检查等相关方向；本次不新增搜索或作“first”声明。

实验上，当前最缺的不是另一个漂亮例图，而是统一profile的完成、所有适用门禁的独立实际执行、同预算共同评估器下的可解释对照，以及被正确定义的多来源迁移。现有局部成功和小DEV不足以宣称广泛泛化、工业全部组件、designer-quality普遍优越、全部原模型OP/AC/TRAN或DAC录用准备完成。

不建议为了“看起来更AI”立即加LLM。若确定性合同已经解决当前缺陷，它本身可能更易复现。未来任何learned proposal只能在不变source事实与独立门禁内提出布局候选，收益要用新增且事先登记的同预算实验测量，不能把模型自评和正确性证据混用。

## 6. 四来源计划如何继续，而不制造四份独立性

保留当前 [F0/F1/F2协议](/workspace/n2s-cloud/continuation/benchmark-design-astra-01/PROTOCOL_FROZEN_v1.md)：原55全为已暴露工程回归；AG/Mick全族DEV；SG/CI2N按原上游簇计划保留队列，未到F1/F2不打开。当前source准入22 opened →6 full structural +2 limited，生成/native/sim尚不能由source pass替代。

四个release family是AG、Mick、SG、CI2N，但不能对外写成“四套独立顶会完整基准”。Mick等于Schemato来源；AG与Circuit-Think有引用血缘；AMSNet/Masala/AMSnet2共享教材；SG是workshop且含上游镜像；CI2N原出版物族未明。顶会身份、作者发布权威、原始设计血缘、模型完整性和公开许可要分栏。没有满足条件就保留空缺，不用P07的未下载未审release或一个AAAI标题补数。

S/P/N/L/Q最终逐例独立列出：S unknown不伪补，P/N不允许角色交换救分，L保留stage/caption/层次差异，Q先复现原bench且使用同模型/刺激/温度/分析范围。原bench没有AC/TRAN则不是该分析通过；默认诊断模型能跑不等于原源数值保真。失败、unsupported、tool-blocked、not-provided各自可见；无输出不能从总体分母消失。

## 7. 下一步最小行动序列

1. 沿当前已批准安排结束A114及A115 source/native/observer集成，完成A116/A117共享接口后的source/actual验收；不在阅读任务中插入新生产改动。
2. 先补P1失效阶段trace，其次P2小型语义变换控制；P3覆盖manifest随最终deck统一实现，避免单case手工截屏。
3. 统一profile、确切输入集合、工具/模型、支持域、candidate/native/Q预算和最终gate冻结后，才执行已授权下一批；不复用或改名旧预算。
4. 对原39及全部现有记录和新增已准入DEV保留完整状态，生成新的plain PPT/pagemap，原143页和A105–A112历史包继续归档。
5. 完成实际结果后再决定研究主张和需要的最小对照；论文写作/外部新颖性裁决仍按后续单独阶段处理。

这一序列直接服务用户的两个目标：交付真实保源、可读、可追溯的原理图框架，以及在不过度扩大数据和计算规模的前提下，积累足以支撑严谨研究问题的证据。

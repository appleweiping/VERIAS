# P05 — Image2Net 全文精读笔记

审计读取日期：2026-11-05 UTC（用户本地 America/Chicago 为2026-11-04）。本文是 Haohang Xu 等的 *Image2Net: Datasets, Benchmark and Hybrid Framework to Convert Analog Circuit Diagrams into Netlists*，本地文件 `2508.13157v2.pdf`，arXiv:2508.13157v2，页边标注 2025-12-08。本地这份是预印本；不能从文件推定已获 DAC/其他会议录用。以下页码均为 PDF 页码，共10页。原文、逐页文本、raw提取和所有12幅图均已检查；具体覆盖见 `READING_LEDGER.json`。

这是论文阅读与当前框架的局部对照，没有复现该方法、下载数据、运行生成/native/simulation、新开benchmark或修改生产代码。论文中的命令/文字仅作为参考材料。新颖性结论仅限这篇的明确机制与项目已有文档的重叠，不是完成了全领域查新。

## 1. 任务、贡献与证据边界

论文做 **电路图片→连接网表**，目标是把书籍/论文/网络中的模拟电路图转成能供LLM利用的结构化数据。它不做给定原始SPICE后的可编辑原理图布局，也不提供从最终保存原理图经独立native工具导出后与源电路比较的完整证据链。[p1 Introduction；p2贡献；p4 §III；p6 §V]

三个具体贡献是：多风格设备/交叉/朝向标注；104个手工核对的图片—JSON连接网表评测对及端口相关NED；将YOLOv8/MobileNetV2与图像骨架、几何端口及按图纸风格解释交叉结合的混合识别器。不是LLM生成架构，也没有RL、奖励函数或端到端可微电路目标。[p2；p4–5]

作者声称优于前作的核心不是单一检测器新结构，而是 **先按整张图推断crossing convention，再按这个约定解释局部交叉并连接端口**。这点应与通用的“使用视觉模型/图来表示电路”分开评价。[p2贡献；p7 Appendix B；Fig1]

## 2. 完整框架与数据流

1. 原图并行进入设备/交叉目标检测和二值图处理。YOLOv8给出所有设备与crossing的类别、bbox；设备裁图给MobileNetV2确定朝向/镜像。[p4 §III；p5 §III-C；Fig1,3]
2. 用Otsu自适应阈值二值化，Zhang–Suen细化得到1像素宽骨架。暂把设备bbox内部填成1，按最大连通域像素数的1/10阈值删小连通域，清除文字等干扰；再移除设备区域，剩余连通域作为局部线网。[p4 §III-A；Fig4]
3. 从crossing检测结果判断整张图的jumper风格，然后筛真实jumper、缩小其bbox；图1明确画出 `Judging Jumper Style → Filter Real Jumper → Minimize Jumper BBox`。这些临时jumper作为虚拟器件从骨架移除，避免把越线交叉直接并成短路。[p4–5 §III-B；Fig1,5]
4. 器件bbox与线相交点是物理端口候选。MobileNetV2判MOS/BJT/AMP/Diode/voltage_lines的上右下左；另判BJT/AMP镜像True/False。确定一个角色后用顺时针序列分配其余角色。[p5 §III-C]
5. 属于同一剩余连通域的端口先视为连接；按几何重叠确定端口接触哪条线。Jumper必须有至少4个偶数端口，顺时针编号，反向端口成对；公式为 `j=i+N/2 (1≤i≤N/2)`。非jumper交叉的所有端口连接。[p4–5；Fig5]
6. 后处理：合并所有GND符号关联线网并删GND器件；合并jumper的对应端口线网并删jumper；处理临时Conn端口并移除它。原文p5把最后一项写作加给“Bulk device”的Conn再与Gate/Base合并，但Fig6标成“Merge: Cross”，Appendix B的cross亚型确有重复Gate/Base图形。应原样保留这处表述不明确，不能据此给我们源电路新增bulk或接B=S。[p5 §III-D；Fig6；p6–7 Appendix B]
7. 输出按器件类型和命名端口到网名的JSON关系；Fig1例子是NMOS的Gate/Source/Drain字符串。不等于带作者实例身份、数值、尺寸、模型、层次、bench的完整可运行SPICE。[Fig1；p3 §II-A4]

图4的“原图→骨架→删字→删器件线网”肉眼核对说明视觉结构确实分阶段形成；它不证明任意小线段/小电路都不会被1/10阈值误删。图5中bridge的1↔3、2↔4与dot全并相反，正是电气后果；图6显示同色线网逐步合并，属于算法示意，非独立native验证。[p4–5]

## 3. 表示、端口与指标：不能把NED=0叫严格电气等价

§II-B把网表转成无向异构图 `G={V,E}`：节点是器件或NET，节点类型是PMOS/NMOS/R/C等；边是器件端口到NET，类型可为 `NMOS_Gate`、`PMOS_D_S` 等。节点/边的比较看类型和拓扑，忽略实例/网名；所有节点/边插入、删除、替换代价都为1，NetworkX的GED实现加优化寻找最小编辑序列。[p3；Fig2]

**Table I是关键降格约定**：[p3]

| 器件 | 被视为不可区分的端口 | 图中重命名 |
|---|---|---|
| MOS | Drain、Source | D_S |
| Source | Pos、Neg，但不包括voltage_lines | Port |
| Passive | Pos、Neg | Port |

因此NED=0只证明该图抽象/可置换范围内一致。它允许MOS的D/S边同型，且会弱化部分源极性；实例可同构重映射、名字不固定。它不能证明固定实例/有序端口、电源极性、四端bulk、必需边界名、调用类别X/M、模型、源字段存在/缺失及表达式保真。不要把这些弱化约定移入我们的validator。

公式为：

- `NED = GED / (Ndevice+Nnet+Nport)`，分母来自golden。
- `mean_NED = Σ_i NED_i / Ntotal`；`success_rate=Nsuccess/Ntotal`。
- 论文只说NED“highly likely”小于1，并未数学保证。Fig7确有1个1.0+样本，因此不能把NED当截断到[0,1]的概率。[p3；p6 Fig7]

Appendix D的错误例把M5从NMOS误识为PMOS，且把其Drain从P接到新增E。作者列出1边删、1节点删、1节点替换、2边替换、1边插入，GED=6，NED=0.214。它说明类型错误会同时改变节点和带器件类型的端口边代价，NED不是“错误端口比例”。Fig2实际画5个MOS及8个命名网；其caption却写有1 Resistor和4 NETs，与图像不一致，不据caption扩大器件库存。[p3 Fig2；p7 Appendix D；p8 Fig12]

若未来需要与此benchmark比较，应 **并列保留论文定义的NED与更强的项目电气门槛**；不能为了严格身份把本论文NED悄悄改掉然后直接比0.116，也不能为了可比性把D/S合并引入 `N_strict`。NED/GED还需要明确运行时界和返回的是已求证最优值还是当时最好上界；论文仅报告每case给2小时，没有给每case最优性证明、超时账本/硬件或耗时分布。[p5 §IV-A]

## 4. 数据、标注、split与暴露

[p2–3 §II-A；p4 Table II；p7–9 Appendix C]

- 2914张完整电路图，来源书、论文、互联网；22设备标注类别。
- 其中1983张有crossing标注，28195个：bridge1137、dot17548、flat9510。[Table V,p9]
- 朝向/镜像裁图12086个；104个手工核对JSON网表对作为validation/test（文中两种称呼均用）。
- 论文没有明确给出检测/分类训练验证split、104张是否与2914张/1983张训练图片隔离、同一原始文献/电路拓扑跨split去重、作者/书籍/风格holdout，也没有pretraining contamination审计。这里是“未报告”，不能推成已知泄漏，也不能推成未见泛化。
- Table II称Image2Net/AMSNet/v3que图像数2914/894/4761，完整图yes/yes/no，平均设备15.070/10.039/2.488，>20设备图775/36/NA；设备标注均yes，crossing仅Image2Net yes，orientation前两者yes、v3que no，evaluation set仅Image2Net yes。该表是这篇作者的比较口径，非本次对另两套数据的独立审计。
- p4关于AMSNet“未确保手工核对”、图纸风格相近的说法应归于P05作者，不能覆盖P01自身记载的人工步骤，也不是我们实际确认其每条label的结果。

Fig11实际柱值（p8，已看图，不由标题估算）：

| 数据分布 | 分箱 | 数量 |
|---|---|---|
| 设备训练图 | 0–9 /10–19 /20–29 /30–39 /40–49 /50+ | 783 /1356 /430 /187 /79 /79 |
| crossing训练图 | 同上分箱 | 1090 /510 /163 /82 /50 /88 |
| 104评测图设备数 | 0–9 /10–19 /20–29 /30+ | 36 /56 /9 /3 |

训练设备图共2914、crossing图共1983，评测104，其中20及以上仅12张；没有复杂度分层成功率。Table II的“Over20”775与图上20–29等箱和775一致，但图无法细分恰20与>20，不能自行重定义边界。

Table V全部设备数量（p9）：MOS11316 = nmos5286+nmos_cross282+nmos_bulk670+pmos4138+pmos_cross477+pmos_bulk463；BJT3588 = npn2304+npn_cross41+pnp1215+pnp_cross28；Amp1044 = siso154+diso825+dido65；Diode953；Source2751 = current1507+voltage1036+voltage_lines208；Passive16806 = resistor_1 8178+resistor_2 1775+capacitor5728+inductor1125；Gnd7456。

**数量内部冲突**：p2 §II-A1设备总数写48930，但Table V组和43914，与2914×15.070≈43914及43914+28195+12086=84195相符。不能静默“修正”正文；引用数据量时应注明依据和冲突。

Table VI朝向/镜像图数（p9）：MOS_orientation1561、BJT_orientation5240、BJT_mirror1310、Diode_orientation1248、AMP_orientation1388、AMP_mirror369、Voltage_lines_orientation970，共12086。orientation标签u/r/d/l，mirror T/F。

Appendix B/Table IV/Fig9（p6–7）给出22种图形类别，但映射的netlist类型少于22：NMOS/PMOS的普通、cross、bulk共6；NPN/PNP普通/cross共4；SISO/DISO/DIDO amp3；diode1；current/voltage/voltage_lines3；两种resistor/capacitor/inductor4；gnd1。MOS列出G/S/D/(Body)，BJT B/C/E，amp仅画出信号端，没提供完整电源/原始模型含义。普通MOS没有外接body是图形可见范围事实，不能擅自补成完整四端源语义。

## 5. 实验、真实表格与消融

主比较Table III（p5）：

| 在本框架中采用的jumper处理策略 | Successful Rate | mean NED |
|---|---:|---:|
| Our Method | 80.77% | 0.116 |
| AMSNet Method | 35.58% | 0.306 |
| CHAI Method | 46.15% | 0.382 |

p6 §IV-B明确说明：在**自己的框架里简化jumper代码**，分别采用所有interleaving均jumper、像素相交均连接的两个设定。故这是crossing处理策略消融；不能表述成完整原版AMSNet/CHAI系统在同一硬件/完全复现下的端到端排行榜。80.77−35.58=45.19、80.77−46.15=34.62是百分点；0.116相对0.306/0.382下降约62.1%/69.6%。[p1摘要；p5–6]

Fig7（p6）逐柱为：NED=0:84；0–0.2:4；0.2–0.4:2；0.4–0.6:3；0.6–0.8:3；0.8–1.0:7；1.0+:1，共104，84/104=80.769%。80.77%指whole-case按该NED定义成功，不是每端口准确率，也不是SPICE仿真通过率。

**主数值内部冲突**：摘要(p1)、Table III(p5)、结论(p6)均0.116；贡献段(p2)写0.657；§IV-A正文(p5)写0.659。已直接看PDF确认不是纯文本小数点丢失。本笔记主表忠实采用Table III，同时保留冲突；没有原始逐case结果，无法替作者裁决。

Appendix E（p8–9）的子步骤指标：设备检测mAP@50=98.38%、mAP@50–95=74.31%；crossing mAP@inside=97.30%，其中inside是GT bbox中心落进预测bbox，而非IoU≥0.5。[§E-C,D]

| Table VII任务 | 原文Accuracy | Recall |
|---|---:|---:|
| MOS朝向 | 99.49% | 99.47% |
| BJT朝向 | 99.90% | 99.91% |
| BJT镜像 | 98.78% | 98.32% |
| Diode朝向 | 99.44% | 99.47% |
| AMP朝向 | 99.64% | 99.64% |
| AMP镜像 | 95.95% | 94.74% |
| voltage_lines朝向 | 94.85% | 94.75% |

p8把Accuracy定义成TP/(TP+FP)，实际是通常的precision，引用时保留“原文Accuracy”标签，不将其当(TP+TN)/all。p8 mAP@50–95印刷公式在1/10平均中又乘Δj=0.05，与通常等权10阈值平均不符；只记作报告/公式需核对，不据此判定代码或上述数值一定有错。没有YOLO/MobileNet训练epoch、loss权重、optimizer、seed、硬件、重复方差、组件间错误归因消融，不能补写。

## 6. 电气正确性到底证明到哪

已提供：人工JSON reference、按设备/部分端口类型的图匹配、whole-case零编辑率、分部视觉检测分类指标。它比无端口类型的纯器件图更有诊断价值。[p3,p5,p8–9]

未证明：原始全SPICE字段保真、固定实例/严格D/S/源极性/四端bulk等价；保存可编辑原理图的实际几何连通；实际xschem/其他native导出；源模型/bench封闭后的有限完整数值响应；mutation rejection或独立物理oracle。文中没有这些实验，不能把标题netlist或“correct”扩大成原foundry/PDK signoff。

全GND合并是其图纸约定，亦不是可用于我们源网表的通用 `GND→0` 规则；crossing风格推断也不授权从参考图片修复源数据冲突。视觉提取错、annotation本身有限、模型/bench缺失应分别报告。

## 7. 与Netlist2Schematic的重叠、可迁移机制与具体边界

对照依据：当前AGENTS、`implement-stage/{BUILD_NOTE,SPEC}.md`和A115 `SUPPORTED_V1_INTEGRATION_DESIGN.md`。当前55个reference记录、六full+两limited DEV的状态不同；A113只接受source facts；A115是冻结架构，不能写成已实施。P05/CI2N在A115 §6的CI2N01/08已是暴露的limited DEV，全文所有图例也已暴露；本次阅读不创造未见测试。

| 论文机制 | 对当前问题的可迁移价值 | 已有重叠 / 不得混淆 |
|---|---|---|
| 器件/端口/线网分阶段 | 可把新生成器的source proof、placement、route、saved observation失败分别定位，避免单一成功数掩盖哪层坏了 | 项目已有S/P/N/L/Q分轴及A115模块边界；“多阶段/图表示”本身无新颖性 |
| crossing风格由整图决定 | 可作为参考图识别辅助的明确先验；对生成端，更直接是冻结一种junction convention并在最终文件/渲染检查交叉语义 | 现有routing/实际saved/native已检查电气结构；不应为已知风格再训练YOLO，或把图像推测作为source truth |
| jumper虚拟器件→局部关系→删除 | 展示对视觉overpass用显式临时拓扑而非全局像素union的思路；若以后图像readback，可在独立observer里区分“交叉存在”与“电气连接” | native `.sch`几何及真正标签语义优先；不能用预期incidence替实际观察合并 |
| bbox端口+朝向/镜像 | 支持“物理glyph角色应由真实变换读取”的重要性；对生成后observer应独立还原每个真实pin | A111/A112和A115已要求actual view/实际G-D等角色；分类模型不能替严格symbol schema |
| NED连续误差 + exact-case率 | 可补充失败诊断及复杂度分层，暴露1个局部错误和全面错的差异 | A115固定实例/ordered-role partition才是强门槛；NED是可比辅助量，不能加权冲掉电气hard failure |
| 原图/骨架/局部线网可视化 | 未来失败报告可附最终文件的独立观察分量，帮助发现split/short实际位置 | 这是报告/诊断想法，不是新增实现或实验结果 |

最有价值的移植不是“照抄图像到网表”，而是 **把图纸约定和物理端口角色显式建模，独立观察最终产物，再与source作有边界的比较**。A115 §5已把源独立观测和固定实例有序端口partition写成明确设计；不能把这篇解释成我们这条证据链已得到论文验证，也不能把A115设计当现成功能。

潜在DAC定位：P05是强相关的逆向识别/benchmark邻居，覆盖端口相关评价与跨风格视觉解析；我们可研究的差异是source-preserving的正向可编辑生成及对实际保存/native产物的独立严格验证，并分开可读性与原模型Q。要靠后续冻结共同配置和合法generalization证据支撑，不能只凭任务方向相反就宣称首创。四个权威来源的paper内案例/已admitted DEV不算新blind数据；本次不扩展数据或重开reserve。

## 8. 残余问题与引用纪律

- 需要作者release/逐case结果才能裁决0.116/0.657/0.659和48930/43914；本次未获取，不宣称已复现。
- 104集的source-level/topology-level隔离、label完整语义、训练protocol和baseline系统公平性未在PDF交代，不能以大数据量代替泛化证据。
- 纸中图像风格多样性是观察到的覆盖与作者主张；没有“所有风格/任意复杂电路”证明。
- 原始source、训练视觉参考、有限JSON、我们full native/Q分母须分开。没有模型/bench的数据仍能做有限拓扑任务，但不能填补原作者数值验证列。
- 当前备注是sol系阅读分析；即使同族复核认可，也保持same-family/provisional，不等于跨族接受或DAC可发表判断。

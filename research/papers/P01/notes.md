# P01｜AMSNet 完整阅读笔记（中文）

阅读日期：2026-11-04（America/Chicago）。证据为用户提供的5页PDF、逐页全文及本地渲染，未下载论文外资源、未运行电路/模型/生成器。本笔记是文献理解，未作新的实现或性能声明；同family语义复核仍为provisional。

## 身份、范围及阅读覆盖

- 实际论文：Zhuofu Tao、Yichen Shi等，**AMSNet: Netlist Dataset for AMS Circuits**；首页明确 **arXiv:2405.09045v2 [cs.CV], 8 Oct 2024**。本地上传文件名却为 `2411.14299v3.pdf`，不得据文件名把它当成Masala-CHAI。
- p1–5全部文本已读（p5参考文献）；p2、p3、p4的图已逐页渲染并查看。本文2024 IEEE页脚；P04/P07引用将其列作2024 IEEE LLM Aided Design Workshop (LAD), pp.1–5，但本次没有额外查发布元数据，不能称其为DAC/ICCAD或ML顶会数据集。
- 任务是**图像→器件/网络→SPICE网表**与数据集建设。不是从坐标自由网表生成可读原理图，也没有对最终原生保存文件的独立电气验收实验。

## 问题与核心贡献

p1摘要、§I：AMS设计仍依赖人工选拓扑和尺寸，MLLM缺乏示意图、网表、功能之间的配对知识。作者初步实验称GPT-4器件检测约90%，晶体管级net检测约45%；未给样本数、分割、置信区间或严格指标定义，不能和后续97.1/96.7混作同一受控benchmark。本文提出自动提取与人工校正的数据生产流程，并讨论利用数据作功能识别与模块库检索。

## 框架与数据处理链（p2 §II，Fig.1–4）

1. **来源与人工训练标签**（§II-A）：初始来源为Razavi *Design of Analog CMOS Integrated Circuits* [10]、Sedra/Smith *Microelectronic Circuits* [11]。作者先标器件而非先裁电路：人工在50页上画bounding box，标类别与朝向，训练YOLO-V8，再扫描其余书页。器件包含晶体管、电阻、电容、junction等。利用同一本教材绘图风格近似一致降低识别难度；不代表跨教材、手绘、低质图或异构符号库泛化已验证。
2. **由器件框聚合整电路**（§II-A）：页面二值化成二维矩阵，器件框沿相邻黑像素递归扩张，覆盖连线。以“每张电路完全连通”为假设，把页面上的连通分量当作一幅原理图。标签式远程net、分离bias图、多个不连通子图可能违反这个边界；论文未给这些失败的分母。
3. **局部连接分组**（§II-B，Fig.2）：从每个bounding box边上的像素出发，沿所有方向黑像素搜索，碰到其他器件框则收集为group。1个器件的group视为不完整，可加一个额外junction连接；2个则直接连；大于2的奇数组视为可能漏junction，整图标例外转人工；大于2的偶数组按无dot交叉处理。
4. **交叉线消歧**（§II-B，Fig.3）：对线像素作二维卷积，密度峰值当交叉点，临时加入intersection器件，重新分组，再按角度排序把对向连接配对、删除临时intersection；多于4的group迭代减小。卷积核要按线宽/布局调整。
5. **按角色排序并写SPICE**（§II-C，Fig.4）：器件框的朝向决定各连接的角度范围，MOS四端按D/G/S/B排序。注意Fig.4画出的source/gate/drain角区只说明几何判别思路，不能证明不可见bulk或所有符号风格的角色都原始已知。
6. **人工质控与参数补缺**（p3 §II-C）：人工核查net标注，错误再人工改正。由于大部分原图没有晶体管尺寸，输出各器件用SPICE默认参数；该补缺在数据语义上必须与原始可见电气事实分开。

这套方法不是只靠MLLM直接看图写网表。真正生产链是对象检测、像素搜索/交叉几何规则、pin-order规则以及人工异常处理。

## 假设、人工工作与ground truth上限

- 明示假设（p2 §II-B）：所有net以实线画出；无junction的交叉线不连。偶数组处理进一步假设没有漏junction；奇数组无法判断哪部分连/交，要人工介入。原图若惯例不同，不能把规则结果称为真实电路。
- 人工工作包括50页训练框标注、检测准确率核查、异常图修复、net核验与错误校正。论文没有双人独立标注、一致性统计、逐图审计ledger、未经修正预测与校正后release的差异、失败率或耗时分布。
- 数据提供的是**教材图像推断并人工校正的结构标签**。未给作者native工程→实际导出SPICE→原图的逐案闭环，没有原始foundry model/尺寸/bench完整性证据，也没有实际电气仿真结果。因此适合作结构/图像对应候选，不是原电路numerical ground truth。
- 加junction、默认参数、推定隐含角色都属于数据生产解释，不能在Netlist2Schematic里默认为原source事实。应保留原图、原记录及补充说明；未知bulk/值/model保持unknown，不能由生成输出反补GT。

## 数字、图表与内部不一致

| 来源 | 作者报告/可见数据 | 指标边界 |
|---|---|---|
| p1 §I | GPT-4 component约90%、net约45% | 初步实验，样本/指标细节缺失 |
| p2 §II-A | 50页人工标注；检测97.1% | 作者人工评估的object detection accuracy；没有AP定义、独立split/分母 |
| p3 §II-C | net labeling accuracy 96.7% | 作者人工核验，错误再人工修正；不是独立保留测试集的整图正确率 |
| p3 Fig.5 caption | “summary from 894 schematics” | 应原样保留此caption计数 |

**Fig.5实看存在算术矛盾**：器件数bin分别为1–5:227、6–10:388、11–15:284、16–20:57、21–25:20、26–30:9、31–35:5、36–40:0、41–45:1、46–50:1。这些柱端数字合计**992**，并非caption的894；此为图内数字算术核对，不是另一次数据集统计。后来的P03 §V-C称AMSNet约800，P04摘要称旧AMSnet792；版本/过滤口径未知，不能任选一个统一或以992冒充实际release规模。Fig.5各bin值是这篇PDF的可见值，真正候选池必须以之后获准核验的官方release记录为准。

论文没有train/val/test电路split，没有类别间泛化结果、跨书holdout、原生文件导出成功率、全端角色严格一致率或数值仿真表。97.1和96.7不可相乘后宣称整图正确率。

## 图中实例、未来工作与“已完成”边界

p3 §III、p4 Fig.6是功能识别与生成的演示/未来方向。Fig.6上排：GPT-4V识别NMOS共源放大器、cascode current mirror，构建带默认尺寸的子电路库。下排给“高增益、宽带宽”定性要求，直接生成网表的连通被人工判断整体错误；限制为选模块后，人工认为能选出NMOS差分对与folded-cascode load。没有量化增益/带宽仿真，不能把库组装示例看成通过电气或性能验收的完整opamp。

§III-A的尺寸/性能扩充、§III-B功能macro识别、§III-C自动前端设计、§III-D MLLM4EDA benchmark是讨论或计划，不是本文已经交付的完整实验。

## 论文明确开放资源（只记录链接，未访问/下载）

- p1、p3正文以及PDF链接：<https://ams-net.github.io/>。作者称当前数据库与generation tool公开并快速扩展。
- 本PDF没有给dataset release commit、逐记录manifest、明确数据许可、下载文件版本或一个额外GitHub精确地址。书籍引用不是重分发许可；代码许可也不能自动覆盖教材图。
- 论文入口身份：<https://arxiv.org/abs/2405.09045v2>（据首页ID构成的规范入口，非PDF中的另一个数据资源链接）。

## 对source-faithful Netlist2Schematic的用途和差异

可复用思想：把器件识别、交叉/junction判定、ordered-pin角色与异常原因分别记录；实际官方图对照中逐项观察交叉与junction，不能只看图像相似度；无可识别尺寸时显示unknown而非补数字。其角度pin识别可作为**图像侧有限审查工具候选**，不宜成为producer/source oracle共用的唯一正确性来源。

已有工作重叠：从教材收集schematic–netlist pair、显式pin-order、模块/功能标签、人工质控都不是本项目可声称首创的点。潜在差异应落在：坐标自由原source→可读保存文件→独立真实native观察、固定器件/有序角色partition一致、缺失字段保留、最终ink/readability和原图对应分开，而不是泛称“自动网表/原理图转换”。当前A115是冻结设计，本文不使其实现或实验自动成立。

## 作为四个official/顶会generalization来源之一的判断

目前只属**有用但受限的官方候选**：若之后核验release、来源和逐图角色，可作为limited结构/原图对应轨；默认尺寸绝不能进入原始数值Q分母。它与Masala-CHAI、AMSnet2.0、AnalogGenie等书图来源可能重叠；同书figure/page-family与拓扑变体需保守同侧，不能按论文名称算三个独立benchmark。LAD非DAC/ICCAD或ML主会，仅凭这篇不能满足“顶会benchmark”标签。

本次已暴露的是PDF全部图例（Fig.1输入、Fig.2–4示意、Fig.6共源/cascode mirror/opamp模块示例），不是打开全dataset。本项目现有冻结协议已把已知AG/Masala/HF家族放DEV；维持该保守约束。不得把论文图例或同页/同DUT变体放进新盲TEST。尚未打开的release个体也不能仅因未看图就认定独立未见。

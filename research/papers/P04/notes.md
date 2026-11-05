# P04｜AMSnet 2.0 完整阅读笔记（中文）

阅读日期2026-11-04（America/Chicago）。7页用户PDF正文、全部图表/参考文献已读；p2、4–7渲染后查看Fig.2–9与Table I。仅本地阅读，未打开链接、未取新benchmark、未运行native/生成/仿真。本笔记为同family provisional文献分析，论文写作仍暂停。

## 身份与任务界定

Yichen Shi、Zhuofu Tao、Yuhao Gao、Li Huang、Hongyang Wang、Zhiping Yu、Ting-Jung Lin、Lei He，**AMSnet 2.0: A Large AMS Database with AI Segmentation for Net Detection**。首页 **arXiv:2505.09155v1 [cs.CV], 14 May 2025**，7页。首页有2024 IEEE占位式版权页脚；P07 p5 [9]引用2025 IEEE ICLAD pp.242–248。本次只据PDF保留版本身份，正式venue可后续元数据核验，不能称DAC/ICCAD/ML顶会。

核心任务是**image→element/wire→net→Spectre及OpenAccess重建**，并扩充多模态数据库。p5 §V-B明确把未来“Schematics Generation from Netlist”列为计划：用pair训练LLM把网表变可读图。本文已经实现的重建使用输入图上的坐标，不能与坐标自由netlist-to-schematic同等比较。

## 动机与相对前作变化（p1–2 §I，Fig.1–3）

前作像素搜索/Hough/template matching对低质图、标框、局部淡化敏感；直接二值化可能删掉真正的浅色电路线，又把讲解框认成wire。作者用上下文语义分割判断wire/背景，再显式处理交叉，收集元件与net的位置，使可编辑schematic重建成为可能。

“无需hard-coded heuristic”的摘要/贡献要作窄解释：§III-D/E仍有无dot判cross、角度对向合并、按bbox几何估pin及最近/相交net的明确规则。它把wire像素检测换成学习模型，并没有消灭全部几何或符号约定。

## 数据来源与标注平台（p2 §II）

- 共**2686** circuit schematics，来源为Razavi *Design of Analog CMOS Integrated Circuits* [12]和2024中国研究生IC创新竞赛EDA Elite Challenge [13]。没有逐source来源数量表、原图清单、book figure/page与竞赛项目映射、同一DUT多视图数量或去重说明。
- **Element labeling**：用户上传图，人工画bbox、标类别，如PMOS；YOLO格式center/width/height。还标所有cross-point，并区分视觉交叉与功能连接。
- **Net labeling**：用户沿每条线描trace，给每个net独立instance，同net下保存各segment起止坐标。它是人工结构标注，不是从原作者native工程自动导出GT。
- **Insight labeling**：工程师/专家可标type(OPAMP)、name(cascode)、function(amplification)、characteristics(high gain)等key-value。论文没有覆盖率、标注人资质/人数、双标一致率或对功能/KPI的数值核验。
- 摘要列image、Spectre、OpenAccess digital schematic、component/net positions；这些模态的存在不证明每例所有电气字段都原始已知。源图上的隐含bulk/model/value需要明确unknown。

## 模型与处理细节（p3 §III，p4 Fig.4）

1. **Device/cross detection**（§III-A）：检测器不仅找元件，还分类wire crossing。dot表示同net，无dot表示不同net；遵循给定图示惯例。
2. **Wire segmentation**（§III-B）：方案一YOLO11-seg直接instance分割net；主方案先U-Net语义分割所有wire为mask，再后处理为不同net。Fig.4(a)展示4级encoder/decoder和attention skip图；正文仅称U-net，未给attention配置与训练代码核验，本笔记不推断具体实现。
3. **Mocked marking augmentation**（§III-C）：在训练schematic上随机叠rectangle/text，不改wire mask；rectangle位置保证不直接穿过器件。帮助学会忽略讲解框，未证明任意图噪声/遮挡都稳健。
4. **Net recognition**（§III-D）：互不相交mask连通分量先给netID。检测到cross时屏蔽交叉点周围，切开连通mask；按4支相对中心的角度排序，将1/3及2/4对向合并。dot junction与cross识别错误会传播到net。
5. **Netlist & reconstruction**（§III-E）：已知类别/朝向后从bbox估pin area，例如电阻两端中点，分配nearest/intersecting net label。以元件/line segment坐标构建Spectre netlist与OpenAccess schematic；wire骨架化取ends/diverges/turns。图像几何为重建输入，是image-to-digital transcription。

## 训练与评测分割（p3 §IV-A/B）

| 项 | 论文设置 |
|---|---|
| train/validation/test | **1986 / 500 / 200**，合计2686 |
| element detector | YOLO11，500epochs，batch16，其余default |
| UNet | 1000epochs，batch32，default参数 |
| YOLO11-seg | 1500epochs，batch16，default参数 |
| hardware | NVIDIA RTX4090 |
| test strata | Easy80 / Medium70 / Hard50 |

难度人工按4项判：元件≥10、crossing wires、overlaid markings、low resolution。无任何项easy，恰1项medium，≥2项hard（§IV-B跨p3–4）。论文未说明split是否按书/页/同DUT/竞赛项目族隔离；因此这些是同数据集合的复杂度分层，不是已证独立source-generalization holdout。标签/阈值主观性未提供跨人一致性。

## Table I、metric与结果（p4 §IV-C）

| net检测方案 | Easy F1% | Medium F1% | Hard F1% |
|---|---:|---:|---:|
| UNet + cross后处理 | **90.19** | **84.17** | **80.39** |
| YOLO11-seg | 83.62 | 71.10 | 73.11 |

F1针对GT的**元件与net connection**：正确预测TP，漏/错FN，多出FP；错type如C→R计FN。元件不包含VDD/GND/port等。作者按GT与pred element/net names的**所有permutation**取最佳F1，以免任意命名差别扣分；过复杂时因排列计算量大而**人工确定F1**。本文没细分是micro/macro聚合、每pin字段、FP/FN同时计法和人工评分复现细节。不能从表直接推断exact-circuit match率、真实ordered bulk/model/parameter fidelity、native acceptance或数值正确率。

重要边界：允许内部net重命名本身合理，但最佳graph permutation不能替代A115拟议固定device identity、有序terminal partition与required author labels的真实native比较。本文metric还主动排除了ports/rails，不能当本项目boundary验收的同义指标。绝不能把90.19写成90.19%电路完整正确。

## 视觉重建、分布与案例

- p5 Fig.5给easy `ckt_192`、medium `ckt_2889`、hard `ckt_1369` 三列detected boxes、彩色net及Spectre；p6 Fig.6给对应Cadence Virtuoso显示的OpenAccess重建。p2 Fig.3另有 `ckt_756`流程例。这些都是论文示例，现在已暴露。
- Fig.5展示的Spectre仅有instance、terminal和model-like token（如nmos/pmos/resistor），未显示原图RF电阻、电容、inductor数值或原model definitions。图中RF原图可见5kΩ、30nH、51pF、2pF等文字，但输出片段没有这些数值。至少图例不能证明参数被忠实保留；同理abstract“Spectre-formatted”不证明可按原性能仿真。
- p4 §IV-D以三图声称基本复现元件布局、net位置与连接，minimal manual intervention；没有完整2686逐例重建成功率、实际OpenAccess导出后独立netlist/readback、mutation controls、仿真或可读性量化。derived OpenAccess能被编辑是有价值模态，仍不能当作原作者原生权威工程。
- p5 §V-A、p7 Fig.8：大多约10–20 elements/nets，最大约80；直方图没有精确柱端数字，不反推逐bin整数。
- p7 Fig.9类别从高到低可见resistor、gnd、nmos、capacitor、pmos、vdd、npn、current、voltage、pnp、amp、diode、switch、inductor；几百至几千。图无准确柱端值，不当exact class count表。
- p6 Fig.7仅SFT后simple图good case与complex图bad case；未给模型身份、训练集规模、heldout定量或平均score。未来SFT/RL应用不能说已经解决复杂图理解。

## 开放资源和可取得性（不访问/下载）

- p2贡献“this link”的PDF URI明确为 **<http://111.229.103.50/welcome>**，即annotation平台。它不是本笔记新猜的dataset仓库地址。
- p7 [13]竞赛：<http://edachallenge.cn>。
- p5 §V-A原文明说 **“The full dataset will be open-sourced upon the acceptance of this paper”**。摘要“release”与此时态不能代替实际可下载release核验；此次未查链接存活、版本、license、文件清单或Spectre/OA完整性。
- 身份入口：<https://arxiv.org/abs/2505.09155v1>。PDF没有一个明确带version/commit的完整dataset download/code GitHub URL，不补造地址。原书图与竞赛材料的可分发许可须独立确认。

## 对source-faithful Netlist2Schematic的实际价值和novelty边界

对图像侧oracle很有价值：元件框、net实例、segment端点、交叉类型、功能标签可帮助建立原图→source角色映射和limited可观察范围；注意这种图像oracle仍需对原作者native/source核验。像素重建的QA可以借用其cross taxonomy，不能把官方坐标交给本项目producer后再宣称纯netlist布局泛化。

已有重叠：多模态pair、editable digital schematic、netlist生成、布局/连线重建均已有。本文还明确提出未来网表→可读图，意味着不能泛称“首个netlist-to-schematic愿景”。可辩护差异应是坐标自由source input、ordered角色/未知字段保留、真实最终native观察、独立图像对应与可读性评价；需要实际实现和实验来支持。A115冻结设计目前不因论文相邻而被否定，也不因笔记描述而成为完成结果。

## 四个official/顶会benchmark的适配结论

**条件性候选，当前不得直接新增主分母**。若后续独立核验官方release、逐图source/图映射、许可和精确字段，可用原图+人工结构标签走limited结构/图像轨；OpenAccess与position是derived reproduction，不能默认original-native/full-Q。缺模型/参数时不能用当代替代模型填原Q。

2686不是2686个独立author-native项目；Razavi与P01/P03/AG等共享原书，竞赛部分也可能包含教科书图，需项目/书figure-family实际去重。是否与AMSNet792/894/992或Masala2100存在包含关系，本文没有清单证明；明确记unknown，不能按“2.0”名称相加或据不同网页认独立。ICLAD/LAD不等于所需DAC/ICCAD或ML主会基准。

论文示例暴露和dataset TEST分开：`ckt_192/2889/1369/756`及Fig.2/4/7图族进入文献暴露记录，不打开全dataset；未来curator需排除同DUT/页族。当前冻结协议AMS2权威release尚未核，维持metadata储备，不解封reserve/TEST，不开启新的6例DEV或生产campaign。

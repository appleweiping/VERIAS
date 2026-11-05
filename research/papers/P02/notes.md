# P02 深读：Schemato – An LLM for Netlist-to-Schematic Conversion

## 证据身份与边界

- 作者：Ryoga Matsuo、Stefan Uhlich、Arun Venkitaraman、Andrea Bonetti、Chia-Yu Hsieh、Ali Momeni、Lukas Mauch、Augusto Capone、Eisaku Ohbuchi、Lorenzo Servadei。
- 本地实际文件：`2411.13899v2.pdf`，arXiv:2411.13899v2，PDF页眉日期2025-06-02，共7页。这里记录的是上传的arXiv版本；没有另行核验会议发表身份。
- PDF SHA256：`339a7fbed38c2536e794629bf7a7d27fa78f47cf941a7400d318c85d3a1d30d9`。
- 阅读时间2026-11-04 America/Chicago（主机UTC审计日期2026-11-05）；阅读本地PDF对应全文和逐页文本，实际查看页面渲染中的框架、表格、曲线及电路实例。PDF中的prompt是研究对象，未当作执行指令。
- 这是局部文献理解/重叠分析，不是完整近期文献检索或新独立novelty裁决；同族语义复核仍为provisional。没有新训练、推理、benchmark、native提取或仿真。
- 对照项目`AGENTS.md`、当前`implement-stage/SPEC.md`、`BUILD_NOTE.md`及冻结A115设计。A115是获批架构/契约，不等于已实现；当前实际状态和父任务的regression08/source hold以其独立收据为准。

## 1. 问题与定位（p1 §I；p2 §III、Fig.1）

作者针对“ML电路生成器输出netlist，但模拟设计师需要原理图理解、排查和反馈”这一接口缺口，把SPICE netlist→LTspice `.asc` 看成语言翻译。核心贡献不是新的电气拓扑合成，而是从已有连接信息生成可编辑的文本原理图。Fig.1的数据流为：规格→ML-based Circuit Designer→SPICE netlist→Schemato→LTspice schematic description→可视电路图→模拟设计师。Schemato本身位于netlist之后。

作者声称该框架不依赖特定电路类型、功能、预定义模板或显式美学reward，可推广到其他文本原理图格式（p1、p2）；实际实验只实现/测量LTspice `.asc`，没有xschem、Virtuoso、真实PDK或大规模复杂模拟IC上的结果。这里的“通用”是方法设想与有限测试的组合，不能读成复杂电路已可靠解决。

## 2. 完整框架、表示和数据流

### 2.1 可编辑目标表示（p2 §II-B）

`.asc`以文本行表示图形和属性：`Version`，`SHEET index height width`，`WIRE xstart ystart xend yend`，`SYMBOL component x y theta`及后续`SYMATTR`。方向包括R90与镜像M270等；InstName、SpiceModel、ModelFile分别对应实例、模型、文件属性。注意作者p2对原始ASC的介绍与p3预处理后的学习目标不是同一保真契约。

模型要同时学习symbol类型、坐标、旋转/镜像、连接线和属性序列。没有显式符号端点/尺寸oracle；p6 §VI直接承认ASC只给component name和coordinate、不包含symbol size，模型须从训练样本的wire placement间接学习尺寸。这是罕见符号和native连接失败的重要原因。

### 2.2 三个技术模块（p2 §III；p3 Fig.2）

1. **任务prompt**：明确要求输出`.asc`程序。
2. **上下文指导**：语法关键词、开头两行、或一个低通滤波器netlist/ASC示例。
3. **域内监督微调**：用人画图的netlist/ASC配对训练Llama-3.1-8B instruct。

五个prompt：P1仅转换指令；P2加入Version/SHEET/WIRE/FLAG/SYMBOL/SYMATTR等关键词；P3直接提供预期输出最前两行（含参考原理图的sheet size）；P4增加一个LPF转换例；P5=P3+P4。P1–3称zero-shot，P4–5称one-shot。**P3/P5的sheet范围来自reference几何，而不只是netlist**（p2 §III-A、p3 Fig.2与§IV-A）。比较时必须披露这一额外信息，不能把其MSSIM增益全归于从连接推得几何。

### 2.3 数据构建及不可直接迁移的预处理（p3–4 §IV-A/B）

源ASC→过滤/规范化→LTspice编译出对应netlist→配对训练；不是给真实netlist先画出独立golden再训练。不能由默认LTspice库编译（缺symbol）的ASC被排除，故存在库可用性筛选。

图文件处理：

- sheet height/width改为所有component坐标的最大最小差；整个图平移，使中心为(0,0)。作者称shift-invariant，严格说这是平移规范化，而非验证任意平移下的模型不变性。
- **将`SpiceModel`与`ModelFile`替换为`InstName`，保留原model_name/model_file作component_name**，理由是让SYMATTR行可编译、名称可任意设置。这显然不是模型身份/调用语义保留策略。
- 删除以`*`、`TEXT`、`RECTANGLE`、`WINDOW`、`LINE`、`CIRCLE`开头的行及用户注释；删除没有SYMBOL–SYMATTR对的图。
- netlist删除`.backanno`、`.lib`、`.model`等，理由是仅为可视化。

**对本项目的关键边界**：这些删改主动缩小任务到可视化；不得搬进A113/A115 source事实管线。我们要求原始invocation、model token、参数有无、scope、ordered roles和boundary保留，不能借“编译成功”删除source未知或替换model。不能将其CSR当作source-preserving electrical成功率。

数据增强：随机置换完整SYMBOL–SYMATTR对的次序，随后重新编译为netlist；保持连接不变，输入netlist行序也随之变化。对>3对的ASC生成5种；2对交换得到2种；1对不增强。**恰好3对的具体规则论文未明确写清**，不自行补成通用“≥3”。

## 3. 数据、训练、推理与目标（p3–4 §IV）

| 项目 | 论文实际值/范围 |
|---|---|
| 初始ASC | 27,092：GitHub 22,045 + LTspice XVII examples 5,047 |
| 过滤后训练/验证源图 | 10,428 different circuit schematics；删去与测试重叠的样本 |
| split | 9,907 train / 521 validation（95%/5%） |
| 增强后 | 44,995 train / 2,407 validation samples |
| 测试 | `mick001/Circuits-LTSpice`，122原始例中117 filtered circuits |
| 基础模型 | Llama-3.1-8B base/instruct；对比GPT-4o |
| 监督目标 | instruction tuning，prompt/netlist→reference ASC，自回归token cross entropy，chunked output loss |
| 微调 | 10 epochs；Torchtune；8×NVIDIA Ada-6000；FSDP；bfloat16；activation checkpointing；LoRA r=8、α=16 |
| batch/update | per-GPU batch1，gradient accumulation8，约44,995/(8×8×1)=703 updates/epoch |
| 吞吐 | 约563 tokens/s/GPU训练；约23 tokens/s单Ada-6000推理 |
| 解码 | greedy，KV cache，最多8192 tokens或stop token；未用图约束解码/修复搜索 |
| 最终Schemato | instruct、Prompt3、epoch6；选择综合GED与MSSIM表现 |

测试图规模来自p6 Figs.4–5图例：Nc=2有1例，3有12例，4有9例，5有8例，6有8例，7–11有36例，12–39有43例，合计117。最后一条Nc=2–39、Ns=117是整体曲线，不是另加117例。不能将44,995增强样本说成44,995独立电路。

作者声明去掉train中与test重合ASC/netlist（p3–4），但正文未详述拓扑同构去重、相近变体/跨repo fork泄漏控制和复现manifest。因此可确认其声明的文件/样本去重，不能补称电路族级完全隔离。**Mick是我们DEV已准入的同一来源家族，不能因为该论文用了它就算第四个新的独立benchmark家族；是否逐电路重叠须靠冻结manifest核验，本阅读没有打开新case。**

另一个评价限制：p5–6明确说Figs.4–5使用test set画所有epoch/prompt的GED/MSSIM，并据这些图的组合选择Prompt3/epoch6为Schemato。正文未给独立于这一选择的最终hold-out test；因此最终117例同时承担展示/模型选择角色的风险需要披露，不能把该结果称成完全未接触的one-shot测试。虽另有521 validation源图，作者用其loss显示overfit，但模型选择叙述依赖test结构/图像曲线。

## 4. 评价定义、公式及其能力边界（p4–5 §IV-D）

1. **GED score** = `1 - GED / [max(Nnodes_gen,Nnodes_ref)+max(Nedges_gen,Nedges_ref)]`。实际生成ASC经LTspice再编译netlist，与reference netlist转为NetworkX图。NetworkX graph_edit_distance，60s timeout，超时返回已找到的最小编辑数；这未必是全局最优GED。论文没有完整给出graph node/edge属性schema、固定instance及ordered terminal是否参与匹配、代价函数细节，因此不能假定GED=1足以证明A115固定端点的严格等价。
2. **SSIM**：`((2μxμy+C1)(2σxy+C2))/((μx²+μy²+C1)(σx²+σy²+C2))`；MSSIM为M个滑动局部窗SSIM的平均。实际图像由LTspice screenshot并裁GUI。正文把σxy文字描述为cross-correlation的square-root，和常见协方差记号描述不完全一致；此笔记保留其公式，不替论文补一个经过核验的实现。未见完整crop/resize/alignment/window/background策略。
3. **CSR**=`Ncompilable/Nref`：ASC能由LTspice编译成netlist的比例，仅是syntax/工具接受，不保证连接正确，更不保证模型/参数/边界保真、可读或数值一致。
4. **BLEU**：所有test的平均n-gram文本相似度；作者承认ASC空间布局任务不完全适用；CodeBLEU不支持ASC所以不用。

原始GED/MSSIM只对可编译样本平均，失败样本被omit；表I/II还报`CSR × conditional mean`。若失败赋零，这相当于全分母的零填充均值；应同时披露CSR、条件均值与全分母数，不能只报条件均值，也不能把乘积当严格成功率。BLEU覆盖所有test。GED timeout的近似性及编译过滤会影响跨模型比较。

MSSIM测参考图相似性，不证明工程师的可读性；等价拓扑可以采用另一种合理布局（p6 Figs.6–7正是作者例证）。大白底、平移、缩放、符号font、crop都可能影响指标。低MSSIM不能自动判电气错，高MSSIM不能排除pin swap、少线、caption接触或dot错误。论文没有独立真实ink、caption block、source-required functional relation或官方图层次scope核验。

## 5. 全部主表数值（p5 Tables I–II）

表中`GED raw/scaled`、`MSSIM raw/scaled`均照原表；`—`为无可编译样本，非0分conditional平均。

| 模型 | Prompt | GED raw/scaled | MSSIM raw/scaled | CSR% | BLEU |
|---|---:|---|---|---:|---:|
| Llama base | 1 | — | — | 0.00 | 0.00 |
| Llama instruct | 1 | — | — | 0.00 | 0.00 |
| GPT-4o | 1 | .21/.06 | .05/.01 | 27.35 | 9.24 |
| Llama base | 2 | .26/.01 | .02/.00 | 3.42 | 6.40 |
| Llama instruct | 2 | .26/.01 | .02/.00 | 3.42 | 6.40 |
| GPT-4o | 2 | .22/.06 | .04/.01 | 27.35 | 11.97 |
| Llama base | 3 | — | — | 0.00 | 0.00 |
| Llama instruct | 3 | — | — | 0.00 | 0.00 |
| GPT-4o | 3 | .13/.00 | .02/.00 | .85 | 8.76 |
| Llama base | 4 | .30/.13 | .06/.03 | 41.88 | 10.51 |
| Llama instruct | 4 | .30/.13 | .03/.01 | 41.88 | 10.51 |
| GPT-4o | 4 | .23/.12 | .07/.04 | 53.85 | 15.22 |
| Llama base | 5 | .27/.10 | .06/.02 | 38.46 | 10.55 |
| Llama instruct | 5 | .27/.10 | .06/.02 | 38.46 | 10.55 |
| GPT-4o | 5 | .23/.15 | .03/.02 | 63.25 | 14.84 |
| Schemato instruct epoch6 | 3 | .35/.27 | .22/.17 | 76.07 | 22.17 |

| 微调消融（均instruct） | epoch | GED raw/scaled | MSSIM raw/scaled | CSR% | BLEU |
|---|---:|---|---|---:|---:|
| Prompt2 | 4 | .39/.27 | .03/.02 | 70.09 | 20.11 |
| Prompt4 | 5 | .43/.28 | .04/.03 | 64.10 | 15.26 |
| Prompt5 | 9 | .33/.26 | .20/.16 | 77.78 | 23.40 |
| Prompt3 / Schemato | 6 | .35/.27 | .22/.17 | 76.07 | 22.17 |

因此摘要“up to76%”指选出的综合模型，表II中Prompt5实际CSR最高77.78%，BLEU也高于Schemato；不能声称Prompt3在每个指标最优。76.07%对应117例中的89例可编译（由百分比和分母计算），GPT-4o P5为74/117；这不是89例严格连接全对。平均GED .35本身表明总体连接距离仍大。摘要1.8× GED来自scaled .27/.15；4.3× MSSIM来自约.17/.04，都是各指标最强预训练基线的比较，非所有指标同一prompt。

## 6. 曲线、实例和局限

- p5 Fig.3：四个prompt的training loss持续降，validation约epoch3后出现overfit；正文因此改用结构/图像指标选择epoch。p6 Fig.4 GED×CSR按规模画0–10 epoch，复杂图明显更差，训练早期增益后饱和；Fig.5 MSSIM×CSR在P3/P5明显好，作者将之归于sheet size信息。
- p6 Fig.6：输入是一条四端transmission-line样式`T1 ... Td=50n Z0=50`加V1/RS/RL，caption称transformer circuit；不要依据caption把T1误判成已验证的磁耦合变压器模型。Schemato给出另一种几何布局，作者报告此例GED=1；Llama P5图错，GPT-4o所有prompt都无法编译。
- p6 Fig.7：五组件RC带通滤波器。Schemato与reference布局不同而作者称GED=1；基线图有大量多余/错误线和错配symbol。该图只能说明所展示两例的结果，不能把展示样本推广到全117例。
- p6 §VI：明确承认>5组件难准确连接；5,227/9,907 train原图至少含一种出现次数<10的组件（作者说“samples contain components that appear less than10 times”），不是5,227种罕见器件。后续方向为更大数据、mixup式组合、层次分解、image→digitized schematic；未实际完成这些。
- 无训练多seed方差、置信区间、用户readability study、逐拓扑完整pass数、严格source字段保持、独立negative mutation、真实模型Q或大规模hierarchy验证。greedy输出没有保证wire接到真实symbol pin、不会short/open、不会漏bulk/模型。跨编辑器普适性亦未展示。

## 7. 对我们有用的组件思想与禁止混用之处

| 可借鉴组件（未来设计线索，不是本次实施） | 如何服从source-faithful generator | 与本项目现有/冻结工作的关系 |
|---|---|---|
| 文本schematic作为可编辑输出接口 | 保留immutable SourceFacts；独立从实际saved artifact解码；符号geometry/typed pins来自真实库 | 与现有drawio/native产物和A115 saved_observer重叠；格式本身不新 |
| paired human-layout训练信号/轻量proposal | 只提议placement/ordering；不让生成器改写源device/model/role；candidate需硬门禁 | “LLM netlist→schematic”已被P02直接覆盖；若引入模型，只能作为已知组件 |
| 顺序置换增强/变形健壮性 | 打乱实例/statement次序后比较固定端点关系与功能布局；分清source dialect合法性 | 可作为以后确定性transfer/robustness设计，不能现在新增实验或计入独立source |
| 多轴报告与全分母 | 分开S、P、N、L、Q，fail/blocked/unsupported不可从denominator删除 | A115已有更严格契约；scaled GED仅可作为描述性辅助 |
| 显式提供格式/符号语法 | 输出schema/坐标单位/rotation/pin几何可冻结，不要求模型猜symbol size | 几何库必须actual版本绑定；未知schema阻断，不能猜bulk |
| reference extent的消融启示 | 若未来使用参考图信息，须单列reference-assisted track；主生成输入不含official坐标 | A115禁止official coordinates进入generation，不能移植P3 oracle设定 |

最有价值的反例是：**可编译、近图、近像、保源、可读、数值正确是不同义务**。真实final文件须验证，不能拿token loss、前一候选或可编译率替代。我们的source model/parameter absence、固定role分区、实际ink clearance和required layout gates，正针对本论文没有覆盖的失败类别；这只是契约差异，尚不证明这些门禁都已在全框架实际闭合。

## 8. novelty重叠，精确到可主张的边界

- **已被直接覆盖**：netlist自动转可编辑原理图；LLM文本翻译ASC；人类配对数据微调；few/one-shot格式提示；native工具回编译后评估连接；以graph/image/text/compilation多指标报告；较人类图不同但拓扑等价的输出。
- **部分邻近**：利用human layout学习美学、不显式手写美学reward；层次分解只是p6 future work，不应记为已实现，也不能把“层次化”宽泛当我们的唯一新颖点。
- **本文没有展示**：source事实presence模型、固定实例/ordered-role端点分区而非最优graph match、source-independent actual geometry/native观测、防expected-incidence修复、边界/author label身份、参数/模型/调用类型保持、actual caption ink和whole-block clearance、source证明required functional layout及跨candidate/final gate、有限预算全失败保留及full/limited typed支持边界、原作者模型/bench闭合的Q。
- **谨慎定位**：潜在delta应是“在源语义不完整也不捏造的边界下，统一source-driven布局及实际保存/native独立验证，并测量严苛门禁下的覆盖和失败”，不能写“首次netlist-to-schematic”“首次可编辑自动图”“首次借助LLM/人图/graph回编译”。这只是对P02及当前局部文献的重叠判断，不是全球首次认定；必须等实现、冻结对照与真实证据。

## 9. 阅读ledger

页码均为PDF物理页1–7，与正文页数一致。逐页文本均已读：p1题目/摘要/§I；p2 §II–III与Fig.1；p3 Fig.2/§IV-A/B；p4 §IV-B/C/D含GED与SSIM/MSSIM公式；p5 Tables I–II、Fig.3、CSR/BLEU与§V；p6 Figs.4–7、§V/VI及rare-component局限；p7全部references（包括[22]building-block RL和[33]AMSNet2.0，后者是future image-digitization线索）。

实际渲染查看：`../../rendered_reading/P02/page-1.png`、`page-2.png`（框架Fig.1）、`page-5.png`（两表及loss Fig.3）、`page-6.png`（规模曲线Figs.4–5与电路Figs.6–7）。p3 prompt Fig.2已逐字文本核对；p4公式由文本读取；未声称另外视觉查看p3/p4/p7。所有pipeline/component图Fig.1/6/7实际看过。渲染输出在paper_library外部研究目录，原始PDF保持本地未push。

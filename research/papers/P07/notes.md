# P07｜PCBnet 完整阅读笔记（中文）

阅读日期2026-11-04（America/Chicago）；用户PDF5页含全部正文、图表和参考文献已读，p3–4渲染核对Fig.2/Table I–III。仅本地PDF，无外部数据取得、native调用或电路生成/仿真。本笔记为同family provisional分析；不构成完整查新或新增实现结果。

## 身份与任务

Zhen Huang、Yuhao Gao等，**PCBnet: A Dataset and Automatic Constructing of SPICE Netlists from Schematic Images**，首页 **arXiv:2608.27923v1 [cs.CV], 28 Aug 2026**。PDF未给本论文正式conference/journal接受信息，故记preprint，不因其参考文献中有DAC/ASP-DAC就称它为顶会benchmark。

论文面向**PCB schematic图→可结构化SPICE connectivity**。与缺陷检测的DeepPCB/HRIPCB不同；它也不是从网表做PCB placement/routing，不是坐标自由的netlist-to-readable-schematic生成，也没有实际保存原理图→native重新提取→独立source比较实验。

## 数据血缘与标签（p1–2 §II）

- **超过300**个real-world PCB schematic files，来自open-source hardware projects与EDA tools，包括KiCad、EasyEDA。没有精确design数、工程列表、上游project URLs、commit、tool/version、层级页数、同项目变体/fork去重或source→image→netlist manifests。
- 关键优点（p2 §II-A）：每设计由**原工程文件渲染image，并从原工程抽取对应SPICE**，作者以此保证one-to-one。相比教材图反推netlist，它至少声称存在更强的author-engineering provenance；但本次只读到论文主张，未拿到工程验证，不能把“correspondence”直接提升为每pin/每参数/模型闭包确真。
- 注解包括component bbox、pin locations、text regions、wire masks；component/text由预训练模型初始化再人工修正。pin/wire labels具体怎样从原native导出/人工获得、图/netlist冲突如何处理、双标与一致率没有说明。
- 报告**>50,000 component instances、150,000 wire annotations、100,000 text regions、400,000 labeled characters**；均为近似/下界陈述，没有逐class精确表。这些不是300个不同模型完整电路的数值GT证明。
- §II-B把图定义为pin节点V与electrical connections E。以pin–wire距离 `d(p_i,k,w_m)<epsilon` 建连；没有给epsilon数值、标准化尺度、junction/cross/label/hierarchy处理细节。数据定义与预测几何建连的叙述邻近，不应误读为原native真值只能由距离得出。

## 三阶段pipeline（p2–3 §III，Fig.1/2）

### 1. Visual Element Extraction（§III-A）

YOLOv11检测components；YOLOv11另找text regions，PaddleOCR认字。竖排text对原crop和90°旋转crop各OCR一次，按confidence选高者。原版U-Net默认设置分割wire成binary mask，再skeletonization得到one-pixel-wide wiring。没有training epochs/batch、图尺寸、wire阈值或detector AP阈值细节。

### 2. Structure Construction（§III-B）

按类别和几何layout估pin位置；规则依赖电阻/电容/IC等“consistent pin configurations”。pin与wire邻近则建连接图。没有证明任意多pin IC、反向/旋转、隐藏供电、原生symbol pin numbering/自定义库都被支持；如原始schema未知，不能靠几何“常识”恢复完整端口权威性。

Text-component先局部Euclidean nearest-neighbor，再三条约束：prefix R/C/U等与类别一致；水平/竖直alignment优先；local uniqueness避免一个元件被多个local text竞争匹配。输出component/pin/wire/text结构并写SPICE。名称前缀是消歧提示，不能成为Netlist2Schematic source type的唯一证据（例如当前项目Pot/QN边界仍由实际symbol/schema决定）。

### 3. Multi-agent Correction（p3 §III-C）

主体处理**OCR低confidence token纠错**，不是已证明通用电路拓扑多agent推理：

1. Gatekeeper：`c_i>=tau`直接接受，高疑似才走纠错。tau没给具体数值，也没报告confidence calibration/漏检高置信错误率。
2. Knowledge-guided LLM：检索轻量PCB knowledge base中的命名规范、1/l/I与O/0混淆、漏underscore及例子，约束生成合法token。
3. Multimodal image agent：规则不够时看text crop，文中例举GPT-4.1/GPT-5.4。候选只有比原OCR更高confidence才采用；未给跨模型置信可比方式、确定实际模型/API版本、prompt、调用预算、重试/失败规则或成本。
4. Component-aware pairing：结合Stage2匹配的component category限制token，如R/C。

这种分工是实际可理解的“专用视觉→结构→不确定文本局部修复”。不能从multi-agent标题推论它执行完整D/G/S/B、model/parameter/electrical truth校验。上下文知识修正常见名字有用，但也可能把不常见真实名字改成常见错误值；本项目必须保留原token、sourceauthority及修复理由，不能据此改source。

## 实验设置与指标（p3 §IV-A）

设计级train/validation/test = **8:1:1**；没有精确design数、split IDs、seed或project/fork隔离。设计级优于同图crop随机混入，但同upstream项目的不同sheet/fork仍可能跨侧；泛化独立性未证明。PyTorch，NVIDIA RTX3090、Intel Core i9。没有统计置信区间、多seed或速度/cost表。

组件检测mAP，text CER/WER/ACC，netlist connectivity accuracy定义为**正确恢复pin-to-pin connections的比例**。缺少mAP的IoU阈值、macro/micro聚合、edge false-positive惩罚、全图exact-circuit率、net partition/有序pin严格率及对未连pin的处理。因此84.47不能写成84.47%电路完整正确，亦不是Netlist2Schematic全部S/P/N/L/Q通过率。

## Table I（p4，全部百分比）

| Method | Comp. mAP | Wire IoU | Conn. Acc. |
|---|---:|---:|---:|
| Ours (PCBnet) | **94.54** | **93.70** | **84.47** |
| GPT-5.4 | 34.28 | – | 8.74 |
| Claude Opus4.6 | 29.63 | – | 7.91 |
| Gemini3 Pro | 33.05 | – | 9.26 |
| DeepSeek-V3.2 | 27.17 | – | 7.02 |
| Qwen3.5-Plus | 29.44 | – | 8.01 |

正文§IV-D把93.70称wire extraction accuracy，表头明确是**IoU**；应按表记录IoU而不是泛泛像素accuracy。正文说即使给cropped component regions，通用模型仍约30%“accuracy”，与表mAP措辞不完全一致；未列prompt/schema/调用budget，不能直接继承为对等净架构胜出证明。

## Table II（p4，OCR引擎对比）

| Setting | OCR | CER% | WER% | ACC% |
|---|---|---:|---:|---:|
| Full Image | PaddleOCR | 21.35 | 37.40 | 78.65 |
| Full Image | EasyOCR | 60.34 | 94.68 | 39.66 |
| Full Image | Tesseract | 22.34 | 42.16 | 77.66 |
| Full Image | DocTR | 22.99 | 50.00 | 77.01 |
| Full Image | MMOCR | 39.02 | 50.77 | 60.98 |
| YOLO+ | PaddleOCR | **6.33** | **19.04** | **93.67** |
| YOLO+ | EasyOCR | 49.90 | 85.83 | 50.10 |
| YOLO+ | Tesseract | **50.84** | **70.80** | **49.16** |
| YOLO+ | DocTR | 13.86 | 32.40 | 86.14 |
| YOLO+ | MMOCR | 16.61 | 33.10 | 83.39 |
| YOLO+ | TrOCR | 13.26 | 35.95 | 86.74 |

**不能照抄正文“across all methods improves”**：Tesseract在YOLO+下CER/WER更差，ACC77.66→49.16；TrOCR无Full Image对照。正文“Full Image WER typically above40%”是概述，Paddle为37.40。所有可见ACC恰为100–CER，故没有足够定义把它称作whole-word、whole-text或whole-design exact accuracy；应写作者报告的ACC，与CER并列。文字识别98.57不等于电路端口/电气98.57。

## Table III（p4，累加ablation）

| 累加模块 | CER% | WER% | ACC% |
|---|---:|---:|---:|
| YOLO+PaddleOCR | 6.33 | 19.04 | 93.67 |
| +Knowledge-guided LLM | 4.07 | 8.45 | 95.93 |
| +Multimodal Image Agent | 2.52 | 4.67 | 97.48 |
| +Component Pairing | **1.43** | **3.59** | **98.57** |

仅有累加链，未报告每模块独立移除、端到端connectivity的对应ablation或统计误差；可说低confidence文本组合修复效果改善，不能确定每组件对最后84.47的独立因果贡献。也没有把人工修正dataset与模型预测严格分离的逐案错误报告。

## 图例与真正电气权威性

Fig.1概览、Fig.2流程只放低分辨率dense PCB图和示意性SPICE文本。Fig.2输出文本可见重复R1/C1及拼接式行，图为pipeline示例，不能作可运行deck或严格电气正确性的证据。论文没有endpoint-complete真实native保存文件、source/export audit、模型定义、include closure、作者bench、数值波形/OP/AC/TRAN结果，亦无bulk/pin-number/hierarchy严格保持表。

原工程导出主张比纯图片推断更有希望，但工具能render和export不自动证明SPICE覆盖所有PCB元件/IC黑盒/层级、未省属性、所有symbol有model与仿真接口。数值Q仍需原项目、精确模型/bench与工具语义闭合，不能以原工程存在或同名part推定。

## 开放资源（严格区分明确与缺失）

- 本PDF唯一对应本文的外部URI为首页 <https://arxiv.org/abs/2608.27923v1>。
- **全文/参考文献/PDF annotations没有PCBnet dataset或code的明确URL**，也无release/version/license或原工程项目清单。不要猜GitHub地址，不因“introduce dataset/benchmark”就说已能下载。KiCad、EasyEDA只是在§II-A点名来源类别，不是论文给出的精确数据入口。
- p5引用EasyOCR <https://github.com/JaidedAI/EasyOCR> 与docTR <https://github.com/mindee/doctr> 是依赖工具链接，不是PCBnet资源。AMSnet系列引用也不能替它提供PCB source清单。

## 对source-faithful Netlist2Schematic的借鉴、差异与benchmark用途

可借鉴：先记录component/pin/net/text证据再组合；低confidence局部复查；source工程与render/export建立显式对照。可作为将来caption/author-label审查或PCB图像oracle的组件想法，但**prefix/最近距离/LLM纠错不应覆盖真实source字段**。真实native已提供pin schema时，直接保留原schema，不必从图片重新估pin；独立观察器要读实际保存数据，不能用source期望incidence补缺断线。

重叠已明确存在：视觉+结构建图+RAG/多agent纠错、pin-level graph、image-netlist pairing。可检验新差异仍应围绕坐标自由网表生成、source-presence、固定角色/native partition及最终可读性；不声称首创整个pipeline或“first automated schematic”。本文方向相邻，不足以否定该差异，也不足以免除DAC所需比较与实证。

若以后拿到官方source release，PCBnet可能是四篇里**最有潜力提供真正原工程血缘和异域PCB组件/密集标注**的候选，尤其R/C/L/diode、multi-pin IC、power/net label、rotated text。但目前缺权威入口与source manifest，**只能列待核来源，不能新增已取/可跑/独立/顶会benchmark分母**。>300并非已证300独立上游项目；design-level8:1:1并不证明project/fork heldout。应先核原native、模型closure、pin编号/可支持schema、许可证、项目族去重，再决定full structural还是limited；不可用90%+局部指标掩盖不支持项。

本次暴露仅PDF Fig.1/2所示dense-board示例与结果表，未打开任一新dataset工程。它们及同项目图族不能进入后续新盲TEST；未获取的300余项目保持unknown与封闭，不能为了凑“四套”绕过现有MULTI_BENCHMARK_PROTOCOL_v1的frame/run freeze、curator隔离或A115无campaign授权边界。

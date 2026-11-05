# 八篇论文的基准来源、重叠与验证能力

状态：FROZEN_RESEARCH_GUIDANCE_V1；仅冻结本次研究总结，不是生产设计或实验授权。

审读日：2026-11-04 America/Chicago；审计文件时间使用 UTC 2026-11-05。状态：文献分析与既有冻结协议的对照，不是新数据准入、实验登记或来源解封。原始 PDF 身份、版本和 SHA 见 [CATALOG.json](CATALOG.json)。本文没有读取 reserve。

## 不能混为同一个“权威性”的五件事

1. 论文由作者正式发表或上传；2. 数据由该论文作者正式发布；3. 电路图由原设计者绘制；4. 网表有完整、可独立核验的端子/模型/参数/bench；5. 数据可公开再分发。任一项成立都不自动推出其余四项。顶会论文也可能使用已存在的数据；官方重录图也不是原作者 native 文件。

“四个基准”的最小计数单位应同时报告 **release family / 原项目或书籍图页族 / 拓扑族**。不同论文名称、文件扩展名、同一电路的 Book/Cadence 两个视图、裁剪、增强、不同模型的预测，不增加独立电路或独立来源数。

## 论文与数据血缘矩阵

| 论文 | 原文支持的数据来源与规模口径 | 和其他材料的关系 | 最强可用事实与缺口 | 对当前项目的处理 |
|---|---|---|---|---|
| P01 AMSNet，实际 2405.09045v2 | Razavi、Sedra/Smith 教材；人工标 50 页后检测/连线；p3 称 net 人工核验并纠错；Fig.5 标 894，柱数合计另见阅读笔记的冲突 | 与 P03 同两本教材；P04 继承 AMS 系列且含 Razavi；P05/P08 使用或比较 AMSNet | 图像及推断/纠正结构标签；没有尺寸时使用默认参数。无原作者 native/model/bench 闭包证明 | 不把默认值当原值；AMS archive 仍保持关闭。论文图例已暴露 |
| P02 Schemato，2411.13899v2 | 训练来自 GitHub + LTspice XVII；27,092 初始 ASC，过滤后 10,428，训练 9,907/验证 521；测试 Mick 122 中过滤 117 | **Mick 就是 Schemato 的官方测试来源**，不是两个独立基准；5 倍重排增强不是 5 倍独立电路 | 真实 LTspice ASC→netlist 编译，但预处理删除 .lib/.model 等、改模型字段、移注释；Prompt3/5 给参考图 sheet extent | 已有 Mick 全族 DEV。原 ASC 可保留更强源事实，但不能把论文预处理指标改称原模型数值正确率 |
| P03 Masala-CHAI，2411.14299v3 | Razavi + Sedra/Smith，约 2,100 图；默认参数；另在约 800 AMSNet 图上报告图相似度 100% | P01 同教材，且有直接 AMSNet 再评估；与 AG 等教材图存在待逐案去重风险 | 图像检测/40px 聚类/LLM/反馈生成标签；不是原作者网表。论文承认 cluster 人工一致性核查 | 保留 generated annotation 血缘；100% 图相似不是严格角色/参数/native/Q 完全正确 |
| P04 AMSnet 2.0，2505.09155v1 | 2,686，Razavi + 2024 中国研究生 IC 创新竞赛 EDA 赛；人工框、逐线/net、交叉标注 | AMS 系列；与 P01/P03 至少共享上游教材。新增竞赛来源不等于已证明所有样本独立 | 图像/位置/结构标注；OpenAccess 是**从检测位置重建**的数字图，不是原设计者工程来源；原模型未闭包 | 适合以后获准的图像/结构或重录布局轨；不以 OA 扩展名把 derived native 升级 original native |
| P05 Image2Net，2508.13157v2 | 2,914 图，12,086 朝向标注，104 有 JSON netlist 的验证图；书/论文/web 多风格 | CI2N 是当前 frozen family；当前 pinned release 有 122 JSON/PNG，和论文 104 的版本口径不能抹平；上游书图族待判 | 手工检查的有限结构；NED 合并 MOS D/S，source 正负端有 voltage_lines 例外，passive 正负也合并。不能推出严格四端/模型/bench | 现有两例只进 limited S/P/L；原出版物族仍 unknown，TEST 不开 |
| P06 EEschematic，2510.17002v1 | inverter、5T-OTA、telescopic cascode，各 10 次；预制 analog substructure examples | 三个已知小电路，不是额外大型独立 corpus；常见 OTA/inverter 也不构成拓扑新颖性证据 | JSON placement/routing + visual loop；人工 correctness/aesthetics，未给同文件独立 native/原模型仿真闭环 | 可比较方法思想；30 trials 不能报告成 30 种未知电路或跨家族验证 |
| P07 PCBnet，2608.27923v1 | >300 PCB 原工程，KiCad/EasyEDA/open hardware；原工程渲染图并导出网表，设计级 8:1:1 | 上游具体项目未列，无法确认与已暴露工程/其他库无重叠 | 原工程血缘在论文描述上较强；当前 PDF 无可核验项目 manifest/release pin/数据链接/模型闭包，邻近阈值也未形成 strict 接触规则 | 可作为未来候选线索，当前不能登记为已拿到的第四个官方完整源基准；不抓取新 corpus |
| P08 Circuit-Think，AAAI-26 | 3,100 image–netlist pairs，2,500 train/600 test；数据构造引 **Gao et al.2025 AnalogGenie**；另评 AMSNet/AMSBench | 不是可以直接计成 AG 之外的独立 family；确切筛选、增补和重叠比例需 release manifest 才能定。AMSBench 的 QA 任务也不是新的 netlist→schematic 同任务测试 | 人工专家结构标注、推理轨迹与训练 reward；图一致性为自身 reasoning↔answer；例图输出是简化序列，不证明完整可仿真 SPICE | AAAI 主会身份和数据独立性分别写。当前 AG 全族 DEV，不因换成 Circuit-Think 名称恢复盲性 |

直接原文定位：P01 pp2–3、p5 refs10–11；P02 pp2–4；P03 pp3–5、p7 refs24/30；P04 pp2/4–7；P05 pp2–4；P06 pp2–4；P07 pp2–4；P08 pp3/5–6、p8 Gao 引用。页码为 PDF 顺序页。详细审读见各目录 notes.md / READING_LEDGER.json。

## 关键重叠关系及其证据等级

| 两者 | 已知关系 | 不能从现有证据推出的结论 | 防泄漏决定 |
|---|---|---|---|
| Mick ↔ Schemato test | P02 明确给出 Mick URL 与 117/122 | 不能算两套数据、不能把已看 Mick 变成未看 Schemato | 同 family，同原项目/DUT 身份 |
| AMSNet ↔ Masala | 同 Razavi + Sedra/Smith；P03 直接对 AMSNet 约800图评估 | 不能声称两个 release 全相同，也不能假设全独立 | 教材/图页族与严格角色拓扑去重；未知保持 DEV/unknown |
| AMSNet/AMSnet2 ↔ Masala/AG/CI2N | 已知共享教材或教材图可能来源 | 无逐图 manifest 不能给重叠百分比，不能将“可能”写成已证实同一图 | 上游图页族保守分组；不为本分析打开新样本 |
| Circuit-Think ↔ AG | 数据构造唯一相关 Gao2025 引用明确为 AnalogGenie | 不知道其 3,100 如何从 AG 筛选/修订，也不能断言每对完全相同 | 不计独立来源；确证源前不可新盲测 |
| AMSnet2 OA ↔ 其原图 | OA 由图像检测位置重建 | OA 不能作为独立于同一图像识别管线的原作者 oracle | 同一条衍生链，重录视图 |
| 同一源的 ASC/PNG/JSON/SPICE | 不同表示 | 不增加样本数、不能随机拆 train/test | 一起分组 |
| SG mirror ↔ 上游项目/NSX/TT | frozen protocol 要求上游归因；SG09 child 有 Sylvain Munaut credit | 不凭 SG 仓库名确定独立作者 | 依现有归因和授权 curator 去重，reserve 仍关闭 |

## 当前四来源计划：真实可交付范围

现行权威为 [冻结协议](/workspace/n2s-cloud/continuation/benchmark-design-astra-01/PROTOCOL_FROZEN_v1.md) 与 [source 准入包](/workspace/n2s-cloud/continuation/benchmark-curator-resume-01/ADMISSION.md)，本文不替换它们。

| 当前 family | 发布/会议身份 | 本轮准入事实 | 可得结论边界 |
|---|---|---|---|
| AG | 作者 release；ICLR2025 论文关联有作者声明/文献，冻结目录保留 OpenReview API403 未独立复核事实 | 2 opened、2 full structural；6 个四端 BJT /17 个四端 MOS；缺尺寸/原模型定义/bench；Book847 多一个 image-only IBIAS | 原图映射 core scope + source structural；不是原始数值 Q，AG 全族 DEV |
| Mick | 原作者 LTspice；Schemato MLCAD2025 测试来源，DOI 已在冻结目录登记 | 3 opened、2 admitted；22/6 symbols、51/13 ordered terminals；coordinate-free manifest 已核对64 pins | 原 ASC/ASY 静态事实；未运行 LTspice 原生提取；ngspice 不能替代 LTspice original-native claim |
| SGAnalog | 作者聚合 release；NeurIPS2026 AI for Chip Design workshop，非主会 | 9 opened、2 admitted；14/13 expanded leaves；top 图为 blocks；原子图/库/模型版本仍有具体范围限制 | 可测试层次保存与新元件范围；不能以 top 图验收 flat transistor layout；原模型 Q 未解决 |
| CI2N | 论文作者 release；当前未确认顶会主会 | 8 opened、2 limited；5/17 components、11/49 ports；未知原出版物族 | limited S/P/L；不伪造完整 SPICE，不并入6例 full 分母，不开 TEST |

已打开22个候选，准入 **6 full structural +2 limited**；准入不是生成/提取/仿真通过。现有55 ALIGN 记录另列（原39+13 primitive+3 alternate），不是55独立拓扑；全为已暴露回归。训练重排、重复视图、补充scope也不增加独立N。

因此现在可以准确称“多个作者 release、不同源格式和部分不同上游来源上的有界 DEV 支持验证计划”；**不能称已完成四套相互独立的顶会完整基准泛化**。P08 的 AAAI 发表不能补足独立 corpus；P07 的原工程来源宣称也不能替代实际可用 release。若日后确需四套独立顶会基准，先另行解决源 manifest、任务一致性与上游去重，再登记新增研究范围；本轮不扩库、不借 reserve 凑数。

## 评估分母和论文指标互译

S=源/独立oracle；P=最终保存物理图；N=实际native提取；L=功能布局/可读性；Q=原模型数值。未提供、不可观察、工具阻塞、范围外与失败分开。既报 pass/applicable，也报 pass/selected，保留未生成、超时和全部历史失败。

GED/NED/F1/Jaccard/CSR/SSIM/人工 aesthetic 分别只能作为其定义下的诊断。P05 的 D/S 合并会漏掉我们必须拒绝的端子变异；P04 允许元件/网名置换的最佳 F1 不等于固定实例验证；P02 的编译成功不证明模型保真；P08 的推理与答案一致不证明两者与原图都正确。允许无可见命名的内部网做 **固定实例、有序端子 partition** 比较，但不能把预期 net name 贴回每个断开的观测岛。formal/实际作者标签需要词面身份，原始内部名字保留在 SourceFacts；无需为满足内部命名观测而强制给每条网加可见标签。

所有论文 PDF 图例在本次阅读后属于已暴露参考材料。没有读取某个 release 的其他样本，不等于其来源独立性已经证明。尚未获得的数字、模型、源接口和未决许可均不由本文补全。

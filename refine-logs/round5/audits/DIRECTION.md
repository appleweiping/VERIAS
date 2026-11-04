# Round 5 接续设计决定与执行合同

日期：2026-11-04 UTC。审查基线：Netlist2Schematic `3e9bdd54d6757851122bb9365990a87f4333b502`；ARIS `f76ec8d6b77792e2242cca049e08d0cbb7d54e19`。

本次只读审查源码、交接与现有证据，唯一写入是本文件；未修改框架、生成新电路或运行真实 EDA。性质为同属 OpenAI GPT 家族的设计咨询，`same-family / provisional`，不构成 ARIS 的 cross-family accepted verdict。没有可核验的独立外部审查返回时，不填写虚假的 reviewer PASS。

## 1. 继续什么，何处重新开始

用户当前目标是 ALIGN 官方图对的正确生成、逐对校对、按根因修复、全量不回归、ngspice 验证及新三栏 PPT。停止在此目标之外增加 baseline、论文、LLM 优势实验或重做全套文献流程。Round 4 原冻结实验和 TEST/DEV 记录完整保留；Round 5 全39逐对修复是明确的发展集工作，不再包装成未见 TEST 性能。

Claude 已完成的东西应直接复用：严格 parser/ledger、活跃的 `probe/m3` designer search、rule intent、布局路由、r3 certificate、展示副本与节点名、xschem/Netgen 路径、层级绘图、9项 ALIGN-Ref 标注及人工修订历史。Round 4 主要实验及12例展示输出已做完；额外17输入仅15图且声明无官方参考。Round 5 已完成的是39来源归档和 manifest，尚无 pair_check、inputs 决策、39对新输出或新三栏 PPT。云 onboarding 的18/39 primary parse与五管OTA smoke是新环境事实，不能倒推39对已验证。

推荐继续 `r4_run_designer --arms rules` 的成熟路径，补一个以39对 manifest 为入口的 Round 5 薄编排层。不要为了接续另建一套识别器、placer、verifier或大范围重构旧 skeleton。旧 SYNTHESIS 是改进前诊断；现存缺陷以实际保存图和当前代码为准。

## 2. 优先级与依赖顺序

| 顺序 | 必须完成的工作 | 完成证据 |
|---|---|---|
| P0a | 锁定基线、39 pair IDs、原文件 hash、版本与当前失败集 | 不变来源 manifest；本机版本与测试日志；无数据失踪 |
| P0b | 修复验证假阳性和导出对象错位 | NaN/Inf、缺分析、缺工具、非零返回码等负例被拒绝；真实镜像案例的保存文件与选择结果一致 |
| P1 | 图↔网表逐对审查；选 DUT/top、层级、方言、外部参数与模型边界 | `pair_check.json` 和 `inputs.json` 全39条；原文到规范输入逐行/逐器件映射 |
| P2 | 恢复本机 xschem、EDA Netgen、ngspice，跑既有 flat/hierarchy smoke | 本次工具版本、真实 log/raw；正例通过，保存文件 mutation 被拒绝 |
| P3 | 先小中电路验证统一路径，然后所有已具备明确输入的pair跑 seed 0；阻塞pair保留记录 | 39条 run ledger，成功/失败/阻塞全部有证据，完整输出链 hash |
| P4 | 按真实逐对缺陷修 rails/ports、pairs/stacks、层级表示、路由/标注 | 根因记录→通用修复→全39逐对回归；既有合格输出不退步 |
| P5 | 对具备条件的每对执行已登记的 ngspice profile；逐对官方图与展示图复查 | 原生网表/bench/模型/分析结果；缺模型、输入不一致或不可模拟原因清楚 |
| P6 | 从固定 manifest 生成新三栏 PPT，检查每页并附原文件/规范输入/输出证据包 | 39个 pair 主页面完整覆盖；失败页面不能混称完成；交用户人工复核后继续 |

P0b 与 P1 图审核可独立开展；环境恢复可与只读审核并行。批量输出只有在 P0b 完成后才具有可复用的验收意义。不要用“先跑所有然后全都 verified”代替这些前置工作。

### P0b 的具体修复范围

1. `simcheck._run` 保留 returncode、超时/异常、stdout/stderr 与实际输出清单。非零状态、明确 simulator 错误、缺必需输出不得 agree。空源、只有坐标向量、零器件或未实例化的 `.subckt` 不得构成有效 conformance/simulation。
2. 按请求的 analysis ID 与实际 Plotname核对；每项均有预期坐标、向量、点数和有限的实部/虚部。未知/空 analysis 请求拒绝。两侧比较集合及 rename 一一对应，碰撞/额外/缺失的目标向量明确失败，不能字典覆盖后通过。
3. 时间/频率坐标必须对应。op/ac通常可直接比；tran先用共同记录的采样网格，必要插值须预先声明方法、范围与误差，禁止为通过而放宽容差或跳过失败区段。
4. `reverify(sim=True)` 的 exception/缺模型/未执行必须使“要求仿真”的合成结论不通过；结构状态仍单列。没有请求仿真时，结构 verified 仍只表示结构合同，不能暗示仿真。
5. `run_designer_method` 的最终 `sch` 包括方向 normalize结果，应明确返回/保存 `selected.drawio` 及其 hash。exporter只读取此文件，不通过 `selected_idx` 重建，也不再次盲目mirror。candidate pools保持原样作诊断。由展示转换得到最终交付图后，所有 certificate、native、layout评分、PNG/PPT都绑定最终保存图 hash。
6. 批量 runner、parser、exporter在所请求工作失败/缺项时返回非零或由严格编排器统一返回非零；“进程退出0”不替代逐项检验。旧脚本兼容路径若保留宽松退出，Round 5必须显式检查每条行级状态和39个唯一ID。
7. 修复 `on_d[7] -> on_d_7_` 等名字转义：可逆映射、碰撞检测、native实际端口存在性/顺序检查同时成立。sidecar不能补回被删的端口或连线。

## 3. 输入与官方图校对合同

### 来源和范围

原始39对与所有原图、原网表永不覆盖；manifest的“文件同目录配对”不是“图电气正确且完全匹配”的结论。官方图可以是原作者提供但有省略/错误/不同版本的图。出现图与网表冲突，分别记录，不得为了让两边看起来相同而偷偷改电路。

最新 `dataset-audit.md` 已记录固定 ALIGN commit 的完整 tree：2703项、`truncated=false`，全部可直接配对的官方原理图已被39对覆盖；结论是“该固定版本同源独立官方图对新增0”。93个本地源文件hash与manifest相符，源网表的CRLF检出换行与上游git blob需分开说明；40个图文件只有35个不同blob，不能称39个独立拓扑。保留检索 tree、候选筛除理由；版图或说明PDF不能冒充电路图。额外17例留作既有回归资料，不冒充新官方三栏样本。

该审计提出的官方Xschem外部样本具备另一个来源的价值，但在当前ALIGN-only问题锚点内不纳入主交付。没有必要为了新增数量而改变来源边界。若用户后续明确扩大来源，可另建独立来源分组；现阶段保留其来源调查记录即可。

小例优先使用39中已有的 Generalized 5t、lv_cas、cm/cascode、telescopic，以及规范化后的 adder/TIA等。名称“五管”不决定器件数：有明确偏置支路时应如实包含第六管。若需要更小的说明例，可以从已有官方图裁剪**完整可识别的子电路**，且精确提取相同实例、全部跨边界网络为端口、保留bulk/参数/层级上下文。记录parent pair、原图hash、crop矩形、实例集合、cut-net→port映射和完整父图位置。标为“官方原图的派生子电路”，仅附页，不计新增独立官方pair，也不作为独立泛化样本。不能将相似拓扑拼成“对应官方图”。

### 每对必须留下的决策字段

`pair_id`；original netlist/image路径及hash；图页/选图理由；`image_kind`；`reference_scope`；chosen source及top；ordered ports与globals；DUT/testbench分界及每项纳入/排除理由；hierarchy policy；原/目标dialect；转换版本及source spans；实例与网络可逆映射；参数与include依赖；primitive pin schema来源；预期器件数/类别/层级；图中device→source对应；不匹配/未辨识列表；结构与仿真适用级别；review evidence与status。

图审核先按器件/宏块身份、pin与net关联、端口/rails、参数可见性确认同一scope，再看左右/上下、成对关系、共享轴、stack列、信号方向、bias位置、clock/label、junction与层级符号。不能先照图片排版后补连线依据。

输入状态可为 `ready`、`needs_normalization`、`needs_scope_decision`、`source_reference_conflict`、`external_model_or_parameter_missing`、`unresolved_primitive_semantics`。每个字段的unknown如实保留。39条全覆盖与39条可接受是两个不同门槛。

### 规范化边界

采用受限、可审计的方言适配层接现有严格IR/ledger；只接受已实现且有测试的语法。不要给 parser加广泛 permissive/allow_blackbox开关来扩大绿灯数量。原文件保留；规范输入是明确的派生物。每个原语句都必须 classified：保留、语法等价转换、抽取到bench、明确不支持。

Spectre/混合方言必须保持case、数值后缀、参数scope/precedence、continuation、global、subckt边界与pin order。显式master和方言上下文优先于实例首字母：TIA的 `N1 ... nmos`、`P1 ... pmos` 在当前混合语法中不能仅凭N/P判为OSDI/未支持器件。转换为SPICE合法实例名时保存原名双射。`.PSS`可属于非绘图的分析context而单独归档，不可声称ngspice执行了PSS。

X调用 `nmos/pmos` 只有在明确的primitive declaration/来源映射及四针脚合同下才能作为MOS；不能将任意未定义X子电路猜成晶体管。外部符号参数应保持符号与来源，发现官方参数文件则固定并引用；没有数值不阻止**明确支持的符号结构保存**，但不得声称完成数值仿真。不能自造 `c0=1p` 或尺寸以换取通过。

三/四端电感、三端PDK电阻/电容、moscap等保留所有端口/模型/尺寸。缺真实定义时可输出带有原pin序的opaque symbol并验证接口合同，但必须标“块接口已保存，内部电气模型未验证”。这不能满足全部leaf电气保真，也不能把多端器件压成两端无源后计成功。

### 全39逐对行动表（规划，未冒充图片审核结果）

以下沿用原ID；“18已parse”仅说明当前loader接受，表中的图scope、DUT裁切与官方对应仍须实际核对。除明确证据外不提前宣布任何pair最终ready。

| pair_id | 输入决策/下一项检查 |
|---|---|
| ex_double_tail_sense_amplifier | 保留examples原14管输入；PDF逐器件映射；与CDB12管版本单独处理，不能假定完全重复 |
| ex_high_speed_comparator | 保留原15管；核对图中的命名/节点映射及clock/反相输出角色 |
| ex_high_speed_comparator_charge_flow | 独立保留原15管与variant参数；官方图与上一对同hash，逐项确认覆盖差异 |
| ex_switched_capacitor_filter | 原32器件与官方抽象层级核对；clock/OTA表示先定scope，保留所有子cell电路 |
| ex_telescopic_ota | 原10管；核对id、ground、bias端口及bulk，作为小中stack回归 |
| ex_telescopic_ota_guard_ring | 原10管，图与上例同hash；核对端口及guard-ring是否纯版图约束，不抹去差异 |
| cdb_tb_single_ended_ota_testbench_2s_ota | 明确DUT；8MOS+R/C；追溯c0/r0与尺寸外部参数，允许符号结构状态，未绑定不得数值仿真 |
| cdb_tb_single_ended_ota_testbench_5t_ota | 明确DUT，当前6管；保留bias管，参数外部依赖与原图逐项对照 |
| cdb_tb_single_ended_ota_testbench_cascode_ota | 明确DUT，10管；核对vb2、bias与bulk，参数分结构/数值两级 |
| cdb_tb_single_ended_ota_testbench_cm_ota | 明确DUT，10管；核对mirror分支和输出侧，保留外部符号参数 |
| cdb_tb_single_ended_ota_testbench_lv_cas_ota | 明确DUT，8管；核对低压cascode层级、vb2与器件尺寸context |
| cdb_lfa_cascode_current_mirror_ota | 当前27包含源/负载且ports为空；根据图定DUT器件及bias/负载边界后显式包top |
| cdb_lfa_comparator_clocked | Spectre规范化；图中的NOR用hierarchy页/符号并保留真实定义，不与flat管图作无说明比较 |
| cdb_lfa_comparator_not_clocked | Spectre global/instance语法规范化；核对是否整图或单DUT，不能简单删global行 |
| cdb_lfa_current_mirror_ota | 当前17含12MOS与bench；dataset图审核确认原图为12MOS核心，提取准确核心并保留I/C/3V作为图外bench及其端口边界 |
| cdb_lfa_five_transistor_ota | 6个X nmos/pmos；建立显式primitive pin映射，选择本DUT，testbench单列 |
| cdb_lfa_five_transistor_ota_stacked_single_ended | 当前17含bench；按图提取stack DUT，保留并联/串联与m/nfin语义 |
| cdb_lfa_five_transistor_ota_v2 | 当前11含6MOS与bench；依赖ASAP7绝对include缺失须披露，图与five_transistor共享不能假设参数一致 |
| cdb_lfa_fully_differential_telescopic_ota | 归档.PSS分析；选择已定义telescopic top；检查vbiasn/vbiasp等子ckt内部bias是否未导出/未绑定，禁止自动接外部bias |
| cdb_lfa_non_overlapping_clock_generator | Spectre/parameters及逻辑层级规范化；保留时钟反馈/延迟级，tran优先 |
| cdb_lfa_switched_capacitor_filter | 76是整bench；根据官方scope选择filter/OTA/CMFB/clock边界，记录所有被抽为端口的驱动；与examples32管不预认同一完整电路 |
| cdb_lfa_telescopic_ota_fully_differential | dataset确认官方图是与ex_telescopic相同的10管核心；主三栏选精确OTA子ckt，完整VCVS/continuous-time CMFB另存图外scope，不作整系统DF |
| cdb_lfa_telescopic_ota_fully_differential_sc_cmfb | 53是整bench，dataset确认官方图仅共享10管OTA；主三栏选精确OTA核心，保留SC-CMFB/clock全系统原文与图外声明，不能拿53管整体与10管图打分 |
| cdb_lfa_telescopic_ota_stacked_single_ended | 42含bias及bench；图展示的bias生成电路必须保留，不能仅取主OTA为更易通过 |
| cdb_pm_charge_pump | Spectre语法/层级规范化；核对up/down、pump节点和供电，使用适当switching激励 |
| cdb_pm_gate_driver_dldo | 两张原图逐一识别block vs transistor范围；选与Netlist.txt相同scope的一张主图，另一张附证据 |
| cdb_pm_sc_dc_dc_converter_3_1 | 原DUT+单独bench；X primitive与cap/multiplier模型边界明确；保留开关相位与端口 |
| cdb_rf_bandpass_filter | moscap等未定义模型和多端primitive先审pin合同；可能仅能block接口验证，不能虚构有效C数值 |
| cdb_rf_lna | 三端电感/电阻/电容与RF MOS真实模型缺口；保留substrate端，若无定义标模型受阻 |
| cdb_rf_mixer | 多层级X MOS/primitive；先建立准确层级与pin-map，再决定展开/宏块对齐官方图；不能仅为通过扁平化猜测 |
| cdb_rf_oscillator | 四端ind、moscap、capbank层级和bus名；opaque接口或真实PDK模型二选一须明确，不能降阶为理想LC冒充原电路 |
| cdb_wl_adder | 比较adder.sp与Netlist.sp：后者含stacked subcell且参数不同；按原图pin/实例/参数选定，保留另一版本与差异证据 |
| cdb_wl_double_tail_sense_amplifier | 当前12管，与examples14管不同；明确独立图对应及clk/clkb、in/out/rails映射 |
| cdb_wl_linear_equalizer_2_switches | 混合subckt/ends、R/C语法规范化，保留完整2-switch控制端与参数 |
| cdb_wl_linear_equalizer_4_switches | 同上，4-switch控制不折叠；与2-switch分开验收 |
| cdb_wl_single_to_differential_converter | 规范化明确DUT；核对输入耦合/负载边界、差分输出命名，已有extra结果仅作回归参考 |
| cdb_wl_transimpedance_amplifier | 按显式nmos/pmos master转换N/P实例首字母并保留原名；核对反馈R及4MOS stack |
| cdb_wl_variable_gain_amplifier | 规范化DUT与参数；vout不可误认rail，gain控制端必须保留 |
| cdb_wl_variable_gain_amplifier_4_level | 支持有限parameters语法/作用域；逐级保留stage和控制接口，按图决定层级而非任意拆stage |

## 4. 正确验证边界：六个状态轴

任何页面、manifest和汇总都至少分开以下状态；总体“通过”只针对明确声明的合同，不能把其中一项替代其他项。

| 状态轴 | 可证明什么 | 不可据此声称什么 |
|---|---|---|
| reference_pair | 官方图与选定source的同一scope/器件/端口映射已核对 | 官方原图无误、未显示细节已证实 |
| input_preservation | 原文→规范化DUT的语义映射完整，符号参数/bench边界明确 | 缺失PDK模型已补齐 |
| saved_structure | 最终保存图的器件身份、类型、原model、完整参数、pin/net/ordered ports/global/hierarchy保持 | 波形/功能/工艺正确 |
| native_extraction | 实际xschem回网表与规定source的连接、名称/接口/属性比较；Netgen verdict单列 | 无保留的全参数PDK LVS、完全独立于转换器的数学证明 |
| simulation | 规定模型、bench、corner、分析、刺激下的实际数值一致 | 任意输入/工艺条件功能正确；PDK signoff；图布局相同 |
| official_layout | 逐项图对校对、可读性缺陷记录和已适用DF分项 | 电气/仿真正确；人类普遍偏好 |

### 结构门禁

项目r3 certificate和saved-file reverify继续保留；增加Round 5严格pin/属性证据，覆盖所有保存实例和所有属性。当前 `r4_native_lvs.name_bound` 允许MOS D/S交换、尺寸仅双侧存在时比较且不完整覆盖passive值，不能独自承担“全部针脚与参数相同”。默认要求named D/G/S/B及多端器件的每个pin按源语义对应；如某模型有明确可交换性，要列为显式例外，不能用通用MOS对称假设掩盖连错或bulk错误。

必须区分原source Netgen、规范化source Netgen与name-bound三项。`MATCH_PROPERTY_ERRORS`不是完整MATCH，`MISMATCH`不能由另一个检查pass抹掉。若原方言不支持，标 `unsupported_original_dialect`，记录经审计转换后对比的较窄范围；不能改标签为“原网表独立通过”。所有器件和参数缺失必须硬拒绝，表达式未解时保留表达式等价状态而非数值相等。

hierarchy symbol必须能追溯对应child定义和端口次序。只显示宏块时验证顶层图与所有child页面/定义；无法访问child内部时明确opaque scope。黑盒接口保存的成功不能算全晶体管验证。

### ngspice门禁与模型层级

源侧使用保留的原始DUT或经审计的语法转换DUT；输出侧必须来自**最终交付图→xschem真实原生网表器**。项目自己 `write_spice(c)` 的正反相同比较仅属内部回归，不能证明图线正确。两侧分别显式实例化top，并使用同一独立bench、供电/共模/负载、温度、model cards/corner、端口映射。保存实际调用、工具版本、源/输出deck、模型/bench hash、logs/raw、分析完成性和比较清单。

模型状态明确分为 `original_compatible_model`、`explicit_surrogate`、`model_missing_or_unsupported`。即使 `surrogates=[]`，显式传入的level-1仍是替代模型，不能写“真实PDK”。若nfin、nf、m、lr/wr等不能进入替代模型，则另存每项parameter transformation与限制，原始属性结构合同仍必须原样保留。没有工艺来源和兼容模型证据时不追求“所有39原PDK仿真通过”，也不通过随意公开PDK替换来冒充原工艺。

每对**运行之前**固定适用分析：线性放大器通常op/ac并视需要tran；latch/comparator、clock、SC/DC-DC主要采用有时钟及正确reset/初值的tran；oscillator需要启动条件和足够周期，未必适用线性ac。无意义分析标N/A及理由。所有请求分析必须完整成功；不能因失败临时降为只比op。

除了数值容差，要求源侧bench实际受激，关键输出/电流非空且有可辨识响应；空电路、全零未驱动、仅frequency/time相等不能证明功能。容差先固定，真实方程相同但自适应步长不同先查采样/精度，不随结果放宽。负例应选择有敏感度的端口/参数；某个对称改动波形相等仍应被严格结构合同发现。

浮空/奇异/不收敛可与结构正确并存。不可偷偷接地、补大电阻、加偏置使它通过；任何稳定性bench元件或初值均声明并做必要敏感性记录。输出“结构通过；原模型缺失，数值未运行”比伪造成功更接近用户目标。

## 5. 根因修复和全量不回归

先看真实图对，再按原因处理：明确的rail/port metadata及拓扑证据优先于字符串启发式；错误hard pair降级/移除必须有依据；差分/镜像/stack/反馈层级对齐官方设计；最后处理布线、gate bar、junction、labels、bus与节点名。不要先调漂亮总分掩盖错误连接，也不要把所有case写成独立坐标模板。

本轮允许依据官方参考修发展集，但每个reference辅助约束都需注明。若测试reference-guided模式，和默认netlist-only模式的输出/配置分开，不能把注入的官方坐标或手工关系宣称是网表自动推断。默认路径继续使用规则和可验证通用约束；只有当前失败有证据支持时增加新机制。

固定全39输入版本、seed=0、预算、求解器worker数与配置，按每对保存before/after。每次修复的最低门禁是：

- 全39均重新进入runner/审核ledger；可缓存严格未变且内容寻址的产物，但任何共享框架变更须实际重跑所有可执行pair，不能只跑修复案例。阻塞pair仍检查阻塞原因没有被静默放宽。
- 原合格pair结构/接口/属性/验证状态不得降级。原失败pair转成功必须有完整新证据，不能靠数据删减或校验器更宽。
- 用户可见的逐项缺陷不能新增；无missing devices/ports/labels、连线歧义、gate-bar侵占、错rail/错node-name等新错误。
- 9个已有可用ALIGN-Ref按分项/每对报告；没有对应标注的pair不用虚构DF。总平均提升不能抵消某对退步，未定义项仍N/A。镜像/排版可接受等价的判定预先固定且受端口语义约束。
- 新缺陷修复同时加入有意义负例：保存图断线/merge、交换port、删bulk/实例、改参数、模型缺失，及验证基础设施的NaN/缺分析等。不能只检验函数返回值或对实现逐行复刻。
- 继续 curated acceptance、tests/round4与触及模块现有测试；区分本机工具skip与pass。历史legacy失败集合单独冻结，新增失败不因历史“本来就红”被吞掉。

不要求每一细小编辑都重跑昂贵搜索：可将同一根因的连续修复组成一个候选变更，局部快速检查后再过完整门禁；完整门禁通过才能称该修复完成并替换交付。发现回归应修改或撤回该候选变更，不让pair质量以换一个总体更高分为代价下降。

已生成旧12主例/extra17输入是附加防回归资源，尤其mirror、bracket names、hierarchy和fixed_height/VCO旧失败；不可替代39主分母，也不强迫恢复历史所有研究跑量。

## 6. 交付门槛与停止规则

**审计可交付**：39原图/源完整；39输入决策和任何冲突有记录；所有可执行case已尝试；三栏PPT全39页有对应状态，失败页显示来源与明确阻塞，不显示伪造生成图。它可供人工指出问题，但不能称“框架全部修好”。

**框架修复可交付**：本次改动有根因证据；统一实现；已声明支持的39子集全部通过严格结构、展示、可运行native合同；每对官方画法无已知严重错误；全39逐对无回归；所有未满足项准确列出。对真实源文件冲突/缺模型的pair，不把修数据或虚构模型算框架修复。

**数值验证可交付**：每个可模拟pair实际完成预登记profile、finite/completion/coverage检查，并由保存图mutation或对应敏感负例验证链路；准确报告原模型与替代模型数量。其余逐对为model_missing、unresolved_params、source_error、no_valid_testbench、unsupported或nonconvergent，不计pass。

**用户最终验收**：用户在实际三栏PPT上逐对人工复核，反馈根因并继续迭代。当前代理不能替未来人工复核宣布“39全部无瑕疵”；自动检查通过也不等于所有读图歧义消失。

PPT以机器manifest为唯一输入：左栏为**本页实际生成的选定DUT网表**并注明提取/规范化，中央为最终保存图对应PNG，右栏为原官方图或明确标注裁剪。页脚仅pair id和短状态，例如“结构通过 / 原生通过 / level-1数值通过”或“结构通过 / PDK缺失，数值未运行”。每页绑定相同pair/input/output/image hash，防止图列错位。

复杂图不把网表随意截断后伪称完整：主页面展示可读的顶层/选定scope并明示“完整层级网表见附包”；附包包含原始全文、准确规范输入、所有child定义及必要放大页。小中电路尽量完整网表同页。保持39个主pair页，派生子电路和放大页仅为附页；无花哨主题、无研究演讲内容。

实际执行达到可修问题已解决、所有可用验证已跑、剩余确为源/模型/环境缺失时，应交具体证据和未完项，不把等待外部材料变成无说明的无限循环。源码/输出/回归记录齐备后即可交人工review包，无需先询问是否继续已有授权工作。

## 7. ARIS记录与下一步最小落地

使用实际ARIS版本的problem anchor、checkpoint、evidence/claim分离、raw trace与provisional身份规则；接续的是Round 5实现/验证，不从idea discovery或research-lit重启。最小持续记录为：本方向合同、`refine-logs/round5`状态/日志、逐对输入/输出manifest、根因修复记录、回归对比、工具与模型证据；复用已有文件，不重复产生互相冲突的状态文档。

已补读 `aris-process-audit.md`。其中一般研究路由推荐的近邻novelty、基线/方法比较、旧主arm与DEV/TEST冻结，不能覆盖最新Round 5的“不新增baseline、逐对查看全部图、接续未完、不写论文”授权。这些旧研究事实保留，当前按用户目标限定适用范围。实现技能的SPEC/ASSUMPTIONS/BUILD_NOTE与spine/rung回归、真实原图证据、PPT渲染后逐页看像素以及同族provisional规则直接适用。已由root开展的工具恢复和修复结果以其最新真实日志为准，本文件的基线风险不暗指它们修复后仍存在。

下一批可落地提交建议：

1. **验证基础设施**：simcheck完整性/finite/异常门禁＋focused负例；明确simulation与structure状态。
2. **同一保存对象贯通**：final selected artifact＋hash、export一致性、严格批量覆盖/返回状态；用真实需mirror案例验证。
3. **来源输入适配**：逐对scope manifest＋受限Spectre/混合语法转换＋可逆名称/primitive声明；先打通小/中代表case，再全39记账。
4. **真实工具链与全量首轮**：当前环境native smoke＋39 ledger＋适用仿真profile；输出第一份真实缺陷表。
5. **逐根因修复与交付**：每项完整不回归后替换输出；机器生成并逐页检查三栏PPT。

这些是实现顺序，不是已完成清单。仅已保存日志、真实文件hash和实际执行结果能将项目项从pending转为done。

主要依据：`CLAUDE.md`；Round 5 HANDOFF；Round 4 HANDOFF/SYNTHESIS与frontend notes；`/workspace/n2s-cloud/history-audit.md`、`ngspice-audit.md`、`dataset-audit.md`、`aris-process-audit.md`、`align-pairs-parse.jsonl`；实际manifest与选定原网表；`src/n2s/simcheck.py`、`reverify.py`；`r4_run_designer.py`、`r4_export_deliverables.py`、`r4_native_lvs.py`；`probe/m3/designer_search.py`、`drawing.py`；ARIS `shared-references/reviewer-backends.md`、`reviewer-routing.md`、`research-review/SKILL.md`。本文件对图像的新增具体事实明确归因dataset审计，未冒称自己完成了39图逐针视觉审核。

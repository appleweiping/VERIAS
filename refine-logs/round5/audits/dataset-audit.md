# ALIGN 数据与展示证据审计

审计日期：2026-11-04。代码与原39对未修改；仅记录现有证据、刷新严格解析结果，并下载少量官方来源供核验。本文没有把候选当作新增成功，也未重新生成已完成的实验或PPT。

## 结论

- 原39对必须保留原ID、源文件、manifest；其来源是真实ALIGN-public官方仓库。但“同目录的网表+原图”只证明来源关联，不证明每张图与当前选中网表逐针等价。
- 固定版本 `8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18` 的完整GitHub树共2703项、`truncated=false`。原39已覆盖仓库中可直接配对的电路原理图；未找到可直接新增的1–4器件官方ALIGN图。不能给反相器、buffer、common_source随意配一张同类电路图。
- 39对的严格加载为18成功、21拒绝，与现有 `n2s-cloud/align-pairs-parse.jsonl` 一致。拒绝有方言/PDK映射缺口，也有输入文件本身不自足，不能全归因于生成器。
- `round4_extra` 已做17个输入、15个可展示生成结果；这15张是本项目生成图，不是官方原图。当前本地没有任何 `.pptx` 成品，因此不能从脚本与图片推断新三栏PPT已做完。
- 要新增“小/中难度+可核对官方参考”，可扩展为官方Xschem源图来源；下文给出已下载并锁版本的具体候选。其原图须由作者 `.sch` 原样渲染，网表须由同一份 `.sch` 官方netlister导出并复核，不能与现有ALIGN同名输入混配。此路线尚未完成导出，不能报告为新增成功。

## 1. 来源完整性与重复

原manifest：`Netlist2Schematic/data/align_pairs/manifest.json`。6对来自 `examples/`，5对来自通用OTA测试平台的DUT目录，28对来自 `CircuitsDatabase/Sized_Netlists/`。93个源文件=40个图文件+53个网表文件。

- 93/93个文件本地SHA-256与manifest相同。
- 93/93条manifest路径及git blob与在线固定commit递归树相同。
- 40/40图文件原始git blob相同；53/53网表的本地CRLF检出换行转换回LF后git blob相同。这是Windows换行检出，不能误报数据被改坏，也不能声称本地网表与git对象逐字节相同。
- 40个图文件只有35个不同blob；39对不是39种独立拓扑。重复图需保留并标注variant，统计时按图/拓扑家族分组。

重复官方图：

| 共享图的ID | 影响 |
|---|---|
| ex_high_speed_comparator、ex_high_speed_comparator_charge_flow | 同一比较器图，后者是约束/charge-flow变体 |
| ex_telescopic_ota、ex_telescopic_ota_guard_ring、cdb_lfa_telescopic_ota_fully_differential、cdb_lfa_telescopic_ota_fully_differential_sc_cmfb | 完全同一10管OTA示意；后两者的完整测试平台/CMFB网表不等于这张图 |
| cdb_lfa_five_transistor_ota、cdb_lfa_five_transistor_ota_v2 | 同一6管（含偏置镜）图，目录名five-transistor不能当实际器件数 |

在线证据：[固定commit的树](https://github.com/ALIGN-analoglayout/ALIGN-public/tree/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18)。本地完整API响应：`source-audit/align-tree.json`。

## 2. 原图与输入的真实对应范围

构建脚本 `scripts/align_pairs_build.py` 是按目录、文件名选配，不做电气等价检查。`cdb_wl_adder`明确记录 `AMBIGUOUS: 2 non-testbench netlists ... first taken`，不能将其选择结果当已核实正确。

已通过直接阅读源网表与图像确认的范围问题：

- `ex_telescopic_ota` / guard-ring：网表10个MOS，原图10个MOS另画外部电流源Id。比较DUT结构可用，但要注明“原图含外部偏置示意”；不能把图中Id算成生成器漏画。
- `cdb_lfa_five_transistor_ota`：主输入6个MOS子电路，原图另含偏置电流源与输出负载电容。v2主输入则是完整11器件测试平台（6MOS+3V+I+C）；同张图并未显示全部测试激励。
- `cdb_lfa_current_mirror_ota`：原图为12MOS核心手绘，主网表17器件含电流源、负载和3电压源。应将核心与测试平台范围注明，不能说全图逐器件对照已匹配。
- `cdb_lfa_telescopic_ota_fully_differential_sc_cmfb`：主输入53器件，官方图仅10管OTA核心，未显示完整CMFB/时钟逻辑。这是来源自身图示范围不全，不能用完整53器件生成图与10管原图直接打整体designer fidelity分数。
- `cdb_wl_adder`：原图可见输出负载电容；选中的 `adder.sp` 为9器件DUT，不含输出负载。另一份 `Netlist.sp` 含子电路及测试平台。保留全部原文件，明确选哪个top与展示范围后再比较。

不要用同名推断跨目录配对：

| 拟配对 | 判定 |
|---|---|
| ALIGN `five_transistor_ota.sp` / Bulk (5MOS) + CDB 5t图 | 不可直接配：官方CDB图含偏置镜第6管；Bulk还有 `.subckt` / `.ends` 名称不一致 |
| ALIGN `five_transistor_ota_high_frequency.sp` (6MOS) + CDB 5t图 | 仅核心结构候选；图包含I/C、命名/参数不同，必须提供显式端口与器件映射，不能当新独立官方图 |
| ALIGN `single_to_differential_converter.sp` (8器件) + CDB同名图/网表 (6器件) | 不可直接配：ALIGN输入多两个输出耦合电容，结构及接口范围不同 |
| ALIGN `telescopic_ota_multi_connection.sp` + telescopic官方图 | 不可直接配：multi_connection的两个PMOS支路共享net06；原图为两个独立中间节点 |
| ALIGN `sc_dc_dc_converter.sp` + CDB `SC_DC_DC_converter_3_1`图 | 同属转换器不代表相同；前者7NMOS+2C，后者使用PMOS/NMOS及不同供电/控制结构，须分别保留 |

以上是已识别的问题，不代表其余每一张图已完成逐针审计。

## 3. 解析拒绝应如何归因

读取原文可以区分以下问题；21个拒绝不等于21个源电路错误。

| 类别 | 代表输入 | 证据与后续方式 |
|---|---|---|
| 方言支持缺口 | comparator_clocked/not_clocked、non_overlapping_clock_generator、charge_pump、gate_driver_dldo | Spectre `global` / 无点 `subckt` / `ends` 被按SPICE解释，产生重复M名的连锁报错；不能为消错直接删除层级 |
| 方言支持缺口 | wireline adder、linear_equalizer_2/4、single_to_differential_converter、variable_gain_amplifier | 无点 `subckt` / `ends`；须保留端口顺序并用明确Spectre转换，不是拓扑困难 |
| PDK原语映射/库缺失 | five_transistor_ota、sc_dc_dc_converter_3_1、bandpass_filter、mixer | X前缀实例master为pmos/nmos/moscap/resistor/mimcap；缺模型/原语映射，不能当未定义黑盒后宣称正确 |
| PDK多端器件 | LNA、oscillator | `ind`为3端/4端PDK实例，现框架仅2端电感；额外衬底/电源端不能删掉 |
| 仿真/方言指令 | fully_differential_telescopic_ota、telescopic_ota_fully_differential、variable_gain_amplifier_4_level | `.PSS`、`VCVS`模型式语法、Spectre parameters/options/analysis；应原样记录并有审计转换 |
| 原输入不自足 | 2s_ota.sp | `c0 net3 net2 c0`、`r0 net2 vout r0`，但文件无C0/R0参数定义；MOS尺寸同样依赖外部参数。必须取官方测试平台参数或保持未定义状态，不能猜数值 |
| 方言/源命名歧义 | transimpedance_amplifier | MOS名为N1/N0/P1/P0而非M前缀，且无点subckt；应读取Spectre原语身份，不能仅靠实例首字母猜 |

另一个源文件瑕疵：`examples/telescopic_ota/telescopic_ota.sp` 的 `.ends ota` 与 `.subckt telescopic_ota` 不同；当前parser按ngspice闭合内层作用域并记录note，因此能解析。这应作为输入源瑕疵说明，而不是偷偷改源数据。

完整21个异常原文已存 `source-audit/align-pairs-full-parse.json`。

## 4. 现有simple/extra展示证据

现有 `results/round4_extra/inputs_manifest.json` 自述：`Extra ALIGN-public examples for display (no designer reference, no DF)`；17个源输入的来源路径与sha256已记录。`scripts/r4_make_slides.py` 的EXTRA段也是左右两栏“网表+生成图”，没有官方图栏。

17个结果中：15个 `presentation_ok=true`；2个失败为fixed_height、VCO_type2_65，错误均为源drawing未验证。现有独立native_netgen状态仅11个MATCH；adder与single_to_differential_converter为MISMATCH，powertrain_thermo为PIN_MISMATCH，telescopic_ota_guard_ring为MATCH_PROPERTY_ERRORS。这些状态不能被15个内部 `verified=true` 覆盖，需保留原始结论。

额外发现：manifest将整个extra声明为no designer reference，但 `telescopic_ota_guard_ring` 的官方图本就在39对里。该项应复用既有官方图与生成结果补成三栏，而不能当“39之外的新官方样本”。

本地未发现 `.pptx`，只能确认脚本、输入和PNG/drawio/svg已经存在；远程或Claude工作区PPT是否另存，须由实际文件/消息/commit补证，不能凭这些路径猜测。

## 5. 补充候选与复杂度分层

在当前固定ALIGN版本中，没有新的低复杂度独立官方图可直接收入。建议保留39，并以“官方Xschem示例”独立来源分组补充。官方源仓库是 [StefanSchippers/xschem](https://github.com/StefanSchippers/xschem)，本次锁定commit `a8a4ac75fab6e4460890163a330f1a4ec48d4055`；下载的是原始作者源图，不是本项目生成图。

分层按真实可见/导出器件计数：小型约2–5个器件，中型约6–12个，较大中型约13–24个；仿真激励、测流零伏源与寄生元件单列，不能仅统计MOS数。以下器件数为源图符号审计，最终导出数量仍需验证。

| 优先级 | 候选及可验证官方源 | 难度与已见结构 | 当前证据/待完成 |
|---|---|---|---|
| 1 | [test_parametric_ports/inv.sch](https://github.com/StefanSchippers/xschem/blob/a8a4ac75fab6e4460890163a330f1a4ec48d4055/xschem_library/examples/test_parametric_ports/inv.sch) | 小型：1NMOS+1PMOS | 最清楚的2管原图源；须连同符号库/参数环境导出，确认VDD/VSS全局口 |
| 2 | [rlc.sch](https://github.com/StefanSchippers/xschem/blob/a8a4ac75fab6e4460890163a330f1a4ec48d4055/xschem_library/examples/rlc.sch) | 小型：R+L+C，另Vsource与ammeter | 适合补无MOS被动电路；导出实际5器件，不能把测流源遗漏 |
| 3 | [cmos_inv.sch](https://github.com/StefanSchippers/xschem/blob/a8a4ac75fab6e4460890163a330f1a4ec48d4055/xschem_library/examples/cmos_inv.sch) | 小型：2MOS+R+2测流源 | 有WN/WP/LLN/LLP符号参数；需取对应参数，不建议与第1项同时当独立拓扑统计 |
| 4 | [opamp_65nm.sch](https://github.com/StefanSchippers/xschem/blob/a8a4ac75fab6e4460890163a330f1a4ec48d4055/xschem_library/ngspice/opamp_65nm.sch) | 中型：8MOS+I+R+C+寄生C | 两级运放+补偿，适合中难度；注意parax_cap是否标netlist忽略、VCC全局口和model依赖 |
| 5 | [TwoStageAmp.sch](https://github.com/StefanSchippers/xschem/blob/a8a4ac75fab6e4460890163a330f1a4ec48d4055/xschem_library/examples/TwoStageAmp.sch) | 较大中型：2NPN+11R+5C+2V+3测流源 | 可加BJT家族；含Q2N3904模型和控制块，需保留原始模型/剥离仿真指令的审计记录 |

暂不推荐直接用 `examples/nand2.sch`：源图两NMOS都叫m1、两PMOS都叫m2，必须确认Xschem导出是否自动唯一化；不能为了增加简单样本而静默改实例名。`ngspice/nand_ngspice.sch` 是行为bsource+寄生模型，不是4管CMOS NAND；`tb_diff_amp.sch` 是行为diff_amp符号测试平台，不是晶体管差分对。这些虽来自官方，也不能按名字包装成想要的拓扑。

所有8份下载源图及SHA-256/git blob记录：`source-audit/xschem/sources.json`。目前环境无 `xschem`可执行，因此仅完成来源/内容初审，没有谎报渲染与网表回读成功。

## 6. 新三栏PPT的可验收要求

1. 原39按原ID完整保留；可以给不能解析/范围不一致的样本保留原图和输入，生成栏写真实状态，禁止以近似图补空。
2. 每页为“原始网表 / 本方法生成图 / 官方参考图”，页脚写源仓库、commit、源路径、scope；核心图与测试平台输入不一致时当页注明。
3. 复用15个extra已存在生成结果；仅对新增官方源及真实失败/不匹配项补工作。guard-ring复用39中的官方图。
4. 新增候选只有完成“作者源图→官方netlist→严格加载→本方法生成→导出回读端口/器件/连接校验”后才能转为成功；如参考图由原始.sch原样渲染，标为“官方源图渲染”，与官方仓库现成PNG区分。
5. 统计同时报告39条记录、35个唯一图blob、通过解析数、可完整图示比较数及新增成功数，不能把变体或候选混计。

## 7. 原39解析与规模附表

下表器件数来自当前严格加载，包含输入实际出现的测试源与负载。失败项不猜器件数。初步难度仅表示尺寸，不替代结构/布局难度。

| ID | 严格加载 | 器件数 | 初步尺寸 |
|---|---:|---:|---|
| ex_double_tail_sense_amplifier | 通过 | 14 | 较大中 |
| ex_high_speed_comparator | 通过 | 15 | 较大中 |
| ex_high_speed_comparator_charge_flow | 通过 | 15 | 较大中 |
| ex_switched_capacitor_filter | 通过 | 32 | 大 |
| ex_telescopic_ota | 通过 | 10 | 中 |
| ex_telescopic_ota_guard_ring | 通过 | 10 | 中 |
| cdb_tb_single_ended_ota_testbench_2s_ota | 拒绝 | — | 待解析 |
| cdb_tb_single_ended_ota_testbench_5t_ota | 通过 | 6 | 小/中 |
| cdb_tb_single_ended_ota_testbench_cascode_ota | 通过 | 10 | 中 |
| cdb_tb_single_ended_ota_testbench_cm_ota | 通过 | 10 | 中 |
| cdb_tb_single_ended_ota_testbench_lv_cas_ota | 通过 | 8 | 中 |
| cdb_lfa_cascode_current_mirror_ota | 通过 | 27 | 大 |
| cdb_lfa_comparator_clocked | 拒绝 | — | 待解析 |
| cdb_lfa_comparator_not_clocked | 拒绝 | — | 待解析 |
| cdb_lfa_current_mirror_ota | 通过 | 17 | 较大中 |
| cdb_lfa_five_transistor_ota | 拒绝 | — | 待解析 |
| cdb_lfa_five_transistor_ota_stacked_single_ended | 通过 | 17 | 较大中 |
| cdb_lfa_five_transistor_ota_v2 | 通过 | 11 | 中 |
| cdb_lfa_fully_differential_telescopic_ota | 拒绝 | — | 待解析 |
| cdb_lfa_non_overlapping_clock_generator | 拒绝 | — | 待解析 |
| cdb_lfa_switched_capacitor_filter | 通过 | 76 | 大 |
| cdb_lfa_telescopic_ota_fully_differential | 拒绝 | — | 待解析 |
| cdb_lfa_telescopic_ota_fully_differential_sc_cmfb | 通过 | 53 | 大 |
| cdb_lfa_telescopic_ota_stacked_single_ended | 通过 | 42 | 大 |
| cdb_pm_charge_pump | 拒绝 | — | 待解析 |
| cdb_pm_gate_driver_dldo | 拒绝 | — | 待解析 |
| cdb_pm_sc_dc_dc_converter_3_1 | 拒绝 | — | 待解析 |
| cdb_rf_bandpass_filter | 拒绝 | — | 待解析 |
| cdb_rf_lna | 拒绝 | — | 待解析 |
| cdb_rf_mixer | 拒绝 | — | 待解析 |
| cdb_rf_oscillator | 拒绝 | — | 待解析 |
| cdb_wl_adder | 拒绝 | — | 待解析 |
| cdb_wl_double_tail_sense_amplifier | 通过 | 12 | 中 |
| cdb_wl_linear_equalizer_2_switches | 拒绝 | — | 待解析 |
| cdb_wl_linear_equalizer_4_switches | 拒绝 | — | 待解析 |
| cdb_wl_single_to_differential_converter | 拒绝 | — | 待解析 |
| cdb_wl_transimpedance_amplifier | 拒绝 | — | 待解析 |
| cdb_wl_variable_gain_amplifier | 拒绝 | — | 待解析 |
| cdb_wl_variable_gain_amplifier_4_level | 拒绝 | — | 待解析 |

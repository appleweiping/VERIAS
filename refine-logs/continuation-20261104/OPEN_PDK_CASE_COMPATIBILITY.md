# 原39对与开放PDK的兼容性：原绑定、模板实例和技术移植分开

2026-11-04，只读核查原`3e9bdd5:data/align_pairs/manifest.json`的39对/53份网表、
固定ALIGN树`8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`及相关官方模型/README。
中途取回Claude后续55对；其新增来源已独立验证，见`CLAUDE_55_DATASET_AUDIT.md`。

**原39中没有找到明确绑定SKY130、GF180或IHP/SG13的案例，不能直接宣称原模型仿真。**
原53份网表中`sky130/gf180/ihp/sg13`显式命中均为0。源master名、60/90/180nm长度或
目录分类不提供缺失的工艺授权。新发现的13个官方primitive模板可以用于小型结构验证；
它们也不是完整绑定的开放工艺设计。

## 逐组覆盖原39的证据

所有源路径均相对项目`data/align_pairs/<ID>/`；官方路径见原manifest的`source_dir`。

| 组及ID（完整覆盖39） | 源模型与尺寸事实 | 原始数值仿真结论 |
|---|---|---|
| examples 6：ex_double_tail_sense_amplifier、ex_high_speed_comparator、ex_high_speed_comparator_charge_flow、ex_switched_capacitor_filter、ex_telescopic_ota、ex_telescopic_ota_guard_ring | nmos_rvt/pmos_rvt或n/p；L为14/20/60nm，含nfin、nf。SC源注释写ALIGN_circuits_ASAP7nm。没有原PDK include | 可做保留参数的结构准备；未绑定SKY/GF/IHP。FinFET nfin不能直接作为bulk宽度 |
| generalized OTA 5：cdb_tb_single_ended_ota_testbench_{2s_ota,5t_ota,cascode_ota,cm_ota,lv_cas_ota} | nch_lvt/pch_lvt，L/W引用m0_l/m0_w等符号；官方design_params包含180–360nm等占位尺寸、c0/r0及偏置 | README明确要求换入目标尺寸并自行加入正确PDK模型；L=180nm或lvt字样不证明GF180或其他绑定。占位参数只供已标注结构context |
| LFA 13：cdb_lfa_{cascode_current_mirror_ota,comparator_clocked,comparator_not_clocked,current_mirror_ota,five_transistor_ota,five_transistor_ota_stacked_single_ended,five_transistor_ota_v2,fully_differential_telescopic_ota,non_overlapping_clock_generator,switched_capacitor_filter,telescopic_ota_fully_differential,telescopic_ota_fully_differential_sc_cmfb,telescopic_ota_stacked_single_ended} | 大部分bare nmos/pmos、14/20nm+nfin；部分Spectre deck为60/120nm等W/L。clocked还有pch_25。唯一具体PDK include在five_transistor_ota_v2，见下文 | 该include明确指ASAP7，未交付模型且不是SKY/GF/IHP。其余没有可将同类generic名绑定到该include的证据 |
| PM 3：cdb_pm_charge_pump、cdb_pm_gate_driver_dldo、cdb_pm_sc_dc_dc_converter_3_1 | bare nmos/pmos，加pch_hvt/nch_hvt/mimcap；converter为14nm、nfin40、nf10、200p电容 | HVT结构同名mock声明不等于原库绑定。模型/无源原语缺失者仍阻塞 |
| RF 4：cdb_rf_bandpass_filter、cdb_rf_lna、cdb_rf_mixer、cdb_rf_oscillator | 几何型resistor、多端mimcap/moscap/moscap_rf_nw/ind等；原RF bench保留MODEL_PATH/Model_path include占位 | 原源明确未包含外部模型；不得从W/L自行算电阻或把3/4端改2端。不能由任一开放PDK自动补全 |
| Wireline 8：cdb_wl_adder、cdb_wl_double_tail_sense_amplifier、cdb_wl_linear_equalizer_2_switches、cdb_wl_linear_equalizer_4_switches、cdb_wl_single_to_differential_converter、cdb_wl_transimpedance_amplifier、cdb_wl_variable_gain_amplifier、cdb_wl_variable_gain_amplifier_4_level | bare nmos/pmos；L=0.014u或14n，nfin，部分仅L无W。被动R/C有字面数值 | W缺失时不能把nfin直接换成bulk W；尺寸单位转换只能改同一物理值的表达，不能无声明改技术/长度 |

唯一具体原PDK include：

`cdb_lfa_five_transistor_ota_v2/2019_10_01_5t_OTA.sp:13`

```spice
.INCLUDE /project/design-kits/OpenSource_PDKs/ASAP_7nm/asap7PDK_r1p3/models/hspice/7nm_TT_160803.pm
```

这是ASAP7 r1p3/TT模型文件的原路径证据。该外部文件不在原93件中；本次未获取/运行它，
也不将其授权为其他文件的隐式全局PDK。其它SC deck的asap7ssc7p5t注释是来源线索，
不是模型include闭包。

## 官方SKY130 benchmark存在，但它明确是一条移植/代理路径

同一固定ALIGN树包含`benchmarks/testbenches/sky130/{buffer,current_mirror_ota,
five_transistor_ota,telescopic_ota}/tb.sp`，其开头标明：

`MODELS_BEGIN - sky130_fd_pr__* stubs; run_simulation.sh replaces with real PDK .lib when available`。

独立取回的`benchmarks/scripts/run_simulation.sh`（blob
`c24aacbfb7f6da404c2a091a120058cd1a228875`）第52–143行会：

- 将nmos_rvt/pmos_rvt等换成sky130_fd_pr__模型；对pmos_lvt与nmos_hvt还明确采用不同阈值型号的simulation proxy。
- 把M实例变成X子电路调用，按`.option scale=1u`将米转成微米。
- 将nf/m折入总W、移除nfin/stack/parallel；替换没有晶体管的RC提取deck。

这不是原39的源模型/参数保持不变的仿真证据。它提示实际开放PDK接入必须审清wrapper、
有序端口、全局scale、有效尺寸范围、nf/m以及真实模拟netlist与LVS netlist的区别；
不能照抄这些代理替换后升级原39状态。本次未执行该脚本。

`pdks/README.md`明确公开的是依据文献构造的MockPDKs；`models.sp`中的l=1/w=1
是结构schema默认值，不是真实foundry数值模型。已恢复symbols-only PDK也不改变此结论。

## 原7阻塞：哪些权威信息仍缺

详见`REMAINING_PRIMITIVES_AUDIT.md`及其完整来源索引。

| 案例 | 原源缺口 | 开放PDK能否原样补回 |
|---|---|---|
| comparator_clocked | 4端pch_25无原名声明/工艺绑定 | 不能按pch前缀或25猜PMOS/2.5V |
| gate_driver_dldo | 4端pch_hvt无原源include | 官方mock有D/G/S/B继承事实，但不是原foundry绑定；结构额外context亦须明示 |
| charge_pump | pch_hvt/nch_hvt及5个2端mimcap | 即使明示mock HVT结构context，mimcap模型/属性含义仍缺 |
| RF bandpass | 3端resistor/mimcap/moscap | 不得把第三端猜成substrate并丢弃 |
| RF LNA | 3端resistor/mimcap/ind | 2端理想L/R/C或同名开放PDK器件不提供原接口 |
| RF mixer | 几何型2端resistor、3端mimcap | W/L不提供sheet resistance；mimcap额外端仍未知 |
| RF oscillator | 3端resistor/mimcap/moscap_rf_nw、4端ind | 不能猜第四端为center tap；原MODEL_PATH仍为空 |

取回Claude后发现其generic正则会赋p/n/b/ct等角色，但没有新原语定义；这不解除上述
权威来源缺口。新增clocked_alt引用同一源，也应受同一阻塞约束。

## 小/中规模探针：可做什么、不声称什么

1. **新的官方prim_switch / prim_dcl / prim_cm / prim_dp**最适合先做1–2 MOS结构、端口和
   参数保存验证。官方模板的w/w1/l1未全部绑定，L常为90nm；套入SKY/GF/IHP仍须独立
   声明型号、有效尺寸和测试条件，不能声称模板原工艺仿真。Dummy图有已披露交叉歧义。
2. **原39的TIA**（`cdb_wl_transimpedance_amplifier`，4 MOS+R=100Ω反馈）源小且有真实
   反馈拓扑，适合检查尺寸/模型/连接变异拒绝。源L14nm、nfin12、未给bulk W；不能为
   SKY/GF/IHP自动推宽度。官方图可见拓扑匹配，也不授权工艺尺寸变换。
3. **CDB six-MOS 5t OTA**（`cdb_lfa_five_transistor_ota/five_transistor_OTA.sp`）有原
   `five_transistor_OTA_testbench.sp`、偏置/供电/负载上下文。可保留其测试目的建立新
   技术变体；原L14nm/nfin/m需要显式移植决定，不能借同名SKY benchmark冒充原始模型。
4. **Generalized 5t/2s/cascode/cm/lv-cas OTA**提供统一DUT接口和官方HSPICE测试框架。
   README明确参数是placeholder且应添加正确PDK。适合独立声明的参数化模板实例；
   原接口/原图继续保留，测量语法需经真正ngspice有限完整输出核验。
5. **2019新增OTA**有同源`.PARAM idc=20u`，比原39对应的缺电流源版本更适合原图
   结构对应。模型仍为20nm/nfin nmos_rvt/pmos_rvt，不能因此宣称开放bulk原模型通过。

任何开放工艺版本都应另列case family，记录官方model repo/固定commit/corner、wrapper
顺序、units/scale、明确修改的模型/几何/电压/偏置、实际simulation native文本及突变
对照。原39/原93和既有blocked状态不因变体成功而改写。没有新增完整图像逐pin证明，
也没有在本次审计执行PDK仿真。

旧“额外官方图0”的全面说法已由新证据纠正：13个官方primitive裁图和3个alternate
参考记录真实存在。它们的模型绑定问题与来源真实性是两项独立结论。

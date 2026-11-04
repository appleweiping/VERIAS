# 剩余7对原语来源审计

日期：2026-11-04。固定上游：`ALIGN-public@8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`。本轮仅只读核查；未改原93份source/image、原manifest、准备代码、registry、生成器或状态。现有32 parsed / 7 blocked维持不变。

## 结论

**没有找回能直接把7对全部解除阻塞的原始PDK上下文。** 找到的是以下不同证据层级：

1. **有官方定义、但原网表没有绑定该库：** `PCH_HVT` / `NCH_HVT` 在官方MockPDK明确继承PMOS/NMOS，拥有有序四端D/G/S/B。可提出一个明示的、仅用于结构解释的额外上下文候选；不能称作找回源设计真实PDK，也不能自动混入生产registry。若设计审查允许这种新上下文，gate-driver是唯一有望完整解除当前原语阻塞的案例；charge-pump还缺`mimcap`。
2. **有通用名字、但公开签名与源实例端数不符：** 官方基础IND仅2端；官方MockPDK的`resistor`继承2端RES。RF网表中的`ind`有3/4端、`resistor`有3端，不能套用2端规则。
3. **未找到原名定义：** 搜索到的全部非Unsized网表/模型文件与ALIGN/PDK Python库中，没有`pch_25`、`mimcap`、`moscap`、`moscap_rf_nw`的model/subckt声明。`CAP_MIM_wt32_lt32`是另一完整名字的2端黑盒，不能替代RF的3端`mimcap`。
4. **原文件明确缺少外部模型：** RF四份官方测试平台均留有`MODEL_PATH` / `Model_path`占位include。它们没有交付真实foundry库路径、模型参数或多端原语有序角色声明。

没有注入mock尺寸/值，没有丢弃任何额外终端，没有发明可仿真模型。即便将来显式选择官方结构上下文，数值状态仍是`not_simulatable`，直至真实模型与测试平台独立具备。

## 1. 搜索范围、完整性与边界

- 使用已保存的完整GitHub递归树：2703项，`truncated=false`，路径 `/workspace/n2s-cloud/source-audit/align-tree.json`。
- 实际读取286份官方小文本，共1,156,582字节，0下载错误；每份原始字节的git blob均与固定树相同。
- 包含固定树中**全部141份非Unsized `.sp/.scs/.cir/.lib/.mdl/.mod/.cdl`文件**、全部`align/`与`pdks/`的Python定义、相关model/library JSON、目标7案例README、repo/CircuitsDatabase许可证。
- 7对原始主输入和RF测试平台另直接读取项目已保存、已核验来源的原文件。
- 没有逐个下载1087份自动生成Unsized OTA输入/生成片段；这些不是目标RF/电源原语的被引用PDK目录。本文的“未找到定义”限定于上面明确列出的完整模型/库与非Unsized网表搜索面，不声称已读遍仓库每一份任意格式文档。
- 完整文件URL、commit、git blob、SHA-256及大小：`remaining-primitives-sources/sources.json`。声明命中/零命中：`declaration-search.json`。原始语句端数：`blocked-master-arities.json`。

## 2. 官方HVT继承链：确有结构定义，缺原source绑定

- [pdks/Bulk65nm_Mock_PDK/models.sp:25](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/pdks/Bulk65nm_Mock_PDK/models.sp#L25)：`.model PCH_HVT pmos l=1 w=1 nf=1 m=1 stack=1 parallel=1`。
- [pdks/Bulk65nm_Mock_PDK/models.sp:26](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/pdks/Bulk65nm_Mock_PDK/models.sp#L26)：`.model NCH_HVT nmos ...`。
- [align/schema/library.py:32](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/align/schema/library.py#L32) / [align/schema/library.py:47](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/align/schema/library.py#L47)：NMOS/PMOS基础模型分别声明`pins=[D,G,S,B]`。
- [align/schema/model.py:55](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/align/schema/model.py#L55)–65：派生模型不得加pins，未显式指定时从base复制pins。
- [align/schema/library.py:21](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/align/schema/library.py#L21)：库内`find(name)`查找`name.upper()`，[align/schema/model.py:44](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/align/schema/model.py#L44)将声明名转为大写。这说明ALIGN库自身的同名查找策略；源文本的literal `pch_hvt`仍应保留。
- [align/compiler/read_library.py:15](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/align/compiler/read_library.py#L15)–29：调用方先指定`pdk_dir`，再读该目录`models.sp`；不是任意设计自动搜索全repo所有同名model。
- [pdks/Bulk65nm_Mock_PDK/README.md:8](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/pdks/Bulk65nm_Mock_PDK/README.md#L8)明确称`models.sp`和`schema/library.py`为device definitions。[pdks/README.md:17](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/pdks/README.md#L17)明确这些是依据公开文献构造的MockPDK。

同样的HVT名也出现于Bulk45/FinFET14nm MockPDK及测试/benchmark模型。这加强“公开结构别名存在”的证据，但不能唯一判定源设计使用哪个工艺或哪份数值模型。

**源绑定检查：** `cdb_pm_gate_driver_dldo/Netlist.txt`、`cdb_pm_charge_pump/Netlist`与`cdb_lfa_comparator_clocked/Netlist_comparator`没有`.include`/`include`/`.lib`绑定这些MockPDK。目标README没有给出MockPDK目录。相同master名、65nm分类或60nm长度都不能补出缺失绑定。

若后续在明确登记的新策略下允许额外官方结构context，建议仅暴露`pch_hvt→(pmos,D,G,S,B)`与`nch_hvt→(nmos,D,G,S,B)`的**类型/顺序事实**，保留原master名和原参数；不复制`l=1/w=1/...`默认值、不改`spiceprefix`、不导入它们作为真实foundry模型，不将数值状态升级。该选择需要astra设计判断，当前未执行。

## 3. 通用无源模型为什么仍不够

- [pdks/Bulk65nm_Mock_PDK/models.sp:9](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/pdks/Bulk65nm_Mock_PDK/models.sp#L9)：`.model resistor res r=1`，[align/schema/library.py:74](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/align/schema/library.py#L74)–75的RES仅`PLUS,MINUS`。
- [align/schema/library.py:86](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/align/schema/library.py#L86)–87的IND仅`PLUS,MINUS`；MockPDK通常给出的是`.model inductor ind ...`，名字`inductor`也不等于源master `ind`，更没有3/4端的角色声明。
- [examples/bottom_plate_4path_beamforming/1_topology/__primitives_library__.json](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/examples/bottom_plate_4path_beamforming/1_topology/__primitives_library__.json)给`CAP_MIM_wt32_lt32`的pins为`PLUS,MINUS`；它与源`mimcap`不是同名，并且不包含第三端。

同一literal `mimcap`在charge-pump有2个节点、RF有3个；`resistor`在Mixer有2端、其他RF输入有3端；`ind`在LNA有3端、Oscillator有4端。不能构造一个统一2端registry规则后丢弃其余节点。也不能未经声明将第三端命名为body/substrate、第四端命名为center tap，因为这些物理角色正是缺失上下文要证明的内容。

官方schema parser另有未知设备fallback：

[align/schema/parser.py:150](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/align/schema/parser.py#L150)–164在找不到模型时，以源位置生成`P0..Pn`通用名，并用`{参数名:'1'}`构造占位schema。这证明上游可保留未知器件的有序位置；**它不证明物理pin角色、值、foundry model或 typed MOS/cap/res/ind身份**。若未来设计一种明确标记的opaque source review图，可保留literal master、全部有序节点和原参数，但不能将这种占位提升成现有`parsed`/严格typed/native/simulation通过。当前没有实施此方案。

## 4. 每一对的结论

下表端数来自原主输入中的实际语句，不是推测角色；语句数按原definition计数，不当作flatten后的器件总数。

| ID | 本轮查到的原语事实 | 可以从已交付上下文恢复的部分 | 仍缺什么 / 当前结论 |
|---|---|---|---|
| cdb_lfa_comparator_clocked | 2条`pch_25`，每条4节点 | 无`pch_25` model/subckt定义；原图可确认器件存在但不替代模型声明 | 不得按`pch`前缀猜PMOS或猜2.5V型号；保持blocked |
| cdb_pm_charge_pump | `pch_hvt`/`nch_hvt`各1条4端，另5条2端`mimcap` | HVT存在官方MockPDK结构继承链，但未被源绑定 | 即使新context解释HVT，仍缺原名mimcap定义/属性语义；保持blocked |
| cdb_pm_gate_driver_dldo | 1条4端`pch_hvt`是唯一未知master | 可提出公开MockPDK HVT的显式结构context候选，不改变原literal/尺寸 | 原source到MockPDK的绑定未找到；在新策略审查/验证前保持blocked。候选获准后预计可恢复10MOS结构，不能宣称原PDK数值有效 |
| cdb_rf_bandpass_filter | 4条3端resistor、4条3端mimcap、2条3端moscap | 只有普通2端RES/CAP相近概念，无这些原名多端声明 | MODEL_PATH占位，额外端角色未知；保持blocked |
| cdb_rf_lna | 16条3端resistor、7条3端mimcap、3条3端ind | 官方IND/RES为2端，与原语不符 | MODEL_PATH占位；不得删第三端；保持blocked |
| cdb_rf_mixer | 28条2端resistor、3条3端mimcap | 2端resistor存在MockPDK结构context候选，但未绑定；原L/W仍不提供真实电阻值 | mimcap仍无原名3端声明，Model_path占位；保持blocked |
| cdb_rf_oscillator | 7条3端resistor、5条3端mimcap、2条3端moscap_rf_nw、1条4端ind | 无可适配这些端数和原名的公开声明 | 除当前首个ind报错，还必须保留moscap_rf_nw等潜在后续阻塞；MODEL_PATH占位；保持blocked |

## 5. 官方RF测试平台的缺口是显式的


[CircuitsDatabase/Sized_Netlists/Wireless-Radio_frequency/Bandpass_filter/BPF_TB.scs:11](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/CircuitsDatabase/Sized_Netlists/Wireless-Radio_frequency/Bandpass_filter/BPF_TB.scs#L11)

```spectre
// INCLUDE YOUR MODEL PATH HERE
include "MODEL_PATH"
```

[CircuitsDatabase/Sized_Netlists/Wireless-Radio_frequency/LNA/LNA_TB.scs:7](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/CircuitsDatabase/Sized_Netlists/Wireless-Radio_frequency/LNA/LNA_TB.scs#L7)

```spectre
// INCLUDE YOUR MODEL PATH HERE
include "MODEL_PATH"
```

[CircuitsDatabase/Sized_Netlists/Wireless-Radio_frequency/Mixer/MIXER_TB.scs:7](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/CircuitsDatabase/Sized_Netlists/Wireless-Radio_frequency/Mixer/MIXER_TB.scs#L7)

```spectre
// INCLUDE YOUR MODELS HERE
include "Model_path" section=tt
```

[CircuitsDatabase/Sized_Netlists/Wireless-Radio_frequency/Oscillator/ILO_TB.scs:8](https://github.com/ALIGN-analoglayout/ALIGN-public/blob/8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18/CircuitsDatabase/Sized_Netlists/Wireless-Radio_frequency/Oscillator/ILO_TB.scs#L8)

```spectre
// INCLUDE YOUR MODEL PATH HERE
include "MODEL_PATH"
```

这些是官方源原文，不是本项目遗漏了已经给出的真实include路径。没有尝试猜测/访问私有foundry模型。

## 6. 来源与许可证

根`LICENSE`与`CircuitsDatabase/LICENSE`均为BSD-3-Clause，字节相同；官方公开schema/MockPDK/电路记录可按该许可证保留来源。这里未交付任何真实foundry PDK模型文件，不能从公开代码许可证推断缺失外部模型的许可或数值性质。

关键文本的SHA-256如下；每项git blob/下载URL见完整sources.json。

| 固定commit中的路径 | SHA-256 |
|---|---|
| pdks/Bulk65nm_Mock_PDK/models.sp | `605331a582edb3473921580fef162b381c56d6ba20a6ceddd2664ad8ebf0f748` |
| align/schema/library.py | `cd786ffd553595385a2817da170496aece1f1c883dadabf717012a95d5c02635` |
| align/schema/model.py | `8406c91b4f6e52d0f366ae3fc8fb362be0d9cf9bf820117d5f5d095f4b8e3511` |
| align/compiler/read_library.py | `3b531885cba26309c68aa371ea16b21ea0d22811206cb4d4d33d4718f046a13c` |
| pdks/Bulk65nm_Mock_PDK/README.md | `0afeffcbee9e7305c4294c02e69c60ff2377238c55e9a7c7624710e3c77e6cab` |
| pdks/README.md | `e823804a47a46b6087852399933a800e5cf0c5b74b691f3619ea6c0eceabb1e7` |
| LICENSE | `6df94b63a936c95832182598d85a93f5966dc3cb8fe45072c42e89ebdcf1499e` |
| CircuitsDatabase/LICENSE | `6df94b63a936c95832182598d85a93f5966dc3cb8fe45072c42e89ebdcf1499e` |

## 7. 可继续的工作及边界

- 先完成astra对“额外官方结构context、没有原source库绑定”的设计判断。若允许，先做gate-driver的最小结构正例及master/pin/value突变负例，并在每页/metadata标清context权威；其余6例不得随之自动放行。
- `pch_25`与RF多端原语缺乏原名、有序角色声明。没有新的可验证声明时，保留原网表、官方图与明确blocked原因，比通过通用2端替代更忠实。
- 无需因缺失模型立即向用户提问；已经把公开源中可核实的内容、确实缺少的接口及可能的显式结构context分开整理。数值仿真仍另需可执行的真实模型/bench证据。

本轮未修改任何仓库代码或输入状态。

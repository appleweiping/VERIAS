# 显式 ground 0 接口：实际工具复现与最小修复决定

日期：2026-11-04。重大边界设计咨询，same-family / provisional。本次未修改项目源码或任何官方/规范源网表；在 `/workspace/n2s-cloud/ground-port-probe/` 写入隔离诊断产物，调用已安装 ngspice 41 和实际 xschem 网表器。

## 结论

应修复 `scripts/verify_align_ngspice.py::_drawn_interface` 对**图上已经存在的无文字 ground glyph** 的识别。无需放宽实际native header有序接口检查，也无需修改官方 `.subckt ... 0` 声明。`src/n2s/eda/xschem.py::_Writer` 已支持声明中实际绘制的 `0` 端口，能将它导出为真正 `iopin lab=0`；xschem实际输出可完整保留10个端口。

同时明确语言边界：ngspice 41接受formal list中的 `0`，但它仍指全局地，不是可绑定任意实际节点的普通ground参数。本项目可忠实保存它的**源声明槽位和实际typed terminal**，不能据此声称 `0` 可重绑定，也不能将其改名为 `vss` 后当同一语义。

## 1. 失败链已定位

原证据目录：`/workspace/n2s-cloud/round5/run-01/ex_telescopic_ota/`。

- 源声明顺序：`vbiasn vbiasp1 vbiasp2 vinn vinp voutn voutp id vdd 0`。
- 最终保存图 `schematic.drawio` 再读后：rail3、rail4均是实际 `role='gnd'`，其 `net=''`、`label=''`，属性均有 `n2s_net='0'`。这是无文字地符号的既有语义，并非端口根本没有绘制。
- `_drawn_interface` 仅计算 `name = inst.net or inst.label`，随后 `if not name: continue`，因此在组装extracted interface时漏了这两个实际ground terminals。导出sidecar的ports此时已仅9口，说明失踪发生于网表器调用之前。
- `_Writer.run` 自己已有 `net = inst.net or inst.label or ('0' if inst.role == 'gnd' else 'VDD')`。它仅在 `net in required_ports` 时把rail terminal写成typed port；因为上一步丢失0，Writer正常地把它导出成普通 `gnd.sym`。实际xschem `.subckt` 因而只有9口。

故本例不是“xschem无法导出0”、不是“全部地节点自动算接口”，也不是器件连接出错。当前严格40pin/完整属性pass与header失败相容：它们是不同合同。

## 2. 实际xschem正向复现

隔离内存诊断仅对已存在且 `role='gnd'`、`net/label`皆空的实例按既有语义赋 `net='0'`，再调用现有 `_drawn_interface`、`write_bundle`、`verify_native_bundle`。没有从source添加实例、没有给最终native header后处理、没有sidecar补端口。

产物：

- `ground-port-probe/native_semantic_ground_normalization/`：真实保存 `.sch` 与bundle。
- `ground-port-probe/native_semantic_ground_verification/xschem_actual.sp`：真实网表器结果。
- 同目录 `report.json`：原生核对结果。

实际header为：

```spice
.subckt ex_telescopic_ota vbiasn vbiasp1 vbiasp2 vinn vinp voutn voutp id vdd 0
```

结果：native ports顺序完全相同；name_bound通过；10器件/40针脚严格角色与完整属性通过；structure通过。该诊断未提供MOS模型和bench，因此**没有**声称实际OTA数值仿真通过。

额外直接修改隔离`.sch`里的一个 `gnd.sym`为 `iopin.sym lab=0 sim_pinnumber=10` 的实验也证明xschem保留0。但standalone `.sch`没有关联 `.sym` 时，header顺序取C记录顺序，`sim_pinnumber`本身不负责排序。首次直接替换使0出现在第二位；正确路径必须继续使用Writer现有 `port_lines` 排序，不能只补一行header或依赖sim_pinnumber。

## 3. 实际ngspice语义复现

最小元件源：

```spice
* explicit ground interface probe
.subckt dut a 0
R1 a 0 1k
.ends dut
Vin in 0 1
Vret ret 0 0.25
X1 in ret dut
.control
listing e
op
print v(in) v(ret) i(Vin) i(Vret)
quit
.endc
.end
```

执行实际 `ngspice -b source.cir`；各case的source、stdout、stderr均保存在 `ground-port-probe/<case>/`。

| case | 实际展开 | 数值结果 |
|---|---|---|
| zero_bound_to_zero：X1 in 0 dut | `r.x1.r1 in 0 1k` | i(Vin)=-1mA |
| zero_bound_to_nonzero：X1 in ret dut | `r.x1.r1 in 0 1k` | i(Vin)=-1mA，i(Vret)=0 |
| named_ground_bound_to_nonzero：改formal为g，R1 a g | `r.x1.r1 in ret 1k` | i(Vin)=-0.75mA，i(Vret)=0.75mA |

因此 `formal 0` 在该工具中保持全局ground语义；把它机械改为可重绑定的名字会改变电气行为。当前ALIGN case原声明的最后0可以被忠实保留，但其语义不等同普通signal/supply pin。

追加arity探测发现本机ngspice 41对某些缺/多实际参数仍返回0：缺参数甚至可能把subckt名误作node；这些原始日志位于 `middle_zero_omitted/`、`named_pin_missing/`、`named_extra_pin/`。这不是接受这些输入的理由。正式bench应在运行前校验调用实际节点数、最后subckt标识与有序接口，不能用“ngspice退出0”替代接口合同。本例已有严格actual-native-header gate必须继续保留。

## 4. 最小实现建议（交sol）

仅对实际typed terminal解析语义名：显式 `inst.net/inst.label`优先；若二者为空且`role=='gnd'`，采用现有reader/Writer规定的默认0。空名普通port/netlabel不能推断0；未画ground符号时，source.interface/globals/器件bulk或普通`lab_pin 0`不得凭空构造端口。是否将同样默认规则应用空名vdd应跟Writer共享，且用独立测试证明，避免额外扩大本修复。

随后沿用现有逻辑：只有source确实声明了该名字且图上存在真实typed ground terminal时，记录source顺序；Writer在同一实际terminal位置输出iopin，真实xschem生成header。重复ground glyph只产生一个接口端口，其余保持地连接。无需修改_Writer的排序和source数据。

必须保留的针对性验收：

1. 正例：真实saved draw.io中无文字ground glyph、source显式0端口→实际native header含0且位置正确；40pin/属性不变。
2. 负例：删全部实际ground terminals必须缺0端口并失败。已用原输出隔离执行，证据 `negative_deleted_all_ground_terminals/` 与 `negative_deleted_ground_verification/`；native header只9口、name_bound/ports失败，并同时检测到ground连接退化。
3. 更精确的接口负例：从上述正向native bundle将**实际iopin lab=0**改成普通 **lab_pin lab=0**，完整sidecar保持原样，另一ground符号和所有电气连接保留。证据 `negative_zero_label_not_port/`、`negative_zero_label_verification/`。实测40针脚/全部属性仍通过，但native header仅9口且name_bound/ports失败。这证明普通label或sidecar不能补回真正端口。
4. 未声明0的正常电路：ground符号保持global reference，不额外加header端口。
5. 原有删普通port、交换ordered ports、bracket-name等测试继续通过；镜像与ground多次重复不能导致重复端口。

可只重做受影响的native导出/验证，不需重跑正确的placement/search。本轮完整campaign继续，全部pair完成后按修复影响范围重新验native链，保留旧失败日志。若后续改变generation/placement代码才重跑对应完整搜索回归。

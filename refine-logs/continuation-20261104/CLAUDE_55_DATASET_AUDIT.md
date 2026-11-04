# Claude 55 对数据：来源、转换与严格接续审计

2026-11-04，只读核查 `origin/claude/stoic-goodall-lxvczv@65009295`。
当前工作树正在整合，故比较以 `git show` 的固定对象为准，未执行远端构建脚本。

## 直接结论与旧结论纠正

**新增来源是真的；原7个缺失PDK绑定并未因此恢复。** 55 = 原39 + 13个原语裁图 +
3个中型参考记录。原39条manifest记录与初始`3e9bdd5`完全相同，不能将远端更宽松的
parser成功直接替代本轮32 parsed / 7 blocked的权威性结论。

此前我的“ALIGN没有可直接补充的小图/额外官方对为0”结论搜索范围过窄：漏查了
官方文档的复合原语表和其模板，以及历史2019仓库的配对源。应撤回这个全面表述。
旧审计文件保留为历史证据；不能继续用旧0结论排除本次已核实的新增材料。

## 独立来源核验

从固定官方raw URL重新读取小文件，计算git blob与SHA-256；没有克隆大仓库。
完整路径/URL/哈希见`claude-55-audit/upstream/upstream-fetch.json`。

| 内容 | 官方固定对象 | 独立核验 |
|---|---|---|
| 原语完整复合图 | ALIGN-public `8d3cc2e` / `docs/sphinx_docs/source/images/primitives.png` | blob `c09aae21db0a46ff7571ef2c5c57a5fb082a80df`；SHA `ae1841ec921083b678c52b06c5c3f6280a24f06f84c33881c14fe5a81074e536` |
| 当前模板 | `8d3cc2e` / `align/config/basic_template.sp` | blob `246b101dbf52d1b99533e19dc0087a9bf99e5ec3` |
| 历史模板 | `b143b125feaf28bec8b5c5b7e44613190744d10c` / 同路径 | blob `1a9a25c6bb702dafb067f94e383ab8755195ef24` |
| CMFB结构Verilog | `8d3cc2e` / `examples/cascode_current_mirror_ota/cascode_current_mirror_ota.v` | blob `886e7297e4ba03f931e6244048bf15cfd2028b91` |
| 2019 SC-filter testcase源 | 2019-01-ALIGN `931263cec2efc05d58657af9ecca88ae0040c3a5` / `Design Database/Testcases/Switched Capacitor Filter/switched_capacitor_filter_2018_10_09/Netlist/netlist` | blob `ae9d66c520ec5c1f59170983e5763846053e71e2` |
| 2019 OTA Visio PDF | 同commit / `Design Database/Testcases/OTA/ota_2018_12_06/Circuit Description/Switched_capacitor_filter_ota.pdf` | blob `e1151dbcae75566dcfaf1cbf2776d04736ca1447` |
| 2019 OTA Virtuoso图 | 同commit / `Design Database/Testcases/Switched Capacitor Filter/switched_capacitor_filter_2018_10_09/Telescopic OTA/schematic_ota.PNG` | blob `af2f83ddb33a0c2c400e7bc094252f9d327352ee` |

13个原语图严格按manifest裁框从独立下载的完整图重算，**13/13与远端official.png
逐字节相同**，并匹配crop_sha256。证据：`upstream/primitive-crop-verification.json`。
文档`notes/adding_pdk.rst:105–107`明确引用该图。独立看了完整原语图、2019 PDF渲染及
Virtuoso图。2019根LICENSE为BSD-3-Clause（blob `175313045edf36c4f73afde311af48c00d46554e`）；
ALIGN-public原有BSD-3-Clause来源延续。

## 新增16条应如何解释

| ID | 选用官方定义 | 规模 / 对应边界 |
|---|---|---|
| prim_switch | 当前NMOS_S | 1 MOS；图未标极性/体端，模板明确S体连接 |
| prim_dcl | 当前DCL_NMOS_S | 1 MOS，D=G |
| prim_dp | 当前DP_NMOS | 2 MOS，共源 |
| prim_ccp_s | 当前CCP_NMOS | 2 MOS，共源交叉耦合；图沿用历史_S名字 |
| prim_ccp | 历史CCP_NMOS | 2 MOS，分离源；不能偷换成当前含额外B端版本 |
| prim_cm | 当前SCM_NMOS | 2 MOS，简单电流镜 |
| prim_cmfb | 官方CMFB_NMOS Verilog + 当前DCL_NMOS_S/NMOS_S模板 | 2 MOS；显式记录旧primitive名桥接与有序端口绑定，不把n10/X/Y名称后缀猜成数值尺寸 |
| prim_cmc | 当前CMC_S_NMOS | 2 MOS，共栅/分离源，图用历史名字 |
| prim_cmc_s | 当前CMC_NMOS | 2 MOS，共栅/共源，图用历史名字 |
| prim_ls | 历史LS_NMOS | 2 MOS；不能增加图未定义的B端 |
| prim_dummy | 当前DUMMY1_NMOS_S | 1 MOS全端同网；图gate/loop交叉无点，应保留near/歧义，不给无条件exact结论 |
| prim_dummy1 | 当前DUMMY_NMOS_S | 1 MOS，G=S而D独立；行名与模板名字不一致，按连接而非名字配对 |
| prim_decap | 当前DCAP_NMOS | 1 MOS，D=S、G独立；不能把它改成理想数值电容 |
| cdb_lfa_comparator_clocked_alt | 原clocked源 + 同目录image.PNG | 原源的第二个官方视图，不是新拓扑；pch_25权威定义仍缺，严格准备应继续blocked |
| a2019_telescopic_ota_visio | 2019 cascode_current_mirror_ota子电路 + PDF | 10 MOS + I3；与原39中那个冲突网表不同，是能解释该官方图的源 |
| a2019_telescopic_ota_virtuoso | 同一2019子电路 + screenshot | 同一源的第二视图，不是第二种独立拓扑；M2体连接在图中仅flight line，不能声称完整可见逐pin证明 |

当前模板含符号参数`w/w1/l1`，多数L=90n；历史模板有Spectre式括号MOS行。它们是
原语结构模板，不是可直接以真实工艺数值仿真的完整尺寸设计。图未标极性/体端/尺寸的
事实要与模板定义分开记录。图中CP行没有对应已选用模板，本次没有擅自补CP。

2019源第7行明确`.PARAM ... idc=20u ...`；I3第32行为`i3 vdd! net1 DC=idc`。
Claude的normalized子电路保留I3但裁掉顶层.PARAM，失去可直接数值求值的上下文。
严格接续应保留同一原文件的这条权威参数声明，原字面`DC=idc`不改；无需猜新值。

## 原7个阻塞为什么不能照远端直接放行

远端`src/n2s/spice/grammar.py:170–190`添加了通用名字正则fallback：

- `(nmos|nfet|nch)...` / `(pmos|pfet|pch)...`直接赋MOS及D/G/S/B。
- `resistor`赋`p,n,b`；`mimcap/momcap/capacitor/moscap...`赋`p,n,b`。
- `ind/inductor`赋`p,n,b,ct`，允许两个可选末端。
- `spectre.py`会将未定义、非已知原语但有四节点的master转成M实例。

这些规则没有提供原设计的include、foundry模型或额外引脚角色声明；名字模式匹配不是
权威绑定。远端recipes对原7例主要做wrap/从图建立formal接口，没有补出缺失PDK文件。
因此它能画出更多typed符号，不证明原pch_25或RF多端器件的物理语义已恢复。
严格扩展保持原7阻塞，新增clocked_alt亦应阻塞；其他15条预计可以做保真结构准备，
最终数量以实际严格重放为准。禁止删除额外端子、回填模型参数或将工艺移植当原39通过。

## 与开放PDK的关系

这16条也没有交付SKY130/GF180/IHP原模型绑定。primitive master为通用NMOS、几何含
未绑定符号；2019 OTA为nmos_rvt/pmos_rvt、20nm及nfin。可用于独立声明的开放工艺
模板实例/技术移植，但不能自动称作原始foundry仿真。

原39与开放PDK的逐组结论另见`OPEN_PDK_CASE_COMPATIBILITY.md`。上游虽有SKY130
benchmark示例，其脚本会替换模型、转换M/X、尺寸单位和乘数，并对部分阈值型号明确
使用simulation proxy；这也是移植/代理上下文，而不是回溯找到了39例原模型绑定。

未修改原93文件、原39manifest记录、远端源文件或数据状态；本报告不作完整图像逐pin
或真实PDK数值通过结论。

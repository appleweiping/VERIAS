# ngspice / 原生回读验证审计

日期：2026-11-04（UTC）。初始审计阶段只读 `/workspace/Netlist2Schematic` 源码、测试与已保存证据，并以进程内 mock 探测比较器边界；该阶段未安装工具或运行真实 EDA。随后按主任务追加安排，在仓库外用户前缀实际安装并验证工具（见末节）。全过程未修改 tracked 源码；报告中的缺口描述是修复前快照，主任务可随后修补。

## 结论

无 Virtuoso 环境时，可沿用项目已有的 **保存图文件 → xschem 实际回网表 → 结构/属性/端口合同 + ngspice 数值比较 + 编辑负例** 路径，获得开放工具链的真实电气验证。ngspice 本身不能读取 draw.io/xschem 图形，必须由独立原生网表器提供图文件的实际连接。把项目自己 `write_spice()` 的结果与原网表互比，只能作为项目内部回归，不能证明交付原理图连线正确。

现有 `sim_agree` 仍有非有限数值、分析不完整及异常处理漏洞，应修补后再把它作为强门禁。对 39 个 ALIGN 对应图任务，必须继续逐对保留结构保真、官方图人工核对与不回归门禁；数值一致不证明画法与官方图相似，也不能替代每页三栏 PPT。

## 当前工具状态

本审计 shell 中 `command -v` 与 Python `shutil.which()` 均未找到：`ngspice`、`xschem`、EDA `netgen`、`virtuoso`、`spectre`。`N2S_NGSPICE`、`N2S_XSCHEM`、`N2S_NETGEN`、`N2S_NETGEN_LVS`、`N2S_ROOT`、`XSCHEM_SHAREDIR` 均未设置。审计查询只反映该时点；主任务后续安装或配置应另存实测版本记录。

checkout 没有 `tools/eda_env.sh` 或根目录 `eda_t.sh`；README 中这些命令属于历史服务器环境，不能直接宣称本机可运行。`/workspace/n2s-cloud/env.sh` 只配置 Python/r3/offline 绘图，未配置 EDA 工具。`/workspace/n2s-cloud/START.md`、`REPORT.md` 也明确说明此前未安装或本机原生验证 EDA。

可复用恢复材料在 `results/round3b_environment/`：

- `tools/xschem_netlist.sh`、`tools/netgen_lvs.sh`、`tools/eda_env.sh` 的文本归档及依赖锁定材料；不是工具二进制。
- wrapper 内历史 `N2S_ROOT=/media/lenovo/data2/netlist2schematic` 需要在独立本机副本中正确配置，不能假设旧路径存在。通过 `N2S_XSCHEM` / `N2S_NETGEN` 指定实际可执行文件。
- `src/n2s/eda/xschem.py::run_xschem` 已支持无 wrapper 时直接 headless 调用；使用私有临时目录与 HOME、禁用 bespice，检查返回码、非空文件和 missing symbols。
- Netgen 是 LVS 工具，不能用同名网格生成 Python 包代替。`scripts/oracles/netgen_lvs.py` 需要实际二进制和 wrapper；默认路径仍来自历史 `N2S_ROOT`。

## 已有链路与可复用脚本

| 路径 | 作用 / 可证明的内容 | 限制 |
|---|---|---|
| `pipeline.evaluate` + `n2s.reverify` | 电气合同、器件属性、端口、可见标注；保存后再读文件 | 属于项目自身验证器 |
| `eda/spice_out.py::write_spice/read_spice` | 层级展开、表达式/模型/参数 SPICE 输出与项目回读 | 自己写自己读不足以独立验证 |
| `eda/xschem.py::write_bundle/renetlist` | 保存 `.sch/.sym`，运行 xschem 实际原生网表器，再读实际网表 | sidecar 用于名称恢复；端口与连接必须来自原生输出 |
| `eda/hierarchy_xschem.py` | 保存真实可导航层级；对实例参数环境专门化；逐 cell 保持端口顺序，再比较展开器件 | 不是通用参数化 master 复用的证明 |
| `scripts/r4_native_lvs.py::check` | 从保存的 draw.io 提取图上器件与连接，调用 xschem；原始输入 vs 原生网表 Netgen LVS + name-bound | 默认数据入口是旧 formal_v4 的 12 个，39 对任务应显式传入每对输入；无 ngspice 数值步骤 |
| `scripts/r4_export_deliverables.py` | 交付图显示副本、保存文件回读、PNG、native LVS manifest | 不执行 ngspice；最终只打印计数，消费者仍须严格检查每条 manifest |
| `scripts/run_native_smoke.py` | flat 端到端 draw.io/xschem/Netgen/ngspice，显式 level-1 MOS，改 R2 数值负例 | 正向仿真源侧使用 `write_spice(c)`；可作为链路 smoke，不能覆盖原始 39 对模型语义 |
| `scripts/run_hierarchy_native_smoke.py` | 原始符号层级 vs 实际 xschem 层级，同一 bench，显式 level-1；改保存 leaf R1 与删 top port 负例 | 仅一个构造的层级样本；有原始/解析后 resolved Netgen 结果两层诊断 |
| `simcheck.conformance` | ngspice `listing e` 独立展开，器件集合、pin 顺序及 R/C/L 数值，对比项目 flatten | 不是所有 MOS 参数或 PDK 模型一致性证明；无工具/空结果须额外防止空集合通过 |
| `scripts/oracles/ngspice_dump.py` | 方言语法归一化、自动实例化 top、expanded listing + show all | 默认可加入 surrogate，且支持 drop_params；任何转换必须披露，不能作原 PDK 验证 |
| `eda/virtuoso.py::write_package` | 离线 SKILL/映射/几何包 | `native_execution=not_run`、`native_netlist_verified=False`；DB dump 比较也不等于实际 Cadence 网表仿真 |

`parse_xschem_netlist` 的 sidecar 恢复器件名和网络名，原生 header、实际 `.GLOBAL` 和实际 pin declarations 保持独立；已有删端口反例明确阻止 sidecar 补回不存在的端口。mutation 应直接编辑保存的 `.sch` 或 `.drawio`，而非仅改输入或中间 `Circuit`，否则不能测试这条交付链路。

## 现有测试能力

- `tests/round3/test_EDA_simcheck.py`：ASCII complex raw parser；两个 inverter 层级 ngspice 展开（8 个器件）；非法数字读法负例；同网表一致/2k→2.001k 不一致；source vs 实际 xschem 回网表与 `reverify(sim=True)`。缺 binary 会 skip；安装前 skip 不是真实通过。
- `tests/round3/test_EDA_spice_roundtrip.py`：输出 grammar、层级名称及模型/参数回读。适合内部回归，不是独立仿真证据。
- `tests/round3/test_integrated_native.py`：selected top、有效 deck context、器件属性、端口、global；删全部/单个原生端口、端口次序交换、未声明 supply 不自动升 global。
- `tests/round3/test_virtuoso_backend.py`：仅 offline backend，测试名称和 status 均未声称真正运行 Virtuoso。

## 已保存的历史原生证据

以下是仓库已有 JSON，**本审计未重跑**，不能称作当前云环境本次实测。

| 证据文件 | 正向结果 | mutation 结果 | 声明范围 |
|---|---|---|---|
| `results/round3b_native/native_flat_final/report.json` | draw.io/xschem verified；Netgen MATCH；ngspice 639 个值，max_ratio=0，surrogates=[] | R2 2k→2.1k：agree=false，max_ratio≈28312.43 | explicit level-1 model；无真实 PDK/Virtuoso |
| `results/round3b_native/native_text_refine/report.json` | 5 个 native cells、12 个展开器件；ngspice 1151 个值，max_ratio=0，surrogates=[] | 保存 leaf R1→1.1k：合同失败且仿真失败，max_ratio≈47918.86；删 out2：ordered interface 失败 | 实际 xschem 层级，显式 level-1 MOS |

这两份证据已证明方案曾在项目既有案例上跑通；它们不能覆盖未跑过的 39 对 ALIGN 电路或新 framework 修改。

## 当前强门禁缺口

以下根据本审计读取时的源码（行号可能随主任务修复移动）：

1. **NaN/Inf 会被接受。** `simcheck.py:197–205` 未做有限性检查。`abs(nan)` 与 `inf-inf` 生成 NaN，`score > worst` 为 false，最终可能 `agree=True,max_ratio=0`。
2. **请求 op/ac/tran 却只得到 op 仍可能通过。** `simcheck.py:180–185` 只检查是否有任意 raw，未要求每种请求分析均存在、Plotname 正确、非空、有预期采样点。比较数量 >0 不等于三种分析成功。
3. **外部返回码没有带入报告。** `_run` 只返回 stdout+stderr 和 raws，未返回 `p.returncode`；某一分析/模型错误但已生成其他 raw 时可漏报。应结合分析完成性和明确错误诊断，不能只匹配任意 `error` 字符串。
4. **vector 集合只单向比较。** 仅遍历源侧，未拒绝另一侧 extra vectors，未检查 rename 之后的碰撞；按样本索引比较遇到不同 transient time grids 会误报，或不清晰地比较不对应时刻。应验证时间/频率坐标；需要时统一采样网格，不能宽松跳过不匹配向量。
5. **`reverify(sim=True)` 的异常可不影响 verified。** `reverify.py:1089–1090` 只写 `lint['sim_error']`，未增加 error issue 或设置 ok=false；因此缺 ngspice 等异常可保留结构 verified=True。仿真作为强要求时必须失败关闭，同时将结构与仿真状态独立展示。
6. **自动 surrogate 会缩小验证范围。** `_surrogates()` 对未定义 MOS 自动提供 level-1，BJT/diode 默认模型；目前这些会写入报告，但上层消费者不能忽略。正式可物理模拟的案例应显式模型、`surrogates=[]`；否则标注 generic-model electrical regression。
7. **仅 DC/AC 标量激励不足以检测所有 mutation。** 默认 TRAN=`tran 1n 100n`、AC=`ac dec 2 1 1e9`；若 Vsource 只有 DC/AC 没有 pulse，transient 多是恒定状态，不能声称验证开关瞬态。现有默认 sweep 是 1 Hz–1 GHz、每 decade 2 点，共 19 个频点；raw 可额外包含频率/时间向量，`compared` 不等于独立性能指标个数。

只读进程内探测（`unittest.mock.patch(sc._run, ...)`，未写代码、未运行 ngspice）构造单变量/单点 op.raw，并保留默认请求 `(op,ac,tran)`：

```text
missing_ac_tran: op v(out)=1 on both sides -> agree=True, compared=1, max_ratio=0
nonfinite_nan:   op v(out)=nan both sides -> agree=True, compared=1, max_ratio=0
nonfinite_inf:   op v(out)=inf both sides -> agree=True, compared=1, max_ratio=0
```

这些结果验证的是比较器漏洞，不是任何真实电路的仿真结果。

## 推荐真实验证方案

### A. 每对固定输入与结构保真（39/39 都应有记录）

建立每对稳定 manifest：pair id、官方图原文件/sha256、原始 netlist/sha256、选定 DUT/top/ordered ports、转换理由及 canonical 输入；生成与 PPT 都引用这份 manifest。Spectre 翻译、testbench 剥离、层级符号选择均作为显式决策，不改原始来源文件。

从实际保存的交付图回读：要求器件数量/身份/类型/型号、所有针脚（含 bulk）、参数与乘数、端口次序/名称/global、局部 scope 无误；保持项目 r3 certificate、saved-file reverify、独立 name-bound/netgen。graph 等价可能允许对称置换，画图项目仍需保留器件身份与官方标注。阶段 A 失败的对不能用仿真通过覆盖。

### B. 同一 testbench 下的 ngspice 数值比较（仅具备模型/激励条件的对）

源侧使用独立保留的原始/经审计语法转换的 DUT；输出侧使用实际保存图经 xschem 的原生网表。两侧用同一、单独记录的 bench、供电、输入共模、负载、温度、model cards、corner 和实例 top。明确 pin mapping；从原生网表提取实际端口，不用 sidecar 替补端口。保存运行命令、binary 版本、原始 log/raw、bench/模型文件 hash。

默认数值准则可沿用 `|x-y| <= 1e-9 + 1e-6*max(|x|,|y|)`（raw 文件当前打印精度足够时）。同时要求：请求分析全部成功、预期节点/支路向量两侧一致且非空、每个样本实部/虚部有限、频率/时间坐标匹配、模型无替代与非法参数。DC 比较关键偏置节点/源电流；AC 比较真实受激输出的复数响应和驱动电流；tran 使用合适 pulse/sine/clock、输入变化幅度与时间范围。可额外记录 gain、phase、delay 等直观量，但原始向量比较保留。

对层级网名使用明确、可逆映射，并检查 rename 没有 collision；不要将所有以未知名出现的网络静默丢弃。只有坐标向量一致或经共同指定的网格插值后，才逐样本比较。数值差异用 worst_vector、frequency/time、expected/actual、normalized error 定位。

### C. Mutation 负例（从保存图字节开始）

| mutation | 必须触发的门禁 |
|---|---|
| 电阻值/尺寸/倍乘数改变 | 属性合同失败；选择有敏感度的激励时数值比较也失败 |
| 删/错接一个实际 wire 或 MOS gate/bulk | 连通/针脚合同失败；可仿真时关键响应变化或明确求解失败 |
| 合并两个独立 net / 分裂一个 net | name-bound 和 graph 合同失败；不能只依赖偶然相同电位 |
| 删 native port / 交换 positional ports | 实际 ordered interface 失败；sidecar 不得补救 |
| 改叶子参数/删层级 child symbol | 对应 scope 属性/结构失败，网表缺符号不得进入数值门禁 |
| 缺 model、unsupported 参数、浮空无解 | 明确 failed/unsupported，不得 agree=true |
| comparator 合成 NaN/Inf、缺 ac/tran | 比较器单元门禁失败，用于防止基础设施放行无效证据 |

并非所有数值 mutation 都必须改变波形：短路/对称/未激励支路可能不敏感；因此要求结构/属性门禁必抓，数值门禁用于经过敏感度设计的负例。每个正向必须保留相应的至少一种实际保存图 mutation，并记录预期拒绝原因。

### D. 不回归与 PPT 状态

每次 framework 修复固定同一 39 对输入、seed、配置、模型/bench。逐对对比 before/after：parse→generate→保存回读→native→simulation 状态；不能仅看总体 pass 数。阻塞/模型缺失的对保留准确状态。官方图画法 checklist 与已有 designer fidelity 分值继续逐对不降低。

PPT 每页只放网表、framework 交付图、官方图，pair id 与简短实际验证状态；例如“结构/原生通过；level-1 数值通过”或“结构通过；PDK 模型未提供，数值未运行”。不要标成“全通过”或“Virtuoso 已验证”。长篇工具细节留在 JSON/报告，不塞进三栏图。

## PDK 与浮空电路的明确边界

- ALIGN 示例 n/p/nmos/pmos 模型名不等于已提供工艺；`nfin`、`nf`、`m` 及工艺模型可能不被 ngspice level-1 支持。不能静默删 `nfin`、把 FinFET 当 level-1 或根据名字猜 polarity 后宣称真实 PDK 保真。若只做 generic 对比，应在两侧显式使用同一替代模型、披露每条参数转换，并保留源参数的独立结构合同。
- sky130/SG13G2 等可用公开 PDK，也必须固定实际模型版本、corner、温度、include 路径与适配 xschem symbols/Netgen setup；“机器装了 PDK”不证明某电路用过该 PDK。Spectre 专有模型或 Verilog-A 不一定可直接在 ngspice 使用，缺兼容模型则 numerical=unsupported/model_missing。
- 许多数据集只有 `.subckt`，端口并未驱动或接地；ngspice 不能据此自动知道供电和偏置。要显式实例化 DUT 并附可审计 bench。只有 subckt 定义的空运行不算有效仿真。
- 浮空 gate、未参考地、悬空供电、理想源冲突或没有 DC 通路可能导致 singular matrix、gmin/source stepping、NaN 或不唯一工作点。结构导出可以正确而数值不可模拟，必须分开报告。
- 不应偷偷加泄漏电阻、自动接地或改电路来求解。如果为数值稳定加入两侧一致的 bench 元件，须显式记载其数值、位置、理由与敏感度，不能替代交付电路本体。开关电容/锁存器可能需时钟与初值，op/ac 不总有合适意义；按电路选 tran，并将不适用分析明确标为 N/A，不能说全部三种都通过。
- ngspice + xschem 的实际运行可以证明所选模型/bench 下的开放工具结果；不能证明 Cadence CDF/PCell、Virtuoso schCheck/netlister、Spectre 专有语义、工艺 signoff 或与官方图片布局完全一致。

## 主任务最小执行顺序

1. 主任务按其授权配置本机 xschem/ngspice/EDA Netgen，存版本与路径证据，不更改上游来源文件；审计本身未执行安装。
2. 先修补分析完整性/finite/exception fail-closed；运行合成比较器负例与既有有意义的 test_EDA_simcheck。
3. 在全新输出目录重跑两份已有 native smoke；检查实际退出码、JSON 每项、负例确实拒绝；保留本次 log/raw/模型/bench。
4. 39 对全部做固定输入、结构合同、保存图回读与官方图 checklist；逐对列出哪些具备真实数值验证条件，不能以 smoke 成功替代全数据集。
5. 对可模拟的对运行 source vs 实际输出 native netlist 的数值比较、实际保存图 mutation。其余按 model_missing / no_testbench / floating / unsupported 等原因明确标注。
6. 以本次每对 manifest 生成新的三栏 PPT，保留逐对不回归比较证据，交给用户人工审查。

## 追加执行：当前云端工具已恢复并真实验证

主任务追加授权后，已把全部 55 个 `eda_explicit.txt` 锁定包恢复至 `/workspace/n2s-cloud/eda`。使用官方 micromamba 2.10.0 HTTPS 下载启动器，保留继承的代理与 CA/TLS 验证；micromamba 校验 explicit URL 的 MD5，安装后另行逐包重算 MD5 并保存 SHA-256。包校验记录为 `/workspace/n2s-cloud/eda-packages-verified.json`，55/55 一致；包目录约 265 MB，缓存约 342 MB。不使用 sudo、Docker、VPN 或系统安装。

实际版本日志保存在 `/workspace/n2s-cloud/eda-verification/`：ngspice 41、XSCHEM V3.4.5、Netgen 1.5.272。version 命令均成功退出。xschem 版本查询与后续 wrapper 需要私有可写工具 HOME；验证脚本将其隔离在 `eda-verification/tool-home`，不写用户主目录。

使用：

```bash
source /workspace/n2s-cloud/env.sh
source /workspace/n2s-cloud/eda-env.sh
python /workspace/n2s-cloud/verify-eda-install.py
```

可复用安装材料：`install-eda.sh`（官方 HTTPS bootstrap + explicit restore）、`verify-eda-packages.py`（独立包校验）、`configure-eda.py`（生成仓库外 portable wrapper 副本和 `eda-env.sh`）。归档 wrapper 仅在 `/workspace/n2s-cloud/tools` 副本中修改历史路径；原始源码、测试与归档均未更改。`eda-env.sh` 不配置任何 PDK，也不把整个 conda bin 置于 PATH，只加入所需工具 shims。

真实 ngspice 实测证据 `/workspace/n2s-cloud/eda-verification/report.json`：

- 输入：1.8 V 激励，R1=1 kΩ、R2=2 kΩ、Cload=1 pF，并有非恒定 pulse 输入。
- ngspice batch 退出码 0；op 1 点、AC 19 点、transient 526 点，全部数值有限，log 与三个 ASCII raw 均保留。
- 工作点输出 1.2 V，与分压理论一致；19 点 AC 复数输出与 `1/(1+R1/R2+jωR1C)` 最大绝对误差约 1.11e-16。
- 瞬态输出覆盖约 0–1.2 V，确认 pulse 激励产生变化。
- 范围仅为 RC 分压器的工具安装/数值正确性检查，未验证晶体管模型、真实 PDK、Virtuoso 或整个 39 对数据集；后续主任务仍需重跑当前源码的 native smoke、真实图回网表与逐对不回归。

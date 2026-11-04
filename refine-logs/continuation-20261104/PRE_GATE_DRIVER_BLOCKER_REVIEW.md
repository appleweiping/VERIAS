# 剩余阻塞项只读复核

固定当前仓库：`57dad6c072b001481aea057f120eed857d13c0f8`；复核前后 git status 均为空。未改源码、测试、PPT、状态或原件；未发起新生成/仿真/network campaign。

结论：未发现遗漏的、已被原源授权的现成库可直接解除6个未出图案例。不能据此归为6个同类永久不支持：gate-driver存在已知官方四端类型证据，可作为下一项明确登记的结构补充；它缺原库绑定，而非仅凭名字判不支持。

| 案例 | 具体缺口 | 可行解除方式 |
|---|---|---|
| cdb_pm_gate_driver_dldo | Netlist.txt:20 pch_hvt；官方 MockPDK models.sp:25 已有 PMOS/DGSB，但无原库绑定。 | 原声明/绑定；或单独显式、源SHA限定结构profile，保留model/attrs、不得带mock默认值。 |
| cdb_pm_charge_pump | Netlist:59–63五个2端mimcap、67–68 HVT；缺MIM模型/几何语义。 | 原MIM+HVT声明；结构补充也需独立七实例证据，不能授权RF三端MIM。 |
| cdb_rf_bandpass_filter | BPF6:20–23三端resistor、31–34三端mimcap、79–80三端moscap；BPF_TB:12 MODEL_PATH。 | 各exact master的三端有序schema/模型；原bank定义不能补原语。 |
| cdb_rf_lna | LNA_QM:19–48三端R/MIM/ind；LNA_TB:8 MODEL_PATH。 | 三端原库。IND官方仅两端；不能因第三端vss就推断substrate。 |
| cdb_rf_mixer | mixer.sp:20等两端几何resistor、110–112三端MIM；MIXER_TB:8 Model_path。 | R几何模型及三端MIM声明。TB:170 native resistor r=50不是该X master定义。 |
| cdb_rf_oscillator | ILO:80–81三端moscap_rf_nw、85四端ind及其余三端R/MIM；ILO_TB:9 MODEL_PATH。 | 各多端原库；中心抽头图像线索不能证明另一隐藏端角色。 |
| cdb_lfa_five_transistor_ota_v2 | 原sp:13→actual.sch:94→actual.sp:23保留r1p3 include；原bytes未绑定/未审计。 | 恢复并认证原include递归内容+受支持context/工具路径；不能静默替换为r1p7。 |

已重新逐字节核验保存的286份上游文本（1,156,582 bytes，SHA256和Git blob均一致），复读实际库继承链并重查声明。pch_hvt/nch_hvt存在，pch_25/mimcap/moscap/moscap_rf_nw在该完整限定搜索面无原名声明。普通RES/IND及另名CAP_MIM的两端定义不能覆盖三/四端调用。原RF bench明确要求使用者填模型路径；BPF/ILO另有IdealDAC.va依赖，恢复schema本身不等于完整可执行bench。

ASAP7不应表述为全球模型不可得。已保存官方OpenROAD r1p7 `58d72c9d291e186a77468586ab0c43d8a21eda6a` 同名文件（41,629 bytes，SHA256 `684708eec0f7d5960be1df6a045de811c8dd2d6b0e1ed7d0f805a3f697f262fc`，BSD-3-Clause），本次重新核验。它不证明原r1p3字节身份。既有真实ngspice41直接探测退出1，拒绝HSPICE BSIM-CMG level72/version107，无raw；本次未重跑。现有11器件/34有序角色/全属性通过，与完整native context仍阻塞两条结论同时成立。

两条clocked comparator记录仍在原始8个strict-source blockers内，但已有独立登记的official-image-supported结构补充实际出图/native通过，因此不在本次6个no-drawing内。其pch_25补充不授权HVT/RF，不证明原foundry数值，也不把抽象/省bulk官方图升级为全命名pin证明。

逐条原始语句/行号、文件SHA、当前actual-native报告及可解除条件详见 `REVIEW.json`。同源模型/annotation名字本身不是角色或技术绑定权威；未发现可在不增加显式上下文的情况下安全自动修复的producer缺陷。

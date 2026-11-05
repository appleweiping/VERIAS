# A108 — 保护已经由源证明的完整小型共源输出级

2026-11-04，Astra 设计，GPT 同 family / provisional。状态：父任务已在用户既有授权内批准，现冻结后交 Sol 实现；此设计阶段没有 production 修改或新渲染。原 A106 preflight FAIL 和4候选实图全部保留。

## 实际原因与有限范围

`continuation/astra-A106-raw-stage-diagnostic-01/REPORT.json` 直接记录现有函数的读数：独立单 C 极性对偶源 SHA256 `21d476393e714ea96ed8cdfde82c2977aadfd053809e8399ccc7293d5b0af4d0` 的原始 `rm.res['stages']['blocks']` 已有 input={M401..M405}、output={M407,M408}、bias={M406}。C409 是 parent relation。`probe/m3/_vendor/common_I6r.py:refine_blocks` 的 <=2 非电容 tiny merge 将完整 output 并入 input；使用已存在的 exact-core `keep` 接口则原样保留该块。真实 ALIGN OTA 的 output={m6,m7,r0} 有3个非电容器件，因而不被合并。

这是完整结构保护缺失，不是 raw recognizer 失去源信息。不得修改 vendor、降低 tmin、停用全部 tiny merge、按器件名拆 merged stage，或给单 C 源增添一只 R。A108 只保护满足完整 A106 源拓扑证明的 **原始完整块**。实际 RC 竖向 U 桥另有归属/摆放原因，本修复不声称处理它。

## 单一证明与默认不变的接口

新增明确 default-false R3 选项，例如 `preserve_complete_gain_stage=False`；生产 runner 必须显式请求，不能加入默认 R7 flags。它要求已有 `single_ended_gain_stage=True`，R3 canonical 源与 declared interface。缺少依赖时明确 decline，不隐式打开其它方法。

将当前 A106 完整识别证明抽成可接受原始 stage 分区的纯 helper，或者用只读 raw-stage projection 调用同一证明。后置 intent 和前置保留须复用同一完整 incidence 规则，不能维护两个不同宽度的识别器，也不能先用弱条件修改 hierarchy、随后 intent decline 却残留修改。至少保留以下原条件：

- 真实 declared boundary，唯一非 rail 的 terminal output；两个不同、仅接真实 MOS G 的 formal signal input；它们属于同一个实际 differential pair，公共 S 非 rail。
- output 实际 active incidences 恰为互补 MOS 的两个 D，G 不同，S 分别在当前 source-authorized 高/低 rail；B 身份保持。
- 恰有一个真实同 kind、同 S/B 的外部 diode reference 证明 mirror load；另一个 gain G 由含该输入对的唯一 raw driver stage 的真实 D 驱动。不得凭名字或器件数量作证明。
- 唯一实际单 C，或由私有 degree-two 非 formal/rail 节点连接的 C+R 补偿路径；完整端点、bias、driver/output incidence 均符合现有 A106 限制，额外 feedback、未知器件、分支或歧义必须 decline。
- gain/load 已在同一个独立 raw non-input/output 块，driver/ref 在外部；该输出块的全部非电容 core 恰等于 gain/load 加实际已证明路径中原本归属该块的 R（若有）。任何其它未解释成员都 decline，不把任意小块提升成完整结构。

只在所有条件成立时，将这个 exact non-cap core 加到现有 `build_hierarchy(...)->refine_blocks(...,keep=...)`。与已存在的 bias-diode-chain keep 合并，不能覆盖它。`common_I6r.py` 原文件完全不改。在原始 blocks 到 canonical stage ID 之间完成，随后照常构建所有 H/Z/cache/roles；不要事后只替换 ctx.h 留下旧 ctx.z 或缓存。推荐在 build_arm 的显式 item forwarding、build_ctx/build_hierarchy 的 bounded 参数链实现，不更改源 Circuit 或共享全局环境。

必须在 report 中留下原始块成员、保留 exact core、完整识别事实、apply/decline 原因，以及修改前后的成员集合。没有必要建立新 provenance 系统。最终 intent 再核对同一证明与当前成员；不一致则 fail/decline并保持旧路径，不根据 stale report 强行应用。ID 可依现有 canonical 规则变化；语义比较按实际源成员集合，不固定 S1/S2。

## 原始 A106 结果与控制不可改写

- 真实原例 A1064unique/23attempts/6.708s，10/36/6ports native通过但RC布局未完成，仍为 development partial。A108 对其 h/intent/选项的 source-only 读数应与 A106 一致，不为此重复真实图搜索。
- 独立极性对偶源、预期 JSON、初始 FAIL 与未开始的渲染事实全部保留。这个源现在已经暴露，只能作为 **development follow-up control**，不得再称新盲测。
- A108 在新目录记录 amendment、代码和相同源哈希，然后执行该控制原协议尚未使用的第一 compiled-intent 候选：seed0，target1/max_attempts1/180秒。不得为了满足图而挑第二个 arrangement、改 seed、改 source、补 R 或重置旧记录。一个 preflight 失败和一个后续控制是两条明确历史。
- 原 oracle 的真实成员、gain/load/ref、单 C、边界、9/34 fidelity、两级位置/重叠和直接 capacitor bridge 均不放宽。以前基于 merged IDs 的比较应在单独 amendment 中按相同 source membership 映射比较，不改 frozen JSON。

## 验收与拒绝控制

1. 默认/off/R2、已decline源和原A106真实源（同A106选项）H/Z/intent/config/候选规格相同；既有 biaschain keep 保留。没有 source、model、value、pin、formal、layout-cut变化。
2. dual raw output2保护后真实 input5/output2/bias1、C409 parent relation 全覆盖互斥，所有器件恰出现一次；无新增 stage members、伪 hierarchy边界或 source subckt。
3. 改坏 diode reference、增加 output reader/RC中点分支、未知 incidence、same-G inverter、多输出、内部输出替正式边界或不完整raw块时，必须保持原 hierarchy 与 decline。名字重命名/行顺序和正反极性仅作 metamorphic controls，不算独立数据。
4. actual saved/native9/34/full attrs、六正式端口原顺序、零hard/severe/warning、无新named-wire-cut、真实正确C端点；实际 PNG 看到 output右侧且高度交叠、补偿桥可读。错误G、C端点、参数/模型、formal缺失必须被既有实际文件检查拒绝。
5. 保留本次单C实际结果，无论好坏；不会因A108通过而追溯升级A106，亦不代表RC桥已解决或原模型数值验证。

## 所有权与后续

建议同一 Sol layout executor 仅改 pure proof / intent、shared build_arm/context/hierarchy 参数链与专属 tests；不碰 A107 realize.py 或 vendor。独立 reviewer 读实际源码和控制产物。后续 RC 归属与摆放须另立 A109 设计并冻结，不能夹入此次实现。

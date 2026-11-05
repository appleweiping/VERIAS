# A109 — 已证明补偿链的父级水平摆放

2026-11-04，Astra，same-family/provisional。父任务已批准，现冻结；设计阶段没有 production 编辑或新渲染。执行须待 A108 实际首候选回执结束并统一 source freeze。它与 A108 的完整原始 stage 保留是两个不同原因，不合并结果。

## 直接证据

A106 实际图 `continuation/layout-executor-A106-pilot-01/output/cdb_tb_single_ended_ota_testbench_2s_ota/schematic.png` 与官方 `data/align_pairs/cdb_tb_single_ended_ota_testbench_2s_ota/2s_ota.png` 已查看。源路径是 net3—c0—net2—r0—vout；c0 是父级 relation，r0 被识别器归在 output={m6,m7,r0}。局部求解分别摆放两只无分支串联器件，最终两者同列异行，net2 绕回。官方用短水平串联桥。

必须注意实际 `row.json`：selected_idx2 为 **proxy0，n_blocks1**。因此只修改 blockwise compose 的 relation-cap 插槽，不能保证最终选中的 merged/flat 候选得到修复。不能靠提高 intent 权重、改 DCO、只重画一个看似好的候选隐藏这个路径差异。

最小通用方案：在现有 placement 统一入口、compose/orient 后且 placement_hash/去重/路由前，对完整源证明的 C 或 C+R 串联链做一次显式父级摆放。父级在这里指 placement 的跨级约束；**不要求改变 ctx.h 的源派生 stage membership**，不增加新的分级算法。该钩子一致处理 blockwise、proxy、flat 候选。

## 显式开关与源证明

新增 default-false R3 选项，例如 `compensation_bridge=False`；只能由显式请求且已应用 A106 的 source proof 启用，A108 完整stage保护可以同时请求。默认/R2、旧已声明接口调用、A105、A107 完全不变，不加入 R7_FLAGS。

每次 placement 使用当前源重新验证/绑定 A106 的同一完整 source-incidence proof：真实 declared 输入/唯一输出、共源 gain、外部实际 diode-mirror load、无未知/反向/额外连接；单C或私有degree-two中点C+R路径。保存路径按 **driver node→output node** 的真实端点顺序，不按元件名、C先R后或图像坐标。p/n可反向，但源角色和属性不能交换。任何未解释的端点/中点连接、formal/rail中点、额外路径/active支路均保持原placement并明确decline。

## 所有 proposal 都经过的有限几何处理

建议在 `probe/m3/place.py:placement` 的普通 compose/orient 完成后、返回/哈希之前调用一个纯 placement-copy helper。`state.fixed` 的外部模板先保持原样并报告不支持，不改变源层级模板。不得在 drawing.py 路由后补图。

1. 当前 proof 给出的 driver 成员、output gain/load 和完整 path 必须全部在实际 pl.row/col/info 中恰一次。排除 path 器件后，两个 active 区域须已满足 driver 严格在左、output严格在右，且 row 范围有交集；这是现有 A106 负责的布局，不在此修复倒序/叠级。不得从 stale stage ID 推断这些事实。
2. 两级之间不得夹入未解释的第三 active block、特殊固定 align/template、已有 rung/bridge 定位冲突。遇到这类情况明确 decline 并保留原图，而非把其它块移到无从证明的位置。
3. 以 driver 的最右实际列为插入边界，在其后预留恰 k 个完整列（k=路径器件数，1或2）。所有位于边界右侧的**非路径器件**统一平移 k 列，左侧不动；其 row、相对列距、镜像、文字、各source属性不变。旧路径器件位置不参与占格，按源遍历顺序放入这 k 列。这样 output 与其它右侧器件的内部几何保持，不凭图像尺寸指定某个 x。不要缩小 pitch 或挤进原本无净空的槽。
4. 路径所有器件使用同一个 row。在原有两级高度交集内，用既有 neighbor median-row 思路：仅取整条路径两个外部端点的真实非路径邻居，形成固定 median目标；按距离目标、row索引排序尝试实际空闲行。内部中点不再独立参与取中位数，不能把R/C分开择行。若没有合法共同 row，保留原placement并报告原因，不把路径移到两级之外。此处只选择placement行，不替代实际符号/文字/路由检查。
5. 用已有 horizontal two-terminal glyph/DevInfo/rung-direction 机制设置路径水平朝向：从driver到output，每只元件的实际左/右pin对应源端点；只是 physical reflection/orientation，绝不交换 source p/n 或给 cap 推断极性。若复用 rung_dirs，限两端无额外角色的cap/res，保留已有rung项，不让MOS参与该新分支。无需改 realize/native/parser。
6. 更新 n_cols、geom 与 block_of 的 placement事实（路径记录为一个明确parent bridge group）；对flat混合block按实际成员重算范围，不能把跨插入线的geom误作简单整体平移。既有 stage membership/recognizer结果可保持，报告清楚“placement override”而非新source hierarchy。
7. 哈希/缓存必须绑定实际最终 row/col/方向和该显式处理：如果既有placement_hash未包含新方向数据，只在新已应用分支追加所需字段，默认hash字节不变。所有 search proxy、去重、scoring和routing读取同一个处理后的 pl；不能评分旧位置、渲染新位置。每个 fresh placement只处理一次，不重复插列；对已处理pl的再次调用应识别同源/同input不再位移，变化输入则重新证明或拒绝。

这一步是可解释的跨级串联链摆放规则，不是通用RC图模板。它可以增加宽度；不得以视图拉伸或隐藏参数换取评分。actual visual gate 若发现新的 caption/rail/port问题，保留失败并先定位因果。

## 旧路径与选择的边界

- 默认关闭、source不符合、几何前置条件不满足时，返回旧placement（包括方向/geom/status）并记录decline，不施加半套变换。
- 使用当前 proposal顺序、review_wired、DCO/S、gate优先级和路由配置。不得新增“选择compensation通过者”的权重/过滤来掩盖其它候选；若最终selected没有真正应用/满足整链桥，即此pilot布局未通过。
- 真实 A106 先前4unique/23attempt/6.708s和dual初始FAIL保留。新设计不能重命名成旧run继续、修改旧预算或声称原A106已完成。
- A108对dual的首候选控制单独完成后才进入此实现；它的first-candidate结果不是A109成功证据。

## 冻结后的有限验证

所有权建议：同一Sol layout executor 在A108代码/控制冻结后，仅 place.py、共享build_arm/runner/receipt转发与专属tests；若哈希字段需修，仅新分支。A107 realize.py 和 vendor 原文件不在范围。先冻结代码与下面控制，后生成。

- source-only正负：实际C+R、既有dual单C、两端方向反转与元件/内部net重命名；cap/res实例严格保留，拒中点额外支路、额外pin、formal中点、active/未知角色、缺失stage成员、错误源证据、fixed/alignment/rung冲突。
- 布局正负：同一source对应 blockwise/flat/proxy均通过共同helper；移位后所有非path器件row/相对几何不变、无重复格、path同row/源顺序/完整left-right角色；倒序、夹有thirdblock、无共享row保留原样；重复调用不重复扩宽。采用 source-derived 小型placement控制，不生成替代official图或新数值基准。
- default/off/R2及原A105规格/哈希完全不变；sourceproof/全部正式接口/参数模型/93原文件不变。检查原caller的cache路径，不能只测helper直接调用。
- 新真实源pilot仅 **seed0，target4 unique /64 attempts /180sec**，同现有rules+r5+r7/review_wired/bbox，目录标明A109并链接A106失败。它是一次新cause的development实验，不是补满旧预算或盲测；不全55/NSX重跑。若还不能给可接受图，保留真实失败，不自动再增budget。
- actual selected saved/native10/36/fullattrs/六有序formals/正确有效annotations，0hard/severe/warning，无新增label-cut/alllabelfallback，X0为基线。保存最终行列、物理pin、分组/方向、X/B/WL/源电路与parametercard各自bounds/文字比例。
- 实际像素必须看到c0/r0在两级间形成一条水平串联链，net2是短直接邻接线而非下绕U；净空/端点/符号文字可分辨，级别右移仍成立。它不要求官方像素坐标完全相等。若新crossings或其它可读性倒退，明确失败/取舍，不能以总体分数掩盖。
- actual saved/native变异：调错中点/driver/output端点、交换p/n角色、改值/model、删除formal均依既有严格验证拒绝；保持literal source/MOS角色、无sourcebackfill。实际generic模型控制不能升格为originalPDK数值结论。

完成上述后再进行post-selection DF诊断和独立实际图审查；不要先读取新benchmark heldout内容为此调规则。跨benchmark协议另作冻结，旧143页checkpoint继续保留。

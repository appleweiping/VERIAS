# A111 — 评分使用真正接受的方向变换

2026-11-04，Astra 只读设计；same-family/provisional。父任务已批准并冻结；实施须等 A109 actual source-sensitive 检查结束并协调 A110，不混改或并行改同一源码。原143页checkpoint、所有candidate、DCO和拒绝镜像receipt保留。

## 真实错误与合同

主证据 `continuation/project-history-A105-direction-diagnostic-01/DIAGNOSIS.{json,md}`；另保存修改前10份源码。A105 cand_002/selected/selected_normalized三文件逐字相同，SHA256 `fa534ee4299665dbea77ffe9ad7144ba793e3d73d73f6f175a85361c87f52415`。实际 S1bias→S2driver→S4latch→S3terminal 的x顺序满足全部三个intent关系，Von/Vop/Vout实际在右。

当前 `DesignerPool.dco` 根据不变的 `side_mirror_vote` 先对抽象 Layout 镜像：反向inputpair贡献+4，正确三个output贡献−3，总+1。因此缓存的是假想镜像后的三条stage/三个output违例。最后真实 `normalize` 虽电气通过，却因6→12severe及M16/M18新G4/G5拒绝镜像，返回原图。真实`measure`不重算DCO。这里不是绑定错旧图，而是 **anticipated orientation 与 accepted physical orientation 不一致**。

要求：保留端口侧别偏好、input投票权重、DCO/S系数、verify/hard/severe/representation优先级和真正镜像的电气/visibility gate；所有参与选择的几何指标必须来自该候选真正可接受的保存方向，不能凭预期镜像推算。镜像被拒不等于原图没有inputside偏差：原图的真实偏差仍应按原权重收费。

补充语义边界：官方 comparator 图为 Vp 在左、Vn 在右，当前实际图亦如此；“inputside违例”在这里是已有intent所偏好的 Vn-left/Vp-right，与官方位置不同，不能报告为官方布局错误。本修复只改测量frame，不改变或辩护该历史偏好、权重；将这项偏好与official对应单独披露，未来统一profile若要改变语义须另有设计。

## 显式新profile，旧默认不变

resolved_actual 必须显式给出受支持的 R3 execution context，且实际源为 canonical R3；在任何对象/meta/cache变更前拒绝显式 R2 或不支持context。不得从 ambient N2S_PROFILE、缺失字段或case名字猜测profile；original/off R2仍走旧路径，须以实际字节/指标证明不变。

增加明确 default-legacy 的方向评分模式，例如 `direction_frame='legacy_anticipated'|'resolved_actual'`。只有新的受支持review配置显式使用resolved_actual；旧designer/j/review_wired调用、R2、历史run、历史DCO保持字节/数值行为。不要仅凭当前环境或同名case自动换模式。该新模式须在runner/search/receipt中公开，未来统一配置固定它，不逐case选择。

## 统一 accepted-view 的最小实现

1. 将当前 `run_designer_method` 选中后那段 r5/template_cell/directional_glyph/vote/direction判定抽为一个共用函数，保持全部分支与vote原值。输入实际候选图的deepcopy；输出实际schematic、实际drawio text、mirrored/norm_ok和现有normalization报告。使用现有 `normalize`，绝不修改它的拒绝标准。无变换或拒绝都输出原几何，同时保留 requested/applied/reason。
2. 在resolved_actual模式下，`DesignerPool`对每个需要排序的候选懒执行一次该函数。对输出做真实serialization/readback和既有measure，得到accepted view：actual sch/text/layout/metrics/decision及before/after hash。不改候选原 `ev.sch/ev.text/ev.m`，不原地塞meta让历史raw artifact发生变化；缓存按实际candidate payload与固定intent/config/direction上下文绑定，不能只复用一个已变化candidate的旧idx。
3. 同一个accepted view同时提供 key所用verified/hard/severe/representation事实、DCO的layout与schematic输入，以及 `_lay`/`stages_beside`等实际几何约定检查。DCO不能接actual layout却仍读raw未变换sch的face/extent数据。所有权重和优先级不变，变化只是测量对象真实一致。normalize不可能升级原先invalid源图为verified；异常fail closed，不能退回虚构镜像score。
4. 选中后消费已缓存的accepted view，不再重新投票/镜像第二遍。selected_raw与selected_normalized仍分开保存；normalized必须与用于选择的实际view hash相同，拒绝镜像时几何等于raw，不凭flag宣称已镜像。保持实际完整图native验证在最终export层。
5. 现有body_final属于随后单独受控变换，可能改变最终body/wires。沿用其独立acceptance gate与prebody snapshot；保留 `selection_DCO`（选择时accepted view）和另一个 `final_artifact_DCO`（实际最终保存readback），注明各自hash/frame。禁止再用旧selection分数冒充最后body变换后图的分数，也不因最终重算而回写旧candidate排序。
6. 普通final metrics和DCO都使用同一个实际最后artifact版本。外部annotation/caption-only derivative若没有完整重算，保留父score标签、明确未重算；不得继承为已绑定新bytes的actual score。

这不是新的方向偏好或新selector算法。raw、requested mirror、accepted normalization、body-final和presentation是不同的已存在步骤，需明确实际frame。旧API的DCO保持legacy字段语义；新profile的兼容DCO字段若指selection score，必须同时写 `DCO_frame`/artifact hash，不能只改值不改说明。

## 预算与性能

不增加路由、candidate或seed。normalization/measure缓存每候选一次，它是实际需要的保存校验工作，耗时计入该run总wall/现有deadline，不重置t0。记录请求/接受/拒绝/缓存命中次数与耗时即可，不建立新general provenance系统。若pipeline已超过预算，不生成额外候选来补偿该开销；实际超时状态照常保留。

代理预筛如仍依据compose-only geometry，应保持其原标签，不能把它叫actual accepted score。正式候选selection必须走统一accepted view。需要读取body-final候选时依旧不预支额外body重绘，避免把每个候选扩成另一次路由。

## 冻结后的有限验收

- 对实际归档A105四个candidate至多一次fresh只读accepted-view重评，无routing/generation。保留原DCO与mirror-rejection，给新frame独立receipt；这不是新production search，也不升级那个captionfailed图。
- candidate2实际拒绝镜像后：三个stage关系违例为0、已在右的outputs不应被记为left；Vn/Vp真实inputside不符仍按原规则保留。所有值从真实函数计算，不能手写目标DCO数字或减分补偿。
- 既有小型实际saved正例验证允许的镜像真正序列化并按新方向评分；用真实visibility-regression/electrical-failure负例确保原图与score保持一致。template_cell与directional glyph不镜像；无需镜像路径不变。
- 变更raw候选实际几何/文字后不得命中旧accepted cache；两candidate共享旧ev也不得被相互原地污染。selection→export不得double-mirror，实际normalized hash必须匹配cached view。
- body_final接受/拒绝两路径检查selection与actual-final score各自绑定，无rejected transform被当实际图；修改flag/receipt而未改actual图不能满足snapshot门。
- default/legacy/R2实际candidate排序、DCO、geometry/serializedbytes不变；新模式source/circuit/formals/actualpins/models/attrs不变。保留oldweight测试，不改变visibility阈值。

所有实现/测试完成后由独立reviewer读取实际代码和receipt。无需为A111独立再跑4/64/180或全55，真实后续development运行在方法freeze后统一显式使用新profile。是否采纳A105图仍由caption和全部source/native/actualpixel门决定，不因更准确评分而自动变绿。

建议owner：Sol独占 designer_search.py、共用orientation helper所在drawing.py小范围提取、runner参数/receipt和专属tests；与A109执行错开，保持 A110 realize/validator owner边界。若需要更改shared默认或扩大到其它parser/model问题，先停止并另报实际原因。

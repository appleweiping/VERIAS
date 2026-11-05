# A105：DCO方向与实际选中图不同

结论：**不是旧receipt绑定错图，而是DCO预先按整体镜像方向评分，真实镜像因文字回归被拒绝后仍保留了该评分。** 实际图有输入side偏好冲突，但没有DCO所列三条stage违例/三个output-left现象。

`cand_002.drawio`、`selected.drawio`、`selected_normalized.drawio`逐字相同，SHA `fa534ee4299665dbea77ffe9ad7144ba793e3d73d73f6f175a85361c87f52415`。该SHA恰等于normalization.before_sha256。展示图`4b9ff54b…`虽加入junction/node annotations，但全部device/typedport坐标与选中图相同。A107衍生`1d59da39…`去除captionoffset字段后与展示XML完全相同，物理stage位置未变。

实际中心x：S1bias140、S2driver596、S4latch1328.57、S3terminal2070；三条intent关系全部满足。实际Von/Vop/Vout typedport的x分别1885/2285/2245，输出在右。输入Vn845、Vp355与intent的Vn-left/Vp-right相反。

`side_mirror_vote`对一左一右的inputpair返回+2，再乘inputweight2成为+4；三个已在右的outputs合计-3，所以净+1决定整体镜像。`DesignerPool.dco`立即对抽象Layout做`mirror_layout`再算/缓存DCO37.4724。这样三个stage横向关系全反，三个输出全到左；记录的rel_miss3/side_miss3正是这个虚拟方向。

最终真实`normalize`确实尝试镜像，电气检查通过，但已有记录显示severe6→12；M16/M18新添G4/G5，故visibility_regression拒绝变换并返回原图、mirrored=False、ok=False。`direction_ok=false`的含义是所请求变换没被接受，不是实际stage-flow错误。`_row`透传此结果；后面仅重新measure普通actualartifactmetrics，历史candidateDCO不重算。因此记录不是stale，而是anticipated-scoringorientation与实际acceptedorientation不同。`search.json`/`row.json`也逐字相同。

A107只是M8/M10 captionoffset衍生；没有新routing、candidate、mirror或DCO。它的actualpixelclearance仍failed，不能作为此问题closure。所有5份已有图的device/port坐标相同。

本次没有调用metricfunction、构造mirror、生成候选、渲染或跑tests/EDA。相关dco/sidevote/normalize/mirror/layout/objective函数AST与a0e93d9b一致；实际文件及源码hash、逐stage范围、全部22器件中心与5typedport、原方向回执完整保存在DIAGNOSIS.json。后续只能由owner另行明确actual/anticipated orientation契约并保留mirror-rejection负控；本诊断不修改权重、侧别约定、guard或历史预算。

## 调用链、metadata与对象复用（按root要求补充）

`generate_pair→build_arm→run_designer_method→DesignerPool.key/dco→layout_from_schematic→side_mirror_vote→mirror_layout→designer_cost_layout`：这里仅反射抽象Layout，实际candidate object不动，`_dco[idx]`和`_lay[idx]`缓存预期方向。

最终choose后`sch=chosen.ev.sch`是同一个对象。`normalize`内部先deepcopy为s2再镜像/verify；gate=verified时production_verdict写在s2.meta。若production文字回归，normalizer把失败report写到**原sch.meta**，返回原sch/None/False/False；所以会修改candidate metadata，但不会把原candidate物理位置镜像。接受分支才返回新s2，未请求分支返回原对象/False/True。

本次body-final历史尝试因m12 attrs/text变化被拒，返回传入原sch。`normalized_sch`、row的`_sch/_final_sch`在此失败路径均复用原physicalobject；`persist_selection`检查final对象identity、分别序列化candidate/normalized/final，故三份fa534字节相等。cachedDCO没有按最终拒绝mirror方向刷新。`read_selected`只立即拒绝mirrored=true且dir_ok=false；当前unmirrored/false仍可继续严格验证真实savedbinding，最终A105整体因为visible_full=false而failed，未伪称通过。

A107复用的是实际presentation，不是被拒绝的mirror；它仅改captionoffset，并未重新执行directionnormalize/selection/scoring。完整调用说明和10份before-A109源码副本+SHA见JSON与`source-before-A109/`。副本只是证据，未修改production。A111设计/新策略由Astra负责，本报告不提出实现。

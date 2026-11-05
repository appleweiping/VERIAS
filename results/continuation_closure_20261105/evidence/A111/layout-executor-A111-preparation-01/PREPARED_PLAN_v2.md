# A111 只读实施准备

状态：READY_FOR_PARENT_GO；尚未改生产源码、运行测试、调用评分/normalize、重评候选或生成。A112 实际 pilot/native 窗口仍未释放。2026-11-05 root 已确认：accepted view 必须贯穿所有参与选择的 verify/severe/text/convention 指标；新增显式 EngineConfig 参数并提前拒绝 R2/缺失上下文，旧调用保持兼容。

## 已读合同与证据

`AGENTS.md`、`CLAUDE.md`、当前 `implement-stage/{SPEC,ASSUMPTIONS,BUILD_NOTE}.md`，round5 CODEX_TAKEOVER，round7 HANDOFF/GENERALITY_PROTOCOL/GENERALITY_RESULTS，以及完整49行 `ACTUAL_ORIENTATION_SCORE_DESIGN.md`。A105 `DIAGNOSIS.md`、JSON 的实际几何、方向票、historical DCO、真实 normalize 回执、源码快照与对象复用路径已检查。

ARIS 实际 checkout HEAD 为 `f76ec8d6b77792e2242cca049e08d0cbb7d54e19`，与项目 pin 相同。读取实际 README 安装/执行/能力章节、完整 SETUP_GUIDE 和完整 Codex `research-implement-feature/SKILL.md`，并读关联 reviewer/acceptance/effort/injection/capture 合同。采用已有已批准 A111 语义，ASK=never；执行前记录尚未确定的接口细节，默认平衡工作量；root 所定一次归档重评预算覆盖技能泛化示例。技能不授权提前运行或另建 campaign。独立审核由 root 协调，保留实际身份/完成/范围；同家族仍 provisional。

准备阶段保留外部文档；共享 implement-stage 文件由 root 维护，不能覆盖其他 owner 的状态。后续实现开始时重取 live source hash，旧快照不冒充 A112/A110 后的最终实施 base。

## 原因与不得改动的事实

A105 candidate2、selected、selected_normalized 都是 `fa534ee4299665dbea77ffe9ad7144ba793e3d73d73f6f175a85361c87f52415`。历史 DCO37.4724、三条关系错误和三个 output-left 来自预想镜像。实际 normalize 电气检查成功但 severe6→12、新增 M16/M18 G4/G5，返回原方向；实际三条 stage 关系成立、输出在右。输入偏好仍冲突，必须按原规则计分；官方 Vp-left/Vn-right 与既有 intent Vn-left/Vp-right 不同，这不是官方布局错误。

不改 `side_mirror_vote` 原值、输入权重、DCO 系数、verified/hard/severe/representation 优先级、visibility/electrical guard、原数据/候选/原DCO、R2 字节或旧 API 默认。不以更准确评分修复 A105 caption failure；不重新选择其生产交付，不启动4/64/180或全55。

## 最小接口与实施边界

owner 路径：`probe/m3/designer_search.py`、`probe/m3/drawing.py` 内小范围方向 helper、`scripts/r4_run_designer.py` 的 A111 参数/保存字段、必要的 strict review runner 参数转发、专属 `tests/round7/test_actual_direction_score.py`。不编辑 place/realize/intent/model/parser，不碰 A110/A112 的独占区。若 strict review CLI 确需改 `scripts/run_align_review.py`，先与 root/runner owner 协调单独 freeze。

建议 search API 新增 keyword-only `direction_frame='legacy_anticipated'` 与 `execution_config=None`；EngineConfig 必须实际实例且 profile=r3、writer=object、gate=cert 等支持条件明确；实际 canonical IR 由 Circuit 元数据及 model/params 类型检查，EngineConfig 没有 ir 字段，不使用 ambient `N2S_PROFILE`。build_arm 新参数默认相同；仅显式新配置转发实际 `profile('r3')`。不要求旧调用添加参数。

在 run_designer_method 的 compile_intent/ctx 元数据变更前，以及 DesignerPool 的 super/cache 初始化前执行同一 guard。拒绝未知 direction_frame、显式 R2、缺 EngineConfig、不支持的执行配置、非 production/非完整 verified gate、实际 R2/非 canonical Circuit。canonical 判据同时看原 Circuit 的 `meta.value_types='canon'` 与实际 Device model/param Canon 值；不能只信 profile 字符串，也不能为通过 guard 原地 to_canon 或重解析。拒绝后 ctx/item/source/ev/cache 都不变。

### F0 — 方向 helper 与显式进入路径

将现有选后方向分支提取为唯一 helper：保留 r5 template_cell、directional glyph、side vote、cfg.direction 和其它 conventions 的每个原条件/返回值。helper 可接收既有 side vote/glyph 判定结果，以避免 drawing→designer_search 循环依赖；真实执行仍用原 normalize。legacy 调用保留原对象/调用顺序，确保旧字节不变；resolved_actual 在外层先 deepcopy 原 candidate。

### F1 — 每候选 accepted view

仅 resolved_actual 新分支建立惰性 view；不用 candidate.idx 单独作有效性键。键绑定：实际当前 sch 序列化内容、ev.text 内容、当前 gate/provenance/rung/labels、intent/方向/source-kind 和固定显式配置。尽量复用已有字节/hash工具，不建通用 provenance 框架。两个不同 candidate 共用 ev 时仍不修改原 ev；候选几何、文字、intent 或方向改变必定失效，新的 view 耗时/计数记入当前 run，不改 t0/deadline。

view 保存原字节、request/accepted/rejected/skip 决策、实际返回 sch、canonical-R3 serialization/readback、该 readback 的 layout、实际 measure/production verification、before/accepted hash、计算耗时。错误 fail closed：标记不可选择的 unverified view 与原因；不回退到假想镜像。原 candidate 未验证时不能因 normalize 成功升级。

读回物体用于几何和 DCO，运行时 required meta（production verdict、realization provenance）以独立实际验证/显式复制的非几何字段维护，不能以 meta 声称镜像已发生。当前 `measure` 会再次 read_drawio，但 visual_* 取传入 sch.meta，因此必须将新实际 gate verdict 放到同一 accepted readback 的 meta 后再 measure，不能沿用 raw verdict。

### F2 — 所有参与排序的观测统一

DesignerPool 增加局部 observation/view accessor；旧分支原样返回 raw metrics/layout。resolved_actual 下：

- key 的 verified/hard/severe/float_rail/representation/S 与 DCO 全读同一 view。
- severe_step 的全池 verified 集合与最小 severe、device_text_lines 的真实文字采样也读 view；_dev_lines 缓存不能跨已变更 view 复用。
- select_designer 的 template/replica/stage 候选 verified 过滤、stages_beside/_lay、replicas_in_order 都读 view；_block_attempts 的 base 候选过滤也一致。
- DCO 的 layout、rd.crossings/bends、schematic face/extent/label 数据全部来自 accepted view；绝不以 accepted layout 搭配 raw sch。
- proposal raw gate/label fallback 的原定义及 proxy-only 预筛不改，仍标明未获 accepted score；正式选择一定经过 view。

所有原权重/词典序和 conventions 保持，不新增偏好；参数默认 legacy。

### F3 — selection、body-final、persist

选择后直接消费缓存 accepted view，不能再投票或二次 mirror。原 raw candidate/metrics 仍单独保存。用局部 observation proxy 或显式 row 字段更新方式传给既有 _row，不修改 c.ev.m/sch/text，也不修改共享 search.py 默认。

新 receipt 明确 `direction_frame`、execution_config 摘要、`raw_candidate_metrics`、`selection_metrics`、`selection_DCO`、`DCO_frame='selection_accepted'` 与完整 `DCO_artifact_sha256`。兼容 `DCO` 指向 selection_DCO；旧模式保留原字段/数值/字节。candidate entry 同时区分 raw 与 accepted hash/metrics，不能把 raw SHA 绑定到 actual DCO。

body_final 保持现有独立 gate 与 prebody snapshot，禁止对所有候选额外 redraw。body接受/拒绝后对同一个实际 final serialization/readback 做 verify/measure 和 `final_artifact_DCO`；后者自己的 hash/frame，不改旧候选排序。selected_normalized 的真实文件 hash 必须等于缓存 accepted view；persist_selection 写完后比较实际 bytes，再保存 receipt。_sch/_final_sch 仍指实际最终对象。外部 annotation/caption-only 派生未完整重算时只能保留父 score 标签。

## 预检/测试与一次归档重评

先做功能测试，再冻结代码，最后仅执行一次真实 A105 四候选重评。测试不得提前读取/normalize这四个实际候选；使用既有独立 small saved 正例/负例，或局部副本的定点变化，不启动新的搜索 campaign。

| 预检 | 要检查的真实性质 |
|---|---|
| 模式保护 | explicit R2、missing/unknown config、actual R2 或混合非Canon source 在任何对象/cache/meta变更前拒绝；不同 ambient N2S_PROFILE 不影响显式 R3 |
| legacy/R2 | 对固定已有 saved fixture 比较原路径与显式legacy的排序/DCO/序列化完整字节；保留原 oldweight、representation 和默认调用测试 |
| 接受镜像 | 既有小型真实 saved 正例实际 mirror→serialize→readback→verify/measure；DCO全部输入都是实际accepted方向 |
| 拒绝镜像 | 真 visibility regression 和电气失败 mutation；原方向保留、拒绝原因保留、原不可验证不升级 |
| skip路径 | template_cell、directional glyph、vote<0、vote=0/cfg.direction 路径不变，skip也有明确实际frame |
| cache | 改 raw几何/文字/intent/方向后不命中旧view；共享ev两个候选不互相污染；完整snapshot source/ev不变 |
| 全排序 | verified/hard/severe/floatrail/representation/S、全池severe分档、textline、stage/replica约定实际消费同一view |
| export | cached accepted hash=实际selected_normalized文件；不二次mirror；metadata/flag冒称变换被拒 |
| body | 用既有真实 body变换前后saved fixtures检查接受与拒绝分支，各自selection/final hash与DCO；无新路由 |
| 故障/预算 | normalize/序列化/verify异常不可选择；耗时计入原t0，不加attempt/routing/seed或自动重试 |

拟新增专属测试命令：`pytest -q tests/round7/test_actual_direction_score.py`。继续运行旧相关非生成测试：round4 designer、round5 review_wired/selected_export、round7 latch_side/merge_export 中对应 saved-only或mocked条目，以及项目冻结R2字节回归。若某旧测试fixture会启动生成，先显式登记它的既有单位测试预算，不把它混入“零generation归档重评”的统计。任何超出源设计的真生成需求先回报 root。

归档限定输入：`/workspace/n2s-cloud/continuation/layout-A105-pilot-01/output/cdb_lfa_comparator_not_clocked/cand_00{0,1,2,3}.drawio`，加已有 candidates/search JSON 的 raw metrics、intent、labels/source provenance，及现有 INPUTS/PROTOCOL 的同一 original source。当前阶段仅读取/校验这些字节与既有元数据，不调用 scorer/normalizer。未来一次pass每个候选只创建一次 accepted view，复用缓存读取selection和DCO；无 retry、routing、placement、generation、body redraw、caption修改或原目录写入。归档重评不会执行 run_designer_method。

四项各有终态（SUCCESS/FAILED/NOT_RUN），首次调用前写 STARTED receipt；中断或不明状态保留 partial/计入该调用，不静默重启。保存旧DCO、旧norm拒绝、raw hash、真实accepted hash/决定、新DCO分项、实际key与耗时。candidate2要求真实拒绝镜像后三条关系miss=0、右侧输出无伪left，输入偏好冲突按原函数如实保留；不预设/手写DCO数字，不补分。不将新排序写回旧selection，不升级captionfailed生产结果。

完成实现/限定测试后由 root 指派 fresh reviewer直接读实际 diff/合同/receipt，A112/A110相关非trigger回归以最终共同源码snapshot进行。无fresh review时状态为待审，同家族正审仍 provisional。

## 当前最小共享决策

1. 显式 execution_config 类型为实际 EngineConfig；root已在2026-11-05消息确认，默认None保持旧调用。
2. accepted_view 测量贯穿所有实际选择数据，包括severe/text/conventions；root已确认。
3. 新模式的runtime helper/gate配置与serialization方式须在实施前锁定，默认沿用canonical R3 profile，不引入ambient推断。
4. A112 pilot/native和root GO前不修改生产文件；A110/runner并发改动先协调，之后获取实际fresh base。

本准备不宣称实现正确、测试通过、归档重评完成或新图采纳。

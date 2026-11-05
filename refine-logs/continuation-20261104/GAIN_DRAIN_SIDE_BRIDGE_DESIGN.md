# A112 — 补偿桥位于真实 gain 的 drain-facing 一侧

2026-11-04，Astra设计，same-family/provisional。父任务已全文审读批准，现冻结；本次恢复仅补记重启前已给出的批准，不是再次审批或改变设计。实施由root在A109独立实际检查及环境健康确认后释放；A110/A111源码变更须等A112 pilot/native窗口结束并协调shared freeze。没有A112新候选、位置测试或路由结果。A109原始4unique/25attempts/6.96s与X1图保持，不能因horizontal bridge已完成而采纳新增crossing。

原始draft逐字保存在外部 `continuation/next-goal-triage-01/A112_GAIN_DRAIN_SIDE_BRIDGE_DESIGN.md`。本次批准恢复记录为 `continuation/direction-resumed-A112-approval-01/APPROVAL.json`；它记录root恢复指令的批准来源与本次写入时间，不追造重启前时间戳。批准只覆盖本文既有实际D/G角色证明、原有合法整数row筛选、保持median tie-break和type-aware group顺序维护；actual glyph offsets、最小支持pitch以及非负affine text expansion的不变性证明均须落实。仍仅许可一次新seed0 target4/64attempts/180sec，strict X0和actual10/36/六formal门不变。

## 实际因果

已实际查看A109最终PNG及官方图，读取实际保存glyph引脚和完整native/proof。外部 `continuation/astra-A109-gain-side-diagnostic-01/ASTRA_REVIEW.json` 绑定当前drawio SHA。m7实际PMOS G=(880,110)、D=(920,140)，m6的D=(920,440)。C/R端点在y110，位于gain的G平面而不是D侧。vout从R右端下落接D140时与net3横支路在(850,140)相交，无dot，电气虽正确但X0→1。

`compensation_bridge` 当前使用外部邻居 **device rows** 的median：m3=0,m1=1,m7=0,m6=2，target0.5，tie按row低值选0。它保留了source endpoint identity，却没有使用D/G物理方位。源证明已告诉我们这是common-source gain及同D的bias load；桥应靠输出channel而非跨过输入G。这个原因可以由实际符号端点证明，不能按“这张图试第二行”处理。

## 独立显式mode，其他策略不变

在A109已有开关下增加明确default `legacy_median` 的row mode，例如 `compensation_row_mode='legacy_median'|'gain_drain_side'`。新mode只允许显式canonical R3、已通过当前完整A106/A108/A109 source proof的两端C/RC；未开启A109时不得隐式打开。原默认/R2、旧A109 receipts/图和所有权重保持。

唯一改变是 **筛选已存在的合法共同row，然后沿用相同median/tie-break**。不新增path、不改变C/R顺序/宽度列插入、nonpath相对几何、字体、route cost、selector或界面。无source模型/器件名/官方坐标条件。

## 使用物理有序角色的保守合法性

1. 从当前同一placement所选supported MOS glyph及实际flip/role map取得gain的source-D、source-G与load的source-D位置，source role来自完整proof，不从文字“P/N”猜测。必须是两只真实common-D互补MOS、source已证明各自rail-fed；D/G水平/垂直方向未知、rolemap非一致、horizontal switch/custom glyph或D/G同y时decline，不按kind强行给坐标。
2. 要求gain-D和load-D形成非零的内部vertical output-channel span，gain-G在该span的一端之外；否则本有限规则不适用。不能交换D/S使其适用。
3. 候选bridge所有实际水平端点必须严格位于两个D的内部span，并位于从gain-G指向gain-D的半平面。保留至少一个现有routing grid cell的纵向余量，使桥不在G平面或恰压D转折点。两种极性自动镜像：PMOS上方gain的桥在其G/D下面，NMOS下方gain的桥在其G/D上面；判断取实际角色/方向，不取器件名。
4. 由于placement在realize pitch/text expansion之前，必须证明这项谓词对当前支持的所有pitch-rung和affine text-expansion都成立。对于本工程标准垂直MOS60px、水平两端glyph/现有grid，保守采用严格位于gain/load两器件row之间的整数共同row，并校核实际D/G/端点offset，可给出这一不变性；不能仅用某个假定PX/PY算一次就宣称actual。若没有这样的原有row，decline保持旧placement；不额外插行、缩glyph、改pitch或引入半行API。
5. 继续用原共同高度区间、占格/thirdblock/fixed/rung冲突和source重验。将以上过滤后的free rows交给原median排序。此源自然只留下row1，但这只是由源/物理形状得出的设计预期，不是已通过图。
6. 将mode、source role→glyph pin映射、实际支持的pin offsets/flip、D/G span、过滤前后rows、选中row与decline原因写在既有bridge report；最终保存后从actualglyph再核谓词，不能信producer字段。哈希只在新mode有效分支追加必要orientation/profile事实，旧default字节不变。

不承诺这个几何谓词数学上保证全图零crossing；它去除了当前制造绕交的已知源。实际X0、saved/native、visibility与像素门仍需真的通过。

## A109元数据确定性维护

独立review已发现 `set(groups.values())` 构造 `Placement.blocks` 等可选metadata时hashseed顺序不稳定；当前真实pilot blocks为空、PYTHONHASHSEED0，所以不是已发生的当前图改变。此次仅在显式bridge分支用稳定type-aware顺序（保留int等原key类型、string bridge ID，不全改成字符串），确定geometry/blocks/block_boxes的输出顺序。审计其downstream mixed int/string key consumer，拒绝碰撞，不能用`sorted`直接比较int和str或改变真实group membership。default/off构造不变，0/1/hashseed对实际序列化metadata相等。这是确定性维护，不是新坐标/权重修复。

## 顺序、控制与一次实际pilot

同一Sol layout executor在A109独立源/actual检查结束并root release后，仅place.py、sharedarm/runner/receipt参数与专属tests实施。A110realize与A111selection必须协调sharedfreeze；不得在别人source-sensitive运行时写源码。

- 保留legacy A109源/前后layout/hash/score完全一致；A108单C旧control和A105/default/R2 off不变。新mode必须有explicitR3与source proof，不以metadata-only字段触发。
- 源支持的PMOSgain与独立已暴露NMOSgain对偶控制，actualrole映射应给相反上下方向；flipH不改vertical判断，flipV若supported则依实际D/G而非原kind固定方向。坏D/G/B/compensation endpoint、未证明load、其它glyph、same-row/nointerior-row、stale/source变更必须decline而不半改placement。
- 纯placement对照确保只有桥row选择改变，source/path顺序、统一右侧平移、其余器件geometry/attributes不变；all-arrangement/hash调用仍统一，重复调用不重复插列。hashseed与mixed-group metadata控制无layout变化。
- 冻结前登记 **一次新seed0 target4unique/64attempts/180sec**，同profile/原proposal顺序/review_wired/bbox，目录明确A112并链接A106/A109失败。原run不覆写、不改budget、不因为错过零cross候选追加允许次数。
- 最终actual10/36/fullattrs/六有序formals/annotations/nativephysical、0hard/severe/warning/Lw、X0、C/R水平单行net2直接连线、两级右移及height overlap全部通过；从actualpins检查drain-side谓词与所有真端点。保留尺寸/弯折/WL代价，并实际view与官方对照；源码不会输入官方坐标。
- 若仍X1或其它layout/ink缺陷，保留为失败/partial，不为本次“只有一个cross”放宽。至少在保存文件上拒绝wrong gain gate、RC endpoint/model/value与missingformal。可复用旧突变机制，但必须对新actualartifact跑真实gate。

通过后才可纳入新的统一source-guarded配置；不会把原A109图追溯升级，也不提供原PDK数值验证或exactpixel一致结论。

# A027：无源声明接口与声明零端口的区别

日期：2026-11-04。重大边界设计咨询，same-family / provisional。未修改项目源码、原始输入、规范化输入或run-01结果；只在 `/workspace/n2s-cloud/whole-deck-interface-probe/` 写入隔离副本与真实xschem网表器输出。

## 决定

保留严格的**源声明有序接口**合同，但只对确实声明了接口的源应用。对已证实的whole-deck、无正式接口输入，将这一轴明确标为 `not_applicable`，reason=`source_interface_not_declared`，`expected=null`，不计源接口PASS。同时增加独立、必需的 `inferred_native_boundary` 轴：验证**实际保存draw.io的typed terminals**按明确导出顺序与**实际xschem header**完全一致，且全部边界node存在于源网表、名字映射无碰撞。

当前wrapper可保留为“原生导出用推断边界”，不能称为原作者DUT正式接口，也不能据此从whole-deck偷偷裁取核心或开始数值仿真。暂不为了这一case另改全局exporter，使所有展示port都退为label。根因是把“没有声明”错误当成“明确声明空列表”比较；修正适用合同比改变正确的图表示更小且更可检验。

严禁仅写 `if not source.ports: return passed`、忽略多余native端口、用source/sidecar填补实际缺失口，或从失败统计中移除此pair。

## 1. 本例权威来源事实

`run-01/cdb_lfa_cascode_current_mirror_ota/record.json` 对应的原始与规范化源都没有选中`.subckt`正式接口，全部27个器件是顶层电路，含明确的电流/电压激励和负载。准备记录为：

```text
scope = whole_deck
top = null
selected_definitions = []
source.interface.source = inferred
source.interface.ports = []
source.ports = []
source.meta.declared_top 不存在
```

source.interface.rails明示：`0`来自node0，`vdd!`来自global。它们是rail/global事实，不是正式port声明。source.meta中没有被选择的正式top接口证据。

保存图实际存在6个`role='port'`实例：`port_vbiasn`、`port_vbiasnd`、`port_vbiasp`、`port_vinn`、`port_vinp`、`port_voutp`。这些名称全部是原源图已有node。当前 `_drawn_interface`将它们按名称排序后给native exporter，实际header为：

```spice
.subckt cdb_lfa_cascode_current_mirror_ota vbiasn vbiasnd vbiasp vinn vinp voutp
```

其名字、次序和来源可以严格审计，但来源是本项目保存图的展示选择，不是原作者formal接口。源缺正式接口不妨碍检查所有27个源器件、94个ordered pins与完整属性；也不能把这些结构检查替代官方图scope匹配或数值仿真。

## 2. 解析器已经保存了必要区别

真实parser最小复现保存于 `interface_classification.json`：

| 输入 | interface.source | ports | 允许源接口N/A？ |
|---|---|---|---|
| 顶层 `R1 a 0 1k`，无接口声明 | inferred | [] | 只有whole-deck来源证据一致时允许 |
| `.subckt z`，明确零formal端口 | declared | [] | 不允许；要求实际native header也零口 |
| `.subckt z a` | declared | [a] | 不允许；要求a的真实端口与顺序 |
| `**.subckt z` xschem顶层接口注解，零端口 | declared | [] | 不允许；它仍是实际接口声明 |

因此不能通过列表长度判别。建议分类函数消费source.interface来源、选中scope/top的可追溯准备证据、原始/规范输入hash。原文件里可能有被顶层实例调用的child `.subckt`，所以不能用“整个文件出现过`.subckt`”这个粗糙regex决定顶层接口；应看**被选中的top上下文**。`declared`或显式CLI合同属于需要严格验证的接口；未知、互相矛盾或缺证据的来源应blocked，不能自动落入inferred宽松分支。

## 3. 五组真实native正负证据

每组都复制实际run-01 bundle到独立目录，使用原保存draw.io产生的固定期望边界；再调用现有 `verify_native_bundle` 和真实xschem。**没有修改当前生产门禁**。新增边界策略只在独立probe脚本中计算，结果汇总于 `whole-deck-interface-probe/summary.json`。

| 隔离case | 实际native修改 | 94 pins/完整属性 | 候选边界策略 |
|---|---|---|---|
| unchanged | 不改 | 通过 | 通过：6口与保存图完全相同且源存在 |
| removed_native_voutp | `iopin voutp`替为普通`lab_pin voutp`，连接/名称保留 | 通过 | 拒绝：actual header缺voutp |
| added_existing_internal_net | 额外将源已有内部net17导成iopin | 通过 | 拒绝：虽然是合法source node，但保存图没有该typed terminal |
| added_unknown_net | 额外iopin invented_boundary_node | 通过 | 拒绝：边界不符且源不存在该node |
| reordered_ports | 交换首尾typed-port的C记录顺序 | 通过 | 拒绝：与固定导出顺序不同 |

这些是干净的接口反例：所有器件pin/属性不变，只有边界合同变化。仅检查“actual ports属于source nodes”会错误接受前三种中的删口/增已有node/交换次序，因此必须同时检查实际保存图terminal集合与顺序。

## 4. 最小可落地的合同与数据流

1. 在native导出前，分类源接口。已有declared接口分支保持原先完整的ordered comparison，包括明确零端口和literal ground 0；新的ground-default修复可正交保留。
2. 对确认 `whole_deck + source.interface.source=inferred + 无选中formal声明` 的输入，生成独立导出边界合同：`origin=saved_drawio_typed_terminals`、原draw.io路径/hash、每个typed terminal的cell id/role/semantically resolved node、重复node合并策略、导出顺序、source deck hash及name-map版本。它是生成器的可核对输出，不是假装源声明。
3. `ports`轴报告 `status=not_applicable, reason=source_interface_not_declared, expected=null, actual=[真实native结果]`。另报 `inferred_native_boundary`：expected来自上述已绑定保存图的合同，actual来自原生header及可逆名称恢复；严格一致、unique、source-node membership和无碰撞才passed。
4. `verify_native_bundle`独立调用若没有原saved draw.io或其hash绑定合同，必须把新增轴标 `not_checked/blocked`，不能仅凭source无声明就pass；source/sidecar不能充当原保存图terminal证据。
5. 源声明判定和导出边界检查都使用原source方言的case语义与已验证名字映射；不要将不同名字先casefold成同一节点再默许碰撞。ordinary netlabel不是typed terminal；global/rail也只按实际图角色和明确导出规则处理，不全部升级为formal ports。
6. 保留所有source devices、完整参数、ordered pins、global、scoped cards与实际geometry检查；原图scope_mismatch仍存在，本轮数值状态仍为not_simulatable。

对同一新profile，native导出wrapper若本来没有任何推断typed terminals，expected=[]仍是**从保存图得到的导出边界空列表**，可以核验；这不反向制造“原源显式声明零口”的结论。

## 5. 汇总不能刷成原接口绿色

建议新增明确profile，例如 `whole_deck_saved_structure_with_inferred_native_boundary`。其适用检查全部通过时可记录 `profile_satisfied=true`，但 `source_interface_equivalence=null`。顶层状态用 `limited` 或同义明确受限状态最易避免误读；如果既有schema保留 `pipeline_status=passed`，必须把它严格限定为这个**新profile**且单独统计，不能并入“源声明接口通过”分子。

汇总分开列：声明接口已验证数、源未声明但推断导出边界已核验数、blocked/failed数。PPT短状态可写“结构通过；源未声明I/O；导出边界已核对；仿真未运行”。官方scope不一致继续显示；不能将27器件全bench与核心官方图称为完全对应。

## 6. 负例与不回归要求

- 复用上述5组真实artifact，至少包含ordinary lab替代、增已有source node、增未知node、删口和重排。
- `.subckt z`明确零口：加任何实际native port必须fail，不能落入N/A。
- 已声明非零接口：删全部/任一口、交换顺序、ordinary label替代、sidecar保留原声明都仍fail。
- 没有bound draw.io/contract、drawing hash变化、源hash或scope证据矛盾时，inferred检查不得pass。
- 若直接修改**保存draw.io**，删除一个推断展示口但用普通label保留源网络，原source本来没有该formal口，不能伪称“源端口丢失”。应由冻结的drawing/boundary hash及可读性回归捕获未经重新验收的变化。不能根据source节点名重新猜出6个口来证明自己。

这项变更只影响验证适用范围和native导出边界证据；无需重跑正确的搜索与绘图。批次继续保留旧failed记录，实施与fresh review通过后对所有受影响native输出重新验收并写新版本报告，声明接口分支完整回归。以实际结果决定通过数，不预设所有whole-deck都能接受。

# A110 — 有限的逐行净空求解与保真换行

2026-11-04，Astra设计；same-family/provisional。父任务已审读批准，现冻结；实施须等 A109 source-sensitive 验证 release 并协调 A111/shared freeze。只读诊断与许可的一次M8 scene probe已完成；没有M10点测试、联合成功、实际衍生图或新路由。A109源码敏感验证期间不改production。

## 已证明的原因与未证明的范围

证据在 `continuation/caption-executor-A110-clearance-diagnostic-01/`：ORIGINAL_INK.json、CLEARANCE_ANALYSIS.md、A110_FROZEN_WIRE_GAP_CONSTRUCTION.json、A110_WIRE_GAP_RESULT.json；A107失败实际PNG/PIXEL_GEOMETRY在其独立artifact目录。

原始caption实际墨迹碰radius3的真实net18 T-junction（native1x各2个黑核心重叠像素，4x M8=27/M10=24）。把dot从G4 competitor删除不能让它可读。A107的body-contact位置则碰owner的1.6px source stroke；它向bbox外伸0.8px，而G5缩1px并排除ownbody，自动0finding仍漏了真实接触。两份失败都保留，不修改checker阈值或dot语义来收绿。

已试near-owner槽要求captiontop t>279且 t<=279.8−g，所以g<0.8，与真实stroke后严格正净空矛盾；这只证明该槽无解，不是整个OWN_MAX40邻域无解。M8短name可跨真实wire-gap，许可的唯一scene诊断通过，6→3severe，M10不变。M10同类right-gap要求g>20而长属性行86.4px导致邻M6的G4要求g<=14.8，解析decline，无点尝试。

保留所有已有tokens、改为每token一行后，M10最大行宽变50.4、高57.6，邻body约束变g<=32.8，几何区间可非空；这只是设计依据，不是已验证结果。不能为了成功改值、缩字体、隐藏参数或逐字改写。A110用一次固定有限规则同时处理这些情况，不继续人工一offset试验。

## 接口和对象范围

提供显式default-false最终artifact R3选项，例如 `line_gap_fallback=True`，必须传explicit R3 context，拒绝R2/不支持style再变更对象。正常旧调用、旧成功caption、R2保持字节不变。不自动加入search/R7_FLAGS。它从**原始A105 presentation bytes**出发，不从G1–G6已零但实际碰线的A107失败derivative出发。

保留原vertical±12和24body-anchor pass及其成功结果；只对剩余多行device G4失败调用此新策略。新的严格策略不调用A107零间距edge-contact pass，也不得先接受它后因为零G4跳过新策略。两个实验性fallback选项同时请求时明确拒绝，不隐式选择。A107旧实验记录保留，但不得被新的统一配置标为已接受。

新策略仅允许纯平移caption和最多一次保真换行；身体/符号、每个物理端点、方向、wire、dot、port、legend/directive、其它标签、模型/参数/source/interface均不变。适用canonical plain device label与已知输出字体/旋转0；复杂HTML、未知字体/变换或不能可靠识别token时保持旧文本并decline。

## 最多两种行布局

1. 当前实际visible lines。
2. 至多一个unpack布局：第一行instance不动，余下实际可见tokens按原先顺序每token一行。使用expression/quotation-aware切分，quoted expression或括号value整体不可拆；若存在歧义、不完整quote、未知text syntax则没有variant2。不得从source重构missing token或从attributes补显示。

两种布局使用相同原字串/顺序/字体/字号/颜色/隐藏字段计数；只有空白换行为不同。要求before/after实际token序列完全相等，且既有source-aware parse_text/full visible-semantic检查完全等价（case/model/全部keys不变）。最多8行；超过则该variant不支持，不截断。不能改变MAX_LINE_CHARS全局默认或为了当前case指定某个宽度。

## 单一有限side-region算法

只搜索owner左/右、caption整体与owner垂直范围相交的区域；不声称穷尽所有角落。这个限制让G4解析精确且可核：设wholecaption到owner的水平距离为g，owner距离恒等于g，g<=OWN_MAX_PX40。

### X候选

从当前scene真实wire折线提取水平segments，按相同y合并覆盖区间。只考虑可能穿过该caption且距owner有限的行，取最近4个水平层；每层取与owner近邻side区域相交的最近2个有限gap。依据每条真实line的宽度及其相对anchor，从gap的中心/靠owner的边界导出caption x；另加入owner侧正clearance anchor和当前x。所有候选必须先满足side区域、owner g<=40和stroke净空。按当前side优先、到原位置距离、gap/y/lineindex/x排序，去重后每variant最多16个x（两侧合计）；固定顺序，不看check结果补第17个。

净空使用实际已知的wire/glyph stroke宽度与至少1px正ink余量。逐line文字ink范围须与本工程实际SVG renderer的字体一致：可对每种literal line/style用同一受支持font path缓存一次text extents，再作为rigid translation使用；不得每个候选重渲染全图、拟合case坐标或以字体名猜测零overhang。记录实际字体/renderer与extent来源。若不能可靠取得同一font的extent，不能宣称ink-safe，候选保持不接受。原G3估算盒仍用于原G1–G6，不能拿更窄ink盒替代/放宽G3/G4。

### 固定X后的Y可行区间

对每个x从 `owner.top−H <= t <= owner.bottom` 开始，保持与owner纵向相交。全scene逐行G5、正inkclearance和G6均可转成有限禁入y区间：水平线/竖线、其它body、其它文字的真正范围，按各行相对位置生成并相减。对owner本体必须额外保证真实stroke+正ink净空，不能沿用G5“跳过ownbody”作为通过依据。

G4用不变wholecaption盒。对每个foreign body B，固定x后的水平距离dx已知；若dx>=g+OWN_MARGIN4，无需该body的y限制；否则令 `q=sqrt((g+4)^2−dx^2)`，排除 `B.top−H−q < t < B.bottom+q`。这是原Euclidean G4的精确side-region形式，不修改阈值。所有foreign body仍包括dot/rail，不能只检查已知当前dot或只取当前nearest。

对剩余区间按宽度降序、离原t距离、下界排序，每x最多2个区间，取可序列化内部中点；无可靠内部点则拒绝该区间。先按writer实际精度量化，再检查，不能以未保存的浮点PASS。总共最多 **2 variants ×16 x ×2 y =64** 个最终proposal/失败caption；计算区间不是像素grid或路由搜索。达到上限即停止，不按失败调整常数/次序/源内容。

每个proposal仍执行不变全scene G1–G6、target所有line零问题、全scene严格改进、其它line无新增/升严重度；再增加positive actual-ink/stroke clearance检查。两者均通过才暂存。按原全scene分数、原布局优先、实际位移大小、固定proposal序号选择；同一轮按稳定device-id处理并对最终combined scene复验。无需改变selector DCO或源模型。

## 真正保存、原生与像素门

实现阶段必须在上面有限搜索结束后最多制作一份actual derivative；若任一mandatory caption仍未解决，保存失败receipt，不制作“已接受”图或额外修改候选。不能接受M8-only成功而忽略M10。

保存采用exact XML allowlist：只允许目标device的现有visible label换行和n2s_label_dx/dy／相应几何offset字段变化；literal token序列保持，其它XML/source/参数/native属性无变化。若公共writer重建会丢attrs，使用其算出的field值补到实际输入XML，不任意重写全图。保存后再次readback，full reverify/annotation身份、strict actual22/88/model/fullattrs/五typed boundaries和real nativephysical门全通过。

读取实际保存SVG/PNG，近景检查每条name/参数完整字形与owner lead、dot、wire、邻device/文本有明确正间隙；不能只用边框成功。实际ink门失败仍保持失败，不临场改gap/换字体或增proposal。完整大图保持同一body/wire/endpoint，所有旧残余22crossings与输出stack区别继续披露。没有新增root search、reroute或旧budget重置。

## 回归和下一步

需要实际当前几何positive/negative、左右不对称name宽度、quoted expression/大小写/token顺序、未知style decline、strokewidth变化、单行/非G4/default/R2不变、旧legacy成功不变、拥挤无解保持原样、保存quantization、伪改值/丢token/native属性拒绝。文字换行语义由真实parser和actual文件证明，不用实现镜像assert代替。

全结果保留：原始dotink碰撞、A107 ownerink碰撞、M8一次有限scene成功/M10未测decline、新64上限搜索与actual保存是否通过分别记录。没有数学全域无解结论；若此有限策略仍失败，下一层可以是source-independent junction-radius/text-clearance routing legality，而不是取消dot、G4或不断追加手动offset。那需要另立实际cause/routing预算。

建议owner继续Sol caption_executor，范围realize.py、如需要与既有renderer一致的极小font-extent adapter、专属tests及唯一artifact脚本；不碰display G1–G6定义/parser、A109place或A111selection。先由root审完整设计/ledger，再在统一sourcefreeze窗口实施。

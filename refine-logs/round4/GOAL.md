# Round-4 goal (set by the user on 2026-10-18; governs this round)

This file records the user's goal verbatim. It supersedes the round-3/R3b request in `PROJECT_STATUS.md` as the
current objective. Interpretation, scope decisions and progress are logged in `refine-logs/round4/` (ARIS round 4).

---

Goal: ANCHOR — DAC-Level Research and Framework Optimization

## 一、项目背景与现有进展
我们的研究 idea 是 Analog Design Schematic Generation from Netlist。
项目仓库：https://github.com/appleweiping/Netlist2Schematic
我们的项目是一个 LLM 辅助的模拟电路原理图自动生成框架，旨在将 SPICE 网表转换为可编辑的电路原理图，并自动校验生成原理图与输入网表之间的连接关系及器件参数是否一致。
目前，framework 已经支持保留层级结构的网表到可编辑原理图生成，并完成了代表性层级案例和小型 xschem 原生验证。Cadence Virtuoso 方面已实现离线适配原型，但真实 PDK 环境下的导入、网表生成及仿真验证尚未完成。
项目环境如下：

* 本地项目文件夹： E:\DAC_ANCHOR
* 实验服务器： 8.133.245.52:33123
* 服务器用户： lenovo
* SSH 私钥： 已配置在本地 C 盘
* GitHub： https://github.com/appleweiping/Netlist2Schematic
* 当前实验数据集： https://github.com/ALIGN-analoglayout/ALIGN-public/tree/master/examples
* 自动科研框架： https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep.git

API 可以直接使用 Claude 环境中已有的模型接口，或者电脑上已经配置好的其他 API Key。自动科研与相关 LLM 调用统一使用 Opus 5.5。

## 二、全面理解项目与相关研究
首先，请完整阅读、检查并深入理解项目现有的全部内容，包括代码、架构、方法、各个 component、framework 的执行逻辑、现有实验、实验结果及验证机制，明确每个模块的设计目标、具体作用、输入输出和实际贡献。
与此同时，请深入研究近年来，尤其是最近发表在相关领域顶级会议上的论文，理解其研究问题、核心创新、方法设计、framework 架构、实验设置、评价指标和实际局限。如果存在公开的 GitHub 仓库，也需要阅读并理解其具体实现。
通过这些研究，综合判断我们的 framework 相对于现有工作的优势、不足和可进一步创新的空间，并将有价值的方法作为参考，而不是简单照搬。
我们的目标是将项目推进到 DAC（Design Automation Conference）投稿级别。因此，研究创新性、方法严谨性、实验完整性、论文结构、篇幅、写作质量以及结果可信度，都应按照 DAC 顶会论文的标准执行。

## 三、重新审视现有 Framework、Component 与消融实验
在现有消融实验中，我们发现 LLM-free 与 LLM-intent 介入后的效果差别不大。
这个现象需要重点调查：究竟是 LLM 没有充分发挥作用，还是原先的 LLM-intent 介入方式、component 设计或整体 framework 存在问题？是否说明现有设计方案需要重新思考，甚至重新设计部分模块？
请系统检查现有 framework 中各个 component 的实际必要性及贡献，通过有针对性的消融实验，尝试移除某些 component 并比较结果。
如果取消某个 component 后，生成质量、正确性或其他关键指标没有明显下降，甚至反而提升，那么就说明该 component 的现有设计可能存在问题，需要进一步分析原因，并判断应该改进、重新设计还是删除。
我们的要求不是为了增加创新点而无端叠加模块，而是希望 framework 中每个 component 都有清晰的设计动机、实际作用以及实验支持的有效性。
即使我们的 framework 相较于现有工作已经实现了明显提升，甚至达到 SOTA 水平，也不能仅凭现有评分就认定方法已经足够优秀。因为在真实模拟电路设计中，我们希望生成结果具有极高的正确性，尽可能接近几乎不出错的标准。

## 四、重新审视 Ground Truth、Metrics 与真实原理图质量
我还有一个重要疑问：
如果 ALIGN 数据集中的 netlist 对应真实的电路原理图，或者存在其他权威数据集能够提供 netlist 与正确原理图之间的对应关系，那么我们是否应该把这些真实原理图作为 Ground Truth 来评价生成结果？
目前需要进一步调查，我们原先的 metrics 和评分标准是否存在不足，甚至方向性问题。
例如，我们的目标是把 netlist 转换成实际模拟电路设计师会绘制的原理图，但现有 framework 生成的 output 是否真正与实际原理图 Ground Truth 进行了比较？
是否存在一种情况：生成的原理图在连接关系、器件参数等指标上获得很高评分，但在真实电路原理图的布局、结构表达、功能分组、工程惯例及可读性方面，仍然与有经验的模拟电路设计师绘制的结果存在明显差距？
请调查 ALIGN 数据集及其他权威数据集和资料中，是否存在可靠的 netlist 与真实电路原理图对应关系，并判断是否可以用于更合理的验证、评分及方法改进。
如果确实存在这类数据，请研究如何利用它们改进我们的评价指标，使 framework 不仅能保证电气正确性，也能更准确地衡量生成结果与真实模拟电路设计之间的差距。

## 五、探索基于专业知识、多 LLM 协作与反馈循环的 Framework 优化
在上述分析基础上，我希望进一步探索：
能否通过 Skill、专业知识库、权威模拟电路设计资料，以及真实 netlist–schematic 对应数据，使 LLM 更接近一名有经验的模拟 IC 设计师？
具体而言，是否可以在现有 LLM-free framework 基础上，引入具有模拟电路专业知识的 LLM，使其能够理解电路功能、器件关系、拓扑结构、设计惯例和原理图表达方式，从而对 framework 生成的原理图提供专业提示、修改建议和实际改进？
进一步地，是否可以建立反馈循环，让 LLM 根据生成结果、真实原理图参考、验证结果以及专业设计知识，不断进行判断、审查、修改和优化，使输出逐渐接近真实模拟电路设计师绘制的原理图？
我也希望研究更复杂的 Multi-LLM Framework 是否真正有必要和价值。例如，让不同 LLM 承担不同职责，包括 Designer、Reviewer 等角色，通过多模型协作、交叉审查及反馈机制共同改善生成质量。
同时，探索 framework 是否能够具备一定的自学习、自迭代和经验积累能力，使其能够从以往电路设计、验证与修改过程中获得经验，并在后续生成任务中更有效地利用这些经验，从而逐渐提升其模拟电路设计能力。
但这里的关键不是无条件引入多 LLM、复杂循环或更多 component，而是需要根据现有实验中 LLM-intent 贡献不明显的问题，结合相关顶会研究与实际实验结果，判断这些机制能否带来真正有效、可量化、可验证的提升。
如果现有 LLM 介入机制本身存在设计问题，应优先研究如何使 LLM 真正发挥专业设计作用，而不是简单增加调用次数或扩大 framework 复杂度。
最终目标是让 framework 在保留严格电气正确性验证的基础上，进一步提升原理图的专业性、结构合理性、可读性与实际工程可用性，使生成结果尽可能接近真实模拟电路设计师的设计水平。

## 六、实验范围、验证方法与执行约束
当前阶段不需要进行大规模 benchmark 验证。
现阶段只使用 ALIGN-public 的 examples 数据集开展实验。请从中选择数量合适、类型具有代表性、能够覆盖关键电路结构和方法能力的 netlist，用于验证现有 framework 及必要的改进。
实验应重点关注：

* 当前 framework 的端到端正确性、稳定性及真实输出质量。
* 各 component 的实际贡献，以及移除或调整后产生的影响。
* LLM-free 与 LLM-intent 差别不明显的具体原因。
* 现有 metrics 是否能够充分反映真实模拟电路原理图的质量。
* 如果存在可靠的原理图 Ground Truth，如何利用它们进行比较。
* 专业知识、Skill、知识库、多 LLM 分工、Reviewer–Designer 协作及反馈循环能否产生真实有效的改进。
* 改进后的方法是否真正提高了生成质量，同时保持严格的连接关系与器件参数一致性。

所有判断都应基于真实代码、实际运行结果、合理的对照实验和可靠证据，而不能仅停留在理论推测或方法设计上。
请在保持研究创新性的同时，控制项目范围，避免无端的大规模重构、不断增加实验任务或没有明确研究目的的反复迭代。
本次要求完成一轮有针对性的研究、实现、优化及实验验证，而不是无限制地持续迭代。

## 七、自动科研执行与环境同步
请参考并使用以下项目规范自动科研工作流程：
https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep.git
统一使用 Opus 5.5，按照该自动科研框架的思路组织项目研究、代码修改、实验执行、结果分析和验证工作。
请实际接手并继续推进当前科研项目，而不只是提供研究建议、设计文档或未来计划。
需要在理解当前真实进展的基础上，完成这一轮能够实际完成的 framework 优化、必要的 component 调整、实验验证、问题修复和论文级研究工作。
所有研究结果与代码变更需要保持以下三方同步：

1. 本地项目：E:\DAC_ANCHOR
2. 远程实验服务器：8.133.245.52:33123，用户 lenovo
3. GitHub 仓库：https://github.com/appleweiping/Netlist2Schematic

记得对有效且经过验证的代码修改进行 Git commit 和 push，并确保本地、服务器及 GitHub 三方的代码、实验配置和必要研究结果保持一致。

## 八、最终研究目标
我们的最终目标不是单纯提高现有 benchmark 分数，也不是让 framework 看起来更加复杂，而是开发一个真正具有创新性、专业模拟电路设计能力、可靠验证机制和实际工程价值的 LLM-assisted Analog Schematic Generation Framework。
需要同时解决两个核心问题：
第一，正确性与可靠性。 从 SPICE netlist 生成的可编辑原理图必须严格保持电路连接关系、器件身份及参数一致性，尽可能降低实际设计中的错误风险，并通过可靠的独立验证机制保证结果可信。
第二，设计质量与专业性。 生成结果不仅要电气正确，还应该尽可能符合真实模拟 IC 设计师的绘图习惯、拓扑理解、结构组织与工程表达方式。如果现有指标无法充分评价这一目标，就需要研究更合理的 Ground Truth 与评价机制；如果现有 LLM-intent 没有产生预期价值，就需要找到原因并探索真正有效的 LLM 专业知识介入及协作方式。
在此基础上，参考近期相关顶会论文，保持明确、可验证的技术创新，完善 framework、完成当前阶段必要的代表性实验，并按照 DAC 顶会投稿标准推进研究与论文工作。

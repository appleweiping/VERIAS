# ALIGN 39 对照交付与复核指南

本轮图册已冻结：39 组对照，共 76 页（39 个三栏首页、11 页长网表续页、26 页放大详情）。32 例通过保存图和真实 xschem 结构/属性/引脚/网名/边界检查，7 例保留来源阻塞。最终回归：原验收 999 通过、7 跳过、1 个历史 XPASS；扩展套件 397 通过。全部 76 页实际像素已分工逐页检查，未发现新增裁切、溢出或缺图缺陷。宽图仍需 SVG/附录及人工比对；原设计 PDK 数值仿真尚不具备所需模型。详见 [逐项索引](CASES.md)、[摘要](SUMMARY.json) 和 [完整证据](ALIGN_39_Evidence.zip)。

## 从哪里看

- [三栏 PPT](ALIGN_39_Review.pptx)：源网表｜本框架生成图｜官方原图。
- [PDF](ALIGN_39_Review.pdf)：便于浏览和逐页反馈。
- [证据压缩包](ALIGN_39_Evidence.zip)：保留网表、生成文件、逐项报告与来源记录。
- [结果摘要](SUMMARY.json)、[原始文件保全校验](SOURCE_PRESERVATION.json)。
- [逐例运行清单](evidence/RUN_MANIFEST.json)、[可编辑 draw.io 与 SVG/原生检查文件](evidence/)。各 case ID 目录内查看 `schematic.drawio`；通过检查的文件才是交付选图。
- [页面与来源映射](SLIDE_MANIFEST.json)、[官方图对应审计](../../data/align_pairs/pair_check.json)。

39 对全部保留，按小电路优先编排。过长源网表有续页，源文件全文仍保留；大图另有局部放大附录。SC 滤波器非常宽，三栏总览不能承担全部引脚文字阅读，请打开其 SVG、可编辑图和细节页。放大只改变视口，不改变原图几何，也不代表布局质量已获人工认可。

## 范围和结果应怎样理解

原始 39 对中的 **93 份网表/图文件保持不变**，以保全校验记录为准。官方 ALIGN 固定为 `8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`，核查时仍为上游 HEAD；未找到可直接新增的独立官方对应图，新增官方对数为 **0**。历史 extra 中本项目生成的图不能当作官方原图。

官方图对应审计为 **5 个可见拓扑对应、16 个仅核心范围对应、10 个源图冲突、8 个未解决**。这不是逐引脚完整证明。源文件与原图的范围、标注或器件冲突会保留，不靠删器件、换值或任取子集消除。

严格准备得到 **32 个源输入可执行、7 个 blocked**。后者缺少可权威绑定的原语/模型及有序引脚定义，不能按名字猜 MOS 类型、丢掉无源器件额外端子或编造模型。解析成功、保存图结构通过、实际原生提取通过、官方图对应、人工可读性和数值仿真是不同结论，逐例状态见摘要和清单。

实际使用 xschem 3.4.5、Netgen 1.5.272、ngspice 41。已恢复的部分 PDK **仅为符号库**，不构成原始工艺仿真环境。ngspice 诊断使用明确记录的模型和激励，验证生成前后在该条件下的一致性；它不是原始 PDK 签核。缺模型/激励的案例继续标为 `not_simulatable`。上游占位参数也会明确标注，不能当作真实设计尺寸。

## 本轮主要修复

- 检查最终实际保存的图，保留搜索选中结果及其方向，避免导出后换成另一张图；坐标、标签锚点和 MOS 引脚方向能正确回读。
- 输入转换保留源语句和逐行记录，明确 DUT 范围、方言、参数来源及注册表；数值后缀、大小写或缺失原语不能静默改变含义。
- 区分真实接地、源中已有别名、显式接口和未使用端子；保留单端悬空节点的原名，不从源引脚回填缺失连接。
- 原生检查同时检查器件/引脚/完整属性、名称映射和实际边界。仿真必须完成所请求分析并产生有限、非空结果；改线、改标签、改值等负例仍应被拒绝。
- 记录真实布线尝试、标签回退、候选去重和预算状态；新增有明确开关的布线启发式及复核选图策略。

`review_wired` 先保留验证、硬缺陷和严重可见性缺陷的优先级，再优先选择来源明确的正常布线，而非全信号标签回退；随后仍使用原 DCO、S 与稳定序号。DCO 没有改写，历史 `designer` / `j` 策略和历史评分保持原样。这项偏好不保证零标签或人工可读性。

run-10 实际完成 **3 个候选、`time_limit`**，旧策略选中全标签清单；不能改称完成 best-of-24。独立 run-11 的 **target-1** 正常布线通过保存/展示/原生检查。run-12 是新的 **target-2** 复核，具体完成情况和选择记录见顶部最终状态与摘要。软时间预算在评估间检查，可能超出设定秒数；旧失败、被中断或预算耗尽的记录均保留。

## 复现入口

下例在新外部目录重新执行“准备 → 生成 → 最终保存文件复核 → 幻灯片”。它是一次新运行，不能覆盖或重解释历史搜索预算。若只复核已有最终选择，使用摘要中记录的原始与修复运行清单，按原始在前、修复在后的顺序传给 `--runs`。

```bash
set -e
source scripts/cloud/env.sh
source scripts/cloud/eda-env.sh
source scripts/cloud/pdk-env.sh
review_root=$(mktemp -d /workspace/n2s-cloud/review-reproduce-XXXXXX)

python scripts/prepare_align_review.py \
  --output "$review_root/inputs" --metadata "$review_root/inputs/inputs.json"

review_run_rc=0
python scripts/run_align_review.py \
  --inputs "$review_root/inputs/manifest.json" --out "$review_root/run" \
  --selection-profile review_wired --tree-heuristic tree_l1 \
  --target 2 --max-seconds 900 --workers 2 --seed 0 || review_run_rc=$?
test "$review_run_rc" -eq 1

review_final_rc=0
python scripts/finalize_align_review.py \
  --inputs "$review_root/inputs/manifest.json" \
  --runs "$review_root/run/RUN_MANIFEST.json" --out "$review_root/final" \
  || review_final_rc=$?
test "$review_final_rc" -eq 1

python - "$review_root/run/RUN_MANIFEST.json" "$review_root/final/RUN_MANIFEST.json" <<'PY'
import json, sys
for path in sys.argv[1:]:
    manifest = json.load(open(path))
    summary = manifest['summary']
    assert manifest['completed'] == len(manifest['pairs']) == 39, path
    assert len(set(manifest['requested_ids'])) == 39, path
    assert summary.get('passed', 0) == 32, (path, summary)
    assert summary.get('blocked', 0) == 7, (path, summary)
    assert summary.get('failed', 0) == 0, (path, summary)
PY

python scripts/make_align_review_slides.py \
  --run "$review_root/final/RUN_MANIFEST.json" \
  --out "$review_root/ALIGN_39_Review.pptx"
```

准备脚本的参数是 `--output` / `--metadata`。正常保留 7 个 blocked 时，生成和 finalizer 的整体退出码都为 **1**；仅看退出码无法区分 blocked 与真实失败，因此上面的清单完整性、32/7/0 状态断言不可省略。若新搜索没找到有效图，断言应失败并保留证据，不能吞掉错误后继续宣称完成。准备生成的绝对路径只适用于当前主机，换机请重新准备。

ARIS 固定为 `f76ec8d6b77792e2242cca049e08d0cbb7d54e19`；sol 负责常规实施/复核，astra 负责重大设计。独立新上下文复核仍是同模型家族的暂定保证。论文写作和新基线实验暂停。

反馈请给出 **case ID、页码/局部位置、源器件名与引脚名**，并指出连接、数值、标签或可读性问题；不要仅以三栏缩略图判断宽图的逐引脚对应。

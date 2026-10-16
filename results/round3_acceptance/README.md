# Round 3 acceptance evidence

2026-10-15 服务器实跑结果；本目录归档已有输出，归档时没有新增测试运行。

| 验证范围 | 结果 | 证据 |
| --- | --- | --- |
| 冻结实验代码的综合回归 | 865 passed、2 skipped、1 xpassed；0 failed / 0 errors；342.59 秒 | `acceptance.log`、`acceptance.xml` |
| 后续 reader 修复的定向回归 | 2 passed；0.24 秒 | `reader_regression.log` |

综合回归共收集 868 项。2 个 skip 没有算入通过数，1 个 XPASS 是原先预期失败、此次实际通过的测试。`reader_regression.log` 保存当时工具返回的 pytest 标准输出；该次运行没有请求 JUnit XML。

## 综合回归命令与范围

服务器中执行的命令：

```bash
cd /media/lenovo/data2/netlist2schematic/r3/codex_20261015/tree
PYTHON=/media/lenovo/data2/anaconda3/envs/n2s/bin/python \
  bash scripts/server/verify_integrated.sh . ../logs/final_acceptance_corrected
```

本目录保留了执行时的 `verify_integrated.sh`，其中列出完整测试文件集合和环境变量。测试使用 `N2S_PROFILE=r3`、确定性 CP-SAT 配置及 `OPENAI_OFFLINE=1`，不调用实时 LLM。原始服务器证据位于 `../logs/final_acceptance_corrected/acceptance.log` 和 `acceptance.xml`。

本次修正了 FE1、VERC、VERD、ENG2 中依赖旧默认配置的测试夹具：旧版裸 XML / 名字标签测试显式使用 r2，新版集成测试继续使用 r3。没有降低验证断言，也没有为消除失败而跳过测试。

## 两个 skip 与一个 XPASS

- `tests/round3/test_M3_drawing.py::test_containers_follow_selected_arrangement_quotient_ok`：既有占位测试。容器属于生产输出功能，不属于 M3 probe 搜索引擎的职责；该测试原先即标记跳过。
- `tests/round3/test_WP0_skeleton.py::test_legacy_recognizer_is_a_verbatim_copy`：新版识别器已演进，冻结的 `recognize_legacy.py` 不再要求与新版逐字一致。原测试因此跳过，其提示指向单独的 legacy hint 冻结约束；不把这个 skip 当作该独立约束的验证证据。
- `tests/round3/test_ENG1_contract.py::test_flatten_keeps_path_and_instance_parameters_k1`：原标记为非严格 xfail，理由是等待 WP-A 保留器件实例路径和按路径索引的层次记录。本次断言实际通过：器件路径、实例 cell 和实例参数均已保留，因此显示 XPASS。

## 冻结代码与后续 reader 修复

综合回归针对 `tree` 中的冻结实验源码，**不包含**后来修复的 reader 注释变量覆盖问题。冻结 reader 的 SHA-256：

```text
cac0a9fb8dc3fe6d8f7f94785751b5ad599c97d3f81fa9d2c5be5c22bdb823bd
```

后续修复在 `read_drawio` 中保留 `source_xml`，避免自由注释处理覆盖传给可见性解析器的原始 XML。修复与新增回归仅同步至独立的 `hierarchy_tree`，没有替换正式实验的原始运行记录。修复后 reader 的 SHA-256：

```text
068ac7b7c48eab430ecf94a329cb8eb8f19fca034f7fb1a6b44b9047a45bbd98
```

定向回归的实际命令：

```bash
cd /media/lenovo/data2/netlist2schematic/r3/codex_20261015/hierarchy_tree
PYTHONPATH=src N2S_PROFILE=r3 \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q \
  tests/round3/test_integrated_visibility.py
```

两项分别是 `test_reader_uses_original_xml_after_free_annotation_pass` 与 `test_container_interior_does_not_occlude_member_labels`。这里没有宣称综合 865 项已在后修复源码上重新运行。当前工作区多了新增 reader 用例，因此直接重跑当前文件集合时，收集数量可能与冻结记录不同。

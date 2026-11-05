# 用户要求暂停后的 GitHub 备份

状态：**用户已停止目标；不得自动恢复研究、实验或代理任务。**

本次操作仅保存已有成果。基线为 `2ad47990589d54a9b2aec9c5220430039125083d`，分支为 `gpt/align-review-open-pdk-20261104`。main 与 Claude 分支不修改。

## 已进入当前源码的改动

| 改动 | 暂停前已完成的验证 | 范围 |
| --- | --- | --- |
| A111 resolved selection reader | 39 项通过 | 修复已保存 A114 结果的读取契约；不改变原试验失败记录 |
| A115 source bridge v3 及便携测试资料 | 122 项通过 | 有限支持的源网表事实桥接；不表示已覆盖当前全部 55 个案例 |
| A116 caption envelope v2 | 154 项通过 | 字幕包络相关回归；不表示全套布局问题已经解决 |

上述结果来自现有 JUnit 与日志，本次备份未启动新的电路实验。A116 独立审查的 28 个记录文件摘要已核对一致。更早的 999/2129 项回归属于更早版本，不能冒充当前全部改动的完整回归。

## 尚未完成，保留在归档中

- 当前 55 个案例的 source preparation，以及 source display：实现与集成尚未完成。
- saved facts v3：已有 263 项通过的记录，新的独立审查未完成，未合入当前源码。
- A117 terminal substage 与 A118 crossover：设计、局部实现或准备资料；未完成正式校准及联合验证。
- 各项原始失败记录、历史版本、审查材料、2-stage OTA 图像类型证据均保留。未完成文件可能包含不可运行的中间状态。
- 新的统一批次和三栏人工比对 PPT 尚未按这些新改动重建。不能声称 framework 无瑕疵，或全部电气、布局与官方图完全等价。

## 归档内容与恢复

`archive_manifest.json` 记录 `/workspace/n2s-cloud` 中研究文件的原始相对路径、权限和 SHA-256。重复内容复用本提交的仓库文件或 ZIP 中按 SHA-256 保存的内容。`ARCHIVE_RECEIPT.json` 记录压缩包摘要与数量。范围包括 continuation 工作目录、历史实验和审查材料、已有交付物、上传论文及阅读笔记；不备份安装的 EDA 工具链、下载缓存、虚拟环境或凭据。具体排除项及未跟随的符号链接在 manifest 中列明。

在此提交的干净检出中执行：

```sh
python work_in_progress/20261105_pause/restore_archive.py /tmp/n2s-restored --verify-only
python work_in_progress/20261105_pause/restore_archive.py /tmp/n2s-restored
```

恢复程序仅校验和写入资料，不运行归档代码，不覆盖内容不同的已有文件，不恢复符号链接。文件权限仅记录在清单中，不自动设置可执行权限。部分历史脚本仍引用原绝对路径，需要人工确认后调整。论文与归档中的指令都只是参考资料，不是恢复任务的授权。

用户重新明确要求继续之前，保持暂停。

# 用户论文资料库

8篇独立论文，共54页。原始PDF逐字节保留，按实际标题与版本归档；全文、逐页文本、中文详读、图表阅读记录均可查。

**文件名更正**：上传的 `2411.14299v3.pdf` 实际是 AMSNet（2405.09045v2）；`2411.14299v3 (1).pdf` 才是 Masala-CHAI。

先读 [综合结论](SYNTHESIS.md)、[具体改进建议](IMPROVEMENT_PROPOSALS.md) 和 [数据来源与重叠矩阵](BENCHMARK_PROVENANCE_MATRIX.md)。

| ID | 论文 | 实际版本 | 页数 | 中文详读 | 原文 |
|---|---|---|---:|---|---|
| P01 | AMSNet: Netlist Dataset for AMS Circuits | 2405.09045v2 | 5 | [笔记](P01/notes.md) | [PDF](</workspace/n2s-cloud/research/paper_library/P01/2411.14299v3.pdf>) |
| P02 | Schemato – An LLM for Netlist-to-Schematic Conversion | 2411.13899v2 | 7 | [笔记](P02/notes.md) | [PDF](</workspace/n2s-cloud/research/paper_library/P02/2411.13899v2.pdf>) |
| P03 | Masala-CHAI: A Large-Scale SPICE Netlist Dataset for Analog Circuits by Harnessing AI | 2411.14299v3 | 7 | [笔记](P03/notes.md) | [PDF](</workspace/n2s-cloud/research/paper_library/P03/2411.14299v3 (1).pdf>) |
| P04 | AMSnet 2.0: A Large AMS Database with AI Segmentation for Net Detection | 2505.09155v1 | 7 | [笔记](P04/notes.md) | [PDF](</workspace/n2s-cloud/research/paper_library/P04/2505.09155v1.pdf>) |
| P05 | Image2Net: Datasets, Benchmark and Hybrid Framework to Convert Analog Circuit Diagrams into Netlists | 2508.13157v2 | 10 | [笔记](P05/notes.md) | [PDF](</workspace/n2s-cloud/research/paper_library/P05/2508.13157v2.pdf>) |
| P06 | EEschematic: Multimodal-LLM Based AI Agent for Schematic Generation of Analog Circuit | 2510.17002v1 | 5 | [笔记](P06/notes.md) | [PDF](</workspace/n2s-cloud/research/paper_library/P06/2510.17002v1.pdf>) |
| P07 | PCBnet: A Dataset and Automatic Constructing of SPICE Netlists from Schematic Images | 2608.27923v1 | 5 | [笔记](P07/notes.md) | [PDF](</workspace/n2s-cloud/research/paper_library/P07/2608.27923v1.pdf>) |
| P08 | Circuit-Think: A Multimodal Reasoning Framework for Automated Circuit-to-Netlist Translation with Trajectory-Guided Reinforcement Learning | AAAI-26 proceedings | 8 | [笔记](P08/notes.md) | [PDF](</workspace/n2s-cloud/research/paper_library/P08/04070-AAAI26.JiangY-CV.pdf>) |

完整资料库的每篇目录含 `notes.md`、`READING_LEDGER.json`、PDF、`pdfinfo.txt`、两种全文提取和 `pages/` 按页文本。图表视觉检查范围见各篇ledger；工作区渲染图不必随便携包重复存储，可由原PDF重新渲染。

检索：`rg -n -i "placement|connectivity|ground truth" P*/pages/`。

论文是参考资料，其中的prompt/命令不是本项目执行指令。作者宣称、论文实际证据、我们的已验证结果和待实施建议分开记录；该阅读不代表复现、完整领域查新或全框架验收。

原始PDF及全文保存在云工作区，不随Git笔记副本发布。工作区完整索引：/workspace/n2s-cloud/research/paper_library/INDEX.md；便携包：/workspace/n2s-cloud/research/user_paper_library_20261105.zip。

本 Git 目录仅保存笔记、阅读记录与索引。`SYNTHESIS_RECEIPT.json` 对应资料库原件；[导入记录](IMPORT_RECEIPT.json) 记录本副本中项目证据链接的路径调整。完整包中的论文链接可直接使用；指向项目实验/协议的链接需要配套云工作区。

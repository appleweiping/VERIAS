# A106 实际布局与独立控制裁定

Astra，GPT 同 family，provisional。已实际查看生成 PNG 和原始官方图。

结论：保留为 **development partial / not adopted**。第二级右移有效，实际 saved/native 10 器件、36 个有序端点、六个正式端口通过，X=0；但 C/R 仍同列异行，net2 绕成竖向 U 形，未达到官方直接水平补偿桥的组织。自动零缺陷和 DF 的改善不能替代这个实际布局义务。

独立极性对偶单 C 控制在生成前失败是真实通用性缺口，不修改控制源或预期。当前 raw hierarchy 原本正确包含 input5 / output2 / bias1；`refine_blocks` 的 ≤2 非电容小块合并将 output2 并入 input。原例 output 含一只 R，共3个非电容器件，因而不触发。只读使用既有 exact-core `keep` 接口可保留该原始输出块，C409 仍是父级 relation。诊断没有生成或改变任何 production/source。

建议分开处理：A108 使用完整源拓扑证明保护原始完整 CS 输出块，复用 `keep`，不事后猜测拆级；补偿 C/RC 整链归属/摆放另作有限设计。原 A106 实图与失败控制均保存，不改成成功，不追加旧搜索预算。详见同目录 REPORT.json / ASTRA_LAYOUT_REVIEW.json。

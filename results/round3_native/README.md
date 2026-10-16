# Native roundtrip evidence

本目录保存 `scripts/run_native_smoke.py` 已完成的实际运行结果：draw.io 保存图、SPICE 导出、xschem 原生 `.sch` 与其实际重新生成的网表、Netgen 报告及仿真对照。归档 wrapper 和本说明时没有重跑套件。

`report.json` 记录：draw.io / SPICE / xschem 语义验证及编辑后复核通过，Netgen 为 `MATCH`；ngspice 比较 639 个值，`max_ratio=0`、`surrogates=[]`。将 R2 从 `2k` 改为 `2.1k` 的反例被检测为不一致。

范围明确限定为本例提供的 **`.model nch nmos level=1`** 及基本元件。这里没有使用真实 PDK 模型，也没有进行 Virtuoso 执行或仿真；工具链中安装了 PDK，不代表这份结果已验证 PDK 电路。

## 工具与版本

版本来自现有 [TOOLCHAIN.md](../../refine-logs/round3/TOOLCHAIN.md) 的安装记录，本次没有重新探测或升级工具。

| 工具 | 记录的版本 | 实际服务器入口 |
| --- | --- | --- |
| xschem | 包 `3.4.4_558_g6405ac4c`，自报 `3.4.5` | `/media/lenovo/data2/netlist2schematic/tools/eda_bin/xschem` |
| Netgen | `1.5.272_0_g178af5f`，自报 `1.5.272` | `/media/lenovo/data2/netlist2schematic/tools/eda_bin/netgen` |
| ngspice | `41` | `/media/lenovo/data2/netlist2schematic/tools/eda_bin/ngspice` |
| Python | 本项目 n2s 环境 | `/media/lenovo/data2/anaconda3/envs/n2s/bin/python` |

上述 EDA 入口对应 `/media/lenovo/data2/netlist2schematic/envs/eda` 安装。xschem 的符号资源位于该安装的 `share/xschem`；版本、构建号和环境恢复资料见 TOOLCHAIN。

## 已归档的 Netgen wrapper

[`scripts/server/netgen_lvs.sh`](../../scripts/server/netgen_lvs.sh) 是服务器现有 `/media/lenovo/data2/netlist2schematic/tools/netgen_lvs.sh` 的逐字节副本，外部原件未修改。二者 SHA-256 相同：

```text
e607c6d0fc0a34ffca55f6cd0dc8609320274dc4a1dde888c213e0c756569ec3
```

`scripts/oracles/netgen_lvs.py` 通过 `N2S_NETGEN_LVS` 选择本仓库副本，使用 Bash 调用，无需依赖仓库外的 LVS wrapper。该副本保留原有硬编码 `N2S_ROOT` 默认路径；迁移机器时必须设置 **`N2S_NETGEN`** 指向当地有效的 Netgen 启动程序，仅设置 `N2S_ROOT` 不会覆盖 wrapper 内部默认值。Netgen 自身也依赖安装中的 Tcl 脚本与库，不能仅复制入口脚本代替安装。

wrapper 依赖 Bash、`timeout`、`sed`、`grep` 等标准 Linux 命令；`NETGEN_TIMEOUT` 默认为 600 秒。它解析报告的 `Final result`，区分 `MATCH`、属性错误、端口错误和不匹配，不把 Netgen 的退出码 0 单独当作匹配。

## 复现命令

从仓库根目录执行；其他机器将工具路径替换为对应安装路径。输出写入新目录，保留本目录已有证据。

```bash
export N2S_ROOT=/media/lenovo/data2/netlist2schematic
export N2S_NETGEN_LVS="$PWD/scripts/server/netgen_lvs.sh"
export N2S_EDA_TOOLS="$PWD/scripts/server"
export N2S_NETGEN="$N2S_ROOT/tools/eda_bin/netgen"
export N2S_NGSPICE="$N2S_ROOT/tools/eda_bin/ngspice"
export N2S_XSCHEM="$N2S_ROOT/tools/eda_bin/xschem"
export XSCHEM_SHAREDIR="$N2S_ROOT/envs/eda/share/xschem"
export PYTHONPATH="$PWD/src:$PWD/scripts"
export N2S_PROFILE=r3 PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2
PYTHON=/media/lenovo/data2/anaconda3/envs/n2s/bin/python

"$PYTHON" scripts/run_native_smoke.py --out work/native_reproduce
```

xschem 后端在外部 `xschem_netlist.sh` 不存在时直接调用配置的 xschem，仍为每次运行设置独立临时目录。本例使用 bundle 内的 `xschemrc` 和 stock 元件库，不需要 PDK 配置。

如仅复查已保存的两份 LVS 网表，在同一环境下运行：

```bash
"$PYTHON" scripts/oracles/netgen_lvs.py \
  results/round3_native/lvs_source.sp native_smoke \
  results/round3_native/lvs_extracted.sp native_smoke \
  --level bound --prefix work/native_lvs_reproduce/report
```

该命令由 oracle 生成基本元件的 generic setup，保留并联器件身份；它不是某个 PDK 的 LVS setup。上面的完整 smoke 命令同时复查 xschem、Netgen、ngspice 正例及改值反例。

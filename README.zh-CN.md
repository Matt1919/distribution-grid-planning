# 含风光电源的 33 节点配电网规划

[English](README.md) · [在 GitHub 上运行](https://github.com/Matt1919/distribution-grid-planning/actions/workflows/reproduce.yml) · [打开 Codespaces](https://codespaces.new/Matt1919/distribution-grid-planning)

同样的负荷、同样的风光出力，换一种接线方式，线路上损耗的功率会差多少？2024 年，我在本科毕设中比较了两套 33 节点、10 kV 配电网方案。2026 年，我用 Python 重建两套网架，在相同的 27 个工况下重新做了潮流计算。

![两套网架。圆点是节点，彩色线路是一套方案独有的线路，虚线是两套方案共有的 35 号线。](figures/topologies.png)

## 2024 年 · 本科毕设

方案 A 按确定性条件规划，方案 B 考虑风光出力的不确定性。论文比较了 20 年规划期内的建设费用和运行损耗费用。光伏接在 6、15、28 号节点，风机接在 13、17、25 号节点。

| 论文原表（万元） | 方案 A | 方案 B |
|---|---:|---:|
| 建设费用 | 170.9629 | 164.8182 |
| 运行费用 | 49.8185 | 41.9853 |
| 综合费用，按原表列示 | 220.7815 | 206.8036 |

表 5-2 和表 5-3 报告的综合费用相差 **6.33%**。图 5-3 有连接节点 11 和 21 的 35 号线，表 5-2 的建设支路清单漏列该线。单按表接线会使节点 21 孤立。现存材料无法确认原建设费是否已经计入这条线。原稿保存在作者档案中；仓库[输入文件](data/case.json)同时保留原表清单 `A_table` 和按图连通的网架 `A`。

## 2026 年 · 同工况潮流复核

两套网架各投运 32 条线路。负荷取原表的 60%、80%、100%，风电和光伏各取额定出力的 0%、50%、100%，共 27 个工况。每个工况都用前推回代法和独立的节点功率平衡求解交叉核对。

对 27 个工况等权取平均，**方案 A 的有功网损为 152.37 kW，方案 B 为 114.03 kW，B 比 A 低 25.2%**。下图每条横线连接同一工况下两套网架的结果。

![三种负荷水平下，每个风光组合的网损。每行两个点表示同一工况下的两个方案。](figures/losses.png)

<details>
<summary>各工况的节点电压</summary>

下图为满负荷、风光出力均为零时的节点电压，每对点对应同一个节点。0.90–1.10 p.u. 是本次复核采用的筛查范围。各工况的最低电压和筛查结果见[逐工况数据表](results/paired_flows.csv)。

![满负荷、零风光工况下的逐节点电压，两套网架使用相同输入。](figures/voltages.png)

</details>

复核采用论文的逐节点负荷（含 32 号节点零负荷）、10 kV 电压、6 台 150 kW 机组及 0.9 功率因数，并假设机组向电网注入无功。线路电阻、电抗采用 MATPOWER 算例的欧姆值。原实验的线路长度、载流上限、全年工况和网损电价尚未恢复，各工况也未赋予真实发生概率。代码对两个固定网架做潮流复核；2024 年优化器的求解过程和 6.33% 的费用差额仍待原始输入验证。[线路数据来源](https://github.com/MATPOWER/matpower/blob/master/data/case33bw.m) · [原始文献](https://doi.org/10.1109/61.25627)

## 运行

打开 **Actions → Reproduce the 33-bus study** 可查看运行记录。要自行在 GitHub 上重算，先 fork 仓库，在副本中启用 Actions，然后在 main 分支点击 **Run workflow**。成功后可下载含图片和数据的 `feeder-study-results`。

在本地或 Codespaces 中，使用 Python 3.11，在仓库根目录运行以下命令。

```bash
python -m pip install -r requirements.txt
python run_case.py
python verify.py
```

运行会重新绘制三张图并写入[逐工况网损](results/paired_flows.csv)、[逐节点电压](results/bus_voltages.csv)和[汇总指标](results/summary.json)。验证命令针对仓库默认算例。汇总文件中的成本敏感性试算采用 `data/case.json` 所列假设，2024 年原表单列于上文。

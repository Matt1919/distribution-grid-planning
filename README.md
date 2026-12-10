# Planning a 33-bus distribution grid with wind and solar

[中文说明](README.zh-CN.md) · [Run on GitHub](https://github.com/Matt1919/distribution-grid-planning/actions/workflows/reproduce.yml) · [Open in Codespaces](https://codespaces.new/Matt1919/distribution-grid-planning)

My 2024 undergraduate thesis compared two layouts for a 10 kV feeder. In 2026 I rebuilt both layouts and checked how they behave under the same load, wind and solar conditions. **Plan B lost less power in all 27 cases, but more cases fell below the voltage screen.**

![Two radial layouts with buses numbered 0–32. Colored branches distinguish A from B; branch 35 is common to both.](figures/topologies.png)

## 2024 · Undergraduate thesis

Plan A used deterministic planning assumptions. Plan B considered uncertainty in wind and solar output. The thesis evaluated investment and operating losses on a 20-year planning horizon. It placed wind units at buses 13, 17 and 25 and solar units at buses 6, 15 and 28.

| Reported cost (CNY 10,000) | Plan A | Plan B |
|---|---:|---:|
| Construction | 170.9629 | 164.8182 |
| Operating losses | 49.8185 | 41.9853 |
| Total as printed | 220.7815 | 206.8036 |

Tables 5-2 and 5-3 give a **6.33% difference in reported total cost**. Figure 5-3 shows branch 35 (bus 11 to bus 21), which is absent from the Plan A construction list. The table alone leaves bus 21 disconnected. Whether the investment figure included this line remains unresolved. The original manuscript is preserved in the author's archive. The public [case inputs](data/case.json) retain both the printed list (`A_table`) and the connected layout drawn in the thesis (`A`).

## 2026 · Paired power-flow check

Each fixed layout serves the same demand with load at 60%, 80% or 100% of the thesis values. Wind and solar output each take 0%, 50% or 100% of rated power. The 27 combinations are equally weighted for the averages below. Each layout has 32 energized branches. A backward/forward sweep and a separate nodal AC power-balance solve check each operating point.

| Default run | Plan A | Plan B |
|---|---:|---:|
| Mean active loss | 152.37 kW | **114.03 kW** |
| Lowest bus voltage across all cases | **0.8798 p.u.** | 0.8511 p.u. |
| Cases with every bus within 0.90–1.10 p.u. | **23 / 27** | 19 / 27 |

![Active feeder loss in kW for nine PV and wind combinations at each of three load levels.](figures/losses.png)

At full load with wind and PV both at zero output, the most pronounced voltage drop in Plan B occurs near the end of the feeder. Each pair of points below compares the same bus in the same operating condition.

![Voltage magnitude by bus for both layouts at 100% load and zero wind and solar generation, with the 0.90 p.u. screen marked.](figures/voltages.png)

The check uses the thesis bus loads, including zero demand at bus 32, six 150 kW generators, and a generator power factor of 0.9 with reactive injection. Branch impedances come from MATPOWER's Baran–Wu case in ohms; the power flow is solved at the thesis voltage of 10 kV. Original line lengths, thermal ratings, hourly scenarios and loss prices could not be traced to the reported costs. The voltage band is a screening assumption. The operating points have no historical probabilities assigned. The two fixed layouts are evaluated directly; rerunning the 2024 planning optimizer or reproducing its cost difference would require the missing inputs. [Case data source](https://github.com/MATPOWER/matpower/blob/master/data/case33bw.m) · [Baran & Wu (1989)](https://doi.org/10.1109/61.25627)

## Run the study

On GitHub, open **Actions → Reproduce the 33-bus study** to inspect a completed run. To start your own, fork the repository, enable Actions in the fork, then choose **Run workflow** on its main branch. Each successful run attaches the plots and tables as `feeder-study-results`.

Locally or in a Codespace, open the repository root with Python 3.11 and run:

```bash
python -m pip install -r requirements.txt
python run_case.py
python verify.py
```

The runner regenerates all three figures and writes [the 27 paired operating points](results/paired_flows.csv), [the 1,782 individual bus voltages](results/bus_voltages.csv) and [the numerical summary](results/summary.json). The verification command checks the bundled default case. The cost sensitivities in the JSON use the assumptions in `data/case.json`; the thesis costs are listed separately above.

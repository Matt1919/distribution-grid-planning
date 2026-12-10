"""Paired AC-flow and cost check. Run with Python, NumPy and SciPy from any directory."""
import csv
import json
from collections import deque
from itertools import product
from pathlib import Path
from statistics import mean

import numpy as np
from scipy.optimize import root
from plot_case import draw_figures

HERE = Path(__file__).resolve().parent


def radial_tree(branches, n):
    adjacency = [[] for _ in range(n)]
    for idx, a, b, imped in branches:
        adjacency[a].append((b,idx,imped))
        adjacency[b].append((a,idx,imped))
    parent = {0: None}
    order = []
    queue = deque([0])
    while queue:
        a = queue.popleft()
        for b,idx,z in adjacency[a]:
            if b not in parent:
                parent[b] = a
                order.append((a,b,idx,z))
                queue.append(b)
    if len(order)!=n-1 or len(branches)!=n-1:
        raise ValueError("Selected branches do not form one spanning tree")
    return order


def paired_solver(branches, demand, kv):
    # Single-phase equivalent of balanced three-phase constant-PQ loads. Demand is in kVA.
    v0 = kv * 1000 / np.sqrt(3)
    n = len(demand)
    order = radial_tree(branches,n)
    y = np.zeros((n,n),dtype=complex)
    for _,a,b,z in branches:
        y[a,a] += 1/z
        y[b,b] += 1/z
        y[a,b] -= 1/z
        y[b,a] -= 1/z
    v = np.full(n,complex(v0))
    per_phase_va = demand * (1000/3)
    for _ in range(100):
        current = np.conj(per_phase_va/v)
        for a,b,_,_ in reversed(order):
            current[a] += current[b]
        v_new = v.copy()
        for a,b,_,z in order:
            v_new[b] = v_new[a] - z*current[b]
        change = max(abs(v_new-v))/v0
        v = v_new
        if change < 1e-12:
            break
    else:
        raise RuntimeError("Sweep did not converge")
    loss_kw = sum(3*abs((v[a]-v[b])/z)**2*z.real/1000 for _,a,b,z in branches)
    source = v[0]*np.conj((y@v)[0])*3/1000
    balance_kw = abs(source.real - demand.real.sum() - loss_kw)
    # Cross-check from a flat start using the nodal AC power-balance equations.
    def mismatch(x):
        u = np.r_[1+0j,x[:n-1]+1j*x[n-1:]]*v0
        residual = (u*np.conj(y@u)*3/1000 + demand)[1:] / 1000
        return np.r_[residual.real,residual.imag]
    nr = root(mismatch,np.r_[np.ones(n-1),np.zeros(n-1)],tol=1e-10)
    if not nr.success or np.max(np.abs(mismatch(nr.x))) > 1e-8:
        raise RuntimeError("Independent power-balance solve failed")
    u = np.r_[1+0j,nr.x[:n-1]+1j*nr.x[n-1:]]
    deviation_pu = float(max(abs(v/v0-u)))
    if balance_kw>1e-6 or deviation_pu>1e-7:
        raise ArithmeticError((balance_kw,deviation_pu))
    max_kva = max(3*max(abs(v[a]),abs(v[b]))*abs((v[a]-v[b])/z)/1000 for _,a,b,z in branches)
    metrics = dict(loss_kw=loss_kw,min_pu=float(min(abs(v))/v0),max_pu=float(max(abs(v))/v0),
                   max_branch_kva=float(max_kva),balance_error_kw=balance_kw,solver_diff_pu=deviation_pu)
    return metrics, abs(v)/v0


def run():
    d=json.loads((HERE/"data"/"case.json").read_text(encoding="utf8"))
    results = HERE / "results"
    results.mkdir(exist_ok=True)
    bench=d["benchmark"]
    loads=np.array([complex(p,q) for p,q in d["load_kW_kvar"]])
    branch_data=[(i,a,b,complex(r,x)) for i,a,b,r,x in d["branch_data"]]
    schemes={k:[b for b in branch_data if b[0] in ids] for k,ids in d["branch_sets"].items()}
    try:
        radial_tree(schemes["A_table"],len(loads))
    except ValueError:
        pass
    else:
        raise AssertionError("The disconnected table-only A should have failed")
    low,high=bench["voltage_screen"]
    samples=[]
    bus_rows=[]
    for load,pv,wind in product(bench["load_fraction"],bench["pv_fraction"],bench["wind_fraction"]):
        net = loads * load
        unit = d["unit_kW"] * (1+1j*np.tan(np.arccos(d["dg_power_factor"])))
        for nodes,scale in [(d["pv_nodes"],pv),(d["wind_nodes"],wind)]:
            net[nodes] -= unit*scale
        row={"load_fraction":load,"pv_fraction":pv,"wind_fraction":wind}
        for name in ("A","B"):
            measured,voltage=paired_solver(schemes[name],net,d["nominal_line_kV"])
            bus_rows.extend({"load_fraction":load,"pv_fraction":pv,"wind_fraction":wind,
                             "plan":name,"bus":bus,"voltage_pu":float(value)}
                            for bus,value in enumerate(voltage))
            row.update({name+"_"+k:float(v) for k,v in measured.items()})
            row[name+"_within_voltage_screen"]=bool(measured["min_pu"]>=low and measured["max_pu"]<=high)
        row["loss_difference_A_minus_B_kw"]=row["A_loss_kw"]-row["B_loss_kw"]
        samples.append(row)
    for filename,rows in [("paired_flows.csv",samples),("bus_voltages.csv",bus_rows)]:
        with (results/filename).open("w",newline="",encoding="utf8") as stream:
            writer=csv.DictWriter(stream,fieldnames=rows[0],lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    # Equal weights, repeated for 20 years. All scenarios are retained as a stress experiment.
    factor=d["years"]*bench["hours_per_year"]*bench["loss_price_yuan_per_kWh"]/10000
    report={"scenarios":len(samples),"plans":{},"loss_to_cost_factor_wanyuan_per_mean_kw":factor}
    for name in ("A","B"):
        kw=mean(row[name+"_loss_kw"] for row in samples)
        capex=len(schemes[name])*d["capex_wanyuan_per_km"]*bench["branch_km_for_capex_only"]
        op=factor*kw
        report["plans"][name]={"mean_loss_kw":kw,"capex":capex,"loss_cost":op,"total":capex+op,
            "bus_voltage_range_pu":[min(r[name+"_min_pu"] for r in samples),max(r[name+"_max_pu"] for r in samples)],
            "screen_pass_count":sum(r[name+"_within_voltage_screen"] for r in samples),
            "max_branch_kva":max(r[name+"_max_branch_kva"] for r in samples)}
    a,b=(report["plans"][k] for k in ("A","B"))
    report["benchmark_cost_reduction_pct"]=100*(a["total"]-b["total"])/a["total"]
    report["loss_improved_count"]=sum(r["B_loss_kw"]<r["A_loss_kw"] for r in samples)
    report["both_within_voltage_screen"]=sum(r["A_within_voltage_screen"] and r["B_within_voltage_screen"] for r in samples)
    report["active_loss_difference_range_kw"]=[min(r["loss_difference_A_minus_B_kw"] for r in samples),max(r["loss_difference_A_minus_B_kw"] for r in samples)]
    report["max_ac_checks"]={k:max(r[name+"_"+k] for r in samples for name in ("A","B")) for k in ("balance_error_kw","solver_diff_pu")}
    original=d["reported_cost_wanyuan"]
    report["reported_pct"]=100*(original["A"][2]-original["B"][2])/original["A"][2]
    ratios=[r["B_loss_kw"]/r["A_loss_kw"] for r in samples]
    # With common nonnegative time/price weights, the total loss-cost ratio is a weighted
    # average of these ratios, where the new weights also include A's loss at each point.
    report["paired_loss_cost_B_over_A_range"]=[min(ratios),max(ratios)]
    report["original_loss_cost_B_over_A"]=original["B"][1]/original["A"][1]
    anchor_base=original["A"][0]+original["A"][1]
    def anchored_gain(ratio):
        return 100*(1-(original["B"][0]+original["A"][1]*ratio)/anchor_base)
    report["conditional_using_reported_capex_and_A_loss_cost"]={
        "A_total_from_parts":anchor_base,
        "B_total_equal_weights":original["B"][0]+original["A"][1]*b["mean_loss_kw"]/a["mean_loss_kw"],
        "saving_pct_equal_weights":anchored_gain(b["mean_loss_kw"]/a["mean_loss_kw"]),
        "saving_pct_any_common_nonnegative_weights":[anchored_gain(max(ratios)),anchored_gain(min(ratios))]}
    report["capital_cost_difference_implied_km_if_both_correct"]=(original["A"][0]-original["B"][0])/d["capex_wanyuan_per_km"]
    report["branch_differences"]={k:sorted(set(d["branch_sets"][k])-set(d["branch_sets"][other])) for k,other in [("A","B"),("B","A")]}
    # Under these operating assumptions, the extra length B could cost before its ranking flips.
    report["breakeven_extra_B_km"]=(a["loss_cost"]-b["loss_cost"])/d["capex_wanyuan_per_km"]
    (results/"summary.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    draw_figures(d,samples,bus_rows,HERE/"figures")
    for name,plan in report["plans"].items():
        print(f'{name}: {plan["mean_loss_kw"]:.2f} kW mean loss; '
              f'{plan["screen_pass_count"]}/{len(samples)} scenarios within voltage limits')
    print(f"Wrote {len(bus_rows)} bus voltages and three figures.")

if __name__ == "__main__":
    run()

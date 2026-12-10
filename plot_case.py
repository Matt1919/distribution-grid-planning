"""Figures for the paired 33-bus study, using the same records as the CSV outputs."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

BLUE = "#14627c"
ORANGE = "#b34f27"
INK = "#23353c"
GRID = "#d9e0df"


def plan_key():
    return [Line2D([], [], marker=marker, color=color, linestyle="none", label=label)
            for marker, color, label in [("o", BLUE, "Plan A"), ("D", ORANGE, "Plan B")]]


def finish(fig, path):
    fig.savefig(path, dpi=160, bbox_inches="tight", pad_inches=0.18, facecolor="white")
    plt.close(fig)


def topology(case, path):
    pos = {i: (i, 0) for i in range(18)}
    pos.update({18+i: (1+2*i, 1.75) for i in range(4)})
    pos.update({22+i: (2+1.6*i, -3.0) for i in range(3)})
    pos.update({25+i: (5+1.32*i, -1.5) for i in range(8)})
    plans = {key: set(case["branch_sets"][key]) for key in ("A","B")}
    common = plans["A"] & plans["B"]
    fig, axes = plt.subplots(2, 1, figsize=(10.4, 5.7), layout="constrained")
    for ax, name, color in zip(axes, plans, [BLUE, ORANGE]):
        for i, a, b, *_ in case["branch_data"]:
            if i not in plans[name]:
                continue
            x0, y0 = pos[a]
            x1, y1 = pos[b]
            unique = i not in common
            ax.plot([x0,x1], [y0,y1], linewidth=2.8 if unique else 1.4,
                    color=color if unique else "#8a989b", linestyle="--" if i == 35 else "-",
                    solid_capstyle="round", zorder=1)
            if unique or i == 35:
                ax.annotate(f"L{i}", ((x0+x1)/2, (y0+y1)/2), xytext=(0,7),
                            textcoords="offset points", ha="center", fontsize=8,
                            weight="bold", color=color if unique else INK,
                            bbox=dict(facecolor="white", edgecolor="none", alpha=.87, pad=.2))
        for i, (x,y) in pos.items():
            ax.scatter(x,y,s=160,edgecolors=color if i == 0 else "#728388",
                       facecolors=color if i == 0 else "white",linewidths=1,zorder=2)
            ax.text(x,y,str(i),va="center",ha="center",fontsize=7.1,
                    color="white" if i == 0 else INK,zorder=3)
        ax.set(xlim=(-.55,17.55),ylim=(-3.55,2.40))
        ax.set_title(f"Plan {name}  /  " + ("Deterministic layout" if name=="A" else "Uncertainty-aware layout"),
                     loc="left",weight="bold",color=color,fontsize=12)
        ax.set_axis_off()
    fig.suptitle("Two radial layouts for the same 33 buses", x=.015, ha="left",
                 fontsize=17, weight="bold", color=INK)
    fig.supxlabel("Colored lines occur in only one plan. Dashed L35 is shared. Bus 0 is the source. Schematic, not to scale.",
                  fontsize=9,color=INK)
    finish(fig,path)


def losses(case, rows, path):
    loads = case["benchmark"]["load_fraction"]
    fig, axes = plt.subplots(1,len(loads),figsize=(10.8,4.4),sharex=True,sharey=True,
                             squeeze=False,layout="constrained")
    for ax,load in zip(axes[0], loads):
        block = [r for r in rows if r["load_fraction"] == load]
        for y,row in enumerate(block):
            a,b = row["A_loss_kw"],row["B_loss_kw"]
            ax.plot([a,b],[y,y],color="#a4b4b7",linewidth=1.5,zorder=1)
            ax.scatter(a,y,color=BLUE,s=30,zorder=2)
            ax.scatter(b,y,color=ORANGE,s=28,marker="D",zorder=2)
        labels = [f'{r["pv_fraction"]:.0%} / {r["wind_fraction"]:.0%}' for r in block]
        ax.set_yticks(range(len(block)),labels=labels)
        ax.set_ylim(len(block)-.5,-.5)
        ax.set_title(f"Load {load:.0%}",loc="left",fontsize=11,weight="bold")
        ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
        ax.grid(axis="x",color=GRID)
        ax.set_axisbelow(True)
    axes[0,0].set_xlim(0,1.06*max(max(r["A_loss_kw"],r["B_loss_kw"]) for r in rows))
    axes[0,0].set_ylabel("PV / wind output")
    axes[0,-1].legend(handles=plan_key(),loc="lower right",bbox_to_anchor=(1,1.005),ncol=2,
                      frameon=False,fontsize=8,handletextpad=.25,columnspacing=.7,borderpad=0)
    fig.suptitle("Active power loss under matched operating conditions",x=.015,ha="left",
                 fontsize=16,weight="bold",color=INK)
    fig.supxlabel("Total feeder loss (kW)",fontsize=10)
    finish(fig,path)


def voltages(case, rows, path):
    b = case["benchmark"]
    operating_point = (max(b["load_fraction"]), min(b["pv_fraction"]), min(b["wind_fraction"]))
    selected = [r for r in rows if (r["load_fraction"],r["pv_fraction"],r["wind_fraction"]) == operating_point]
    by_plan = {k:{r["bus"]:r["voltage_pu"] for r in selected if r["plan"] == k} for k in ("A","B")}
    low, _ = b["voltage_screen"]
    fig, ax = plt.subplots(figsize=(10.6,4.1),layout="constrained")
    floor = min(low, *(min(values.values()) for values in by_plan.values()))-.015
    ax.axhspan(floor,low,color="#fbefe7")
    ax.axhline(low,color="#926d57",linestyle="--",linewidth=1)
    for bus, va in by_plan["A"].items():
        ax.plot([bus-.13,bus+.13],[va,by_plan["B"][bus]],color="#acbcbf",linewidth=1,zorder=2)
    for name,offset,marker,color in [("A",-.13,"o",BLUE),("B",.13,"D",ORANGE)]:
        values=by_plan[name]
        ax.scatter([bus+offset for bus in values],list(values.values()),s=24,marker=marker,
                   color=color,zorder=3)
    ax.set(xlabel="Bus ID",ylabel="Voltage magnitude (p.u.)",xlim=(-.8,len(by_plan["A"])-.2),
           ylim=(floor,max(max(v.values()) for v in by_plan.values())+.012))
    ax.set_xticks(list(range(0,len(by_plan["A"]),2)))
    ax.grid(axis="y",color=GRID,linewidth=.6)
    ax.set_axisbelow(True)
    fig.legend(handles=plan_key()+[Line2D([],[],color="#926d57",linestyle="--",label=f"{low:.2f} p.u. screen")],
               ncol=3,loc="outside lower center",frameon=False,fontsize=9)
    load,pv,wind = operating_point
    ax.set_title(f"Load {load:.0%}  ·  PV {pv:.0%}  ·  wind {wind:.0%}",loc="left",fontsize=10,pad=8)
    fig.suptitle("Voltage at each bus in the high-load, low-generation case",x=.015,ha="left",
                 fontsize=15,weight="bold",color=INK)
    finish(fig,path)


def draw_figures(case, flows, bus_rows, directory):
    directory.mkdir(exist_ok=True)
    with plt.rc_context({"font.family":"DejaVu Sans","text.color":INK,"axes.labelcolor":INK,
                         "axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#aab6b7",
                         "xtick.color":INK,"ytick.color":INK,"font.size":9}):
        topology(case,directory/"topologies.png")
        losses(case,flows,directory/"losses.png")
        voltages(case,bus_rows,directory/"voltages.png")

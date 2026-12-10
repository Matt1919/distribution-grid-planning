"""Check the published default case against the 2026 audit and the exported bus data."""
import csv
import json
from collections import defaultdict
from itertools import product
from math import isclose
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_rows(name):
    with (HERE / "results" / name).open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def point(row):
    return tuple(float(row[k]) for k in ("load_fraction", "pv_fraction", "wind_fraction"))


def close(value, expected):
    if not isclose(float(value), expected, abs_tol=1e-7, rel_tol=1e-8):
        raise ValueError(f"Expected {expected}, got {value}")


def verify():
    rows = load_rows("paired_flows.csv")
    buses = load_rows("bus_voltages.csv")
    summary = json.loads((HERE / "results" / "summary.json").read_text(encoding="utf8"))
    points = set(product((.6,.8,1), (0,.5,1), (0,.5,1)))
    if len(rows) != 27 or {point(r) for r in rows} != points or len(buses) != 1782:
        raise ValueError("Missing scenarios or bus voltages")
    profiles = defaultdict(dict)
    for r in buses:
        profiles[point(r), r["plan"]][int(r["bus"])] = float(r["voltage_pu"])
    for plan, mean_loss, minimum, passes in (("A",152.3689606012,.8798258027,23),
                                             ("B",114.0253300404,.8511092223,19)):
        losses, minima, screened = [], [], 0
        for row in rows:
            profile = profiles[point(row), plan]
            if set(profile) != set(range(33)):
                raise ValueError(f"Incomplete profile for {plan} at {point(row)}")
            low, high = min(profile.values()), max(profile.values())
            close(profile[0], 1)
            close(row[plan+"_min_pu"], low)
            close(row[plan+"_max_pu"], high)
            passed = low >= .90 and high <= 1.10
            if (row[plan+"_within_voltage_screen"] == "True") != passed:
                raise ValueError("Voltage screen disagrees with bus data")
            screened += int(passed)
            losses.append(float(row[plan+"_loss_kw"]))
            minima.append(low)
        close(sum(losses)/len(rows), mean_loss)
        close(min(minima), minimum)
        close(screened, passes)
        close(summary["plans"][plan]["mean_loss_kw"], mean_loss)
    if any(float(r["B_loss_kw"]) >= float(r["A_loss_kw"]) for r in rows):
        raise ValueError("Loss ranking changed for the default case")
    for name in ("topologies", "losses", "voltages"):
        if not (HERE / "figures" / (name+".png")).read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Missing PNG: {name}")
    print("Verified 27 matched scenarios, 54 power flows, 1,782 node voltages and three figures.")


if __name__ == "__main__":
    verify()

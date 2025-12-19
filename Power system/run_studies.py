from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from datetime import datetime
import sys

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

import pandapower as pp
import pandapower.shortcircuit as sc


# Helps Windows console handle UTF-8 text safely (optional)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUTPUT_DIR = Path("outputs")


@dataclass
class ScenarioResult:
    name: str
    converged: bool
    min_vm_pu: float | None
    max_line_loading_pct: float | None
    notes: str = ""


def build_demo_network() -> pp.pandapowerNet:
    """
    Builds a small HV->MV network:
    - 110 kV slack/ext_grid
    - 110/20 kV transformer
    - 20 kV radial feeder with multiple loads and one PV (sgen)
    """
    net = pp.create_empty_network(sn_mva=100.0)

    # -------------------------
    # Buses
    # -------------------------
    b_hv = pp.create_bus(net, vn_kv=110.0, name="HV Bus (110kV)")
    b_mv0 = pp.create_bus(net, vn_kv=20.0, name="MV Bus 0 (20kV)")
    b_mv1 = pp.create_bus(net, vn_kv=20.0, name="MV Bus 1 (20kV)")
    b_mv2 = pp.create_bus(net, vn_kv=20.0, name="MV Bus 2 (20kV)")
    b_mv3 = pp.create_bus(net, vn_kv=20.0, name="MV Bus 3 (20kV)")
    b_mv4 = pp.create_bus(net, vn_kv=20.0, name="MV Bus 4 (20kV)")

    # -------------------------
    # External grid (slack)
    # Short-circuit parameters included so calc_sc can run.
    # -------------------------
    pp.create_ext_grid(
        net,
        bus=b_hv,
        vm_pu=1.02,
        name="Grid Connection",
        s_sc_max_mva=3000,   # example
        rx_max=0.1,          # example
        s_sc_min_mva=2000,   # example
        rx_min=0.1           # example
    )

    # -------------------------
    # Transformer HV->MV
    # -------------------------
    pp.create_transformer_from_parameters(
        net,
        hv_bus=b_hv,
        lv_bus=b_mv0,
        sn_mva=40.0,
        vn_hv_kv=110.0,
        vn_lv_kv=20.0,
        vk_percent=12.0,
        vkr_percent=0.6,
        pfe_kw=35.0,
        i0_percent=0.1,
        shift_degree=0.0,
        tap_side="hv",
        tap_neutral=0,
        tap_min=-8,
        tap_max=8,
        tap_step_percent=1.25,
        tap_pos=0,
        name="T1 110/20kV 40MVA"
    )

    # -------------------------
    # MV lines (demo parameters)
    # -------------------------
    def add_mv_line(frm, to, length_km, name):
        return pp.create_line_from_parameters(
            net,
            from_bus=frm,
            to_bus=to,
            length_km=length_km,
            r_ohm_per_km=0.32,
            x_ohm_per_km=0.38,
            c_nf_per_km=210,
            max_i_ka=0.28,
            name=name
        )

    add_mv_line(b_mv0, b_mv1, 2.0, "L1 MV0-MV1")
    add_mv_line(b_mv1, b_mv2, 1.5, "L2 MV1-MV2")
    add_mv_line(b_mv2, b_mv3, 2.2, "L3 MV2-MV3")
    add_mv_line(b_mv3, b_mv4, 1.2, "L4 MV3-MV4")

    # -------------------------
    # Loads (MW / MVAr)
    # -------------------------
    pp.create_load(net, b_mv1, p_mw=3.0, q_mvar=1.0, name="Load MV1")
    pp.create_load(net, b_mv2, p_mw=2.0, q_mvar=0.8, name="Load MV2")
    pp.create_load(net, b_mv3, p_mw=2.5, q_mvar=0.9, name="Load MV3")
    pp.create_load(net, b_mv4, p_mw=1.5, q_mvar=0.6, name="Load MV4")

    # -------------------------
    # Distributed generation (PV-like)
    # IMPORTANT for short-circuit: sn_mva must be set for all sgens
    # sn_mva should be >= your max PV MW scenario (we test 2.5 MW later)
    # -------------------------
    pp.create_sgen(
        net,
        b_mv3,
        p_mw=1.2,
        q_mvar=0.0,
        sn_mva=3.0,   # FIX: required for short-circuit calculations
        k=1.2,        # optional, recommended for current-source contribution
        name="PV @ MV3"
    )

    return net


def run_powerflow(net: pp.pandapowerNet) -> bool:
    try:
        pp.runpp(net, init="auto")
        return bool(net.converged)
    except Exception:
        return False


def scenario_base(net: pp.pandapowerNet) -> ScenarioResult:
    conv = run_powerflow(net)
    if not conv:
        return ScenarioResult("Base", False, None, None, "Power flow did not converge.")
    return ScenarioResult(
        "Base",
        True,
        float(net.res_bus.vm_pu.min()),
        float(net.res_line.loading_percent.max()),
    )


def scenario_peak_load(net: pp.pandapowerNet, factor: float = 1.25) -> ScenarioResult:
    # scale loads
    net.load["p_mw"] *= factor
    net.load["q_mvar"] *= factor

    conv = run_powerflow(net)

    # restore
    net.load["p_mw"] /= factor
    net.load["q_mvar"] /= factor

    if not conv:
        return ScenarioResult("Peak Load", False, None, None, "Power flow did not converge.")
    return ScenarioResult(
        "Peak Load",
        True,
        float(net.res_bus.vm_pu.min()),
        float(net.res_line.loading_percent.max()),
        notes=f"Loads scaled by x{factor:.2f}"
    )


def scenario_high_pv(net: pp.pandapowerNet, pv_mw: float = 2.5) -> ScenarioResult:
    old = float(net.sgen.loc[:, "p_mw"].sum())
    net.sgen.loc[:, "p_mw"] = pv_mw

    conv = run_powerflow(net)

    net.sgen.loc[:, "p_mw"] = old  # restore

    if not conv:
        return ScenarioResult("High PV", False, None, None, "Power flow did not converge.")
    return ScenarioResult(
        "High PV",
        True,
        float(net.res_bus.vm_pu.min()),
        float(net.res_line.loading_percent.max()),
        notes=f"PV set to {pv_mw:.2f} MW total"
    )


def contingency_n_1_lines(net: pp.pandapowerNet) -> pd.DataFrame:
    rows = []
    base_in_service = net.line["in_service"].copy()

    for lid in net.line.index:
        net.line.loc[lid, "in_service"] = False
        ok = run_powerflow(net)

        if ok:
            rows.append({
                "outaged_line": int(lid),
                "line_name": net.line.loc[lid, "name"],
                "converged": True,
                "min_vm_pu": float(net.res_bus.vm_pu.min()),
                "max_loading_pct": float(net.res_line.loading_percent.max()),
            })
        else:
            rows.append({
                "outaged_line": int(lid),
                "line_name": net.line.loc[lid, "name"],
                "converged": False,
                "min_vm_pu": np.nan,
                "max_loading_pct": np.nan,
            })

        net.line["in_service"] = base_in_service

    return pd.DataFrame(rows)


def short_circuit_3ph(net: pp.pandapowerNet) -> pd.DataFrame:
    """
    3-phase short circuit calculation. Results go to net.res_bus_sc (ikss_ka).
    FIX: ensure sn_mva exists for all sgens (required by pandapower SC).
    """
    try:
        # safety: make sure sn_mva is present for all sgens
        if len(net.sgen.index) > 0:
            if "sn_mva" not in net.sgen.columns:
                net.sgen["sn_mva"] = np.nan
            net.sgen["sn_mva"] = net.sgen["sn_mva"].fillna(3.0)

            # optional: ensure k exists (default to 1.2 if missing)
            if "k" not in net.sgen.columns:
                net.sgen["k"] = 1.2
            else:
                net.sgen["k"] = net.sgen["k"].fillna(1.2)

        sc.calc_sc(net, fault="3ph", case="max")
        out = net.res_bus_sc.copy()
        out["bus_name"] = net.bus.loc[out.index, "name"].values
        return out.reset_index(names=["bus"])
    except Exception as e:
        return pd.DataFrame([{"error": str(e)}])


def save_plots(net: pp.pandapowerNet) -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)

    # Voltage profile
    vm = net.res_bus.vm_pu.copy()
    labels = net.bus["name"].tolist()

    plt.figure()
    plt.bar(range(len(vm)), vm.values)
    plt.xticks(range(len(vm)), labels, rotation=35, ha="right")
    plt.ylabel("Voltage (p.u.)")
    plt.title("Bus Voltage Profile (Base Case)")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "bus_voltage_profile.png", dpi=200)
    plt.close()

    # Line loading
    loading = net.res_line.loading_percent.copy()
    line_labels = net.line["name"].tolist()

    plt.figure()
    plt.bar(range(len(loading)), loading.values)
    plt.xticks(range(len(loading)), line_labels, rotation=35, ha="right")
    plt.ylabel("Loading (%)")
    plt.title("Line Loading (Base Case)")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "line_loading_base.png", dpi=200)
    plt.close()


def write_report(
    scenarios: list[ScenarioResult],
    contingency_df: pd.DataFrame,
    sc_df: pd.DataFrame,
) -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)

    scen_df = pd.DataFrame([{
        "Scenario": s.name,
        "Converged": s.converged,
        "Min V (p.u.)": s.min_vm_pu,
        "Max Line Loading (%)": s.max_line_loading_pct,
        "Notes": s.notes
    } for s in scenarios])

    report_path = OUTPUT_DIR / "REPORT.md"
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    from tabulate import tabulate

    with report_path.open("w", encoding="utf-8") as f:
        f.write("# Power System Studies Mini-Portfolio\n\n")
        f.write(f"Generated: **{now}**\n\n")

        f.write("## What this project demonstrates\n")
        f.write("- Building a small power network model\n")
        f.write("- Running power flow (load flow)\n")
        f.write("- Running a basic N-1 line outage screening\n")
        f.write("- Running a 3-phase short-circuit study\n\n")

        f.write("## Scenario results\n\n")
        f.write(tabulate(scen_df, headers="keys", tablefmt="github", showindex=False))
        f.write("\n\n")

        f.write("## N-1 line outage screening\n\n")
        f.write(tabulate(contingency_df, headers="keys", tablefmt="github", showindex=False))
        f.write("\n\n")

        f.write("## Short-circuit (3ph, max) results\n\n")
        f.write(tabulate(sc_df, headers="keys", tablefmt="github", showindex=False))
        f.write("\n\n")

        f.write("## Plots\n")
        f.write("- `bus_voltage_profile.png`\n")
        f.write("- `line_loading_base.png`\n")


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)

    net = build_demo_network()

    # Run base + scenarios
    base = scenario_base(net)
    peak = scenario_peak_load(net, factor=1.25)
    high_pv = scenario_high_pv(net, pv_mw=2.5)

    # Ensure base converged for plots/exports
    run_powerflow(net)

    # Exports (base)
    net.res_bus.to_csv(OUTPUT_DIR / "res_bus_base.csv")
    net.res_line.to_csv(OUTPUT_DIR / "res_line_base.csv")
    net.res_trafo.to_csv(OUTPUT_DIR / "res_trafo_base.csv")

    # Contingency screening
    cont_df = contingency_n_1_lines(net)
    cont_df.to_csv(OUTPUT_DIR / "n_1_line_outages.csv", index=False)

    # Short circuit
    sc_df = short_circuit_3ph(net)
    sc_df.to_csv(OUTPUT_DIR / "short_circuit_3ph_max.csv", index=False)

    # Plots + report
    save_plots(net)
    write_report([base, peak, high_pv], cont_df, sc_df)

    print("Done")
    print("Outputs saved to:", OUTPUT_DIR.resolve())


if __name__ == "__main__":
    main()

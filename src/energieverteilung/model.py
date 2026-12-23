"""Three-phase positive sequence planning model, SI units unless stated."""

from math import sqrt, acos, tan, ceil, exp
import json
from pathlib import Path
import pandas as pd
import numpy as np
import pandapower as pp

ROOT = Path(__file__).resolve().parents[2]
CONFIG = json.loads((ROOT / "config/design.json").read_text())
PROTECTION = CONFIG["protection"]
U_N = CONFIG["voltage"]
SQRT3_U = sqrt(3) * U_N
TABLE = ROOT / "results/tables"
GRID_R = CONFIG["grid_r_ratio"]
GRID_X = sqrt(1 - GRID_R**2)

# IEC 60909-0, voltage factor c_max for maximum short-circuit current
C_MAX = 1.1
# IEC 60909-0, voltage factor c_min for minimum short-circuit current at LV
C_MIN_LV = 0.95
# IEC 60909-0, transformer correction K_T = 0.95 * c_max / (1 + 0.6 * x_T)
TRAFO_CORRECTION = 0.95
TRAFO_XT_FACTOR = 0.6
# IEC 60364-4-43, overload condition I2 <= 1.45 * Iz
OVERLOAD_RATIO = 1.45


def kappa(rx):
    """IEC 60909-0 peak factor for a given R/X ratio."""
    return 1.02 + 0.98 * exp(-3 * rx)


def main_clearance():
    """Total clearing time for a fault on the transformer-to-main link."""
    return PROTECTION["main_s"] + PROTECTION["grading_s"]


def feeder_design():
    """Design voltage for feeder sizing at minimum voltage and maximum drop."""
    return CONFIG["voltage_min"] * (1 - CONFIG["drop_limit_pct"] / 100)


def demand(factor=1):
    rows = []
    for load in CONFIG["loads"]:
        name = load["name"]
        b = load["section"]
        k = load["priority"]
        n = load["count"]
        kw = load["rated_kw"]
        eta = load["efficiency"]
        pf = load["cos_phi"]
        ku = load["ku"]
        ks = load["ks"]
        motor = load["motor"]
        p = n * kw / eta * ku * min(1, ks * factor)
        q = p * tan(acos(pf))
        rows.append([name, b, k, n, kw, eta, pf, ku, ks, p, q, motor * n * kw / (eta * pf)])
    return pd.DataFrame(
        rows, columns="name bus priority count kw eta pf ku ks P Q motor_kva".split()
    )


def power(df):
    return complex(df.P.sum(), df.Q.sum())


def compensate(s):
    return max(
        0,
        ceil((s.imag - s.real * tan(acos(CONFIG["pf"]))) / CONFIG["step_kvar"])
        * CONFIG["step_kvar"],
    )


def zgrid(mva):
    return U_N**2 / (mva * 1e6) * complex(GRID_R, GRID_X)


def ztrafo(kva, uk=None):
    return U_N**2 / (kva * 1000) * complex(
        CONFIG["ur"], sqrt((uk or CONFIG["uk"]) ** 2 - CONFIG["ur"] ** 2)
    )


def cable_z(area, length, n, hot=True):
    rho = CONFIG["copper_resistivity_hot_ohm_mm2_km" if hot else "copper_resistivity_cold_ohm_mm2_km"]
    return complex(rho / area, CONFIG["cable_reactance_ohm_km"]) * length / 1000 / n


def cable(ib, length, pf, ik, areas=None, main=False):
    setting = next(v for v in CONFIG["settings"] if v >= ib)
    options = []
    for a in areas or CONFIG["feeder_areas_mm2"]:
        base = CONFIG["ampacity"][str(a)]
        for n in range(1, CONFIG["max_parallel_conductors"] + 1):
            iz = base * CONFIG["temperature"] * CONFIG["group"] * n
            z = cable_z(a, length, n)
            drop = sqrt(3) * ib * (z.real * pf + z.imag * sqrt(1 - pf**2)) / U_N * 100
            time = main_clearance() if main else PROTECTION["feeder_s"]
            # Allow the entire fault current through one conductor, even with parallel runs.
            thermal = (CONFIG["k"] * a / 1000) ** 2
            stress = ik**2 * time
            if cable_ok(setting, iz, drop, stress, thermal):
                options.append(
                    dict(
                        area=a,
                        n=n,
                        ib=ib,
                        ir=setting,
                        iz=iz,
                        drop=drop,
                        length=length,
                        thermal=thermal,
                        stress=stress,
                        time_s=time,
                        fault_ka=ik,
                        bundles=ceil(n / CONFIG["max_circuits_per_group"]),
                        iz_hot=iz * CONFIG["hot_factor"] / CONFIG["temperature"],
                        iz_group_065=iz * CONFIG["group_tight"] / CONFIG["group"],
                        required_n_065=ceil(
                            setting
                            / (base * CONFIG["temperature"] * CONFIG["group_tight"])
                        ),
                        ir_group_ok=setting <= iz * CONFIG["group_tight"] / CONFIG["group"],
                    )
                )
    if not options:
        raise ValueError("No cable meets the design constraints")
    # Feeders: fewest parallel runs, then smallest area. Main link: smallest area, then fewest runs.
    return min(options, key=lambda o: (o["area"], o["n"]) if main else (o["n"], o["area"]))


def cable_ok(setting, iz, drop, stress, thermal):
    return (
        setting <= iz
        and overload_ok(setting, iz)
        and drop <= CONFIG["drop_limit_pct"]
        and stress <= thermal
    )


def overload_ok(setting, iz):
    """IEC 60364-4-43 overload condition I2 <= 1.45 * Iz."""
    return PROTECTION["i2_mult"] * setting <= OVERLOAD_RATIO * iz


def zsc(kva, uk=None):
    """Transformer correction for maximum three-phase short circuits."""
    x = sqrt((uk or CONFIG["uk"]) ** 2 - CONFIG["ur"] ** 2)
    return ztrafo(kva, uk) * TRAFO_CORRECTION * C_MAX / (1 + TRAFO_XT_FACTOR * x)


def prospective(kva):
    """Prospective three-phase short-circuit current at the LV terminals in kA."""
    return (
        C_MAX
        * U_N
        / (
            sqrt(3)
            * abs(C_MAX * zgrid(max(CONFIG["grid_mva"])) + zsc(kva))
        )
        / 1000
    )


def main_cable(kva):
    return cable(
        kva * 1000 / SQRT3_U,
        CONFIG["main_m"],
        CONFIG["main_cos_phi"],
        prospective(kva),
        CONFIG["main_areas_mm2"],
        True,
    )


def impedance(line, hot=True):
    return cable_z(line["area"], line["length"], line["n"], hot)


def cables(df):
    lines = []
    for route in CONFIG["routes"]:
        b = route["section"]
        k = route["priority"]
        m = route["length_m"]
        s = power(df[(df.bus == b) & (df.priority == k)])
        # Minimum voltage envelope plus margin for feeder drop
        row = cable(
            abs(s) * 1000 / (feeder_design() * SQRT3_U),
            m,
            s.real / abs(s),
            CONFIG["break_ka"],
            CONFIG["feeder_areas_mm2"],
        )
        lines.append(dict(bus=b, priority=k, P=s.real, Q=s.imag, **row))
    return lines


def operating(lines, kva, main, mva, uk=None, details=False):
    """Fixed point: common source, independent transformer branches, radial loads."""
    zs = zgrid(mva)
    zt = ztrafo(kva, uk) + impedance(main)
    u = U_N / sqrt(3)
    branch = np.array([complex(x["P"], x["Q"]) * 1000 / 3 for x in lines])
    groups = np.array([x.get("group", 0) for x in lines])
    nb = groups.max() + 1
    z = np.array([impedance(x) for x in lines])
    comp = np.array([compensate(branch[groups == i].sum() * 3 / 1000) for i in range(nb)])
    v = np.full(len(lines), complex(u))
    bars = np.full(nb, complex(u))
    for _ in range(60):
        currents = np.conj(branch / v)
        it = np.array(
            [currents[groups == i].sum() for i in range(nb)]
        ) + 1j * comp * 1000 / 3 / np.conj(bars)
        bars = u - zs * it.sum() - zt * it
        new = bars[groups] - currents * z
        if max(abs(new - v)) < 1e-10:
            break
        v = new
    else:
        raise ArithmeticError("No convergence")
    losses = (
        3 * (sum(abs(currents) ** 2 * z) + sum(abs(it) ** 2) * zt + abs(it.sum()) ** 2 * zs) / 1000
    )
    supply = 3 * u * it.sum().conjugate() / 1000
    error = abs(supply - (sum(branch) * 3 / 1000 - 1j * comp.sum() + losses))
    if not error < 1e-6:
        raise ArithmeticError("Complex power balance")
    if details:
        return np.r_[abs(bars), abs(new)] / u, abs(it), losses.real
    # In a transfer the capacitor banks remain on their respective sections.
    tie = 0.0
    if lines[0].get("transfer"):
        remote = np.array([x["bus"] == lines[0]["transfer"] for x in lines])
        remote_q = compensate(branch[remote].sum() * 3 / 1000)
        tie = abs(currents[remote].sum() + 1j * remote_q * 1000 / 3 / np.conj(bars[0]))

    return dict(
        coupler_a=tie,
        max_main_a=max(abs(it)),
        load_pct=100 * max(abs(it)) * SQRT3_U / (1000 * kva),
        umin=min(abs(bars)) / u,
        umax=max(abs(bars)) / u,
        drop_pct=max(abs(bars[groups]) - abs(new)) / u * 100,
        min_end=min(abs(new)) / u,
        p_kw=sum(branch).real * 3 / 1000,
        qc_kvar=comp.sum(),
        pf=supply.real / abs(supply),
        loss_kw=losses.real,
        balance_kva=error,
        feed_ratio=max(abs(currents) / [x["ir"] for x in lines]),
        main_ratio=max(abs(it)) / main["ir"],
    )


def cases(lines):
    return dict(
        A0=lines,
        B0=[dict(x, group=x["bus"] - 1) for x in lines],
        B1a=[dict(x, transfer=1) for x in lines if x["priority"] <= 2],
        B1b=[dict(x, transfer=2) for x in lines if x["priority"] <= 2],
        Bfull=[dict(x, transfer=1) for x in lines],
    )


def meets(row, normal):
    return (
        row["load_pct"] <= 100 * CONFIG["normal" if normal else "reserve"]
        and row["umin"] >= CONFIG["voltage_min"]
        and row["umax"] <= CONFIG["voltage_max"]
        and row["min_end"] >= CONFIG["voltage_min"]
        and row["drop_pct"] <= CONFIG["drop_limit_pct"]
        and row["feed_ratio"] <= 1
        and row["main_ratio"] <= 1
        and row["pf"] >= CONFIG["min_pf"]
        and row["coupler_a"] <= PROTECTION["ir_coupler"]
    )


def select(lines):
    choices = {}
    trials = []
    for name, targets in [("A", ["A0"]), ("B", ["B0", "B1a", "B1b"])]:
        for kva in CONFIG["transformers"]:
            main = main_cable(kva)
            if kva < min(
                sum(x["P"] for x in cases(lines)[t]) / (2 if t == "B0" else 1) for t in targets
            ):
                continue
            ok = True
            for t in targets:
                row = operating(cases(lines)[t], kva, main, min(CONFIG["grid_mva"]))
                good = meets(row, t.endswith("0"))
                trials.append(dict(case=t, kva=kva, accepted=good, **row))
                ok &= good
            if ok:
                choices[name] = kva
                break
    if set(choices) != {"A", "B"}:
        raise ValueError("No transformer meets the design constraints")
    return choices, trials


def fault(kva, main, df, parallel=1, mva=None, uk=None):
    z = C_MAX * zgrid(mva or max(CONFIG["grid_mva"])) + (
        zsc(kva, uk) + impedance(main, False)
    ) / parallel
    grid = C_MAX * U_N / sqrt(3) / abs(z) / 1000
    motors = CONFIG["motor_factor"] * df.motor_kva.sum() / SQRT3_U
    peak = sqrt(2) * (
        kappa(z.real / z.imag) * grid + kappa(CONFIG["motor_rx_ratio"]) * motors
    )
    return dict(
        grid_ka=grid,
        motor_ka=motors,
        total_ka=grid + motors,
        peak_ka=peak,
        rating_ok=grid + motors <= CONFIG["break_ka"]
        and peak <= CONFIG["peak_ka"]
        and (grid + motors) ** 2 * PROTECTION["main_s"] <= CONFIG["bus_1s_ka"] ** 2,
    )


def independent(kva, main, parallel=1):
    """Check grid current with a separate 20/0.4 kV transformer model."""
    from pandapower.shortcircuit import calc_sc

    n = pp.create_empty_network()
    a = pp.create_bus(n, 20)
    d = pp.create_bus(n, U_N / 1000)
    pp.create_ext_grid(n, a, s_sc_max_mva=max(CONFIG["grid_mva"]), rx_max=GRID_R / GRID_X)
    for _ in range(parallel):
        b = pp.create_bus(n, U_N / 1000)
        pp.create_transformer_from_parameters(
            n,
            a,
            b,
            kva / 1000,
            20,
            U_N / 1000,
            CONFIG["ur"] * 100,
            CONFIG["uk"] * 100,
            0,
            0,
            power_station_unit=False,
        )
        pp.create_line_from_parameters(
            n,
            b,
            d,
            CONFIG["main_m"] / 1000,
            CONFIG["copper_resistivity_cold_ohm_mm2_km"] / main["area"],
            CONFIG["cable_reactance_ohm_km"],
            0,
            main["iz"] / main["n"] / 1000,
            parallel=main["n"],
        )
    n.trafo["power_station_unit"] = False
    calc_sc(n, case="max", fault="3ph", lv_tol_percent=10)
    return n.res_bus_sc.at[d, "ikss_ka"]


def reference_check(active, kva, main):
    """Rebuild the balanced equivalent from raw data, then solve by Newton."""
    n = pp.create_empty_network()

    def bus():
        return pp.create_bus(n, U_N / 1000)

    def branch(a, b, z):
        zpu = z / (U_N / 1000) ** 2
        pp.create_impedance(n, a, b, zpu.real, zpu.imag, sn_mva=1)

    slack = bus()
    source = bus()
    pp.create_ext_grid(n, slack)
    grid_z = (U_N / 1000) ** 2 / min(CONFIG["grid_mva"])
    branch(slack, source, grid_z * np.exp(1j * acos(GRID_R)))
    groups = sorted({x.get("group", 0) for x in active})
    sections = []
    ends = [None] * len(active)
    trafo_z = (
        U_N**2
        / (1000 * kva)
        * CONFIG["uk"]
        * np.exp(1j * acos(CONFIG["ur"] / CONFIG["uk"]))
    )
    for group in groups:
        section = bus()
        sections.append(section)
        terminal = bus()
        branch(source, terminal, trafo_z)
        pp.create_line_from_parameters(
            n,
            terminal,
            section,
            main["length"] / 1000,
            CONFIG["copper_resistivity_hot_ohm_mm2_km"] / main["area"],
            CONFIG["cable_reactance_ohm_km"],
            0,
            main["iz"] / main["n"] / 1000,
            parallel=main["n"],
        )
        need = 0
        for j, line in enumerate(active):
            if line.get("group", 0) != group:
                continue
            end = bus()
            ends[j] = end
            pp.create_line_from_parameters(
                n,
                section,
                end,
                line["length"] / 1000,
                CONFIG["copper_resistivity_hot_ohm_mm2_km"] / line["area"],
                CONFIG["cable_reactance_ohm_km"],
                0,
                line["iz"] / line["n"] / 1000,
                parallel=line["n"],
            )
            pp.create_load(n, end, line["P"] / 1000, line["Q"] / 1000)
            need += line["Q"] - line["P"] * sqrt(1 / CONFIG["pf"] ** 2 - 1)
        pp.create_sgen(
            n,
            section,
            0,
            max(0, ceil(need / CONFIG["step_kvar"])) * CONFIG["step_kvar"] / 1000,
        )
    pp.runpp(n, numba=False, tolerance_mva=1e-10)
    voltages = n.res_bus.loc[sections + ends, "vm_pu"].to_numpy()
    amp = n.res_impedance.i_to_ka.to_numpy()[1:] * 1000
    loss = 1000 * (n.res_impedance.pl_mw.sum() + n.res_line.pl_mw.sum())
    direct, amps, kw = operating(active, kva, main, min(CONFIG["grid_mva"]), details=True)
    du = max(abs(voltages - direct))
    di = max(abs(amp - amps))
    dl = abs(kw - loss)
    if not (du < 1e-6 and di < 1e-3 and dl < 1e-4):
        raise ArithmeticError((du, di, dl))
    return dict(
        newton_end=min(voltages[len(sections) :]),
        error_u_pu=du,
        error_i_a=di,
        error_loss_kw=dl,
        newton_pct=max(amp) * SQRT3_U / (10 * kva),
        newton_loss_kw=loss,
    )


def clearing_time(current, setting, stage):
    """Illustrative total clearing time in seconds, no manufacturer curve."""
    ratio = np.asarray(current) / setting
    return np.where(
        ratio >= PROTECTION[stage + "_mult"],
        PROTECTION[stage + "_s"],
        PROTECTION["overload_s"] / ratio**2,
    )


def interlock_ok(q1, q2, qk):
    """At most two of Q1, Q2 and QK may be closed."""
    return not (q1 and q2 and qk)


def transfer_allowed(isolated, healthy, load_shed, q1, q2):
    return isolated and healthy and load_shed and q1 != q2

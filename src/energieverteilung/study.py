"""Operating studies and protection checks built on the planning model."""

from math import sqrt

import pandas as pd

from .model import (
    CONFIG,
    C_MIN_LV,
    OVERLOAD_RATIO,
    PROTECTION,
    U_N,
    cases,
    clearing_time,
    demand,
    fault,
    impedance,
    independent,
    main_cable,
    meets,
    operating,
    power,
    reference_check,
    transfer_allowed,
    zgrid,
    ztrafo,
)


OPERATING_COLUMNS = [
    "case",
    "p_kw",
    "kva",
    "accepted",
    "coupler_a",
    "max_main_a",
    "load_pct",
    "umin",
    "umax",
    "drop_pct",
    "min_end",
    "qc_kvar",
    "pf",
    "loss_kw",
    "balance_kva",
    "feed_ratio",
    "main_ratio",
    "newton_end",
    "error_u_pu",
    "error_i_a",
    "error_loss_kw",
    "newton_pct",
    "newton_loss_kw",
    "transfer_ok",
]


def mains(picks):
    """Main cable and protective settings for each transformer variant."""
    result = {}
    for name, kva in picks.items():
        main = main_cable(kva)
        main.update(
            pickup_a=PROTECTION["main_mult"] * main["ir"],
            break_ka=CONFIG["break_ka"],
            delay_s=PROTECTION["main_s"],
            time_10ka_s=float(clearing_time(10000, main["ir"], "main")),
        )
        result[name] = main
    return result


def main_rows(picks, mains):
    return [dict(variant=name, kva=picks[name], **main) for name, main in mains.items()]


def operating_rows(lines, picks, mains):
    rows = []
    for name, active in cases(lines).items():
        variant = name[0]
        kva = picks[variant]
        main = mains[variant]
        row = operating(active, kva, main, min(CONFIG["grid_mva"]))
        if name in {"B1a", "B1b", "Bfull"}:
            row["transfer_ok"] = transfer_allowed(
                isolated=True,
                healthy=True,
                load_shed=all(x["priority"] < 3 for x in active),
                q1=(name != "B1a"),
                q2=(name == "B1a"),
            )
            if not row["transfer_ok"] and name != "Bfull":
                raise ValueError("Unsafe transfer")
        row.update(reference_check(active, kva, main))
        assert abs(row["newton_end"] - row["min_end"]) < 1e-6
        rows.append(dict(case=name, kva=kva, accepted=meets(row, name.endswith("0")), **row))
    if not all(x["accepted"] for x in rows if x["case"] in {"A0", "B0", "B1a", "B1b"}):
        raise ArithmeticError("Operating limits")
    return pd.DataFrame(
        rows, columns=OPERATING_COLUMNS
    ).astype({"kva": float, "qc_kvar": float})


def sensitivity_rows(lines, picks, mains):
    rows = []
    for name, active in cases(lines).items():
        variant = name[0]
        kva = picks[variant]
        main = mains[variant]
        for spec in CONFIG["sensitivity"]:
            adjusted = demand(spec["ks_factor"])
            updated = []
            for x in active:
                s = power(
                    adjusted[(adjusted.priority == x["priority"]) & (adjusted.bus == x["bus"])]
                )
                updated.append(
                    dict(
                        x,
                        P=s.real * spec["demand_factor"],
                        Q=s.imag * spec["demand_factor"],
                        length=x["length"] * spec["length_factor"],
                    )
                )
            r = operating(updated, kva, main, spec["grid_mva"], spec["uk"])
            rows.append(
                dict(
                    case=name,
                    ks_factor=spec["ks_factor"],
                    demand_factor=spec["demand_factor"],
                    uk=spec["uk"],
                    grid=spec["grid_mva"],
                    length_factor=spec["length_factor"],
                    accepted=meets(r, name.endswith("0")),
                    **r,
                )
            )
    return rows


def fault_rows(df, picks, mains):
    rows = []
    for name, variant, parallel, bus in [
        ("A0", "A", 1, 0),
        ("B0-I", "B", 1, 1),
        ("B0-II", "B", 1, 2),
        ("B1", "B", 1, 0),
        ("BP", "B", 2, 0),
    ]:
        online = df[df.bus == bus] if bus else (df[df.priority <= 2] if name == "B1" else df)
        kva = picks[variant]
        main = mains[variant]
        f = fault(kva, main, online, parallel)
        check = independent(kva, main, parallel)
        if abs(check / f["grid_ka"] - 1) >= 0.01:
            raise ArithmeticError("Grid current discrepancy")
        rows.append(dict(case=name, check_ka=check, **f))
    if not all(x["rating_ok"] for x in rows if x["case"] != "BP"):
        raise ArithmeticError("Insufficient short-circuit rating")
    return rows


def feeder_rows(lines, picks, mains):
    for line in lines:
        # Conservative loop proxy: full PE, identical positive and zero source impedance.
        values = []
        for variant in picks:
            zs = zgrid(min(CONFIG["grid_mva"])) + ztrafo(picks[variant])
            zline = 2 * (impedance(mains[variant]) + impedance(line))
            values.append(C_MIN_LV * U_N / sqrt(3) / abs(zs + zline))
        # Compare an alternative gG fuse with the selected circuit breaker.
        fuse = next(rating for rating in PROTECTION["gg_ratings_a"] if rating >= line["ib"])
        line["gg_a"] = fuse
        line["gg_i2_a"] = fuse * PROTECTION["gg_mult"]
        line["i2_limit_a"] = OVERLOAD_RATIO * line["iz"]
        line["gg_overload_ok"] = fuse <= line["iz"] and line["gg_i2_a"] <= line["i2_limit_a"]
        line["min_a"] = min(values)
        line["pickup_a"] = PROTECTION["feeder_mult"] * line["ir"]
        line["pickup_ok"] = line["min_a"] >= PROTECTION["pickup_margin"] * line["pickup_a"]
        line["end_time_s"] = float(clearing_time(line["min_a"], line["ir"], "feeder"))
    if not all(x["pickup_ok"] and x["stress"] <= x["thermal"] for x in lines):
        raise ArithmeticError("Inadequate feeder protection")
    return lines


def protection_rows(lines, mains):
    chain = [
        ("feeder", next(x["ir"] for x in lines if x["bus"] == 2 and x["priority"] == 2)),
        ("coupler", PROTECTION["ir_coupler"]),
        ("main", mains["B"]["ir"]),
    ]
    return [
        dict(
            stage=k,
            ir_a=ir,
            pickup_a=PROTECTION[k + "_mult"] * ir,
            delay_s=PROTECTION[k + "_s"],
            time_10ka_s=float(clearing_time(10000, ir, k)),
        )
        for k, ir in chain
    ]

"""Formatted values from the result tables and checks of report statements."""

import json
import math
from pathlib import Path

from publish import num, table

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config" / "design.json").read_text(encoding="utf-8"))
REFERENCE = json.loads((ROOT / "data" / "referenzwerte.json").read_text(encoding="utf-8"))
PROTECTION = CONFIG["protection"]

_SUPERSCRIPT = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
_REVERSE_SUPERSCRIPT = str.maketrans("⁻⁰¹²³⁴⁵⁶⁷⁸⁹", "-0123456789")


def _truth(series):
    return series.astype(str).str.lower().isin(["true", "1"])


def _is_true(value):
    return str(value).lower() in ("true", "1")


def _factor(key):
    return max(float(item[key]) for item in CONFIG["sensitivity"])


def _sensitivity_row(sens, case, **conditions):
    rows = sens[sens.case == case]
    for column, value in conditions.items():
        rows = rows[rows[column] == value]
    if len(rows) != 1:
        raise ValueError(f"Expected one sensitivity row for {case} {conditions}, found {len(rows)}")
    return rows.iloc[0]


def _power_of_ten_above(value):
    exponent = math.floor(math.log10(value)) + 1
    if 10 ** exponent <= value:
        exponent += 1
    return f"10{str(exponent).translate(_SUPERSCRIPT)}"


def _parse_power(text):
    return 10.0 ** int(text[2:].translate(_REVERSE_SUPERSCRIPT))


def short(value):
    """Input values without trailing zeros, German separators."""
    text = f"{float(value):,.3f}".rstrip("0").rstrip(".")
    return text.translate(str.maketrans(".,", ",."))


def _sc_deviation(faults):
    return (faults.check_ka - faults.grid_ka).abs().max()


def values():
    """Return all report values formatted as text from the result tables."""
    loads = table("loads")
    ops = table("operations").set_index("case")
    trials = table("trials")
    mains = table("mains").set_index("variant")
    faults = table("faults").set_index("case")
    sens = table("sensitivity")
    feeders = table("feeders")
    rot = table("protection").set_index("stage")

    main_a = mains.loc["A"]
    main_b = mains.loc["B"]
    a0 = ops.loc["A0"]
    b0 = ops.loc["B0"]
    b1a = ops.loc["B1a"]
    b1b = ops.loc["B1b"]
    bfull = ops.loc["Bfull"]
    fault_a = faults.loc["A0"]
    fault_b = faults.loc[["B0-I", "B0-II", "B1"]].sort_values("total_ka").iloc[-1]

    ks_factor = _factor("ks_factor")
    demand_factor = _factor("demand_factor")
    ks_sens = _sensitivity_row(sens, "B1a", ks_factor=ks_factor)
    demand_sens = _sensitivity_row(sens, "B1a", demand_factor=demand_factor)
    a_ks_sens = _sensitivity_row(sens, "A0", ks_factor=ks_factor)
    b_ks_sens = _sensitivity_row(sens, "B0", ks_factor=ks_factor)

    kva_a = int(round(float(main_a.kva)))
    kva_b = int(round(float(main_b.kva)))
    a_small = max(r for r in CONFIG["transformers"] if r < kva_a)
    b_small = max(r for r in CONFIG["transformers"] if r < kva_b)
    trial_a_small = trials[(trials.case == "A0") & (trials.kva == a_small)].iloc[0]
    trial_b_small = trials[(trials.case == "B0") & (trials.kva == b_small)].iloc[0]
    trial_b1_small = trials[(trials.case == "B1a") & (trials.kva == b_small)].iloc[0]

    loss_ref = REFERENCE["transformer_losses"]["p0_max_w"]
    temperatures = sorted(
        int(key.split("_")[1].rstrip("c"))
        for key in REFERENCE["correction_factors"]
        if key.startswith("temperature_") and key.endswith("c")
    )
    bus_time_s = next(
        key[len("bus_") : -len("s_ka")]
        for key in CONFIG
        if key.startswith("bus_") and key.endswith("s_ka")
    )
    t10_column = next(
        column for column in rot.columns if column.startswith("time_") and column.endswith("ka_s")
    )
    t_test_ka = t10_column[len("time_") : -len("ka_s")]

    row_22 = feeders[(feeders.bus == 2) & (feeders.priority == 2)].iloc[0]
    row_13 = feeders[(feeders.bus == 1) & (feeders.priority == 3)].iloc[0]

    max_errors = {
        "u": ops.error_u_pu.max(),
        "i": ops.error_i_a.max(),
        "loss": ops.error_loss_kw.max(),
    }
    area_240 = min(CONFIG["main_areas_mm2"])
    total_p = loads.P.sum()
    p_b1 = b1a.p_kw

    return {
        "p_total": num(total_p, 1),
        "q_total": num(loads.Q.sum(), 1),
        "kva_a": num(kva_a, 0),
        "kva_b": num(kva_b, 0),
        "limit_normal": short(100 * CONFIG["normal"]),
        "limit_reserve": short(100 * CONFIG["reserve"]),
        "shed_kw": num(b0.p_kw - p_b1, 1),
        "p_b1": num(p_b1, 1),
        "share_b1": num(100 * p_b1 / b0.p_kw, 1),
        "load_a0": num(a0.load_pct, 1),
        "load_b0": num(b0.load_pct, 1),
        "load_b1": num(b1a.load_pct, 1),
        "load_bfull": num(bfull.load_pct, 1),
        "n_main_a": num(main_a.n, 0),
        "area_main_a": num(main_a.area, 0),
        "n_main_b": num(main_b.n, 0),
        "area_main_b": num(main_b.area, 0),
        "ik_a": num(fault_a.total_ka, 2),
        "ip_a": num(fault_a.peak_ka, 2),
        "ik_b": num(fault_b.total_ka, 2),
        "ip_b": num(fault_b.peak_ka, 2),
        "loss_a0": num(a0.loss_kw, 1),
        "loss_b0": num(b0.loss_kw, 1),
        "loss_b1": num(b1a.loss_kw, 1),
        "loss_bfull": num(bfull.loss_kw, 1),
        "p0_a": num(loss_ref[str(kva_a)] / 1000, 2),
        "p0_b": num(2 * loss_ref[str(kva_b)] / 1000, 2),
        "grid_min": num(min(CONFIG["grid_mva"]), 0),
        "grid_max": num(max(CONFIG["grid_mva"]), 0),
        "grid_rx": short(CONFIG["grid_r_ratio"]),
        "uk": short(100 * CONFIG["uk"]),
        "ur": short(100 * CONFIG["ur"]),
        "pf_target": short(CONFIG["pf"]),
        "step_kvar": num(CONFIG["step_kvar"], 0),
        "u_min": short(CONFIG["voltage_min"]),
        "u_max": short(CONFIG["voltage_max"]),
        "drop_limit": short(CONFIG["drop_limit_pct"]),
        "ambient": f"{temperatures[0]} °C",
        "ambient_hot": f"{temperatures[1]} °C",
        "temp_factor": short(CONFIG["temperature"]),
        "group_factor": short(CONFIG["group"]),
        "hot_factor": short(CONFIG["hot_factor"]),
        "group_tight": short(CONFIG["group_tight"]),
        "motor_factor": num(CONFIG["motor_factor"], 0),
        "motor_rx": short(CONFIG["motor_rx_ratio"]),
        "grading": short(PROTECTION["grading_s"]),
        "break_ka": short(CONFIG["break_ka"]),
        "peak_cfg": short(CONFIG["peak_ka"]),
        "bus_1s": short(CONFIG["bus_1s_ka"]),
        "bus_time_s": bus_time_s,
        "qc_a0": num(a0.qc_kvar, 0),
        "qc_b1": num(b1a.qc_kvar, 0),
        "pf_b1": num(b1a.pf, 3),
        "kva_a_small": num(a_small, 0),
        "load_a_small": num(trial_a_small.load_pct, 1),
        "kva_b_small": num(b_small, 0),
        "load_b_small": num(trial_b_small.load_pct, 1),
        "load_b_small_b1": num(trial_b1_small.load_pct, 1),
        "t_main": short(PROTECTION["main_s"] + PROTECTION["grading_s"]),
        "t_lv": short(PROTECTION["main_s"]),
        "stress_a": num(main_a.stress, 2),
        "thermal_a": num(main_a.thermal, 2),
        "area_240": num(area_240, 0),
        "thermal_240": num((CONFIG["k"] * area_240 / 1000) ** 2, 2),
        "req_a": num(main_a.required_n_065, 0),
        "req_b": num(main_b.required_n_065, 0),
        "iz_hot_22": num(row_22.iz_hot, 1),
        "ir_22": num(row_22.ir, 0),
        "iz_hot_13": num(row_13.iz_hot, 1),
        "ir_13": num(row_13.ir, 0),
        "qk_b1a": num(b1a.coupler_a, 1),
        "qk_b1b": num(b1b.coupler_a, 1),
        "ir_qk": num(rot.at["coupler", "ir_a"], 0),
        "factor_ks": short(ks_factor),
        "factor_demand": short(demand_factor),
        "ks_step_pct": num(round((ks_factor - 1) * 100), 0),
        "demand_step_pct": num(round((demand_factor - 1) * 100), 0),
        "ks_max": num(max(item["ks"] for item in CONFIG["loads"]), 0),
        "growth_ks": num(100 * (ks_sens.p_kw / b1a.p_kw - 1), 1),
        "load_ks": num(ks_sens.load_pct, 1),
        "load_growth": num(demand_sens.load_pct, 1),
        "feed_ks_a": num(100 * a_ks_sens.feed_ratio, 1),
        "feed_ks_b": num(100 * b_ks_sens.feed_ratio, 1),
        "load_ks_b0": num(b_ks_sens.load_pct, 1),
        "end_a0": num(a0.min_end, 3),
        "end_b0": num(b0.min_end, 3),
        "end_b1": num(b1a.min_end, 3),
        "end_bfull": num(bfull.min_end, 3),
        "end_bfull_5": num(bfull.min_end, 5),
        "t_test_ka": t_test_ka,
        "t10_feeder": num(rot.at["feeder", t10_column], 2),
        "t10_coupler": num(rot.at["coupler", t10_column], 2),
        "t10_main": num(rot.at["main", t10_column], 2),
        "ir_main_a": num(main_a.ir, 0),
        "pickup_a": short(main_a.pickup_a / 1000),
        "t10_main_a": num(main_a.time_10ka_s, 2),
        "sc_dev": _power_of_ten_above(_sc_deviation(faults)),
        "gg_22": num(row_22.gg_a, 0),
        "gg_i2_22": num(row_22.gg_i2_a, 0),
        "i2_lim_22": num(row_22.i2_limit_a, 1),
        "gg_13": num(row_13.gg_a, 0),
        "gg_i2_13": num(row_13.gg_i2_a, 0),
        "i2_lim_13": num(row_13.i2_limit_a, 1),
        "ls_i2_22": num(PROTECTION["i2_mult"] * row_22.ir, 0),
        "min_end_fault": num(feeders.min_a.min() / 1000, 2),
        "dev_u": _power_of_ten_above(max_errors["u"]),
        "dev_i": _power_of_ten_above(max_errors["i"]),
        "dev_loss": _power_of_ten_above(max_errors["loss"]),
    }


def check_statements():
    """Raise ValueError if a qualitative statement in the report no longer holds."""
    loads = table("loads")
    ops = table("operations").set_index("case")
    trials = table("trials")
    mains = table("mains").set_index("variant")
    faults = table("faults")
    sens = table("sensitivity")
    feeders = table("feeders")
    rot = table("protection").set_index("stage")
    normal = CONFIG["normal"]
    ks_factor = _factor("ks_factor")
    demand_factor = _factor("demand_factor")

    def fail(message):
        raise ValueError("Statement no longer holds: " + message)

    def keys(frame, mask):
        selected = frame.loc[mask]
        return set(zip(selected.bus.astype(int), selected.priority.astype(int)))

    def sens_row(case, **conditions):
        return _sensitivity_row(sens, case, **conditions)

    accepted = _truth(trials.accepted)
    a_kva = float(ops.at["A0", "kva"])
    a_acc = trials[(trials.case == "A0") & accepted]
    if a_acc.empty or float(a_acc.kva.min()) != a_kva:
        fail("the smallest accepted rating in A is not the selected transformer")
    a_small = max(r for r in CONFIG["transformers"] if r < a_kva)
    a_rejected = trials[(trials.case == "A0") & (trials.kva == a_small)]
    if a_rejected.empty or _is_true(a_rejected.iloc[0].accepted):
        fail(f"the next smaller A trial ({a_small} kVA) is not rejected")
    if not a_rejected.iloc[0].load_pct > 100 * normal:
        fail("the next smaller A trial does not exceed the normal planning limit")

    b_kva = float(ops.at["B0", "kva"])
    b_acc = trials[(trials.case == "B0") & accepted]
    if b_acc.empty or float(b_acc.kva.min()) != b_kva:
        fail("the smallest accepted rating in B is not the selected transformer")
    b_small = max(r for r in CONFIG["transformers"] if r < b_kva)
    b_rejected = trials[(trials.case == "B0") & (trials.kva == b_small)]
    if b_rejected.empty or _is_true(b_rejected.iloc[0].accepted):
        fail(f"the next smaller B trial ({b_small} kVA) is not rejected")

    for case in ("A0", "B0", "B1a", "B1b"):
        if not _is_true(ops.at[case, "accepted"]):
            fail(f"case {case} is not accepted")
    if _is_true(ops.at["Bfull", "accepted"]):
        fail("case Bfull is accepted")

    for case in ("B1a", "B1b"):
        if not ops.at[case, "coupler_a"] < PROTECTION["ir_coupler"]:
            fail(f"coupler current in {case} reaches its rating")

    if not _is_true(sens_row("B1a", ks_factor=ks_factor).accepted):
        fail("ks sensitivity in B1a is rejected")
    demand = sens_row("B1a", demand_factor=demand_factor)
    if _is_true(demand.accepted) or not demand.load_pct > 100:
        fail("10 % load increase in B1a does not exceed 100 %")
    for case in ("A0", "B0"):
        if not sens_row(case, ks_factor=ks_factor).feed_ratio > 1:
            fail(f"ks sensitivity in {case} does not exceed the feeder setting")
    if not sens_row("B0", ks_factor=ks_factor).load_pct > 100 * normal:
        fail("ks sensitivity in B0 does not exceed the normal planning limit")

    rejected_gg = ~_truth(feeders.gg_overload_ok)
    if keys(feeders, rejected_gg) != {(2, 2), (1, 3)}:
        fail("gG overload rejection set changed")
    if not (feeders.loc[rejected_gg].gg_i2_a > feeders.loc[rejected_gg].i2_limit_a).all():
        fail("a rejected gG fuse does not exceed its I2 limit")
    if not (PROTECTION["i2_mult"] * feeders.ir <= feeders.i2_limit_a).all():
        fail("a circuit breaker I2 exceeds its limit on some feeder")
    if keys(feeders, ~_truth(feeders.ir_group_ok)) != {(2, 2), (1, 3)}:
        fail("feeder grouping rejection set changed")
    if keys(feeders, feeders.iz_hot < feeders.ir) != {(2, 2), (1, 3)}:
        fail("hot ampacity shortfall set changed")
    if not _truth(feeders.pickup_ok).all():
        fail("a feeder pickup is not valid")

    main_a = mains.loc["A"]
    if float(main_a.area) != float(max(CONFIG["main_areas_mm2"])):
        fail("main A area is not the selected main area")
    if not main_a.stress > (CONFIG["k"] * min(CONFIG["main_areas_mm2"]) / 1000) ** 2:
        fail("main A stress does not exceed the 240 mm² thermal limit")

    if not _truth(faults.rating_ok).all():
        fail("a fault case fails the switchgear rating check")
    if not (faults.total_ka < CONFIG["break_ka"]).all():
        fail("a fault current reaches the breaking capacity")
    if not (faults.peak_ka < CONFIG["peak_ka"]).all():
        fail("a peak current reaches the peak withstand rating")

    vals = values()
    for column, key in (
        ("error_u_pu", "dev_u"),
        ("error_i_a", "dev_i"),
        ("error_loss_kw", "dev_loss"),
    ):
        bound = _parse_power(vals[key])
        if not (ops[column] < bound).all():
            fail(f"Newton deviation {column} is not below {vals[key]}")

    if not _sc_deviation(faults) < _parse_power(vals["sc_dev"]):
        fail("short-circuit check deviates more than stated")

    if len(loads) != 10:
        fail("the number of consumer groups is not ten")

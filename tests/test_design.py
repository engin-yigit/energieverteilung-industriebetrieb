from pypdf import PdfReader
from pathlib import Path
from math import ceil, nextafter, sqrt
import json
import unittest
from itertools import product

import pandas as pd

from src.energieverteilung.model import (
    CONFIG,
    OVERLOAD_RATIO,
    PROTECTION,
    ROOT,
    TABLE,
    cable,
    cable_ok,
    cables,
    cases,
    clearing_time,
    demand,
    fault,
    feeder_design,
    independent,
    interlock_ok,
    kappa,
    main_cable,
    main_clearance,
    meets,
    operating,
    overload_ok,
    prospective,
    reference_check,
    select,
    transfer_allowed,
)


def base_row(**overrides):
    row = dict(
        load_pct=100 * CONFIG["normal"],
        umin=CONFIG["voltage_min"],
        umax=CONFIG["voltage_max"],
        min_end=CONFIG["voltage_min"],
        drop_pct=CONFIG["drop_limit_pct"],
        pf=CONFIG["min_pf"],
        coupler_a=PROTECTION["ir_coupler"],
        feed_ratio=1,
        main_ratio=1,
    )
    row.update(overrides)
    return row


class Design(unittest.TestCase):
    def test_choice(self):
        self.assertEqual(select(cables(demand()))[0], {"A": 1600, "B": 800})

    def test_failures(self):
        with self.assertRaises(ValueError):
            cable(400, 20000, 0.9, 50)
        self.assertFalse(meets(base_row(load_pct=100 * CONFIG["normal"] + 0.01), True))

    def test_meets_boundaries(self):
        self.assertTrue(meets(base_row(), True))
        self.assertFalse(meets(base_row(load_pct=100 * CONFIG["normal"] + 0.01), True))

        reserve = base_row(load_pct=100 * CONFIG["reserve"])
        self.assertTrue(meets(reserve, False))
        self.assertFalse(
            meets(base_row(load_pct=100 * CONFIG["reserve"] + 0.01), False)
        )

        for key in ("umin", "min_end"):
            self.assertTrue(meets(base_row(**{key: CONFIG["voltage_min"]}), True))
            self.assertFalse(
                meets(base_row(**{key: CONFIG["voltage_min"] - 0.0001}), True)
            )

        self.assertTrue(meets(base_row(umax=CONFIG["voltage_max"]), True))
        self.assertFalse(meets(base_row(umax=CONFIG["voltage_max"] + 0.0001), True))

        self.assertTrue(meets(base_row(drop_pct=CONFIG["drop_limit_pct"]), True))
        self.assertFalse(
            meets(base_row(drop_pct=CONFIG["drop_limit_pct"] + 0.01), True)
        )

        self.assertTrue(meets(base_row(pf=CONFIG["min_pf"]), True))
        self.assertFalse(meets(base_row(pf=CONFIG["min_pf"] - 0.0001), True))

        self.assertTrue(
            meets(base_row(coupler_a=PROTECTION["ir_coupler"]), True)
        )
        self.assertFalse(
            meets(base_row(coupler_a=PROTECTION["ir_coupler"] + 0.01), True)
        )

        for key in ("feed_ratio", "main_ratio"):
            self.assertTrue(meets(base_row(**{key: 1}), True))
            self.assertFalse(meets(base_row(**{key: 1.0001}), True))

    def test_cable_boundaries(self):
        area = CONFIG["feeder_areas_mm2"][0]
        time_s = PROTECTION["feeder_s"]
        thermal = (CONFIG["k"] * area / 1000) ** 2
        ik = nextafter(sqrt(thermal / time_s), 0)
        line = cable(100, 1, 0.9, ik, [area])
        self.assertAlmostEqual(line["stress"], thermal)
        self.assertLessEqual(line["stress"], line["thermal"])
        with self.assertRaises(ValueError):
            cable(100, 1, 0.9, ik * sqrt(1.001), [area])

        iz = CONFIG["ampacity"][str(area)] * CONFIG["temperature"] * CONFIG["group"]
        self.assertTrue(cable_ok(iz, iz, 0, 0, 0))
        self.assertFalse(cable_ok(iz * 1.0001, iz, 0, 0, 0))

        setting = 1000.0
        limit_iz = PROTECTION["i2_mult"] * setting / OVERLOAD_RATIO
        self.assertTrue(overload_ok(setting, limit_iz))
        self.assertFalse(overload_ok(setting, limit_iz * 0.999))

        self.assertTrue(cable_ok(1000, 2000, CONFIG["drop_limit_pct"], 1, 1))
        self.assertFalse(
            cable_ok(1000, 2000, CONFIG["drop_limit_pct"] + 0.01, 1, 1)
        )
        self.assertTrue(cable_ok(1000, 2000, 0, 1, 1))
        self.assertFalse(cable_ok(1000, 2000, 0, 1.001, 1))

    def test_select_rejects_next_smaller(self):
        trials = pd.read_csv(TABLE / "trials.csv")
        for case, kva in (("A0", 1250), ("B0", 630)):
            row = trials.query("case == @case and kva == @kva").iloc[0]
            self.assertFalse(bool(row.accepted))
            self.assertGreater(row.load_pct, 100 * CONFIG["normal"])
            self.assertTrue(meets(dict(row.to_dict(), load_pct=0), case.endswith("0")))

    def test_main_thermal_rating(self):
        ik = prospective(1600)
        stress = ik**2 * main_clearance()
        self.assertAlmostEqual(main_clearance(), PROTECTION["main_s"] + PROTECTION["grading_s"])
        self.assertGreater(stress, (CONFIG["k"] * 240 / 1000) ** 2)
        self.assertLessEqual(stress, (CONFIG["k"] * 300 / 1000) ** 2)
        with self.assertRaises(ValueError):
            cable(
                1600 * 1000 / (sqrt(3) * CONFIG["voltage"]),
                CONFIG["main_m"],
                CONFIG["main_cos_phi"],
                ik,
                [240],
                True,
            )
        line = cable(
            1600 * 1000 / (sqrt(3) * CONFIG["voltage"]),
            CONFIG["main_m"],
            CONFIG["main_cos_phi"],
            ik,
            [300],
            True,
        )
        self.assertEqual(line["area"], 300)
        self.assertLessEqual(line["stress"], line["thermal"])

    def test_feeder_design_voltage(self):
        self.assertAlmostEqual(
            feeder_design(),
            CONFIG["voltage_min"] * (1 - CONFIG["drop_limit_pct"] / 100),
        )
        self.assertNotIn("feeder_design_pu", CONFIG)

    def test_motor_peak_factor(self):
        factor = kappa(CONFIG["motor_rx_ratio"])
        self.assertGreaterEqual(factor, 1.29)
        self.assertLessEqual(factor, 1.31)

    def test_voltage_and_priority(self):
        s = pd.read_csv(TABLE / "operations.csv").set_index("case")
        self.assertFalse(s.at["Bfull", "accepted"])
        self.assertLess(s.at["B1a", "p_kw"], s.at["B0", "p_kw"])
        self.assertAlmostEqual(s.at["B1a", "p_kw"], demand().query("priority < 3").P.sum())
        self.assertAlmostEqual(s.at["B1a", "p_kw"], s.at["B1b", "p_kw"])
        self.assertLess(s.balance_kva.max(), 1e-6)

    def test_thermal(self):
        for line in cables(demand()):
            self.assertLessEqual(line["ib"], line["ir"])
            self.assertLessEqual(line["ir"], line["iz"])
            self.assertLessEqual(line["stress"], line["thermal"])

    def test_fault(self):
        for k in [800, 1600]:
            line = main_cable(k)
            self.assertAlmostEqual(
                fault(k, line, demand())["grid_ka"], independent(k, line), places=6
            )

    def test_end_voltage_and_transfer(self):
        rows = pd.read_csv(TABLE / "operations.csv").set_index("case")
        for label in ("A0", "B0", "B1a", "B1b"):
            r = rows.loc[label].to_dict()
            self.assertAlmostEqual(r["newton_end"], r["min_end"], places=6)
            self.assertFalse(meets(dict(r, min_end=0.94999), label.endswith("0")))
        self.assertTrue(all(x["priority"] < 3 for x in cases(cables(demand()))["B1a"]))

    def test_single_conductor_thermal(self):
        for name, time_s in (
            ("feeders", PROTECTION["feeder_s"]),
            ("mains", main_clearance()),
        ):
            table = pd.read_csv(TABLE / f"{name}.csv")
            for _, row in table.iterrows():
                self.assertAlmostEqual(row["thermal"], (CONFIG["k"] * row["area"] / 1000) ** 2, places=6)
                self.assertAlmostEqual(row["stress"], row["fault_ka"] ** 2 * row["time_s"])
                self.assertAlmostEqual(row["time_s"], time_s)
                self.assertLessEqual(row["stress"], row["thermal"])
            self.assertTrue((table.groupby("area")["thermal"].nunique() == 1).all())

    def test_grouping_factor_065(self):
        self.assertEqual(CONFIG["group_tight"], 0.65)
        for name in ("feeders", "mains"):
            table = pd.read_csv(TABLE / f"{name}.csv")
            for _, row in table.iterrows():
                self.assertAlmostEqual(
                    row["iz_group_065"],
                    row["iz"] * CONFIG["group_tight"] / CONFIG["group"],
                    places=6,
                )
                self.assertEqual(
                    int(row["required_n_065"]),
                    ceil(row["ir"] / (row["iz_group_065"] / row["n"])),
                )
                self.assertEqual(bool(row["ir_group_ok"]), row["ir"] <= row["iz_group_065"])
        mains = pd.read_csv(TABLE / "mains.csv").set_index("variant")
        self.assertFalse(mains.at["A", "ir_group_ok"])
        self.assertFalse(mains.at["B", "ir_group_ok"])

    def test_transfer_permission(self):
        for isolated, healthy, load_shed, q1, q2 in product([False, True], repeat=5):
            expected = isolated and healthy and load_shed and q1 != q2
            self.assertEqual(
                transfer_allowed(isolated, healthy, load_shed, q1, q2), expected
            )
        for q1, q2, qk in product([False, True], repeat=3):
            self.assertEqual(interlock_ok(q1, q2, qk), not (q1 and q2 and qk))
        self.assertTrue(transfer_allowed(True, True, True, True, False))
        self.assertFalse(transfer_allowed(False, True, True, True, False))
        self.assertFalse(transfer_allowed(True, False, True, True, False))
        self.assertFalse(transfer_allowed(True, True, False, True, False))
        self.assertFalse(transfer_allowed(True, True, True, True, True))

    def test_coupling_currents(self):
        rows = pd.read_csv(TABLE / "operations.csv").set_index("case")
        self.assertEqual(rows.at["A0", "coupler_a"], 0)
        self.assertEqual(rows.at["B0", "coupler_a"], 0)
        self.assertGreater(rows.at["B1b", "coupler_a"], rows.at["B1a", "coupler_a"])
        self.assertGreater(rows.at["Bfull", "coupler_a"], rows.at["B1b", "coupler_a"])
        for label in ("B1a", "B1b", "Bfull"):
            self.assertLessEqual(rows.at[label, "coupler_a"], PROTECTION["ir_coupler"])
        self.assertTrue(meets(rows.loc["B1a"].to_dict(), False))
        self.assertTrue(meets(rows.loc["B1b"].to_dict(), False))
        self.assertFalse(meets(rows.loc["Bfull"].to_dict(), False))

    def test_demand_scaling(self):
        base = demand()
        low = demand(0.9)
        high = demand(1.1)
        expected_high = sum(
            x["count"] * x["rated_kw"] / x["efficiency"] * x["ku"] * min(1, x["ks"] * 1.1)
            for x in CONFIG["loads"]
        )
        self.assertAlmostEqual(low.P.sum(), 0.9 * base.P.sum(), places=6)
        self.assertAlmostEqual(high.P.sum(), expected_high, places=6)
        for i, row in base.iterrows():
            self.assertAlmostEqual(low.P[i] / row.P, 0.9, places=9)
            self.assertAlmostEqual(low.Q[i] / row.Q, 0.9, places=9)
            self.assertAlmostEqual(high.P[i] / row.P, min(1, row.ks * 1.1) / row.ks, places=9)

    def test_protection_table(self):
        table = pd.read_csv(TABLE / "protection.csv").set_index("stage")
        self.assertEqual(list(table.index), ["feeder", "coupler", "main"])
        expected = {
            "feeder": (630, 3150, 0.08, 5),
            "coupler": (1250, 5000, 0.2, 4),
            "main": (1250, 7500, 0.35, 6),
        }
        for stage, (ir, pickup, delay, mult) in expected.items():
            self.assertAlmostEqual(table.at[stage, "ir_a"], ir)
            self.assertAlmostEqual(table.at[stage, "pickup_a"], pickup)
            self.assertAlmostEqual(table.at[stage, "delay_s"], delay)
            self.assertAlmostEqual(table.at[stage, "time_10ka_s"], delay)
            self.assertAlmostEqual(table.at[stage, "pickup_a"], PROTECTION[f"{stage}_mult"] * ir)
            self.assertAlmostEqual(float(clearing_time(10000, ir, stage)), delay)
        self.assertLess(table.at["feeder", "delay_s"], table.at["coupler", "delay_s"])
        self.assertLess(table.at["coupler", "delay_s"], table.at["main", "delay_s"])
        self.assertLess(table.at["feeder", "pickup_a"], table.at["coupler", "pickup_a"])
        self.assertLess(table.at["coupler", "pickup_a"], table.at["main", "pickup_a"])
        main = pd.read_csv(TABLE / "mains.csv").set_index("variant")
        self.assertEqual(main.at["A", "pickup_a"], 15000)
        self.assertEqual(main.at["B", "pickup_a"], 7500)
        self.assertEqual(main.at["A", "time_10ka_s"], 0.75)
        self.assertEqual(main.at["B", "time_10ka_s"], 0.35)
        self.assertTrue((main.break_ka >= pd.read_csv(TABLE / "faults.csv").total_ka.max()).all())
        feeders = pd.read_csv(TABLE / "feeders.csv")
        self.assertAlmostEqual(
            table.at["feeder", "ir_a"],
            feeders.query("bus == 2 and priority == 2").ir.iloc[0],
        )
        self.assertTrue(feeders.pickup_ok.all())
        self.assertTrue((feeders.min_a >= PROTECTION["pickup_margin"] * feeders.pickup_a).all())

    def test_fault_table(self):
        table = pd.read_csv(TABLE / "faults.csv").set_index("case")
        for _, row in table.iterrows():
            self.assertAlmostEqual(row["check_ka"] / row["grid_ka"], 1, delta=0.01)
            self.assertAlmostEqual(row["total_ka"], row["grid_ka"] + row["motor_ka"])
            self.assertGreater(row["peak_ka"], row["total_ka"])
            self.assertTrue(row["rating_ok"])
            self.assertEqual(
                bool(row["rating_ok"]),
                row["grid_ka"] + row["motor_ka"] <= CONFIG["break_ka"]
                and row["peak_ka"] <= CONFIG["peak_ka"]
                and (row["grid_ka"] + row["motor_ka"]) ** 2 * PROTECTION["main_s"] <= CONFIG["bus_1s_ka"] ** 2,
            )

    def test_operating_table(self):
        table = pd.read_csv(TABLE / "operations.csv").set_index("case")
        df = demand()
        lines = cases(cables(df))
        for label in ("A0", "B0", "B1a", "B1b", "Bfull"):
            kva = 1600 if label == "A0" else 800
            row = operating(lines[label], kva, main_cable(kva), min(CONFIG["grid_mva"]))
            saved = table.loc[label]
            for key in (
                "p_kw",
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
                "feed_ratio",
                "main_ratio",
            ):
                self.assertAlmostEqual(row[key], saved[key], places=6)
            self.assertLess(row["balance_kva"], 1e-6)
            self.assertEqual(meets(row, label.endswith("0")), bool(saved["accepted"]))
            self.assertAlmostEqual(saved["newton_end"], saved["min_end"], places=6)
            self.assertAlmostEqual(saved["newton_pct"], saved["load_pct"], places=6)
            self.assertAlmostEqual(saved["newton_loss_kw"], saved["loss_kw"], places=6)
            self.assertLess(saved["error_u_pu"], 1e-6)
            self.assertLess(saved["error_i_a"], 1e-3)
            self.assertLess(saved["error_loss_kw"], 1e-4)
        self.assertFalse(bool(table.at["Bfull", "accepted"]))
        self.assertGreater(table.at["Bfull", "main_ratio"], 1)

    def test_newton_reference(self):
        df = demand()
        lines = cases(cables(df))
        for label, kva in (("A0", 1600), ("B1a", 800)):
            main = main_cable(kva)
            reference = reference_check(lines[label], kva, main)
            row = operating(lines[label], kva, main, min(CONFIG["grid_mva"]))
            self.assertAlmostEqual(reference["newton_end"], row["min_end"], places=6)
            self.assertAlmostEqual(reference["newton_pct"], row["load_pct"], places=6)
            self.assertAlmostEqual(reference["newton_loss_kw"], row["loss_kw"], places=3)
            self.assertLess(reference["error_u_pu"], 1e-6)
            self.assertLess(reference["error_i_a"], 1e-3)
            self.assertLess(reference["error_loss_kw"], 1e-4)

    def test_sensitivity_regression(self):
        table = pd.read_csv(TABLE / "sensitivity.csv")
        for case, group in table.groupby("case"):
            base = pd.read_csv(TABLE / "operations.csv").set_index("case").loc[case]
            high = group.query("ks_factor == 1.1").iloc[0]
            low = group.query("ks_factor == 0.9").iloc[0]
            growth = group.query("demand_factor == 1.1").iloc[0]
            self.assertGreater(high.p_kw, base.p_kw)
            self.assertLess(low.p_kw, base.p_kw)
            self.assertAlmostEqual(low.p_kw, 0.9 * base.p_kw, places=6)
            self.assertAlmostEqual(growth.p_kw, 1.1 * base.p_kw, places=6)
            self.assertGreaterEqual(high.qc_kvar, base.qc_kvar)
            self.assertGreaterEqual(growth.qc_kvar, high.qc_kvar)
        for _, row in table.iterrows():
            self.assertEqual(
                bool(row["accepted"]),
                meets(row.to_dict(), str(row["case"]).endswith("0")),
            )
        self.assertFalse(bool(table.query("case == 'A0' and ks_factor == 1.1").accepted.iloc[0]))
        self.assertFalse(bool(table.query("case == 'B0' and ks_factor == 1.1").accepted.iloc[0]))
        self.assertTrue(bool(table.query("case == 'B1a' and ks_factor == 1.1").accepted.iloc[0]))
        self.assertFalse(
            bool(table.query("case == 'B1a' and demand_factor == 1.1").accepted.iloc[0])
        )
        self.assertFalse(
            bool(table.query("case == 'B1b' and demand_factor == 1.1").accepted.iloc[0])
        )
        self.assertFalse(table.query("case == 'Bfull'").accepted.any())

    def test_fuse_alternative(self):
        rows = pd.read_csv(TABLE / "feeders.csv")
        rejected = rows[~rows.gg_overload_ok]
        self.assertIn((2, 2), list(zip(rejected.bus, rejected.priority)))
        self.assertTrue((rejected.gg_i2_a > rejected.i2_limit_a).all())
        self.assertTrue((rows.gg_a >= rows.ib).all())
        self.assertTrue((PROTECTION["i2_mult"] * rows.ir <= rows.i2_limit_a).all())
        row = rejected.query("bus == 2 and priority == 2").iloc[0]
        self.assertAlmostEqual(row["gg_i2_a"], row["gg_a"] * PROTECTION["gg_mult"])
        self.assertAlmostEqual(row["i2_limit_a"], OVERLOAD_RATIO * row["iz"])

    def test_published_results(self):
        import sys

        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        import report_values

        reports = list(Path("results/reports").glob("*_DE.pdf"))
        self.assertEqual(len(reports), 2)
        report_values.check_statements()
        values = report_values.values()
        short = next(p for p in reports if "Kurzfassung" in p.name)
        full = next(p for p in reports if "Bericht" in p.name)
        short_text = " ".join(
            " ".join(page.extract_text() or "" for page in PdfReader(short).pages).split()
        )
        full_text = " ".join(
            " ".join(page.extract_text() or "" for page in PdfReader(full).pages).split()
        )
        for key in ("load_a0", "load_b0", "load_b1", "load_bfull", "p_b1", "shed_kw"):
            self.assertIn(values[key], short_text)
        for text in ("Tabelle 1:", "Abbildung 1:", "Quellen"):
            self.assertIn(text, full_text)

        rows = pd.read_csv(TABLE / "operations.csv").set_index("case")
        for name in ("B1a", "B1b"):
            self.assertEqual(str(rows.at[name, "transfer_ok"]), "True")
        self.assertEqual(str(rows.at["Bfull", "transfer_ok"]), "False")

    def test_reference_values(self):
        ref = json.loads((ROOT / "data" / "referenzwerte.json").read_text(encoding="utf-8"))

        self.assertEqual(CONFIG["ampacity"], ref["cable_ampacity"]["ampacity_a"])

        correction = ref["correction_factors"]
        self.assertEqual(CONFIG["temperature"], correction["temperature_35c"])
        self.assertEqual(CONFIG["hot_factor"], correction["temperature_40c"])
        self.assertEqual(CONFIG["group"], correction["grouping_2_circuits"])
        self.assertEqual(CONFIG["group_tight"], correction["grouping_4_circuits"])

        short_circuit = ref["short_circuit_k"]
        self.assertEqual(CONFIG["k"], short_circuit["k_cu_pvc_le_300"])
        self.assertLessEqual(max(CONFIG["main_areas_mm2"]), 300)

        self.assertEqual(PROTECTION["gg_mult"], ref["fuse_gg"]["i2_factor_above_63a"])
        self.assertEqual(CONFIG["uk"], ref["transformer_uk"]["uk_cast_resin"])

        resistivity = ref["conductor_resistivity"]
        self.assertEqual(CONFIG["cable_reactance_ohm_km"], resistivity["reactance_ohm_per_km"])
        self.assertLessEqual(CONFIG["copper_resistivity_cold_ohm_mm2_km"], resistivity["cu_20c"])
        self.assertGreaterEqual(CONFIG["copper_resistivity_hot_ohm_mm2_km"], resistivity["cu_pvc_70c"])

        motor = ref["motor_contribution"]
        self.assertEqual(CONFIG["motor_rx_ratio"], motor["rx_ratio"])
        self.assertEqual(CONFIG["motor_factor"], motor["locked_rotor_factor"])

        for kva, pk in ref["transformer_losses"]["pk_max_w"].items():
            self.assertGreaterEqual(CONFIG["ur"] * int(kva) * 1000, pk)

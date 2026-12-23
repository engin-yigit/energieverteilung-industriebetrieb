"""Recalculate the design from the versioned assumptions."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import pandas as pd
from energieverteilung.model import ROOT, TABLE, cables, demand, select
from energieverteilung.study import (
    fault_rows,
    feeder_rows,
    main_rows,
    mains,
    operating_rows,
    protection_rows,
    sensitivity_rows,
)


def save(name, rows):
    pd.DataFrame(rows).to_csv(TABLE / (name + ".csv"), index=False)


def run():
    TABLE.mkdir(parents=True, exist_ok=True)
    df = demand()
    save("loads", df)
    lines = cables(df)
    picks, trials = select(lines)
    save("trials", trials)
    main_cables = mains(picks)
    save("mains", main_rows(picks, main_cables))
    save("operations", operating_rows(lines, picks, main_cables))
    save("faults", fault_rows(df, picks, main_cables))
    save("sensitivity", sensitivity_rows(lines, picks, main_cables))
    save("feeders", feeder_rows(lines, picks, main_cables))
    save("protection", protection_rows(lines, main_cables))


if __name__ == "__main__":
    run()
    import subprocess

    subprocess.run([sys.executable, str(ROOT / "scripts/presentation.py")], check=True)

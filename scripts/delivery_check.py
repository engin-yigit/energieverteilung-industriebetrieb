"""Static checks shared by the engineering delivery and the publication step."""

import hashlib
import json
from pathlib import Path
import re
import sys
from pypdf import PdfReader
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "results" / "delivery.json"
PRIVATE = re.compile(
    r"/home/|/Users/|[A-Z]:\\Users\\|@users\.noreply|github_pat_|ghp_|[\w.+-]+@[\w-]+\.[\w.-]+", re.I
)

README_PHRASES = [
    'Beide Varianten versorgen die Spitzenlast von {p_total} kW im Normalbetrieb innerhalb der Planungsgrenzen.',
    'Mit einem Transformator (A, {kva_a} kVA) steht der Betrieb bei dessen Ausfall still.',
    'Mit zwei Transformatoren (B, je {kva_b} kVA) und offener Kupplung übernimmt der verbleibende Transformator nach Abwurf der Lastklasse K3 **{p_b1} kW**, das sind {share_b1} % der Spitzenlast, bei **{load_b1} %** Auslastung.',
    'Ohne Lastabwurf läge die Auslastung bei {load_bfull} %.',
    '| Kennwert | A: 1 × {kva_a} kVA | B: 2 × {kva_b} kVA |',
    '| Transformatorauslastung im Normalbetrieb | {load_a0} % | {load_b0} % |',
    '| Versorgung nach Transformatorausfall | keine | K1 + K2: {p_b1} kW, {load_b1} % |',
    '| Hauptleitung je Transformator (Cu) | {n_main_a} × {area_main_a} mm² | {n_main_b} × {area_main_b} mm² |',
    '| Größter Kurzschlussstrom Ik″ / ip an der Hauptverteilung | {ik_a} / {ip_a} kA | {ik_b} / {ip_b} kA |',
    '| Verluste im Spitzenlastfall | {loss_a0} kW | {loss_b0} kW |',
    '| Leerlaufverluste (Höchstwerte EU 548/2014) | {p0_a} kW | {p0_b} kW |',
    '*Die goldfarbenen Linien markieren die Planungsgrenzen von {limit_normal} % im Normalbetrieb und {limit_reserve} % nach einem Transformatorausfall.*',
    'Lastermittlung mit Ausnutzungs- und Gleichzeitigkeitsfaktoren und geregelter Kompensation auf cos φ {pf_target}.',
    'Auswahl der kleinsten Transformatorleistung, die im Normalbetrieb höchstens {limit_normal} % und nach einem Ausfall höchstens {limit_reserve} % Auslastung erreicht und die Spannungsgrenzen einhält.',
    '| A, Normalbetrieb | {load_a0} % | {end_a0} pu | {loss_a0} kW |',
    '| B, Normalbetrieb | {load_b0} % | {end_b0} pu | {loss_b0} kW |',
    '| B, ein Transformator nach Lastabwurf | {load_b1} % | {end_b1} pu | {loss_b1} kW |',
    '| B, ein Transformator ohne Lastabwurf | {load_bfull} % | {end_bfull} pu | {loss_bfull} kW |',
    'Bei A überschreitet ein {kva_a_small}-kVA-Transformator mit {load_a_small} % die Grenze von {limit_normal} %.',
    'Bei B führt {kva_b_small} kVA im Normalbetrieb zu {load_b_small} % und nach dem Ausfall zu {load_b_small_b1} %.',
    'Die Kupplung führt je nach Transferrichtung {qk_b1a} oder {qk_b1b} A und bleibt unter ihrer Einstellung von {ir_qk} A.',
    'Weil kₛ höchstens {ks_max} werden kann, wachsen K1 und K2 bei {ks_step_pct} % höherer Gleichzeitigkeit nur um {growth_ks} %;',
    'die Auslastung erreicht {load_ks} %.',
    'Bei {demand_step_pct} % mehr Leistung übersteigt der Transformatorstrom mit **{load_growth} %** den Nennwert.',
    'Schon im Normalbetrieb überschreiten bei höherer Gleichzeitigkeit einzelne Abgänge ihren Einstellstrom (A {feed_ks_a} %, B {feed_ks_b} %).',
    'Einen Fehler auf der Hauptleitung zwischen Transformator und Einspeiseschalter schaltet der Mittelspannungsschutz nach {t_main} s ab.',
    'In A ergibt das {stress_a} kA²s;',
    'deshalb sind {n_main_a} × {area_main_a} mm² nötig, {area_240} mm² reichen thermisch nicht.',
    'B kommt mit {n_main_b} × {area_main_b} mm² je Transformator aus.',
    'Bei vier gebündelten Stromkreisen (Faktor {group_tight}) wären in A {req_a} und in B {req_b} Parallelleiter nötig;',
    'bei {ambient_hot} reichen die Abgänge II / K2 und I / K3 nicht mehr aus.',
    'An der Hauptverteilung erreicht A {ik_a} kA Anfangs-Kurzschlusswechselstrom und {ip_a} kA Stoßkurzschlussstrom, B im ungünstigsten Betriebsfall {ik_b} kA und {ip_b} kA.',
    'Die vorgewählten Schaltgeräte mit {break_ka} kA Ausschaltvermögen und {peak_cfg} kA Stoßstrom reichen in beiden Varianten.',
    'die Abweichungen liegen unter {dev_u} pu, {dev_i} A und {dev_loss} kW.',
    '- Der Netzanteil des Kurzschlussstroms stimmt mit pandapower `calc_sc` auf weniger als {sc_dev} kA überein;',
]
README_PHRASES_EN = [
    'A consulting engineer compares two supply concepts for the low-voltage main distribution of a metal-working plant with a 20 kV connection and a peak load of {p_total} kW:',
    'one {kva_a} kVA transformer (A) or two {kva_b} kVA transformers with an open bus coupler (B).',
    'In option B the remaining transformer supplies the process-critical and core production loads ({p_b1} kW) through the coupler at {load_b1} % loading after the sheddable loads are tripped.',
]


def readme_values():
    """Every number in the README is recomputed from the result tables and must match."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from report_values import check_statements, values

    check_statements()
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    v = values()
    en = {k: x.translate(str.maketrans(".,", ",.")) for k, x in v.items()}
    phrases = [p.format(**v) for p in README_PHRASES] + [p.format(**en) for p in README_PHRASES_EN]
    missing = [p for p in phrases if p not in text]
    if missing:
        raise ValueError("README differs from the tables:\n" + "\n".join(missing))


def check():
    files = [
        p
        for p in ROOT.rglob("*")
        if p.is_file()
        and p != INDEX
        and not any(
            (s.startswith(".") and s != ".gitignore") or s in ("__pycache__", "raw")
            for s in p.relative_to(ROOT).parts
        )
    ]
    docs = list((ROOT / "results/reports").glob("*.pdf"))
    if len(docs) != 2 or not all(
        any(p.name.endswith(tag + "_DE.pdf") for p in docs) for tag in ("Kurzfassung", "Bericht")
    ):
        raise ValueError("Two German reports required")
    for item in [
        "README.md",
        "METHODIK.md",
        "THIRD_PARTY.md",
        "LICENSE",
        ".gitignore",
        "requirements.txt",
        "scripts/reproduce.py",
        "scripts/verify_delivery.py",
    ]:
        if not (ROOT / item).is_file():
            raise FileNotFoundError(item)
    for p in files:
        if p.suffix == ".pdf":
            doc = PdfReader(p)
            body = str(doc.metadata) + " ".join(page.extract_text() for page in doc.pages)
            if doc.metadata.author != "Engin Yiğit" or any(
                len(page.extract_text()) < 80 for page in doc.pages
            ):
                raise ValueError(p)
        elif p.suffix == ".png":
            with Image.open(p) as fig:
                body = str(fig.info)
                fig.verify()
        elif p.name in {"LICENSE", ".gitignore"}:
            body = p.read_text(encoding="utf-8")
        elif (
            p.suffix in (".md", ".csv", ".json", ".txt", ".py", ".toml", ".yaml")
            and p.name != "delivery_check.py"
        ):
            body = p.read_text(encoding="utf-8")
        else:
            continue
        if PRIVATE.search(body):
            raise ValueError(f"Local information: {p.name}")
    return {
        p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(files)
    }


if __name__ == "__main__":
    readme_values()
    current = check()
    if sys.argv[1:] == ["--record"]:
        INDEX.write_text(json.dumps(current, indent=2) + "\n", encoding="utf8")
    elif json.loads(INDEX.read_text()) != current:
        raise ValueError("Delivery differs from the checked outputs")
    print(f"{len(current)} checked files")

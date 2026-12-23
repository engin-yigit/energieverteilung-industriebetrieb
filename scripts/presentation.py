"""Generate engineering figures and decision reports."""

from matplotlib.ticker import FuncFormatter
from publish import chart, num, plot, plt, table, write
from report_layout import INK, TEAL
from report_values import _factor, check_statements, values
import numpy as np
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
design = json.loads((ROOT / "config" / "design.json").read_text(encoding="utf-8"))
settings = design["protection"]
reference = json.loads((ROOT / "data" / "referenzwerte.json").read_text(encoding="utf-8"))
protection = table("protection").set_index("stage")

o = table("operations").set_index("case")
m = table("mains").set_index("variant")
feeders = table("feeders")
loads = table("loads")
faults = table("faults").set_index("case")
sensitivity = table("sensitivity")
ks_sens = sensitivity.query("case == 'B1a' and ks_factor == @_factor('ks_factor')").iloc[0]
growth_sens = sensitivity.query("case == 'B1a' and demand_factor == @_factor('demand_factor')").iloc[0]
a, b, r, h = [o.loc[t] for t in ["A0", "B0", "B1a", "Bfull"]]

fig, ax = chart()
x = [a.load_pct, b.load_pct, r.load_pct, h.load_pct]
ax.bar(
    [
        "A • Normal",
        "B • Normal",
        "B • K1 + K2 nach Ausfall",
        "B • ohne Lastabwurf",
    ],
    x,
    color=[INK, INK, TEAL, "#BC502A"],
    width=0.58,
)
limit_normal = 100 * design["normal"]
limit_reserve = 100 * design["reserve"]
for i, (v, cap) in enumerate(
    zip(x, [limit_normal, limit_normal, limit_reserve, limit_reserve])
):
    ax.plot([i - 0.37, i + 0.37], [cap, cap], color="#C99526", lw=3)
    ax.text(i, v / 2, num(v, 1) + " %", color="white", ha="center", weight="bold")
ax.set_ylabel("Transformatorauslastung [%]")
plot("auslastung", fig)

fig, ax = plt.subplots(figsize=(11, 4.6))
ax.set(xlim=(0, 12), ylim=(-0.2, 6))
ax.axis("off")


def line(x, y, xx, yy, lw=1.6):
    ax.plot([x, xx], [y, yy], color=INK, lw=lw)


def label(x, y, t):
    ax.text(x, y, t, ha="center", va="center", color=INK, fontsize=10)


line(3, 5.4, 9, 5.4, 3)
label(6, 5.75, "20 kV")
for ix, pos in enumerate([3, 9], 1):
    line(pos, 5.4, pos, 4.95)
    ax.scatter([pos], [5.16], marker="s", s=45, color=INK)
    label(pos - 0.55, 5.15, f"MS{ix}")
    for y in [4.67, 4.31]:
        ax.add_patch(plt.Circle((pos, y), 0.28, color=TEAL, fill=False, lw=2))
    label(pos + 1.15, 4.5, f"T{ix}   {int(b.kva)} kVA")
    line(pos, 4.03, pos, 2.7)
    ax.scatter([pos], [3.6], marker="s", s=65, color=INK)
    label(pos + 1, 3.6, f"Q{ix}   {num(m.loc['B'].ir, 0)} A")
    label(pos - 1.18, 3.25, f"{int(m.loc['B'].n)} × {int(m.loc['B'].area)} mm²")
    line(pos - 2.45, 2.7, pos + 2.45, 2.7, 3)
    for k in [1, 2, 3]:
        xx = pos + 1.65 * (k - 2)
        row = feeders[(feeders.bus == ix) & (feeders.priority == k)].iloc[0]
        line(xx, 2.7, xx, 1.35)
        ax.scatter([xx], [2.25], marker="s", color=TEAL, s=40)
        label(xx, 1.05, f"K{k} • {int(row.ir)} A")
        label(xx, 0.58, f"{int(row.n)} × {int(row.area)}")
        label(xx, 0.15, "mm²")
line(5.45, 2.7, 6.45, 3.07)
label(6.15, 3.65, "QK offen")
label(6.15, 3.32, num(protection.at["coupler", "ir_a"], 0) + " A")
label(6, 2.24, "0,4 kV")
plot("einlinie", fig)

fig, ax = chart()
for stage, name, color in [
    ("feeder", "Abgang II / K2", TEAL),
    ("coupler", "Kupplung QK", INK),
    ("main", "Einspeisung Q1", "#BC502A"),
]:
    row = protection.loc[stage]
    current = np.geomspace(row.ir_a * 1.1, design["break_ka"] * 1000, 500)
    sec = np.where(
        current >= row.pickup_a, row.delay_s, settings["overload_s"] * (row.ir_a / current) ** 2
    )
    ax.loglog(current / 1000, sec, lw=2.2, label=name, color=color)
ax.set(xlabel="Strom [kA]", ylabel="Modellzeit [s]")
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:g}".replace(".", ",")))
ax.legend(ncol=3, frameon=False)
plot("schutz", fig)

check_statements()
v = values()
standards = {item["name"]: item["edition"] for item in reference["standards"]}


def section(bus):
    return "I" if int(bus) == 1 else "II"


def abgang(bus, priority):
    return f"{section(bus)} / K{int(priority)}"


def standard_edition(prefix):
    return next(edition for name, edition in standards.items() if name.startswith(prefix))


pages = [
    (
        "Kurzfassung",
        [
            ("sub", "Fragestellung"),
            (
                "text",
                f"Für einen metallverarbeitenden Betrieb mit zwei Schichten und einem 20-kV-Anschluss wird die Niederspannungs-Hauptverteilung geplant. Die zehn Verbrauchergruppen kommen zusammen auf eine Spitzenlast von {v['p_total']} kW. Variante A sieht einen Transformator mit {v['kva_a']} kVA vor, Variante B zwei Transformatoren mit je {v['kva_b']} kVA und eine offene Kupplung. Die Studie untersucht, ob die Lastklassen K1 und K2 weiter versorgt werden, wenn ein Transformator ausfällt.",
            ),
            ("sub", "Ergebnis"),
            (
                "text",
                f"Im Normalbetrieb reichen beide Varianten für die Spitzenlast aus. Fällt in Variante A der Transformator aus, steht der ganze Betrieb still. In Variante B wird in diesem Fall zuerst die Lastklasse K3 ({v['shed_kw']} kW) abgeworfen. Danach versorgt der verbleibende Transformator über die Kupplung K1 und K2 mit zusammen {v['p_b1']} kW, also {v['share_b1']} % der Spitzenlast. Er ist dabei zu {v['load_b1']} % ausgelastet. Ohne Lastabwurf wären es {v['load_bfull']} %, was nicht zulässig ist. Müssen K1 und K2 weiterlaufen, ist Variante B die richtige Wahl. Darf der Betrieb bei einem Transformatorausfall stillstehen, genügt Variante A.",
            ),
            (
                "table",
                [
                    ["Kennwert", f"A: 1 × {v['kva_a']} kVA", f"B: 2 × {v['kva_b']} kVA"],
                    [
                        "Transformatorauslastung im Normalbetrieb",
                        f"{v['load_a0']} %",
                        f"{v['load_b0']} %",
                    ],
                    [
                        "Versorgung nach Transformatorausfall",
                        "keine",
                        f"K1 + K2: {v['p_b1']} kW, {v['load_b1']} %",
                    ],
                    [
                        "Hauptleitung je Transformator (Cu)",
                        f"{v['n_main_a']} × {v['area_main_a']} mm²",
                        f"{v['n_main_b']} × {v['area_main_b']} mm²",
                    ],
                    [
                        "Größter Kurzschlussstrom Ik″ / ip an der Hauptverteilung",
                        f"{v['ik_a']} / {v['ip_a']} kA",
                        f"{v['ik_b']} / {v['ip_b']} kA",
                    ],
                    ["Verluste im Spitzenlastfall", f"{v['loss_a0']} kW", f"{v['loss_b0']} kW"],
                    [
                        "Leerlaufverluste (Höchstwerte EU 548/2014)",
                        f"{v['p0_a']} kW",
                        f"{v['p0_b']} kW",
                    ],
                ],
                [0.47, 0.265, 0.265],
                9,
                "Kennwerte der Varianten",
            ),
            (
                "image",
                "auslastung",
                145,
                f"Transformatorauslastung je Betriebsfall. Die goldfarbenen Linien markieren die Planungsgrenzen von {v['limit_normal']} % und {v['limit_reserve']} %",
            ),
            (
                "text",
                "Modellstudie auf dem Stand einer technischen Vorplanung. Lastliste und Schaltgerätedaten sind Annahmen. Die Selektivität mit Herstellerdaten, der Motoranlauf, Oberschwingungen und Kosten wurden nicht untersucht.",
                9,
            ),
        ],
    ),
    (
        "Szenario und Annahmen",
        [
            (
                "text",
                "Der Betrieb, seine Lasten und die Schaltgeräte sind frei gewählt. Stammt ein Kennwert aus einer Quelle, ist sie in der Tabelle genannt. Alle übrigen Werte sind Annahmen.",
            ),
            (
                "table",
                [
                    ["Größe", "Wert", "Grundlage"],
                    [
                        "Betrieb",
                        "Metallverarbeitung, zwei Schichten, zehn Verbrauchergruppen",
                        "Annahme",
                    ],
                    [
                        "Netzanschluss",
                        f"20 kV, S″k {v['grid_min']} MVA im Lastfluss, {v['grid_max']} MVA für den größten Kurzschlussstrom, R/X {v['grid_rx']}",
                        "Annahme",
                    ],
                    [
                        "Transformatoren",
                        f"Gießharz, uk {v['uk']} %, ur {v['ur']} %",
                        "Schneider Electric, Fig. G33; EU 548/2014",
                    ],
                    [
                        "Kompensation",
                        f"auf cos φ {v['pf_target']} in Stufen zu {v['step_kvar']} kvar, geregelt",
                        "Annahme",
                    ],
                    [
                        "Planungsgrenzen",
                        f"Auslastung ≤ {v['limit_normal']} % normal, ≤ {v['limit_reserve']} % nach Umschaltung; {v['u_min']}–{v['u_max']} pu an der Hauptverteilung; Spannungsfall Abgang ≤ {v['drop_limit']} %",
                        "Annahme",
                    ],
                    [
                        "Kabel",
                        f"Cu/PVC, Verlegeart C, {v['ambient']} Faktor {v['temp_factor']}, höchstens zwei gebündelte Stromkreise (Faktor {v['group_factor']})",
                        "Schneider Electric, Abb. G20a, G12, G16",
                    ],
                    [
                        "Kurzschluss",
                        f"Verfahren nach IEC 60909-0, Motoren {v['motor_factor']} · Ir mit R/X {v['motor_rx']}",
                        "IEC 60909-0 (Einordnung)",
                    ],
                    [
                        "Schutz",
                        f"Modellkennlinien, Staffelzeit {v['grading']} s zum Mittelspannungsschutz",
                        "Annahme",
                    ],
                    [
                        "Schaltgeräte",
                        f"{v['break_ka']} kA Ausschaltvermögen, {v['peak_cfg']} kA Stoßstrom, {v['bus_1s']} kA für {v['bus_time_s']} s",
                        "Annahme",
                    ],
                ],
                [0.22, 0.50, 0.28],
                9,
                "Szenario und Grundlagen",
            ),
            (
                "text",
                "Zu K1 gehören die Lasten, die für das kontrollierte Herunterfahren des Prozesses nötig sind. K2 hält die Hauptproduktion aufrecht. K3 wird abgeworfen, bevor die Kupplung schließt.",
            ),
        ],
    ),
    (
        "Lasten und Transformatorauswahl",
        [
            (
                "table",
                [["Gruppe", "Abschnitt", "Klasse", "P [kW]", "Q [kvar]"]]
                + [
                    [
                        z["name"],
                        section(z.bus),
                        f"K{int(z.priority)}",
                        num(z.P, 1),
                        num(z.Q, 1),
                    ]
                    for _, z in loads.iterrows()
                ],
                [0.36, 0.16, 0.14, 0.17, 0.17],
                9,
                "Verbrauchergruppen",
            ),
            ("sub", "Leistungsbilanz"),
            (
                "text",
                f"Ohne Kompensation ergeben sich {v['p_total']} kW und {v['q_total']} kvar. Die Kompensation liefert im Normalbetrieb {v['qc_a0']} kvar und nach dem Lastabwurf {v['qc_b1']} kvar. Der Leistungsfaktor an der Quelle liegt dann bei {v['pf_b1']}.",
            ),
            ("sub", "Auswahl"),
            (
                "text",
                f"Gewählt wurde jeweils die kleinste Transformatorleistung, die alle Grenzen einhält. Für Variante A wäre die nächstkleinere Größe mit {v['kva_a_small']} kVA zu knapp, denn sie käme im Normalbetrieb auf {v['load_a_small']} % statt der zulässigen {v['limit_normal']} %. Mit 2 × {v['kva_b_small']} kVA läge Variante B im Normalbetrieb bei {v['load_b_small']} % und nach dem Ausfall bei {v['load_b_small_b1']} %. Die Verluste enthalten nur den Anteil der Serienimpedanzen im jeweiligen Betriebspunkt. Leerlaufverluste und Jahreskosten wurden nicht bewertet.",
            ),
        ],
    ),
    (
        "Verteilung und Kabel",
        [
            (
                "image",
                "einlinie",
                175,
                "Variante B im Normalbetrieb. Quadrate kennzeichnen Schaltgeräte",
            ),
            (
                "text",
                "Fällt ein Transformator aus, wird er zuerst auf beiden Seiten getrennt. Die Kupplung darf erst schließen, wenn die Sammelschiene fehlerfrei und K3 abgeworfen ist. Von den drei Schaltern Q1, Q2 und QK sind nie mehr als zwei geschlossen.",
            ),
            (
                "table",
                [["Abgang", "l [m]", "Cu [mm²]", "Ib [A]", "Ir [A]", "Iz [A]", "ΔU [%]"]]
                + [
                    [
                        abgang(z.bus, z.priority),
                        num(z.length, 0),
                        f"{int(z.n)} × {int(z.area)}",
                        num(z.ib, 1),
                        num(z.ir, 0),
                        num(z.iz, 1),
                        num(z["drop"], 1),
                    ]
                    for _, z in feeders.iterrows()
                ],
                [0.17, 0.10, 0.17, 0.14, 0.12, 0.15, 0.15],
                9,
                "Abgänge",
            ),
            (
                "text",
                f"Die Hauptleitung besteht in A aus {v['n_main_a']} × {v['area_main_a']} mm² je Phase und in B aus {v['n_main_b']} × {v['area_main_b']} mm² je Transformator. Einen Fehler auf dieser Leitung schaltet der Mittelspannungsschutz nach {v['t_main']} s ab ({v['t_lv']} s Einspeiseschalter plus {v['grading']} s Staffelzeit). In A wird die Leitung dabei mit {v['stress_a']} kA²s beansprucht. Der gewählte Querschnitt von {v['area_main_a']} mm² verträgt {v['thermal_a']} kA²s, {v['area_240']} mm² wären mit {v['thermal_240']} kA²s zu wenig. Als Alternative käme ein Schienenverteiler infrage.",
            ),
            (
                "text",
                f"Liegen vier Stromkreise gebündelt (Faktor {v['group_tight']}), braucht A {v['req_a']} statt {v['n_main_a']} und B {v['req_b']} statt {v['n_main_b']} Parallelleiter. Die Abgänge II / K2 und I / K3 wären dann zu schwach. Dasselbe gilt bei {v['ambient_hot']} (Faktor {v['hot_factor']}): II / K2 verträgt nur noch {v['iz_hot_22']} A bei {v['ir_22']} A Einstellstrom, I / K3 noch {v['iz_hot_13']} A bei {v['ir_13']} A. In der Ausführungsplanung müssen die Verlegebedingungen deshalb geprüft werden.",
            ),
        ],
    ),
    (
        "Betrieb nach Transformatorausfall",
        [
            (
                "text",
                f"Je nachdem, welcher Transformator ausfällt, fließen {v['qk_b1a']} oder {v['qk_b1b']} A über die Kupplung. Eingestellt ist sie auf {v['ir_qk']} A. Wie viel zusätzliche Last K1 und K2 noch vertragen, hängt deshalb allein vom verbleibenden Transformator ab.",
            ),
            (
                "table",
                [
                    ["Fall", "P [kW]", "Auslastung [%]", "U Ende [pu]"],
                    [
                        "Ausgangsfall",
                        num(r.p_kw, 1),
                        num(r.load_pct, 1),
                        num(r.min_end, 3),
                    ],
                    [
                        f"Gleichzeitigkeit × {v['factor_ks']}",
                        num(ks_sens.p_kw, 1),
                        num(ks_sens.load_pct, 1),
                        num(ks_sens.min_end, 3),
                    ],
                    [
                        f"Last × {v['factor_demand']}",
                        num(growth_sens.p_kw, 1),
                        num(growth_sens.load_pct, 1),
                        num(growth_sens.min_end, 3),
                    ],
                ],
                [0.40, 0.19, 0.19, 0.22],
                9,
                "Reserve nach dem Lastabwurf (Variante B)",
            ),
            (
                "text",
                f"Steigt die Gleichzeitigkeit um {v['ks_step_pct']} %, nehmen K1 und K2 nur um {v['growth_ks']} % zu, weil kₛ höchstens {v['ks_max']} werden kann. Der Transformator ist dann zu {v['load_ks']} % ausgelastet. Bei {v['demand_step_pct']} % mehr Leistung ist er mit {v['load_growth']} % überlastet. Eine höhere Gleichzeitigkeit macht sich auch im Normalbetrieb bemerkbar. Einzelne Abgänge liegen dann über ihrem Einstellstrom (A {v['feed_ks_a']} %, B {v['feed_ks_b']} %), und die Transformatoren in B kommen auf {v['load_ks_b0']} % Auslastung. Die Abgänge müssten in diesem Fall neu ausgelegt werden.",
            ),
            (
                "text",
                f"Die niedrigste Spannung am Leitungsende beträgt im Normalbetrieb {v['end_a0']} pu (A) und {v['end_b0']} pu (B), nach dem Lastabwurf {v['end_b1']} pu. Ohne Lastabwurf läge sie bei {v['end_bfull']} pu und damit unter {v['u_min']} pu.",
            ),
        ],
    ),
    (
        "Kurzschluss und Schutz",
        [
            (
                "table",
                [["Fall", "Netz [kA]", "Motoren [kA]", "Ik″ [kA]", "ip [kA]"]]
                + [
                    [
                        {
                            "A0": "A",
                            "B0-I": "B Abschnitt I",
                            "B0-II": "B Abschnitt II",
                            "B1": "B nach Umschaltung",
                            "BP": "B parallel (nur Rechnung)",
                        }.get(case, case),
                        num(z.grid_ka, 2),
                        num(z.motor_ka, 2),
                        num(z.total_ka, 2),
                        num(z.peak_ka, 2),
                    ]
                    for case, z in faults.iterrows()
                ],
                [0.32, 0.17, 0.17, 0.17, 0.17],
                9,
                "Kurzschlussströme an der Hauptverteilung",
            ),
            (
                "text",
                f"Parallel geschaltete Transformatoren kommen nur in der Kurzschlussrechnung vor. Die vorgewählten Schaltgeräte sind für {v['break_ka']} kA Ausschaltvermögen, {v['peak_cfg']} kA Stoßstrom und {v['bus_1s']} kA über {v['bus_time_s']} s ausgelegt. Das reicht in allen Fällen aus. Der Netzanteil weicht um weniger als {v['sc_dev']} kA von pandapower calc_sc ab, der Motoranteil ist geschätzt.",
            ),
            ("image", "schutz", 155, "Modellkennlinien in Variante B"),
            (
                "text",
                f"Bei {v['t_test_ka']} kA löst im Modell der Abgang nach {v['t10_feeder']} s aus, die Kupplung nach {v['t10_coupler']} s und die Einspeisung nach {v['t10_main']} s. Im Überlastbereich überlappen sich die Kennlinien von Kupplung und Einspeisung. In Variante A ist der Einspeiseschalter auf {v['ir_main_a']} A eingestellt. Seine Kurzzeitstufe beginnt erst bei {v['pickup_a']} kA. Bei {v['t_test_ka']} kA gilt deshalb noch die stromabhängige Modellzeit von {v['t10_main_a']} s.",
            ),
            ("sub", "Leistungsschalter oder gG-Sicherung"),
            (
                "text",
                f"Für II / K2 wäre eine gG-Sicherung mit {v['gg_22']} A nötig. Ihr großer Prüfstrom liegt mit {v['gg_i2_22']} A über dem zulässigen Wert von {v['i2_lim_22']} A. In I / K3 hat die passende Sicherung mit {v['gg_13']} A einen Prüfstrom von {v['gg_i2_13']} A, zulässig sind dort {v['i2_lim_13']} A. Ein Leistungsschalter hält die Grenze ein, sein Auslösestrom I₂ beträgt in II / K2 nur {v['ls_i2_22']} A. Für alle sechs Abgänge sind deshalb einstellbare Leistungsschalter vorgesehen.",
            ),
            (
                "text",
                f"Am Leitungsende beträgt der kleinste geschätzte Fehlerstrom {v['min_end_fault']} kA. Das vereinfachte TN-S-Modell geht von einem gleich großen Schutzleiter aus. Für eine Freigabe wären Schleifenmessungen, Durchlassenergien, Toleranzbänder und die Selektivitätstabellen der eingesetzten Geräte nötig.",
            ),
        ],
    ),
    (
        "Validierung, Grenzen und Quellen",
        [
            ("sub", "Validierung"),
            (
                "text",
                f"Jeder Betriebsfall der Fixpunktrechnung wurde mit einem eigens aufgebauten pandapower-Netz (Newton-Raphson) nachgerechnet. Die Abweichungen liegen unter {v['dev_u']} pu, {v['dev_i']} A und {v['dev_loss']} kW. Geprüft ist damit die Rechnung. Ob die angenommenen Betriebsmitteldaten zu einer realen Anlage passen, lässt sich so nicht feststellen.",
            ),
            ("sub", "Grenzen"),
            (
                "text",
                "Lastliste, Kabellängen und Schaltgerätedaten sind Annahmen. Nicht untersucht wurden der Motoranlauf, Oberschwingungen, Erdschlüsse im Mittelspannungsnetz, die Selektivität mit Herstellerkennlinien, die Erwärmung von Schienen, Kosten und Verfügbarkeit. Die Normen dienen nur zur Einordnung. Die Studie ist weder ein Konformitätsnachweis noch eine Ausführungsfreigabe.",
            ),
            ("sub", "Quellen"),
            (
                "table",
                [
                    ["Quelle", "Verwendung"],
                    [
                        "Schneider Electric, Planungskompendium Energieverteilung, Abb. G12, G16, G20a",
                        "Strombelastbarkeit, Umrechnungsfaktoren",
                    ],
                    [
                        "Schneider Electric, Electrical Installation Guide, Fig. G33, G38, G52, H10",
                        "uk, Leiterwiderstand, k-Wert, gG-Prüfstrom",
                    ],
                    [
                        "Schneider Electric, Electrical Installation Guide, Estimation of actual maximum kVA demand",
                        "Vergleichswerte kᵤ und kₛ",
                    ],
                    [
                        "Verordnung (EU) Nr. 548/2014, Anhang I",
                        "Verluste von Trockentransformatoren",
                    ],
                    [
                        f"DIN VDE 0298-4:{standard_edition('DIN VDE 0298-4')}, DIN VDE 0100-430:{standard_edition('DIN VDE 0100-430')}, DIN VDE 0100-520:{standard_edition('DIN VDE 0100-520')}",
                        "Einordnung der Kabelprüfungen",
                    ],
                    [
                        f"DIN EN 60909-0 (VDE 0102):{standard_edition('DIN EN 60909-0')}",
                        "Einordnung der Kurzschlussrechnung",
                    ],
                    [
                        "pandapower 3.4.0 (Thurner et al., IEEE Trans. Power Syst. 33, 2018)",
                        "Newton-Raphson und calc_sc als Vergleich",
                    ],
                ],
                [0.62, 0.38],
                9,
            ),
            (
                "text",
                "Alle Links und Lizenzen stehen im Repository in THIRD_PARTY.md, der Rechenweg in METHODIK.md.",
                9,
            ),
        ],
    ),
]
write("Energieverteilung", "Elektrische Vorplanung eines Industriebetriebs", pages)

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
                f"Ein Fachplaner legt für einen metallverarbeitenden Betrieb im Zweischichtbetrieb die Niederspannungs-Hauptverteilung an einem 20-kV-Anschluss aus. Die gemeinsame Spitzenlast der zehn Verbrauchergruppen beträgt {v['p_total']} kW. Zur Wahl stehen Variante A mit einem Transformator ({v['kva_a']} kVA) und Variante B mit zwei Transformatoren ({v['kva_b']} kVA je Abschnitt) und offener Kupplung. Gefragt ist, welche Variante bei Ausfall eines Transformators die Lastklassen K1 und K2 weiter versorgt.",
            ),
            ("sub", "Ergebnis"),
            (
                "text",
                f"Beide Varianten versorgen die Spitzenlast im Normalbetrieb innerhalb der Planungsgrenzen. Fällt in A der Transformator aus, steht der ganze Betrieb. In B übernimmt der verbleibende Transformator nach Abwurf von K3 ({v['shed_kw']} kW) über die Kupplung {v['p_b1']} kW, das sind {v['share_b1']} % der Spitzenlast, bei {v['load_b1']} % Auslastung. Ohne Lastabwurf läge die Auslastung bei {v['load_bfull']} %; dieser Fall ist nicht zulässig. Müssen K1 und K2 weiterlaufen, ist B die geeignete Variante. Dürfen bei einem Transformatorausfall alle Lasten ausfallen, genügt A.",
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
                f"Transformatorauslastung je Betriebsfall; die goldfarbenen Linien markieren die Planungsgrenzen von {v['limit_normal']} % und {v['limit_reserve']} %",
            ),
            (
                "text",
                "Modellstudie für die technische Vorplanung mit synthetischer Lastliste und angenommenen Schaltgeräten. Selektivität mit Herstellerdaten, Motoranlauf, Oberschwingungen und Kosten sind nicht untersucht.",
                9,
            ),
        ],
    ),
    (
        "Szenario und Annahmen",
        [
            (
                "text",
                "Betrieb, Lasten und Schaltgeräte sind Modelle. Kennwerte aus Quellen sind mit der Quelle genannt, alle übrigen Werte sind Annahmen der Studie.",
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
                "Die Lastklassen sind: K1 fährt den Prozess kontrolliert herunter, K2 hält die Hauptproduktion aufrecht, K3 wird vor dem Schließen der Kupplung abgeworfen.",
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
                f"Vor der Kompensation ergeben sich {v['p_total']} kW und {v['q_total']} kvar. Die Kompensation liefert im Normalbetrieb {v['qc_a0']} kvar und nach dem Lastabwurf {v['qc_b1']} kvar. Der Leistungsfaktor an der Quelle beträgt dann {v['pf_b1']}.",
            ),
            ("sub", "Auswahl"),
            (
                "text",
                f"Gewählt wird die kleinste Transformatorleistung, die alle Grenzen einhält. Bei A überschreitet ein {v['kva_a_small']}-kVA-Transformator mit {v['load_a_small']} % die Grenze von {v['limit_normal']} %. Bei B führt {v['kva_b_small']} kVA im Normalbetrieb zu {v['load_b_small']} % und nach dem Ausfall zu {v['load_b_small_b1']} % Auslastung. Die Verlustwerte enthalten nur die Serienimpedanzen im betrachteten Betriebspunkt; Leerlaufverluste und Jahreskosten sind nicht bewertet.",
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
                "Variante B im Normalbetrieb; Quadrate kennzeichnen Schaltgeräte",
            ),
            (
                "text",
                "Bei einem Ausfall ist zuerst der betroffene Transformator auf beiden Seiten zu trennen. Die Kupplung darf nur bei fehlerfreier Sammelschiene und nach dem Abwurf von K3 schließen. Höchstens zwei der drei Schalter Q1, Q2 und QK sind geschlossen.",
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
                f"Hauptleitung A: {v['n_main_a']} × {v['area_main_a']} mm² je Phase; B: {v['n_main_b']} × {v['area_main_b']} mm² je Transformator. Einen Fehler auf der Hauptleitung schaltet der Mittelspannungsschutz nach {v['t_main']} s ab ({v['t_lv']} s Einspeiseschalter plus {v['grading']} s Staffelzeit). In A ergibt das {v['stress_a']} kA²s; {v['area_main_a']} mm² vertragen {v['thermal_a']} kA²s, {v['area_240']} mm² mit {v['thermal_240']} kA²s reichen nicht. Ein Schienenverteiler ist als Alternative zu prüfen.",
            ),
            (
                "text",
                f"Bei vier gebündelten Stromkreisen (Faktor {v['group_tight']}) wären in A {v['req_a']} statt {v['n_main_a']} und in B {v['req_b']} statt {v['n_main_b']} Parallelleiter nötig, die Abgänge II / K2 und I / K3 reichen dann nicht aus. Bei {v['ambient_hot']} (Faktor {v['hot_factor']}) gilt dasselbe für II / K2 ({v['iz_hot_22']} A statt {v['ir_22']} A) und I / K3 ({v['iz_hot_13']} A statt {v['ir_13']} A). Die Verlegebedingungen sind in der Ausführungsplanung zu prüfen.",
            ),
        ],
    ),
    (
        "Betrieb nach Transformatorausfall",
        [
            (
                "text",
                f"Die Kupplung führt je nach Transferrichtung {v['qk_b1a']} oder {v['qk_b1b']} A und bleibt unter ihrer Einstellung von {v['ir_qk']} A. Der verbleibende Transformator begrenzt das Wachstum von K1 und K2.",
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
                f"Weil kₛ höchstens {v['ks_max']} werden kann, wachsen K1 und K2 bei {v['ks_step_pct']} % höherer Gleichzeitigkeit nur um {v['growth_ks']} %; die Auslastung erreicht {v['load_ks']} %. Bei {v['demand_step_pct']} % mehr Leistung übersteigt der Transformatorstrom mit {v['load_growth']} % den Nennwert. Schon im Normalbetrieb überschreiten bei höherer Gleichzeitigkeit einzelne Abgänge ihren Einstellstrom (A {v['feed_ks_a']} %, B {v['feed_ks_b']} %), und B erreicht {v['load_ks_b0']} % Auslastung. Die Abgänge wären dann neu auszulegen.",
            ),
            (
                "text",
                f"Am Leitungsende liegt die kleinste Spannung im Normalbetrieb bei {v['end_a0']} pu (A) und {v['end_b0']} pu (B), nach dem Lastabwurf bei {v['end_b1']} pu. Ohne Lastabwurf läge sie mit {v['end_bfull']} pu unter {v['u_min']} pu.",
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
                f"Der Fall mit parallel geschalteten Transformatoren dient nur der Kurzschlussrechnung. Die Schaltgeräte sind mit {v['break_ka']} kA Ausschaltvermögen, {v['peak_cfg']} kA Stoßstrom und {v['bus_1s']} kA für {v['bus_time_s']} s vorgewählt. Der Netzanteil stimmt mit pandapower calc_sc auf weniger als {v['sc_dev']} kA überein; der Motoranteil ist geschätzt.",
            ),
            ("image", "schutz", 155, "Modellkennlinien in Variante B"),
            (
                "text",
                f"Bei {v['t_test_ka']} kA betragen die Modellzeiten {v['t10_feeder']} s für den Abgang, {v['t10_coupler']} s für die Kupplung und {v['t10_main']} s für die Einspeisung; im Überlastbereich überlappen sich die Kennlinien von Kupplung und Einspeisung. In A ist der Einspeiseschalter auf {v['ir_main_a']} A eingestellt, seine Kurzzeitstufe beginnt bei {v['pickup_a']} kA; bei {v['t_test_ka']} kA gilt noch die inverse Modellzeit von {v['t10_main_a']} s.",
            ),
            ("sub", "Leistungsschalter oder gG-Sicherung"),
            (
                "text",
                f"Für II / K2 wäre eine gG-Sicherung mit {v['gg_22']} A nötig; ihr großer Prüfstrom von {v['gg_i2_22']} A liegt über dem zulässigen Wert von {v['i2_lim_22']} A. Für I / K3 gilt dasselbe mit {v['gg_13']} A, {v['gg_i2_13']} A und {v['i2_lim_13']} A. Der Auslösestrom I₂ des Leistungsschalters liegt in II / K2 mit {v['ls_i2_22']} A unter {v['i2_lim_22']} A. Deshalb sind für die sechs Abgänge einstellbare Leistungsschalter angesetzt.",
            ),
            (
                "text",
                f"Der kleinste geschätzte Fehlerstrom am Leitungsende beträgt {v['min_end_fault']} kA. Das vereinfachte TN-S-Modell setzt einen gleich großen Schutzleiter voraus. Für eine Freigabe fehlen Schleifenmessungen, Durchlassenergie, Toleranzbänder und Selektivitätstabellen der konkreten Geräte.",
            ),
        ],
    ),
    (
        "Validierung, Grenzen und Quellen",
        [
            ("sub", "Validierung"),
            (
                "text",
                f"Die Fixpunktrechnung wird in jedem Betriebsfall mit einem unabhängig aufgebauten pandapower-Netz (Newton-Raphson) nachgerechnet. Die Abweichungen liegen unter {v['dev_u']} pu, {v['dev_i']} A und {v['dev_loss']} kW. Der Vergleich prüft die Lösung der Gleichungen, nicht die angenommenen Betriebsmitteldaten.",
            ),
            ("sub", "Grenzen"),
            (
                "text",
                "Die Lastliste, die Kabellängen und die Schaltgeräte sind synthetisch. Nicht untersucht sind Motoranlauf, Oberschwingungen, Erdschluss im Mittelspannungsnetz, Selektivität mit Herstellerkennlinien, Erwärmung von Schienen, Kosten und Verfügbarkeit. Die Normen dienen nur zur Einordnung; die Studie ist kein Konformitätsnachweis und keine Ausführungsfreigabe.",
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
                "Links und Lizenzen stehen in THIRD_PARTY.md, der Rechenweg in METHODIK.md im Repository.",
                9,
            ),
        ],
    ),
]
write("Energieverteilung", "Elektrische Vorplanung eines Industriebetriebs", pages)

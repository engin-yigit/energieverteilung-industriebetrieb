# Quellen, Daten und Nutzungsbedingungen

**Stand: 21.12.2026**

Die [MIT-Lizenz](LICENSE) gilt nur für den eigenen Quellcode. Für externe Quellen gelten die Bedingungen der jeweiligen Herausgeber. Die Python-Pakete werden separat installiert. Normtexte und Herstellerunterlagen sind in diesem Repository nicht enthalten.

## Daten

Die Verbraucherliste, die Kabellängen, die Schaltgeräte und die Betriebsfälle sind synthetisch. Sie beschreiben einen fiktiven metallverarbeitenden Betrieb im Zweischichtbetrieb; reale Messdaten liegen nicht vor. Die Ergebnistabellen in `results/tables/` entstehen aus `config/design.json` mit `scripts/reproduce.py`. `data/referenzwerte.json` enthält die übernommenen Kennwerte mit Quelle und Abrufdatum sowie die eigenen Annahmen.

## Quellenverzeichnis

| Quelle | Version/Abruf | Lizenz | Verwendung im Projekt | Nachweis |
| --- | --- | --- | --- | --- |
| [pandapower](https://www.pandapower.org/references/) | 3.4.0 | BSD-3-Clause laut Paketlizenz | Lastfluss-Vergleich nach Newton-Raphson, Kurzschlussvergleich mit `calc_sc`; [Impedanzkorrektur K_T](https://github.com/e2nIEE/pandapower/blob/v3.4.0/pandapower/build_branch.py) | [Thurner et al., IEEE Transactions on Power Systems 33 (2018), S. 6510–6521](https://doi.org/10.1109/TPWRS.2018.2829021) |
| [Schneider Electric, Planungskompendium Energieverteilung, Abb. G20a, G12 und G16](https://de.electrical-installation.org/dewiki/Bestimmung_des_Leiterquerschnittes_von_Kabeln_und_Leitungen_nach_ihrer_Verlegeart) | Abruf 21.12.2026 | Webseite verlinkt, nur Einzelwerte übernommen | Strombelastbarkeit und Umrechnungsfaktoren | [Referenzwerte](data/referenzwerte.json) |
| [Schneider Electric, Electrical Installation Guide, Fig. G52](https://www.electrical-installation.org/enwiki/Verification_of_the_withstand_capabilities_of_cables_under_short-circuit_conditions) | Abruf 21.12.2026 | Webseite verlinkt, Einzelwert übernommen | k-Wert für die thermische Kurzschlussfestigkeit | [Referenzwerte](data/referenzwerte.json) |
| [Schneider Electric, Electrical Installation Guide, Fig. G38](https://www.electrical-installation.org/enwiki/3-phase_short-circuit_current_(Isc)_at_any_point_within_a_LV_installation) | Abruf 21.12.2026 | Webseite verlinkt, Einzelwerte übernommen | Leiterwiderstand und Reaktanz | [Referenzwerte](data/referenzwerte.json) |
| [Schneider Electric, Electrical Installation Guide, Fig. H10](https://www.electrical-installation.org/enwiki/Elementary_switching_devices) | Abruf 21.12.2026 | Webseite verlinkt, Einzelwert übernommen | konventioneller Schmelzstrom von gG-Sicherungen | [Referenzwerte](data/referenzwerte.json) |
| [Schneider Electric, Electrical Installation Guide, Fig. G33](https://www.electrical-installation.org/enwiki/Short-circuit_current_at_the_secondary_terminals_of_a_MV/LV_distribution_transformer) | Abruf 21.12.2026 | Webseite verlinkt, Einzelwert übernommen | typische Kurzschlussspannung von Gießharztransformatoren | [Referenzwerte](data/referenzwerte.json) |
| [Schneider Electric, Electrical Installation Guide, Estimation of actual maximum kVA demand](https://www.electrical-installation.org/enwiki/Estimation_of_actual_maximum_kVA_demand) | Abruf 21.12.2026 | Webseite verlinkt, Vergleichswerte übernommen | ku/ks-Vergleichswerte | [Referenzwerte](data/referenzwerte.json) · [Methodik](METHODIK.md#lasten) |
| [Verordnung (EU) Nr. 548/2014](https://eur-lex.europa.eu/legal-content/DE/TXT/HTML/?uri=CELEX:02014R0548-20191114) | konsolidierte Fassung vom 14.11.2019 | Gesetzestext | Leerlauf- und Kurzschlussverluste, Einordnung von ur = 1 % | [Referenzwerte](data/referenzwerte.json) |
| [electrical-engineering-portal](https://electrical-engineering-portal.com/designing-electrical-part-mv-lv-power-substation) | Abruf 21.12.2026 | Sekundärquelle, Webseite verlinkt | R/X = 0,42 für Niederspannungs-Motorgruppen | [Referenzwerte](data/referenzwerte.json) |

## Normen

| Norm | Ausgabe | Stand am 21.12.2026 | Verwendung |
| --- | --- | --- | --- |
| [DIN VDE 0298-4 (VDE 0298-4)](https://www.vde-verlag.de/normen/0200061/din-vde-0298-4-vde-0298-4-2023-06.html) | 2023-06 | gültig mit Berichtigung 1:2023-10; Ausgabe 2013-06 zurückgezogen, Übergangsfrist bis 25.11.2025 | Strombelastbarkeit, Umrechnungsfaktoren (über Schneider-Tabellen) |
| [DIN VDE 0100-520 (VDE 0100-520)](https://www.vde-verlag.de/normen/0100652/din-vde-0100-520-vde-0100-520-2023-06.html) | 2023-06 | gültig; ersetzt 2013-06, Übergangsfrist bis 25.11.2025 | Spannungsfall und Verlegung (Einordnung) |
| [DIN VDE 0100-430 (VDE 0100-430)](https://www.vde-verlag.de/normen/0100154/din-vde-0100-430-vde-0100-430-2010-10.html) | 2010-10 | gültig; Entwurf E DIN VDE 0100-430:2021-12 | Überlastschutz I₂ ≤ 1,45 Iz, Kurzschlussschutz I²t ≤ (k·S)² |
| [DIN EN 60909-0 (VDE 0102)](https://www.dinmedia.de/en/standard/din-en-60909-0/259410088) | 2016-12 | gültig mit Berichtigung 1:2019-02; Entwurf E DIN EN IEC 60909-0:2026-04; IEC 60909-0 Ed. 3.0 am 23.07.2026 veröffentlicht ([IEC](https://webstore.iec.ch/en/publication/68454)) | Kurzschlussrechnung (c-Faktoren, K_T, κ) |

Die Normen dienen nur zur Einordnung der Prüfthemen; die Studie ist kein Normenabgleich und kein Konformitätsnachweis.

Eigene Annahmen sind die Netzkurzschlussleistung von 120/250 MVA mit R/X = 0,1, die Transformatorauslastung von 80 % normal und 100 % nach Umschaltung, die Staffelzeit von 0,3 s und der MS-Schutz mit 0,65 s, das Spannungsband von 0,95–1,05 pu, die Endspannung von mindestens 0,95 pu und der Spannungsfall von höchstens 3 %, cos φ ≥ 0,95 an der Quelle mit Kompensation auf 0,98 in 5-kvar-Stufen, die Schaltgeräte mit 50 kA Ausschaltvermögen, 105 kA Stoßstrom und 50 kA für 1 s, die Modellkennlinie 12 (Ir/I)² s, der Auslösestrom I₂ = 1,3 Ir, die synthetischen Lasten, Kabellängen und der Zweischichtbetrieb sowie ku/ks je Verbrauchergruppe. Die Einzelheiten stehen in [data/referenzwerte.json](data/referenzwerte.json).

## Software und Schriften

NumPy, pandas, SciPy, NetworkX, ReportLab und pypdf werden separat unter BSD-Lizenzen installiert. Matplotlib verwendet die Matplotlib-Lizenz, Pillow die MIT-CMU-Lizenz.

**Schriften.** Die PDF-Berichte verwenden Teilmengen von DejaVu Sans und DejaVu Sans Bold aus Matplotlib. Die eingebetteten Schriftdateien enthalten die Urheber- und Lizenzhinweise zu Bitstream Vera und Arev. Die Lizenztexte liegen auch im installierten Matplotlib-Paket unter `mpl-data/fonts/ttf/LICENSE_DEJAVU`.

Für eigene Berichtstexte und Grafiken wird keine zusätzliche Nutzungslizenz eingeräumt. Die Rechte an den zugrunde liegenden Daten bleiben unberührt.

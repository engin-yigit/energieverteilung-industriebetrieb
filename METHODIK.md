# Methodik

**Stand: 21.12.2026**

Diese Datei beschreibt den Rechenweg von den Parametern in [`config/design.json`](config/design.json) und den Referenzwerten in [`data/referenzwerte.json`](data/referenzwerte.json) bis zu den Tabellen in `results/tables/`. Die Rechnung ist symmetrisch je Phase auf der 400-V-Seite. Sie ist eine Modellstudie für die technische Vorplanung eines fiktiven metallverarbeitenden Betriebs mit 20-kV-Anschluss.

## Ablauf

| Schritt | Datei | Ergebnis |
| --- | --- | --- |
| Lastermittlung | `src/energieverteilung/model.py` | `loads.csv` |
| Transformatorauswahl | `src/energieverteilung/model.py` | `trials.csv` |
| Kabel und Hauptleitungen | `src/energieverteilung/model.py`, `src/energieverteilung/study.py` | `feeders.csv`, `mains.csv` |
| Betriebsfälle und Newton-Vergleich | `src/energieverteilung/study.py` | `operations.csv` |
| Kurzschluss | `src/energieverteilung/study.py` | `faults.csv` |
| Schutzkette | `src/energieverteilung/study.py` | `protection.csv` |
| Sensitivität | `src/energieverteilung/study.py` | `sensitivity.csv` |
| Grafiken und Berichte | `scripts/presentation.py` | `results/figures/`, `results/reports/` |

`scripts/reproduce.py` erzeugt die Tabellen und danach Grafiken und Berichte. Die Berichte übernehmen jede Zahl aus der Konfiguration, den Referenzwerten oder den Ergebnistabellen (`scripts/report_values.py`); ihre Aussagen werden vor dem Schreiben gegen die Tabellen geprüft. `scripts/verify_delivery.py` startet die Tests, prüft die Zahlen im README gegen die Tabellen und vergleicht die ausgelieferten Dateien mit den Prüfsummen in `results/delivery.json`.

## Regelwerke und Grenzwerte

Die Normausgaben sind in [THIRD_PARTY.md](THIRD_PARTY.md#normen) mit Stand 21.12.2026 aufgeführt. Die Normtexte wurden nicht ausgewertet. Die Rechnung nutzt die folgenden Grenzwerte und Kennwerte:

| Grenzwert | Wert | Herkunft |
| --- | --- | --- |
| Transformatorauslastung normal | ≤ 80 % | Annahme, Erweiterungsreserve |
| Transformatorauslastung nach Umschaltung | ≤ 100 % | Annahme |
| Spannung NSHV | 0,95–1,05 pu | Annahme |
| Endspannung | ≥ 0,95 pu | Annahme |
| Spannungsfall Abgang | ≤ 3 % | Annahme |
| Leistungsfaktor an der Quelle | ≥ 0,95; Kompensation auf 0,98 in 5-kvar-Stufen | Annahme |
| Strombelastbarkeit | Cu/PVC, Verlegeart C, 95–300 mm² | Schneider Electric, Abb. G20a |
| Umrechnung | 35 °C: 0,94; 2 gebündelte Stromkreise: 0,80 | Schneider Electric, Abb. G12 und G16 |
| Überlastschutz | 1,3 Ir ≤ 1,45 Iz | I₂ = 1,3 Ir Annahme für Leistungsschalter; Bedingung I₂ ≤ 1,45 Iz nach DIN VDE 0100-430 |
| gG-Sicherung | I₂ = 1,6 In | Schneider Electric, Fig. H10 |
| Thermische Kurzschlussfestigkeit | I²t ≤ (k·S)², k = 115 | Schneider Electric, Fig. G52 |
| Kurzschlussspannung | uk = 6 % | Schneider Electric, Fig. G33 |
| Widerstandsanteil | ur = 1 % | Verordnung (EU) Nr. 548/2014, Einordnung |
| Staffelzeit | 0,3 s | Annahme |
| Schaltgeräte | 50 kA Ausschaltvermögen, 105 kA Stoßstrom, 50 kA für 1 s | Annahme |

## Lasten

Für jede Verbrauchergruppe gilt P = n · Pₙ · kᵤ · kₛ / η und Q = P · tan(arccos cos φ). Bei elektrischen Anschlusswerten gilt η = 1. Es gibt keinen zusätzlichen Gruppenfaktor. Die Klassen K1 (kontrolliertes Herunterfahren), K2 (Hauptproduktion) und K3 (abwerfbar) bilden je Abschnitt drei Abgänge.

| Verbrauchergruppe | Anzahl × kW | kᵤ | kₛ | Vergleichswert |
| --- | --- | --- | --- | --- |
| Pumpen | 4 × 22 | 0,85 | 0,8 | Motoren kᵤ im Mittel 0,75; kₛ Motoren ≤ 100 kW 0,8 |
| Steuerung | 2 × 15 | 0,9 | 1 | kein Vergleichswert |
| Druckluft Grundlast | 1 × 75 | 0,9 | 1 | kᵤ 0,75; Einzelmaschine kₛ 1 |
| Prozesslüftung | 3 × 18,5 | 0,9 | 1 | kₛ 0,9 für 2–3 Stromkreise |
| CNC I | 6 × 45 | 0,8 | 0,8 | kₛ 0,7 für 6–9 Stromkreise |
| CNC II | 6 × 45 | 0,8 | 0,8 | kₛ 0,7 für 6–9 Stromkreise |
| Blechbearbeitung | 3 × 65 | 0,85 | 0,8 | kₛ 0,9 |
| Schweißen | 6 × 50 | 0,85 | 0,65 | kₛ 0,7 |
| Druckluft Spitzenlast | 1 × 90 | 0,85 | 0,85 | Einzelmaschine kₛ 1 |
| Hallenklima und Staplerladung | 5 × 30 | 0,9 | 0,8 | Heizung/Klima kₛ 1; Ladepunkte kᵤ 1 |

Die Projektwerte sind Annahmen für einen Zweischichtbetrieb; höhere kᵤ als 0,75 liegen auf der sicheren Seite; niedrigere kₛ bei Blechbearbeitung, Schweißen, Druckluft Spitzenlast und Hallenklima/Staplerladung werden durch die Sensitivität kₛ ±10 % und Last +10 % abgedeckt.

Die Blindleistung wird je aktiver Sammelschiene auf einen rechnerischen Lastleistungsfaktor von 0,98 in 5-kvar-Stufen kompensiert (geregelte Anlage). Bei Leichtlast schaltet die Regelung Stufen ab; ein eigener Leichtlastfall wird nicht gerechnet.

## Varianten und Betriebsfälle

A0 ist Variante A mit einem Transformator und allen Lasten. B0 ist Variante B mit zwei Transformatoren, offener Kupplung QK und allen Lasten. In B1a und B1b bleiben nach dem Ausfall eines Transformators die Klassen K1 und K2 versorgt; K3 ist abgeworfen. QK schließt nur, wenn der fehlerhafte Transformator auf beiden Seiten getrennt ist, die fehlerfreie Sammelschiene freigegeben ist und K3 abgeworfen ist; höchstens zwei von Q1, Q2 und QK dürfen geschlossen sein (Betriebsvoraussetzung, keine Schaltautomatik). B1a versorgt Abschnitt I über QK, B1b Abschnitt II. Die Kompensationsstufen bleiben dabei auf den jeweiligen Abschnitten. Bfull ist der Fall ohne Lastabwurf; er ist nicht zulässig und zeigt nur die Überlast. BP dient nur der Kurzschlussrechnung bei parallel geschalteten Transformatoren. Jeder Abgang bleibt radial.

## Lastfluss

`src/energieverteilung/model.py` rechnet symmetrisch je Phase auf der 400-V-Seite. Die Quelle hat 120 MVA im Lastfluss und R/|Z| = 0,1 (näherungsweise R/X = 0,1). Die Transformatorimpedanz ergibt sich aus U²/Sₙ mit uₖ = 6 % und uᵣ = 1 %. Ströme folgen aus der konjugierten komplexen Leistung je Phase geteilt durch die konjugierte lokale Spannung; die Kompensationsströme werden mit der Spannung der jeweiligen Sammelschiene gebildet. Der Spannungsfall über der gemeinsamen Quelle hängt von der Summe der aktiven Zweigströme ab. Die Fixpunktiteration endet, wenn die Spannungsänderung unter 10⁻¹⁰ V liegt. Für den Vergleich wird aus den Eingabedaten ein unabhängiges 400-V-Ersatznetz in pandapower mit expliziten Leitungen und neu berechneter Kompensation aufgebaut und mit Newton-Raphson gelöst. Verglichen werden alle Sammelschienen- und Endspannungen, die Transformatorströme und die Wirkleistungsverluste einschließlich der Quelle.

## Transformatorauswahl

Gewählt wird die kleinste Leistung aus der Kandidatenliste, die alle Grenzen für den jeweiligen Betrieb erfüllt. Kandidaten unterhalb der reinen Wirkleistungsuntergrenze werden übersprungen. Die Auslastung ist der Quotient aus Transformatorstrom und Nennstrom bei 400 V. Für A wird A0 geprüft, für B werden B0, B1a und B1b geprüft. Die Grenzen stehen im Abschnitt Regelwerke und Grenzwerte. Das Ergebnis sind 1.600 kVA für A und 800 kVA für B.

## Kabel

Alle Kabel sind Cu/PVC in Verlegeart C mit drei belasteten Adern. Die Strombelastbarkeit stammt aus Abb. G20a. Bei 35 °C gilt ein Temperaturfaktor von 0,94. Der Häufungsfaktor 0,80 setzt je thermisch getrennter Gruppe höchstens zwei gebündelte Stromkreise voraus und wird für jeden Stromkreis angesetzt. Für den Querschnitt S in mm², die Länge l in km und n parallele Leiter gilt Z = (ρ/S + j·0,08) · l / n in Ω. Für Spannungsfall und kleinsten Kurzschlussstrom wird ρ = 22,5 Ω·mm²/km verwendet, für den größten Kurzschlussstrom ρ = 18 Ω·mm²/km; beide Werte liegen auf der sicheren Seite gegenüber 22,21 und 18,51 nach Fig. G38. Der Bemessungsstrom der Abgänge wird mit 0,95 · (1 − 0,03) = 0,9215 pu angesetzt. Die Hauptleitung richtet sich nach dem Transformatornennstrom.

Die Abgänge werden aus 95–240 mm² gewählt, zuerst mit wenigen Parallelleitern, dann mit kleinerem Querschnitt. Die Hauptleitungen werden aus 240/300 mm² gewählt, zuerst mit kleinerem Querschnitt, dann mit wenigen Parallelleitern. Geprüft werden I_b ≤ I_r ≤ I_z, 1,3 I_r ≤ 1,45 I_z, Spannungsfall und I²t ≤ (k·S)².

Für die Abgänge wird konservativ 50 kA für 0,08 s angesetzt, das sind 200 kA²s. 120 mm² ergibt (115 · 120)² = 190,44 kA²s und reicht nicht; 150 mm² ergibt 297,56 kA²s. Für die Hauptleitung wird der Fehler vor dem NS-Einspeiseschalter vom MS-Schutz abgeschaltet: 0,35 s + 0,3 s Staffelzeit = 0,65 s. Bei A ergibt sich 8 × 300 mm² (I_z 2.791,4 A ≥ I_r 2.500 A; I²t 918,56 kA²s ≤ 1.190,25 kA²s). Mit 240 mm² wäre die thermische Grenze überschritten. Bei B werden 5 × 240 mm² je Transformator gewählt (I²t 255,52 kA²s ≤ 761,76 kA²s).

Bei vier gebündelten Stromkreisen (Faktor 0,65) bräuchte A 9 statt 8 und B 6 statt 5 Parallelleiter, II/K2 4 statt 3 und I/K3 3 statt 2. Bei 40 °C (Faktor 0,87) liegt I_z bei II/K2 mit 624,31 A unter 630 A und bei I/K3 mit 474,67 A unter 500 A. Ein Schienenverteiler als Alternative für die Hauptleitung A ist vor der Detailplanung zu prüfen.

## Kurzschluss

Für den dreipoligen Fehler gilt das Verfahren nach IEC 60909: c_max = 1,1, c_min = 0,95 für den Endfehler, K_T = 0,95 · c_max / (1 + 0,6 x_T). Für den größten Strom wird ein Netz mit 250 MVA angesetzt. Der Stoßfaktor ist κ = 1,02 + 0,98 e^(−3R/X). Der Motorbeitrag beträgt das 5-Fache des Nennstroms der markierten Maschinen mit R/X = 0,42; daraus folgt κ_M ≈ 1,30. Der Netzanteil wird gegen pandapower `calc_sc` geprüft. Ergebnisse: A0 hat I_k″ = 39,66 kA und i_p = 88,78 kA; B0 Abschnitt I hat 20,98 kA und 46,74 kA; BP hat 39,79 kA und 89,01 kA (`faults.csv`). Die Gerätevorwahl liegt bei 50 kA Ausschaltvermögen und 105 kA Stoßstrom.

## Schutz

Die Schutzkette wird mit Modellkennlinien 12 (Ir/I)² s und festen Zeiten ab dem 5-, 4- bzw. 6-fachen Einstellstrom gerechnet. Die festen Zeiten betragen 0,08 s für den Abgang, 0,2 s für die Kupplung und 0,35 s für den Hauptschalter. Bei A beträgt I_r 2.500 A und die Schwelle 15 kA; bei 10 kA gilt die inverse Modellzeit von 0,75 s. Bei B sind es 1.250 A, 7,5 kA und 0,35 s bei 10 kA. Die Einstellwerte 1.400, 1.800 und 2.250 A in der Liste sind Einstellwerte einstellbarer Leistungsschalter, keine Baugrößen.

Am Leitungsende dient die TN-S-Näherung 0,95 U / (√3 |Z_Q + Z_T + 2 Z_L|) als minimaler Fehlerstrom; verglichen wird mit 1,25 · 5 I_r. Z_L umfasst Hauptleitung und Abgang. Als Alternative wird je Abgang die kleinste gG-Sicherung mit I_n ≥ I_b gewählt und mit I₂ = 1,6 I_n gegen 1,45 I_z geprüft. Bei II/K2 (I_b 533,15 A) ist eine 630-A-Sicherung nötig; I₂ = 1.008 A liegt über 978,09 A. Bei I/K3 (I_b 496,50 A) ist eine 500-A-Sicherung nötig; I₂ = 800 A liegt über 743,65 A. Die übrigen vier Abgänge bestehen diese Vorprüfung. Die Schalterzeiten werden nicht auf die Sicherungsalternative übertragen. Die Kupplung QK führt 469,2 A in B1a bzw. 589,8 A in B1b bei 1.250 A Einstellung. Die Kurven ersetzen keine Selektivitätsprüfung mit Herstellerdaten.

## Sensitivität

Die Sensitivität variiert jeweils einen Parameter bei festgehaltenen Querschnitten; die Kompensation wird nachgeführt. `ks_factor` skaliert kₛ mit Obergrenze 1, `demand_factor` multipliziert P und Q. Bei B1a führt kₛ +10 % zu 749,1 kW und 99,20 % Transformatorstrom; Last +10 % führt zu 764,4 kW und 101,31 % und liegt über der Grenze.

## Validierung

| Prüfung | Ort | Ergebnis |
| --- | --- | --- |
| Fixpunkt gegen pandapower Newton-Raphson (A0, B0, B1a, B1b, Bfull) | `operations.csv` | Spannung < 10⁻¹¹ pu, Strom < 10⁻⁶ A, Verluste < 10⁻⁸ kW |
| Netzanteil des Kurzschlussstroms gegen `calc_sc` | `faults.csv` (`check_ka`, `grid_ka`) | Abweichung < 10⁻¹² kA |
| Leistungsbilanz | `operations.csv`, `balance_kva` | < 10⁻⁹ kVA |
| Komponenten | `tests/test_design.py` | Grenzwerte genau am Rand und knapp darüber, Kabelwahl, thermische Bemessung, Verriegelung, Referenzwerte |

Die Werte zeigen, dass die Gleichungen numerisch gelöst sind. Über die Genauigkeit des Modells gegenüber einer realen Anlage sagen sie nichts.

## Grenzen

Oberschwingungen, Flicker, Anlauf großer Motoren, Selektivität mit Herstellerkennlinien, Erdschluss im MS-Netz, Erwärmung von Schienen, Leerlaufverluste (A 1,98 kW, B 2,34 kW nach den Höchstwerten der EU-Verordnung, nicht in den Verlusten enthalten), Kosten und Verfügbarkeit sind nicht enthalten.

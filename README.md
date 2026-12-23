# Elektrische Vorplanung eines Industriebetriebs

*Modellstudie mit Python und pandapower | Metallverarbeitung, 20/0,4 kV | Stand 21. Dezember 2026*

![Python 3.11](https://img.shields.io/badge/Python-3.11-blue) ![pandapower 3.4.0](https://img.shields.io/badge/pandapower-3.4.0-orange) ![Code unter MIT](https://img.shields.io/badge/Code-MIT-green)

## Auf einen Blick

**Ein oder zwei Transformatoren: Welche Variante versorgt die wichtigen Lasten eines metallverarbeitenden Betriebs weiter, wenn ein Transformator ausfällt?**

Beide Varianten versorgen die Spitzenlast von 1.037,8 kW im Normalbetrieb innerhalb der Planungsgrenzen. Mit einem Transformator (A, 1.600 kVA) steht der Betrieb bei dessen Ausfall still. Mit zwei Transformatoren (B, je 800 kVA) und offener Kupplung übernimmt der verbleibende Transformator nach Abwurf der Lastklasse K3 **694,9 kW**, das sind 67,0 % der Spitzenlast, bei **91,8 %** Auslastung. Ohne Lastabwurf läge die Auslastung bei 139,1 %.

| Kennwert | A: 1 × 1.600 kVA | B: 2 × 800 kVA |
| --- | ---: | ---: |
| Transformatorauslastung im Normalbetrieb | 68,2 % | 76,6 % |
| Versorgung nach Transformatorausfall | keine | K1 + K2: 694,9 kW, 91,8 % |
| Hauptleitung je Transformator (Cu) | 8 × 300 mm² | 5 × 240 mm² |
| Größter Kurzschlussstrom Ik″ / ip an der Hauptverteilung | 39,66 / 88,78 kA | 21,48 / 47,67 kA |
| Verluste im Spitzenlastfall | 19,9 kW | 20,1 kW |
| Leerlaufverluste (Höchstwerte EU 548/2014) | 1,98 kW | 2,34 kW |

![Transformatorauslastung je Betriebsfall](results/figures/auslastung.png)

*Die goldfarbenen Linien markieren die Planungsgrenzen von 80 % im Normalbetrieb und 100 % nach einem Transformatorausfall.*

Lasten, Kabellängen und Schaltgeräte sind synthetisch. Selektivität mit Herstellerdaten, Motoranlauf, Oberschwingungen und Kosten sind nicht untersucht.

[Kurzfassung (PDF)](results/reports/Energieverteilung_Kurzfassung_DE.pdf) | [Bericht (PDF)](results/reports/Energieverteilung_Bericht_DE.pdf) | [Methodik](METHODIK.md) | [Quellen](THIRD_PARTY.md)

<details>
<summary>English summary</summary>

A consulting engineer compares two supply concepts for the low-voltage main distribution of a metal-working plant with a 20 kV connection and a peak load of 1,037.8 kW: one 1,600 kVA transformer (A) or two 800 kVA transformers with an open bus coupler (B). Both options carry the peak load within the planning limits. If a transformer fails, option A loses the whole plant. In option B the remaining transformer supplies the process-critical and core production loads (694.9 kW) through the coupler at 91.8 % loading after the sheddable loads are tripped. Cables, short-circuit currents (IEC 60909 method) and a simplified protection chain are checked. This is a model study with synthetic loads; it is not a design approval.

</details>

## Fragestellung und Vorgehen

Ein Fachplaner legt die Niederspannungs-Hauptverteilung eines metallverarbeitenden Betriebs im Zweischichtbetrieb aus. Zehn Verbrauchergruppen bilden die Leistungsbilanz; je Abschnitt führen drei Abgänge zu den Lastklassen K1 (kontrolliertes Herunterfahren), K2 (Hauptproduktion) und K3 (abwerfbar). Beide Varianten verwenden dieselben Lasten.

Die Studie geht in fünf Schritten vor:

1. Lastermittlung mit Ausnutzungs- und Gleichzeitigkeitsfaktoren und geregelter Kompensation auf cos φ 0,98.
2. Auswahl der kleinsten Transformatorleistung, die im Normalbetrieb höchstens 80 % und nach einem Ausfall höchstens 100 % Auslastung erreicht und die Spannungsgrenzen einhält.
3. Bemessung der Abgänge und Hauptleitungen nach Strombelastbarkeit, Überlastschutz, Spannungsfall und thermischer Kurzschlussfestigkeit.
4. Kurzschlussrechnung nach dem Verfahren der IEC 60909-0 mit Motorbeitrag.
5. Schutzkette mit Modellkennlinien und Vergleich von Leistungsschalter und gG-Sicherung.

Grenzwerte und ihre Herkunft stehen in der [Methodik](METHODIK.md#regelwerke-und-grenzwerte), Kennwerte aus Quellen in [data/referenzwerte.json](data/referenzwerte.json).

## Ergebnisse

### Welche Transformatoren reichen?

| Betriebsfall | Transformatorauslastung | Kleinste Spannung am Leitungsende | Verluste |
| --- | ---: | ---: | ---: |
| A, Normalbetrieb | 68,2 % | 0,969 pu | 19,9 kW |
| B, Normalbetrieb | 76,6 % | 0,967 pu | 20,1 kW |
| B, ein Transformator nach Lastabwurf | 91,8 % | 0,964 pu | 15,0 kW |
| B, ein Transformator ohne Lastabwurf | 139,1 % | 0,949 pu | 29,3 kW |

Bei A überschreitet ein 1.250-kVA-Transformator mit 87,8 % die Grenze von 80 %. Bei B führt 630 kVA im Normalbetrieb zu 97,8 % und nach dem Ausfall zu 117,5 %. Der Fall ohne Lastabwurf ist nicht zulässig. [Betriebsfälle](results/tables/operations.csv) | [Auswahl](results/tables/trials.csv)

### Wie groß ist die Reserve nach dem Ausfall?

Die Kupplung führt je nach Transferrichtung 469,2 oder 589,8 A und bleibt unter ihrer Einstellung von 1.250 A. Weil kₛ höchstens 1 werden kann, wachsen K1 und K2 bei 10 % höherer Gleichzeitigkeit nur um 7,8 %; die Auslastung erreicht 99,2 %. Bei 10 % mehr Leistung übersteigt der Transformatorstrom mit **101,3 %** den Nennwert. Schon im Normalbetrieb überschreiten bei höherer Gleichzeitigkeit einzelne Abgänge ihren Einstellstrom (A 104,1 %, B 104,3 %). [Sensitivität](results/tables/sensitivity.csv)

### Kabel und Hauptleitung

Einen Fehler auf der Hauptleitung zwischen Transformator und Einspeiseschalter schaltet der Mittelspannungsschutz nach 0,65 s ab. In A ergibt das 918,56 kA²s; deshalb sind 8 × 300 mm² nötig, 240 mm² reichen thermisch nicht. B kommt mit 5 × 240 mm² je Transformator aus. Bei vier gebündelten Stromkreisen (Faktor 0,65) wären in A 9 und in B 6 Parallelleiter nötig; bei 40 °C reichen die Abgänge II / K2 und I / K3 nicht mehr aus. Ein Schienenverteiler ist für A als Alternative zu prüfen. [Abgänge](results/tables/feeders.csv) | [Hauptleitungen](results/tables/mains.csv) | [Einlinienschaltbild](results/figures/einlinie.png)

### Kurzschluss und Schutz

An der Hauptverteilung erreicht A 39,66 kA Anfangs-Kurzschlusswechselstrom und 88,78 kA Stoßkurzschlussstrom, B im ungünstigsten Betriebsfall 21,48 kA und 47,67 kA. Die vorgewählten Schaltgeräte mit 50 kA Ausschaltvermögen und 105 kA Stoßstrom reichen in beiden Varianten. Für II / K2 und I / K3 überschreitet der große Prüfstrom einer gG-Sicherung den zulässigen Wert; deshalb sind für die Abgänge einstellbare Leistungsschalter angesetzt. [Kurzschluss](results/tables/faults.csv) | [Schutzkennlinien](results/figures/schutz.png)

## Validierung

- Die Fixpunktrechnung wird in jedem Betriebsfall mit einem unabhängig aufgebauten pandapower-Netz (Newton-Raphson) nachgerechnet; die Abweichungen liegen unter 10⁻¹¹ pu, 10⁻⁶ A und 10⁻⁸ kW.
- Der Netzanteil des Kurzschlussstroms stimmt mit pandapower `calc_sc` auf weniger als 10⁻¹² kA überein; der Motorbeitrag ist geschätzt.
- Tests prüfen jede Grenze genau am Rand und knapp darüber, die Kabelwahl, die thermische Bemessung, die Verriegelung der Kupplung und die Übereinstimmung der Parameter mit den Referenzwerten.
- `scripts/verify_delivery.py` führt die Tests aus, prüft die Zahlen dieses README gegen die Ergebnistabellen und vergleicht alle ausgelieferten Dateien mit ihren Prüfsummen.

Diese Werte belegen die numerische Lösung, nicht die Genauigkeit des Modells gegenüber einer realen Anlage. [Validierung](METHODIK.md#validierung)

## Grenzen und offene Punkte

Lastliste, Kabellängen, Netzkurzschlussleistung und Schaltgeräte sind Annahmen. Die Schutzzeiten sind Modellwerte; Selektivität und Abschaltzeiten sind mit Herstellerdaten nachzuweisen. Nicht untersucht sind eine zweite Mittelspannungseinspeisung, unterbrechungsfreie Versorgung, Motoranlauf, Oberschwingungen, Erdschluss im Mittelspannungsnetz, Erwärmung von Schienen, Kosten und Verfügbarkeit. Die Normen dienen nur zur Einordnung; die Studie ist kein Konformitätsnachweis und keine Ausführungsplanung.

## Reproduktion

Unter Linux mit Python 3.11 im Projektverzeichnis:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/verify_delivery.py
```

`.venv/bin/python scripts/reproduce.py` berechnet alle Tabellen, Grafiken und Berichte neu (wenige Sekunden). [Ablauf](METHODIK.md#ablauf)

## Projektstruktur

```text
config/                    Parameter der Studie
data/                      Referenzwerte mit Quelle und Abrufdatum
src/energieverteilung/     Rechenmodell und Betriebsfälle
scripts/                   Berechnung, Grafiken, Berichte, Prüfung
tests/                     Automatisierte Tests
results/
  tables/                  Ergebnistabellen
  figures/                 Grafiken
  reports/                 Kurzfassung und Bericht
```

## Quellen und Lizenz

Der projekteigene Code steht unter der [MIT-Lizenz](LICENSE). Die Vergleichsrechnungen nutzen [pandapower](https://www.pandapower.org/references/). Strombelastbarkeiten, Umrechnungsfaktoren und weitere Kennwerte stammen aus dem Planungskompendium von Schneider Electric und der Verordnung (EU) Nr. 548/2014; Quellen, Normausgaben und Lizenzen stehen in [THIRD_PARTY.md](THIRD_PARTY.md).

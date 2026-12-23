# Elektrische Vorplanung eines Industriebetriebs

*Modellstudie mit Python und pandapower | Metallverarbeitung, 20/0,4 kV | Stand 23. Dezember 2026*

![Python 3.11](https://img.shields.io/badge/Python-3.11-blue) ![pandapower 3.4.0](https://img.shields.io/badge/pandapower-3.4.0-orange) ![Code unter MIT](https://img.shields.io/badge/Code-MIT-green)

## Auf einen Blick

**Ein oder zwei Transformatoren: Welche Variante versorgt die wichtigen Lasten eines metallverarbeitenden Betriebs weiter, wenn ein Transformator ausfällt?**

Im Normalbetrieb reichen beide Varianten für die Spitzenlast von 1.037,8 kW aus. Fällt in Variante A der einzige Transformator (1.600 kVA) aus, steht der Betrieb still. Variante B hat zwei Transformatoren zu je 800 kVA und eine offene Kupplung. Fällt einer davon aus, versorgt der andere nach dem Abwurf der Lastklasse K3 noch **694,9 kW**, also 67,0 % der Spitzenlast. Er ist dann zu **91,8 %** ausgelastet. Ohne Lastabwurf wären es 139,1 %.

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

Lasten, Kabellängen und Schaltgerätedaten sind Annahmen. Die Selektivität mit Herstellerdaten, der Motoranlauf, Oberschwingungen und Kosten wurden nicht untersucht.

[Kurzfassung (PDF)](results/reports/Energieverteilung_Kurzfassung_DE.pdf) | [Bericht (PDF)](results/reports/Energieverteilung_Bericht_DE.pdf) | [Methodik](METHODIK.md) | [Quellen](THIRD_PARTY.md)

<details>
<summary>English summary</summary>

The study compares two supply concepts for the low-voltage main distribution of a metal-working plant with a 20 kV connection and a peak load of 1,037.8 kW: one 1,600 kVA transformer (A) or two 800 kVA transformers with an open bus coupler (B). Both options carry the peak load within the planning limits. If a transformer fails, option A loses the whole plant. In option B the remaining transformer supplies the process-critical and core production loads (694.9 kW) through the coupler at 91.8% loading after the sheddable loads are tripped. Cables, short-circuit currents (IEC 60909 method) and a simplified protection chain are checked. This is a model study with synthetic loads; it is not a design approval.

</details>

## Fragestellung und Vorgehen

Für einen metallverarbeitenden Betrieb mit zwei Schichten wird die Niederspannungs-Hauptverteilung geplant. Die Leistungsbilanz umfasst zehn Verbrauchergruppen, die auf zwei Abschnitte verteilt sind. In jedem Abschnitt versorgen drei Abgänge die Lastklassen K1 (kontrolliertes Herunterfahren), K2 (Hauptproduktion) und K3 (abwerfbar). Beide Varianten rechnen mit denselben Lasten.

Die Studie geht in fünf Schritten vor:

1. Lastermittlung mit Ausnutzungs- und Gleichzeitigkeitsfaktoren sowie geregelter Kompensation auf cos φ = 0,98.
2. Auswahl der kleinsten Transformatorleistung, die im Normalbetrieb höchstens 80 % und nach einem Ausfall höchstens 100 % Auslastung erreicht und die Spannungsgrenzen einhält.
3. Bemessung der Abgänge und Hauptleitungen nach Strombelastbarkeit, Überlastschutz, Spannungsfall und thermischer Kurzschlussfestigkeit.
4. Kurzschlussrechnung nach dem Verfahren der IEC 60909-0 mit Motorbeitrag.
5. Staffelung der Schutzgeräte mit Modellkennlinien, dazu ein Vergleich von Leistungsschalter und gG-Sicherung.

Grenzwerte und ihre Herkunft stehen in der [Methodik](METHODIK.md#regelwerke-und-grenzwerte), Kennwerte aus Quellen in [data/referenzwerte.json](data/referenzwerte.json).

## Ergebnisse

### Welche Transformatoren reichen?

| Betriebsfall | Transformatorauslastung | Kleinste Spannung am Leitungsende | Verluste |
| --- | ---: | ---: | ---: |
| A, Normalbetrieb | 68,2 % | 0,969 pu | 19,9 kW |
| B, Normalbetrieb | 76,6 % | 0,967 pu | 20,1 kW |
| B, ein Transformator nach Lastabwurf | 91,8 % | 0,964 pu | 15,0 kW |
| B, ein Transformator ohne Lastabwurf | 139,1 % | 0,949 pu | 29,3 kW |

Für Variante A wäre die nächstkleinere Größe mit 1.250 kVA zu knapp, denn sie käme im Normalbetrieb auf 87,8 % statt der zulässigen 80 %. Mit 2 × 630 kVA läge Variante B im Normalbetrieb bei 97,8 % und nach dem Ausfall bei 117,5 %. Ein Betrieb ohne Lastabwurf ist nicht zulässig. [Betriebsfälle](results/tables/operations.csv) | [Auswahl](results/tables/trials.csv)

### Wie groß ist die Reserve nach dem Ausfall?

Je nachdem, welcher Transformator ausfällt, fließen 469,2 oder 589,8 A über die Kupplung. Eingestellt ist sie auf 1.250 A. Steigt die Gleichzeitigkeit um 10 %, nehmen K1 und K2 nur um 7,8 % zu, weil der Gleichzeitigkeitsfaktor kₛ höchstens 1 werden kann. Der Transformator ist dann zu 99,2 % ausgelastet. Bei 10 % mehr Leistung ist er mit **101,3 %** überlastet. Bei höherer Gleichzeitigkeit liegen außerdem schon im Normalbetrieb einzelne Abgänge über ihrem Einstellstrom (A 104,1 %, B 104,3 %). [Sensitivität](results/tables/sensitivity.csv)

### Kabel und Hauptleitung

Einen Fehler auf der Hauptleitung zwischen Transformator und Einspeiseschalter schaltet der Mittelspannungsschutz nach 0,65 s ab. In Variante A wird die Leitung dabei mit 918,56 kA²s beansprucht. Ein Querschnitt von 240 mm² hält das thermisch nicht aus, nötig sind 8 × 300 mm². Variante B kommt mit 5 × 240 mm² je Transformator aus. Liegen vier Stromkreise gebündelt (Faktor 0,65), braucht A 9 und B 6 Parallelleiter. Bei 40 °C sind die Abgänge II / K2 und I / K3 zu schwach. Für A käme auch ein Schienenverteiler infrage. [Abgänge](results/tables/feeders.csv) | [Hauptleitungen](results/tables/mains.csv) | [Einlinienschaltbild](results/figures/einlinie.png)

### Kurzschluss und Schutz

An der Hauptverteilung erreicht A 39,66 kA Anfangs-Kurzschlusswechselstrom und 88,78 kA Stoßkurzschlussstrom, B im ungünstigsten Betriebsfall 21,48 kA und 47,67 kA. Die vorgewählten Schaltgeräte mit 50 kA Ausschaltvermögen und 105 kA Stoßstrom reichen in beiden Varianten aus. In den Abgängen II / K2 und I / K3 liegt der große Prüfstrom einer gG-Sicherung über dem zulässigen Wert. Für die Abgänge sind deshalb einstellbare Leistungsschalter vorgesehen. [Kurzschluss](results/tables/faults.csv) | [Schutzkennlinien](results/figures/schutz.png)

## Validierung

- Jeder Betriebsfall der Fixpunktrechnung wurde mit einem eigens aufgebauten pandapower-Netz (Newton-Raphson) nachgerechnet. Die Abweichungen liegen unter 10⁻¹¹ pu, 10⁻⁶ A und 10⁻⁸ kW.
- Der Netzanteil des Kurzschlussstroms weicht um weniger als 10⁻¹² kA von pandapower `calc_sc` ab. Der Motorbeitrag ist geschätzt.
- Die Tests decken die Grenzwerte, die Kabelwahl, die thermische Bemessung und die Verriegelung der Kupplung ab. `scripts/verify_delivery.py` führt sie aus und vergleicht die Ergebnisdateien mit ihren Prüfsummen.

Damit ist die Rechnung geprüft. Ob die Annahmen zu einer realen Anlage passen, lässt sich so nicht feststellen. [Validierung](METHODIK.md#validierung)

## Grenzen und offene Punkte

Lastliste, Kabellängen, Netzkurzschlussleistung und Schaltgerätedaten sind Annahmen. Die Schutzzeiten stammen aus Modellkennlinien. Selektivität und Abschaltzeiten müssten mit Herstellerdaten nachgewiesen werden.

Nicht untersucht wurden eine zweite Mittelspannungseinspeisung, eine unterbrechungsfreie Versorgung, der Motoranlauf, Oberschwingungen, Erdschlüsse im Mittelspannungsnetz, die Erwärmung von Schienen, Kosten und Verfügbarkeit. Die Normen dienen nur zur Einordnung. Die Studie ist weder ein Konformitätsnachweis noch eine Ausführungsplanung.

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

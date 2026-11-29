# Gleiche Experimente, andere Ursache – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-gleiche-experimente-demo.streamlit.app/)**

Zweites Stück der Reihe zur Ursachenzuschreibung in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Leitfrage der Reihe: **Was legt die Antwort fest: Daten, Mechanismus, Rechenregel oder Auswahl?**

Das erste Stück der Reihe kennt von den zwei Welten (mit und ohne Ursache) nur ihre Verteilungen; deshalb bleiben dort Schranken. Dieses Stück hebt genau diese Annahme auf: Eine Simulation erzeugt beide Welten gemeinsam. Sie liefert eine Zahl statt eines Intervalls, aber welche, hängt daran, wie sie die beiden Welten verbindet (**Kopplung**). Hier lassen die Daten also einen Bereich offen, und der angesetzte Mechanismus wählt darin.

Das Modell ist **ausgedacht**. Keine Zahl ist eine Haftungs-, Rechts- oder Betriebsaussage.

## Kernfrage

Nach einem Maschinenausfall sind Aufträge zu spät. Welchen Anteil der verspäteten Aufträge hat der Ausfall verursacht? **Anteil durch den Ausfall:** unter den mit Ausfall verspäteten Aufträgen der Anteil, der ohne ihn pünktlich gewesen wäre. Gezählt wird jedes Paar aus Tag und verspätetem Auftrag, nach Wahrscheinlichkeit gewichtet.

Bei 40 Aufträgen und Ausfalldauer D = 2 (Frist 3) sind es 36,0 % „am Auftrag“ und 70,8 % mit neuem Seed. Bei einem Ausfall der Dauer 0 meldet der neue Seed (8 Aufträge) 84,1 % der Verspäteten als verursacht.

## Rechenweg und Einschränkungen vorab

Die Anteile der Seite sind exakt gerechnet (Gleitkomma).

- **„An der Uhrzeit“ rechnet die App live.** Steht der Ausgang eines Auftrags in einer Welt fest, liest die andere Welt für ihn nur noch ungelesene Zahlen; ihre bedingte Wahrscheinlichkeit ist dann die einer Welt allein. So genügen bei 40 Aufträgen (D = 2) 143 277 Übergänge, ohne vorgerechnete Tabelle. Gegengeprüft gegen eine Aufzählung, die die Zeit vorwärts läuft.
- **Verschobener Strom, 40 Aufträge, D = 2:** Der Abstand zu „am Auftrag“ ist 4,60 Punkte. Aus den gerundeten Anteilen (40,60 und 35,99 %) ergäbe sich 4,61.
- **„Am Auftrag ist der kleinste Anteil“ hängt an der Schlangenregel** (Gegenprobe unten). Bei zwei oder drei gleichen Maschinen mit gemeinsamer Schlange nach Ankunft gilt der Satz weiter; bei den drei gemessenen anderen Regeln nicht.
- **Bei gelockerter Struktur ist auch die untere Schranke je Auftrag nicht immer erreichbar:** Bei „letzter Ankunft zuerst“ (8 Aufträge, D = 2) liegt sie bei 62,1 %, der kleinste Anteil, den eine Kopplung für alle Aufträge zugleich erreicht, bei 64,3 %.
- Die Prozentzahlen zum Einzeltag stehen hier nur für 8 Aufträge (alle Tage, exakt). Für längere Schichten sind sie nicht angegeben; für 40 Aufträge lassen sich so nicht alle Tage aufzählen.

## Modell

Eine Maschine, Reihenfolge nach Ankunft, leerer Start. Auftrag i (ab 1) kommt zur Zeit 2(i − 1) an. Die Bearbeitung dauert 1, 2 oder 3 Zeiteinheiten mit 0,3, 0,5 und 0,2, unabhängig. Zu spät ist ein Auftrag, dessen Durchlaufzeit über der Frist 3 liegt (genau 3 ist pünktlich). Der Ausfall ist reiner Stillstand: D Zeiteinheiten unmittelbar bevor Auftrag 3 beginnen kann. Welt 0 läuft ohne, Welt 1 mit Ausfall. Wählbar sind 6 bis 40 Aufträge (gerade) und D = 0 bis 4; D = 0 ist die Nullprobe. Die Schicht ist endlich, startet leer und ist nicht eingeschwungen (im Mittel 1,9 Zeiteinheiten Arbeit je 2 Zeiteinheiten Ankunftsabstand); das ist Teil des Modells.

| Kopplung | Regel |
|---|---|
| am Auftrag | Auftrag i hat in beiden Welten dieselbe Dauer |
| an der Uhrzeit | je Zeitpunkt t eine unabhängige Zahl; wer in einer Welt zur Zeit t beginnt, bekommt sie |
| neuer Seed | die Welt ohne Ausfall zieht alle Dauern neu |
| verschobener Strom (Experiment 4) | ein Zufallsstrom; der Ausfallbaustein zieht vor Auftrag 3 eine Zahl, auch bei D = 0 |

Formeln, Beweise und Symboltabelle stehen im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

- **Eine Welt:** Rekursion über die Durchlaufzeit F_j = max(F_(j−1) − 2, 0) + Stillstand + Dauer. Daraus p0 und p1 je Auftrag; „am Auftrag“ und „neuer Seed“ folgen aus Randformeln, die Schranken je Auftrag nach Fréchet.
- **Verschobener Strom:** Paar-Rekursion über beide Durchlaufzeiten mit der noch offenen Ziehung.
- **An der Uhrzeit:** Zustände (nächster Auftrag und Startzeit je Welt) in der Reihenfolge der Zeit.
- **Einzelner Tag:** exakte Brüche; an der Uhrzeit behalten nie benutzte Zeitpunkte ihre ursprüngliche Verteilung.
- **Experiment 3:** alle 6 561 Tage mit 8 Aufträgen.
- Alle Anteile sind exakt (Gleitkomma), keine Simulation. Zufall (SplitMix64) bestimmt nur das Gezeigte: den Tag, die schraffierten Beispielwerte der Zeitleiste und den Strom in der Tabelle von Experiment 4.

**Rechenaufwand** (gezählte Zustandsübergänge, D = 2): eine Welt 150 bei 8 und 2 790 bei 40 Aufträgen, an der Uhrzeit 1 410 und 143 277, verschobener Strom 867 und 27 651. Lokal dauert die Rechnung an der Uhrzeit für 40 Aufträge rund 0,2 s, Experiment 3 je Ausfalldauer rund 1 s (Richtwerte eines Windows-Rechners, nicht vom Cloud-Server).

## Befunde (gemessen, keine Behauptungen)

Wo nichts anderes steht: Frist 3, D = 2. „Anteil“ ist der Anteil durch den Ausfall. Die Tabelle „Zahl → Test“ steht unter „Tests“.

**A. Je Welt gleich, verschiedene Antworten.** Verspätet ohne → mit Ausfall ist in jeder Kopplung gleich, im Mittel über die Aufträge: 8 Aufträge 11,88 → 48,91 %, 40 Aufträge 29,17 → 45,58 %.

| Aufträge | am Auftrag | an der Uhrzeit | neuer Seed | verschobener Strom |
|---|---|---|---|---|
| 6 | 80,32 % | 80,79 % | 87,73 % | 80,32 % |
| 8 | 75,72 % | 76,38 % | 85,50 % | 75,79 % |
| 12 | 67,39 % | 68,34 % | 82,04 % | 67,94 % |
| 20 | 54,54 % | 55,68 % | 77,34 % | 56,45 % |
| 30 | 43,54 % | 44,66 % | 73,47 % | 47,00 % |
| 40 | 35,99 % | 37,01 % | 70,78 % | 40,60 % |

„Am Auftrag“, „an der Uhrzeit“ und „neuer Seed“ fallen bei D = 1 bis 4 mit jedem Schritt von 6 bis 40 Aufträgen; „am Auftrag“ und „neuer Seed“ liegen ab 8 Aufträgen mindestens 2,2 Punkte unter dem Wert bei 6.

**B. Jede dieser Kopplungen lässt jeder Welt ihr eigenes Gesetz.** Das Gesetz aller Fertigstellungszeiten je Welt ist für „am Auftrag“, „an der Uhrzeit“, „neuer Seed“, „verschobener Strom“ und die antithetische Kopplung (u und 1 − u) exakt gleich dem der Welt allein (5 Aufträge, D = 2, in Brüchen). Gegenprobe: Teilt die Welt mit Ausfall dieselben Zahlen sortiert zu (nach ihrem Wert), ist das Gesetz ein anderes. Der allgemeine Grund steht im Formelteil (er gilt ebenso für 1 − u). Daraus folgt, so eingeschränkt wie es gilt: Ein Versuch, der je Tag **eine** der beiden Welten fährt, diese Wahl unabhängig von den Zufallszahlen des Tages trifft (etwa per Los) und nur Ankünfte, Starts und Fertigstellungen aufzeichnet, unterscheidet diese Mechanismen nicht, auch mit beliebig vielen unabhängigen Tagen. Wer vorab misst, was die Dauer festlegt, dieselbe Einheit unter beiden Bedingungen fahren kann, ohne dass der erste Lauf den zweiten ändert, oder Größen außerhalb dieser Aufzeichnung misst, hat andere Daten; ob das reicht, ist nicht gemessen.

**C. „Am Auftrag“ ist hier der kleinste Anteil.** Mit denselben Dauern ist mit Ausfall kein Auftrag früher fertig (Induktion über die Rekursion). Gegenzählung: alle 6 561 Tage mit 8 Aufträgen und D = 0 bis 6, 367 416 Paare aus Tag, Auftrag und D, kein Verstoß; dazu 300 Zufallsfälle mit anderen Dauern, Abständen, Fristen und Ausfallorten. Daraus: harmed je Auftrag = p1 − p0, Anteil = 1 − Σp0 / Σp1, kleiner kann keine Kopplung sein. Mit neuem Seed: 1 − Σp0·p1 / Σp1.

- **Netto** (harmed − helped) ist in jeder Kopplung p1 − p0.
- **Alle Kopplungen:** Bei 8 Aufträgen und D = 2 sind 75,72 bis 100 % zulässig, bei D = 0 0 bis 100 %.
- Die obere Summe (je Auftrag gebildet) ist 100 % genau dann, wenn p0 + p1 ≤ 1 für jeden Auftrag ist; bei D = 0 bis 2 gilt das bei 6 bis 40 Aufträgen. Bei D = 3 und 4 liegt sie in allen 36 Stellungen unter 100 % (8 Aufträge: 97,02 und 88,50 %).
- **p0 + p1 ≤ 1 ist nicht hinreichend** dafür, dass eine Kopplung 100 % für alle Aufträge zugleich erreicht: abstraktes Gegenbeispiel mit höchstens 2/3.
- Im Modell erreicht eine Kopplung die obere Summe für alle Aufträge zugleich bei 6 bis 14 Aufträgen (gerade) und D = 0 bis 4 (Max-Fluss: 6 und 8 ganzzahlig, 10 bis 14 mit gerundeten Kapazitäten). Ab 16 Aufträgen ist das **nicht gezeigt**.

**D. Der neue Seed** ist zulässig (Befund B) und beantwortet eine andere Frage: „Wie wäre ein anderer Tag ohne Ausfall verlaufen?“ Bei D = 0 meldet er 87,10 / 84,05 / 79,57 / 74,00 / 69,95 / 67,36 % bei 6 / 8 / 12 / 20 / 30 / 40 Aufträgen; „am Auftrag“ und „an der Uhrzeit“ melden 0. Am einzelnen Tag antwortet er für einen Auftrag an jedem Tag gleich mit 1 − p0 dieses Auftrags: für die Aufträge 2 bis 8 zwischen 79,0 und 96,0 %, für 2 bis 40 zwischen 61,1 und 96,0 % (Auftrag 1 ist nie zu spät).

**E. Auftrag gegen Uhrzeit im Mittel.** 48 Zellen (8, 20, 40 Aufträge, Frist 2 bis 5, D = 1 bis 4). harmed **je Auftrag**, gemittelt über alle Aufträge einer Zelle, liegt höchstens 2,65 Punkte auseinander; bei einzelnen Aufträgen sind es bis zu 4,50 Punkte (Frist 2, D = 1, Auftrag 4: harmed am Auftrag 29,86 %, an der Uhrzeit 34,36 %). Der **Anteil an den Verspäteten** liegt bei D = 1 zwischen 1,77 und 6,22 Punkte auseinander (10 Zellen über 2,7), bei D = 2 bis 4 (36 Zellen) zwischen 0,02 und 1,14. „An der Uhrzeit“ liegt im Mittel nicht unter „am Auftrag“, weil „am Auftrag“ die untere Schranke ist.

**F. Ein beobachteter Tag.** Frage je mit Ausfall verspätetem Auftrag: Wäre er ohne Ausfall pünktlich gewesen? Alle 6 561 Tage mit 8 Aufträgen, D = 2, gezählt als Paare (Tag, verspäteter Auftrag):

| Zählung | Anteil |
|---|---|
| an der Uhrzeit offen (Antwort weder 0 noch 100 %) | 85,92 % |
| Uhrzeit und Antwort am Auftrag mehr als 0,1 auseinander | 47,65 % |
| das Gegenteil überwiegt (Abstand über 0,5) | 13,23 % |
| Tage mit mindestens einem solchen Auftrag (unter den Tagen mit Verspätung) | 35,57 % |

„Das Gegenteil überwiegt“ liegt bei D = 1 / 2 / 3 / 4 bei 32,75 / 13,23 / 16,04 / 12,26 %, also nicht monoton in D; bei D = 0 ist es an jedem Tag 0. Beispieltag (Dauern 2,2,2,2,2,2,3,3, Auftrag 8): am Auftrag **nein**, an der Uhrzeit 231/250 = 92,4 % ja, neuer Seed 79,0 %. Auch der volle Widerspruch kommt vor: am Tag 2,3,3,1,1,3,3,1 sagt „am Auftrag“ ja (1) und „an der Uhrzeit“ nein (0); der Tag hat Wahrscheinlichkeit 2,2·10⁻⁵, und solche Paare sind bei 8 Aufträgen und D = 2 weniger als 0,005 % aller Paare. „An der Uhrzeit nie unter am Auftrag“ gilt also nur im Mittel.

**G. Gleicher Zufalls-Seed ist keine gleiche Welt.** Beim verschobenen Strom bekommt ab Auftrag 3 jeder Auftrag die Zahl, die ohne Ausfallbaustein der nächste Auftrag hätte.

| Aufträge | D = 0: „durch den Ausfall“ (am Auftrag 0 %) | D = 2: verschoben gegen am Auftrag |
|---|---|---|
| 6 | 42,72 % | exakt gleich |
| 8 | 37,52 % | +0,08 Punkte |
| 20 | 23,60 % | +1,92 Punkte |
| 40 | 17,48 % | +4,60 Punkte |

Zieht der Baustein schon vor Auftrag 1, sind es bei D = 0 für 8 / 20 / 40 Aufträge 35,73 / 22,36 / 16,86 %. Über 6 bis 40 Aufträge und D = 1 bis 4 liegt der verschobene Strom 0 bis 9,06 Punkte über „am Auftrag“; exakt gleich ist er in vier Stellungen (6 Aufträge mit D = 2, 3, 4 und 8 Aufträge mit D = 4), unter 0,1 Punkten liegt er in zehn. Bei 6 Aufträgen und D = 2 ist der Anteil gleich, obwohl in 96,6 % der Ströme mindestens ein Auftrag eine andere Dauer bekommt. **Ein gleicher Anteil belegt keine richtige Zuordnung.**

**Nullprobe:** notwendig, nicht hinreichend. Ein Baustein, der **nur bei D > 0** zieht, besteht sie und verrutscht trotzdem (Beispiel mit Dauer 1 oder 3, zwei Aufträgen, Ausfall vor Auftrag 2, D = 1: 3/4 statt 1/2). Deshalb prüft man bei D > 0, ob jeder Auftrag in beiden Welten dieselbe Ziehung hat (Nummer im Strom, nicht nur den Wert).

**H. Brücke zum ersten Stück der Reihe** (6 Aufträge, nur Auftrag 6, D = 2): p0 = 8481/50000 = 0,1696, p1 = 151741/250000 = 0,6070, PN-Schranken [0,7205; 1]; am Auftrag 0,7205, an der Uhrzeit 0,7287, neuer Seed 0,8304, antithetisch 0,9794. Der Anteil durch den Ausfall ist die mit p1 gewichtete PN der Aufträge, also PN für ein nach Wahrscheinlichkeit gezogenes Paar (Tag, verspäteter Auftrag).

**Das kleinste Beispiel** (Dauer 1 oder 3 je ½, zwei Aufträge, Ausfall vor Auftrag 2 statt wie im Modell vor Auftrag 3, D = 1): am Auftrag 1/2, an der Uhrzeit, neuer Seed und verschobener Strom je 3/4, antithetisch 1. Bei D = 0: 0, 0, 3/4, 1/2, 1. Dass bei D = 1 an der Uhrzeit, neuer Seed und verschobener Strom zusammenfallen, ist eine Besonderheit dieses Beispiels: Mit drei Aufträgen liegt der verschobene Strom bei 11/16 (an der Uhrzeit und neuer Seed noch 3/4), mit vier Aufträgen sind alle drei verschieden.

## Gültigkeit: Gegenprobe mit gelockerter Struktur

Welche Aussagen hängen an „eine Maschine, Reihenfolge nach Ankunft“? Skript `tools/gex_strukturprobe.py`, vollständig über alle 6 561 Tage mit 8 Aufträgen (52 488 Paare aus Tag und Auftrag), „am Auftrag“, D = 2. Mehrere Maschinen mit Ankunftsabstand 1 (bei Abstand 2 wäre ohne Ausfall niemand zu spät), eine Maschine mit Abstand 2. Ausfall wie im Modell; bei den Prioritätsregeln steht die Maschine unmittelbar vor ihrem dritten Start, danach wählt die Regel.

| Struktur | Paare früher fertig mit Ausfall | am Auftrag | untere Schranke je Auftrag | neuer Seed | kleinster Anteil über alle Kopplungen |
|---|---|---|---|---|---|
| zwei gleiche Maschinen, gemeinsame Schlange | 0 | 83,9 % | 83,9 % | 95,4 % | 83,9 % (= am Auftrag) |
| zwei Maschinen mit eigener Schlange, Zuweisung zur kürzeren | 1 848 | 84,8 % | 81,1 % | 94,6 % | 81,1 % |
| eine Maschine, kürzeste Dauer zuerst | 7 797 | 79,0 % | 70,1 % | 88,2 % | 70,1 % |
| eine Maschine, letzte Ankunft zuerst | 5 970 | 72,9 % | 62,1 % | 90,1 % | 64,3 % |

- **Gemeinsame Schlange nach Ankunft, zwei oder drei gleiche Maschinen:** Bei D = 0 bis 4 wird nie ein Auftrag früher fertig. Der allgemeine Grund: Der sortierte Vektor der Zeiten, zu denen die Maschinen frei werden (Rekursion von Kiefer und Wolfowitz), ist in jeder Dauer und jedem Stillstand nicht fallend. „Am Auftrag = untere Schranke“ gilt dort weiter. Bei drei Maschinen ist in diesem Beispiel ohne Ausfall niemand zu spät.
- **Andere Regeln:** Bei den drei gemessenen wird mancher Auftrag mit Ausfall früher fertig. Bei D = 2 ist „am Auftrag“ dort auch nicht der kleinste Anteil: Zu jeder der drei gibt es eine Kopplung mit denselben Verteilungen je Welt, die darunter liegt (letzte Spalte, lineares Programm über die Verspätungsmuster; jede solche Kopplung lässt sich zu einer der ganzen Aufzeichnungen ergänzen). Bei „letzter Ankunft zuerst“ wird sogar die Verspätungswahrscheinlichkeit eines Auftrags mit Ausfall kleiner.
- **Weiter gültig:** Netto = p1 − p0 und die Schranken je Auftrag gelten unabhängig von der Struktur (Eigenschaften jeder Kopplung). Die Formel 1 − Σp0 / Σp1 für „am Auftrag“ braucht die Monotonie.
- Gemessen sind genau diese Strukturen mit dieser Dauerverteilung und Frist 3. „An der Uhrzeit“ wurde bei den gelockerten Strukturen nicht gerechnet (bei zwei Maschinen müsste man erst festlegen, was zwei Starts zur selben Zeit bekommen).

## Ehrliche Grenzen

- Welche Kopplung in einem Betrieb zutrifft, ist nicht Gegenstand dieser Demo. Sie muss mit Wissen über den Ablauf begründet werden; dass solches Wissen sie festlegt oder dass genau eine zutrifft, ist nicht gezeigt.
- Dass dieselbe wirkungslose Störung nichts verursacht, folgt nicht aus den Verteilungen je Welt; dass ein Tag ohne Änderung gleich verläuft, ist Wissen über den Ablauf.
- Die Aussagen zum Einzeltag mit festen Prozentzahlen gelten für 8 Aufträge. Die Ansicht rechnet den gezeigten Tag für jede Länge.
- Die Zeitleiste zeigt für nie beobachtete Zeitpunkte **einen** möglichen Wert (schraffiert); die Tabelle rechnet mit allen.
- Die Abstände zwischen „am Auftrag“ und „an der Uhrzeit“ gelten für diese Dauerverteilung und diese Störung. Warum sie bei D = 2 bis 4 in den 36 Zellen höchstens 1,14 Punkte betragen, ist nicht erklärt.
- Die Tests vergleichen das Modell nicht mit einer Zahl aus der Literatur.

## Quellen

Nur die Kurzfassungen (Abstracts) wurden gelesen:

- Buffalo, Pearson, Klein: *Realizing Common Random Numbers: Event-Keyed Hashing for Causally Valid Stochastic Models*, Preprint 2026, https://arxiv.org/abs/2603.11084. Zustandsbehaftete Zufallsgeneratoren können gemeinsame Zufallszahlen zerstören, wenn ein Eingriff den Ablauf ändert.
- Klein, Abeysuriya, Stuart, Kerr: *Noise-free comparison of stochastic agent-based simulations using common random numbers*, Preprint 2024, https://arxiv.org/abs/2409.02086.
- Dawid, Musio: *Effects of Causes and Causes of Effects*, https://arxiv.org/abs/2104.00119. Kontrafaktische Ansätze enthalten eine Willkür, die zusätzliche Struktur verringern, im Allgemeinen aber nicht beseitigen kann.

Fréchet-Schranken, Transportproblem mit festen Rändern und gemeinsame Zufallszahlen sind Lehrbuchstoff. Die Demo beansprucht keine Neuheit; die Beweise sind elementar.

## Abgrenzung

In der Demo [Gekoppelte Ziehungen](https://sebastianhanisch-gekoppelte-ziehungen-demo.streamlit.app/) ist die gesuchte mittlere Differenz bei jeder Kopplung dieselbe, und die Kopplung ändert die Streuung der Schätzung. Hier hängt die gesuchte Größe selbst an der Kopplung. Das entsprechende Netto hängt auch hier nicht an ihr.

## Tests

230 Tests: Handwerte und Orakel (vollständige Aufzählung in Brüchen, eine zweite Rechnung „an der Uhrzeit“, die die Zeit vorwärts läuft, alle Vektoren über die Zeitpunkte bei Mini-Instanzen, lineare Programme, Max-Fluss), Eigenschaften und Gegenproben, Randfälle, Verdikte über alle 90 Stellungen von Auftragszahl und Ausfalldauer, die Strukturprobe, Claims, Presets, PDF, Oberfläche (AppTest), Layout, Footer, Laufzeit-Importe und Kopien (`gex_rng.py`, `modul_frisch.py`; die Vergleiche überspringen sich ohne Nachbarordner).
| Zahl in dieser README | Test |
|---|---|
| 36,0 / 70,8 / 84,1 % (Kernfrage) | `test_claims.py::test_headline_numbers` |
| Verspätungsanteile, Tabelle in A, 2,2 Punkte | `test_claims.py::test_table_of_shares`, `test_verdicts.py::test_long_shift_verdict_is_true_in_all_90_positions` |
| Gesetz je Welt, Gegenprobe | `test_eigenschaften_gex.py::test_all_five_couplings_give_each_world_the_same_law_of_the_whole_protocol` und der folgende Test |
| 367 416 Paare, 300 Zufallsfälle | `test_claims.py::test_monotonicity_count`, `test_eigenschaften_gex.py::test_same_job_is_the_lower_bound_for_loosened_parameters` |
| 75,72 bis 100 %, 97,02 / 88,50 %, 36 Stellungen | `test_claims.py::test_bounds_numbers`, `test_verdicts.py::test_bounds_verdict_is_true_in_all_90_positions` |
| 2/3, 6 bis 14 Aufträge | `test_oracle_gex.py::test_upper_bound_per_job_is_not_automatically_joint_counterexample`, `::test_upper_bound_is_jointly_reached_up_to_fourteen_jobs` |
| neuer Seed bei D = 0 und je Auftrag | `test_claims.py::test_new_seed_numbers` |
| 48 Zellen | `test_claims.py::test_forty_eight_cells` |
| 4,50 Punkte, 29,86 und 34,36 % (einzelner Auftrag) | `test_claims.py::test_largest_gap_of_a_single_job_in_the_48_cells` |
| Einzeltage (F) | `test_claims.py::test_single_day_numbers` |
| verschobener Strom (G) | `test_claims.py::test_shifted_stream_numbers` |
| Nullprobe | `test_eigenschaften_gex.py::test_a_component_drawing_only_for_positive_d_passes_the_null_test_and_still_slips` |
| Brücke (H), kleinstes Beispiel | `test_claims.py::test_bridge_numbers`, `::test_smallest_example` |
| Strukturprobe (auch Ankunftsabstand 2) | `test_struktur.py` |
| Rechenaufwand (Übergänge) | `test_claims.py::test_work_counts` (Zeiten sind Richtwerte, nicht getestet) |

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `gex_algorithm.py` | eine Welt: Zeitplan, Verspätungswahrscheinlichkeiten, Randformeln, Schranken |
| `gex_couplings.py` | verschobener Strom und „an der Uhrzeit“ (beide Welten gemeinsam) |
| `gex_day.py` | gezeigter Tag, Rechnung am Einzeltag, Experiment 3, Ziehungstabelle |
| `gex_evaluation.py` | Kennzahlen und Verdikte als reine Funktionen |
| `gex_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `gex_pdf_export.py` | PDF-Bericht (fpdf2) |
| `gex_constants.py` | Regler-Grenzen, Presets, Farben, Leitfrage |
| `gex_presets.py` | Permalink (Begrenzen, Einrasten), Presets, Knopf „Neuen Tag ziehen“ |
| `gex_layout.py` | fester Kopf |
| `gex_rng.py` | SplitMix64 (Kopie der Portfolio-Vorlage) |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `tools/gex_strukturprobe.py` | Gegenprobe mit gelockerter Struktur (nicht Teil der App) |
| `tests/` | Tests; `gex_oracle_helpers.py` enthält die unabhängigen Rechenwege |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit (streamlit, plotly, pandas, fpdf2) und Tests (pytest, scipy) |
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Lauf |

## Bewusst nicht enthalten

- Mehrere Ursachen und ihre Aufteilung (Shapley und andere Regeln): das dritte Stück der Reihe.
- Störungen, die die Dauerverteilung ändern (Verschleiß) oder Aufträge einschieben; ein Gumbel-max-Experiment. Ändert die Störung die Verteilung, legt „dasselbe Werkstück“ allein keine Kopplung fest.
- Zeit bis zum Ereignis.
- Tagestypen und Konfundierung (beides im ersten Stück der Reihe).
- Regler für Frist, Dauerverteilung, Ankunftsabstand und Ausfallort.
- Antithetische Kopplung, Transport-LP und Max-Fluss auf der Seite (nur in Tests und hier).
- Streuung der Differenz je Lauf und Varianzgewinne (dazu die Demo Gekoppelte Ziehungen).
- Mehrere Maschinen und andere Prioritätsregeln auf der Seite (nur als Gegenprobe oben).

## Lokal ausführen

Mit Python 3.14 getestet; der CI-Workflow ist auf Python 3.12 eingestellt.

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Tests:

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, pandas und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Ursachenzuschreibung: Ausfall bis Extremjahr](https://sebastianhanisch.net/konzepte-ursachenzuschreibung.html).

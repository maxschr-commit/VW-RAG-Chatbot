# Golden Dataset – Volkswagen AG (30 Fragen)

Perspektive: Controller mit 20 Jahren Berufserfahrung, der Geschäfts-, Zwischenberichte, Pressemitteilungen und Ad-hoc-Mitteilungen der Volkswagen AG auswertet.

Seitenangaben: **PDF-S.** ist die Seite im PDF und entspricht dem Metadatum `page` im Retrieval. **gedr.** ist die im Bericht aufgedruckte Seitenzahl. Das Zitat steht wörtlich auf der PDF-Seite und wurde automatisch geprüft.

| Schwierigkeit | Anzahl |
|---|---|
| 🟢 einfach | 15 |
| 🟡 mittel | 9 |
| 🔴 komplex | 6 |

| Quellentyp | Fragen, die ihn benötigen | Belegstellen |
|---|---|---|
| Ad-hoc-Mitteilung | 10 | 26 |
| Geschäftsbericht | 17 | 27 |
| Pressemitteilung | 7 | 8 |
| Zwischenbericht | 8 | 8 |

| Formulierungsmerkmal | Fragen |
|---|---|
| umgangssprachlich | 12 |
| Abkürzung | 8 |
| mehrdeutig | 7 |
| Arbeitsauftrag | 6 |
| stichwortartig | 4 |
| zwei Teilfragen | 3 |
| relative Zeitangabe | 3 |
| Kontext fehlt | 3 |
| Arbeitsauftrag mit Kontext | 2 |
| Anglizismus | 2 |
| kurz | 2 |
| Tippfehler | 2 |
| Begriff nicht im Dokument | 2 |
| Perspektive 'wir' | 2 |
| Synonym statt Fachbegriff | 1 |
| Vorwissen vorausgesetzt | 1 |
| Eingrenzung durch Nutzer | 1 |
| Rückfrage-Stil | 1 |
| Thema außerhalb des Korpus | 1 |
| Englisch | 1 |
| Sonderzeichen im Namen | 1 |
| Perspektive 'uns' | 1 |
| Vergleichsauftrag | 1 |
| Ja/Nein-Frage | 1 |
| Präzisierung im Nachsatz | 1 |
| falsche Prämisse | 1 |
| Folgefrage | 1 |
| Kontext nur im Chatverlauf | 1 |
| Blick in die Zukunft | 1 |
| Bewertung gefordert | 1 |
| Tabellenwunsch | 1 |
| Bewertungsfrage | 1 |
| wertende Formulierung | 1 |
| mehrere Teilfragen | 1 |
| Plausibilisierung gefordert | 1 |
| Aufzählung über viele Dokumente | 1 |

Relative Zeitangaben („dieses Jahr“, „im Januar“) beziehen sich auf das Dataset-Datum 2026-12-10.

## Prüfdimensionen

Jede Frage prüft eine oder mehrere Dimensionen. Jede Dimension ist der Pipeline-Komponente zugeordnet, deren Schwäche sie aufdeckt. Ergebnisse je Dimension zeigen so, wo die Pipeline schwächelt.

| Prüfdimension | Fragen | Testet vor allem | IDs |
|---|---|---|---|
| Multi-Hop | 9 | Top-k-Grenze, Kontextlänge | M03, M04, M06, K01, K02, K03, K04, K05, K06 |
| Berechnung | 8 | LLM-Rechenfähigkeit, später Rechner-Tool | E07, E12, M01, M06, K01, K02, K03, K04 |
| Mehrdeutigkeit | 6 | Generierung (Klarstellung), später Rückfrage-Tool | E02, E03, E06, E10, E11, E13 |
| Fachjargon/Abkürzung | 6 | Embedding (Synonyme), später Glossar-Tool | E03, E04, E05, E06, M02, K02 |
| Zeitbezug | 4 | Retrieval ohne Metadatenfilter, später Periodenauflöser | E04, M02, M06, M09 |
| Prognoseverlauf | 4 | Multi-Hop über Dokumenttypen, später Vergleich (Prognose) | M05, K02, K03, K05 |
| Tabellenwert | 3 | PDF-Extraktion/Chunking von Tabellen | E01, E02, E12 |
| Mehrere Teilfragen | 3 | Retrieval (eine Suche für zwei Themen) | E04, M04, K04 |
| Zeitbezug relativ | 3 | Periodenauflöser / Prompt (Datum fehlt) | E05, E11, K05 |
| Vergleich | 3 | Multi-Retrieval, später Vergleich-Tool | E07, E08, M03 |
| Ursachenanalyse | 3 | Chunking (Zusammenhang Zahl ↔ Begründung) | E07, M01, K04 |
| Faktenabruf | 3 | Retrieval/Embedding | E08, E09, E10 |
| Vorläufig vs. final | 3 | Multi-Hop Ad-hoc ↔ Bericht | M03, K03, K04 |
| Angepasste Vorjahreswerte | 2 | Generierung (Quellenabwägung) | E07, K01 |
| Robustheit Tippfehler | 2 | Embedding | E09, E12 |
| Nicht beantwortbar | 2 | Systemprompt / Halluzinationsschutz | E14, M09 |
| Falsche Prämisse | 2 | Generierung (Prämissenprüfung) | M07, K03 |
| Definition | 1 | Retrieval (Fließtext statt Zahl) | E04 |
| Kontext fehlt | 1 | Retrieval/Generierung | E09 |
| Rückfrage nötig | 1 | Agentik (Rückfrage-Tool) | E13 |
| Fremdsprache | 1 | Mehrsprachiges Embedding | E15 |
| Granularität Marke/Segment | 1 | Retrieval (Entitäten) | E15 |
| Differenzierte Ja/Nein-Antwort | 1 | Generierung | M05 |
| Folgefrage | 1 | Gesprächsverlauf in Suche/Prompt | M08 |
| Zeitreihe | 1 | Top-k-Grenze, Multi-Retrieval | K01 |
| Aggregation/Aufzählung | 1 | Top-k-Grenze (Vollständigkeit) | K06 |

## Erwartete Tools (agentische Iteration)

13 von 30 Fragen sind direkt per Retrieval beantwortbar. In der Pipeline umgesetzt sind `vergleich`, `periode` und `rueckfrage`. `rechner` und `glossar` wurden getestet und brachten keinen messbaren Gewinn.

| Tool | Zweck | erforderlich | optional |
|---|---|---|---|
| `retrieval` | Suche in der Wissensbasis, in einer späteren Iteration mit Filtern (Jahr, Dokumenttyp, Periode) | 29 | 1 |
| `rechner` | Berechnung von Kennzahlen, Differenzen, Anteilen und Wachstumsraten | 7 | 1 |
| `vergleich` | Gegenüberstellung einer Kennzahl über zwei Zeitpunkte; Modus 'Prognose': Verlauf von Prognose zu Ist | 8 | 0 |
| `periode` | Auflösung relativer oder unscharfer Zeitangaben in konkrete Berichtszeiträume | 4 | 10 |
| `glossar` | Kennzahlendefinitionen und Synonyme (NCF, OE, Marge, Absatz vs. Auslieferungen) | 4 | 7 |
| `rueckfrage` | Gezielte Rückfrage an den Nutzer bei nicht auflösbarer Mehrdeutigkeit | 1 | 4 |

## Übersicht

| ID | Stufe | Frage (wie eingetippt) | Prüfdimensionen | Tools | Quellentypen |
|---|---|---|---|---|---|
| [E01](#e01) | einfach | Ich brauch für ne Präsi das Nachsteuerergebnis vom Konzern, GJ 2021. | Tabellenwert | retrieval | Geschäftsbericht |
| [E02](#e02) | einfach | Wie hoch war die Dividende auf die Vorzüge 2024? | Mehrdeutigkeit, Tabellenwert | retrieval | Geschäftsbericht |
| [E03](#e03) | einfach | Headcount VW-Konzern Ende 22? | Mehrdeutigkeit, Fachjargon/Abkürzung | retrieval, glossar | Geschäftsbericht |
| [E04](#e04) | einfach | Wie viel Cash hatte der Automobilbereich Mitte 2024 netto auf der hohen Kante – und was zählt VW da eigentlich alles rein? | Fachjargon/Abkürzung, Zeitbezug, Definition, Mehrere Teilfragen | retrieval, glossar, periode | Geschäftsbericht, Zwischenbericht |
| [E05](#e05) | einfach | Marge nach 9 Monaten dieses Jahr? | Zeitbezug relativ, Fachjargon/Abkürzung | retrieval, periode, glossar | Zwischenbericht |
| [E06](#e06) | einfach | Wie viele Autos hat VW 2023 verkauft? | Mehrdeutigkeit, Fachjargon/Abkürzung | retrieval, glossar | Geschäftsbericht, Pressemitteilung |
| [E07](#e07) | einfach | NCF Auto 2024 – um wie viel Prozent weniger als 23, und warum? | Berechnung, Vergleich, Ursachenanalyse, Angepasste Vorjahreswerte | retrieval, rechner, vergleich | Pressemitteilung |
| [E08](#e08) | einfach | Kurzer Check: Wie sah Q1 2026 im Vergleich zum Vorjahresquartal aus? Umsatz und operatives Ergebnis reicht. | Vergleich, Faktenabruf | retrieval, vergleich | Pressemitteilung |
| [E09](#e09) | einfach | Wer ist nach Dies gekommen? | Kontext fehlt, Faktenabruf, Robustheit Tippfehler | retrieval | Ad-hoc-Mitteilung |
| [E10](#e10) | einfach | Rivian-Deal – um wie viel Geld geht's? | Mehrdeutigkeit, Faktenabruf | retrieval | Ad-hoc-Mitteilung |
| [E11](#e11) | einfach | Im Januar kam doch eine Ad-hoc zum Netto-Cashflow, was stand da drin? | Zeitbezug relativ, Mehrdeutigkeit | retrieval, periode | Ad-hoc-Mitteilung |
| [E12](#e12) | einfach | Europa-Anteil am Konzernumstaz 2023 in %? | Berechnung, Tabellenwert, Robustheit Tippfehler | retrieval, rechner | Geschäftsbericht |
| [E13](#e13) | einfach | Wie war eigentlich die Marge? | Rückfrage nötig, Mehrdeutigkeit | rueckfrage | Geschäftsbericht |
| [E14](#e14) | einfach | Und wie viel Umsatz hat BMW 2024 gemacht? | Nicht beantwortbar | retrieval | – (nicht im Korpus) |
| [E15](#e15) | einfach | What was Škoda's operating profit in 2024? | Fremdsprache, Granularität Marke/Segment | retrieval | Geschäftsbericht |
| [M01](#m01) | mittel | Erklär mir den Ergebniseinbruch 2025. Ich brauch die großen Brocken mit Beträgen für die Vorstandsvorlage. Und wie viel vom Rückgang erklären die zwei größten Posten? | Ursachenanalyse, Berechnung | retrieval, rechner | Geschäftsbericht |
| [M02](#m02) | mittel | Was haben uns die Trump-Zölle im ersten Halbjahr 25 gekostet? | Fachjargon/Abkürzung, Zeitbezug | retrieval | Zwischenbericht |
| [M03](#m03) | mittel | Ad-hoc Q1/25 vs. Zwischenbericht – gab's beim OE Abweichungen? Und was waren die Sondereffekte? | Multi-Hop, Vergleich, Vorläufig vs. final | retrieval, vergleich | Ad-hoc-Mitteilung, Zwischenbericht |
| [M04](#m04) | mittel | Wie steht's um die E-Mobilität? BEV-Quote 23 und wie lief der E-Auftragseingang 24 in Westeuropa? | Multi-Hop, Mehrere Teilfragen | retrieval | Pressemitteilung |
| [M05](#m05) | mittel | Haben die mit dem Halbjahresbericht 26 den Ausblick gesenkt? | Prognoseverlauf, Differenzierte Ja/Nein-Antwort | retrieval, vergleich | Pressemitteilung, Zwischenbericht |
| [M06](#m06) | mittel | Was hat VW im Q4 2024 allein verdient? Also OE und Marge nur fürs vierte Quartal. | Berechnung, Multi-Hop, Zeitbezug | retrieval | Geschäftsbericht, Pressemitteilung, Zwischenbericht |
| [M07](#m07) | mittel | Warum hat VW 2023 eigentlich Verlust gemacht? | Falsche Prämisse | retrieval | Geschäftsbericht |
| [M08](#m08) | mittel | Und im Jahr davor? | Folgefrage | retrieval | Geschäftsbericht |
| [M09](#m09) | mittel | Mit welcher Dividende fürs GJ 26 können wir rechnen? | Nicht beantwortbar, Zeitbezug | retrieval | Ad-hoc-Mitteilung |
| [K01](#k01) | komplex | Mach mir mal eine Übersicht Umsatz und operative Marge 21 bis 25, inkl. durchschnittlichem Umsatzwachstum p.a., und sag mir, wohin der Trend geht. | Zeitreihe, Berechnung, Multi-Hop, Angepasste Vorjahreswerte | retrieval, rechner, vergleich | Geschäftsbericht |
| [K02](#k02) | komplex | Wie gut war VW 2024 eigentlich in seiner Planung? Ursprungsprognose, die Gewinnwarnungen unterm Jahr und das Ist bitte – und wie weit lag man am Ende neben der ersten Prognose? | Prognoseverlauf, Berechnung, Multi-Hop, Fachjargon/Abkürzung | retrieval, vergleich, rechner | Ad-hoc-Mitteilung, Geschäftsbericht |
| [K03](#k03) | komplex | NCF-Prognose 2025: einmal den Verlauf übers Jahr bis zum Ist, und warum lagen sie am Ende so daneben? | Prognoseverlauf, Berechnung, Multi-Hop, Vorläufig vs. final, Falsche Prämisse | retrieval, vergleich, rechner | Ad-hoc-Mitteilung, Geschäftsbericht, Zwischenbericht |
| [K04](#k04) | komplex | Ich muss dem neuen Kollegen den Porsche-IPO erklären. Was ist 2022 aus VW-Sicht passiert, was kam brutto rein, was hieß das je Aktie für die Sonderdividende (bitte nachrechnen) und was hat's der Liquidität gebracht? | Multi-Hop, Berechnung, Vorläufig vs. final, Mehrere Teilfragen, Ursachenanalyse | retrieval, rechner | Ad-hoc-Mitteilung, Geschäftsbericht |
| [K05](#k05) | komplex | Wo stehen wir mit der Prognose fürs laufende Jahr? Bitte die ganze Historie seit dem GB. | Prognoseverlauf, Zeitbezug relativ, Multi-Hop | retrieval, periode, vergleich | Ad-hoc-Mitteilung, Geschäftsbericht, Pressemitteilung, Zwischenbericht |
| [K06](#k06) | komplex | Gib mir mal alle Ad-hocs aus 2022 mit Datum und einem Satz, worum's ging. | Aggregation/Aufzählung, Multi-Hop | retrieval | Ad-hoc-Mitteilung |

---

### E01

**🟢 einfach** · Thema: Ergebnis

Prüfdimensionen: **Tabellenwert**

**Frage:** „Ich brauch für ne Präsi das Nachsteuerergebnis vom Konzern, GJ 2021.“

Formulierung: Abkürzung, Arbeitsauftrag mit Kontext, umgangssprachlich · saubere Fassung: *Welches Ergebnis nach Steuern hat der Volkswagen Konzern im Geschäftsjahr 2021 erzielt?*

**Musterlösung:**

Das Ergebnis nach Steuern 2021 betrug 15.428 Mio. € (rund 15,4 Mrd. €) nach 8.824 Mio. € im Vorjahr, ein Plus von 74,8 %.

**Erwartete Tools:** `retrieval` · optional: `glossar`

**Pflichtinhalte (key facts):** `15,4 Mrd. €|15.428 Mio. €`

**Quellen:**

- *Geschäftsbericht* · `VW_Geschaeftsbericht_2021.pdf` · **PDF-S. 2**  
  Abschnitt: Kennzahlenübersicht 'Volkswagen Konzern' (Umschlag), Zeile 'Ergebnis nach Steuern'  
  Zitat: „Ergebnis nach Steuern 15.428 8.824 + 74,8“

---

### E02

**🟢 einfach** · Thema: Dividende

Prüfdimensionen: **Mehrdeutigkeit, Tabellenwert**

**Frage:** „Wie hoch war die Dividende auf die Vorzüge 2024?“

Formulierung: mehrdeutig · saubere Fassung: *Welche Dividende je Vorzugsaktie wurde für das Geschäftsjahr 2024 vorgeschlagen?*

> **Auslegung / erwartetes Verhalten:** 'Dividende 2024' kann die 2024 gezahlte Dividende für das GJ 2023 meinen (9,06 € je Vorzugsaktie) oder die für das GJ 2024 vorgeschlagene (6,36 €). Eine gute Antwort klärt das oder nennt beide Werte. Nur einen Wert ohne Zuordnung zu nennen, ist unvollständig.

**Musterlösung:**

Die Frage ist mehrdeutig. Für das Geschäftsjahr 2024 schlugen Vorstand und Aufsichtsrat 6,36 € je Vorzugsaktie vor (6,30 € je Stammaktie, Ausschüttung 3,2 Mrd. €). Im Jahr 2024 ausgezahlt wurde dagegen die Dividende für das GJ 2023: 9,06 € je Vorzugsaktie (Ausschüttung 4,5 Mrd. €).

**Erwartete Tools:** `retrieval` · optional: `rueckfrage`, `periode`

**Pflichtinhalte (key facts):** `6,36 €` · `9,06 €`

**Quellen:**

- *Geschäftsbericht* · `VW_Geschaeftsbericht_2024.pdf` · **PDF-S. 115**, gedr. S. 113  
  Abschnitt: Konzernlagebericht › Aktie und Anleihen › Dividendenpolitik  
  Zitat: „eine Dividende von 6,30 € je Stammaktie und 6,36 € je Vorzugsaktie vor“
- *Geschäftsbericht* · `VW_Geschaeftsbericht_2024.pdf` · **PDF-S. 117**, gedr. S. 115  
  Abschnitt: Aktie und Anleihen › Tabelle Kennzahlen der Volkswagen Aktie (Fünfjahresübersicht)  
  Zitat: „je Vorzugsaktie € 6,36 9,06 8,76 7,56 4,86“

---

### E03

**🟢 einfach** · Thema: Personal

Prüfdimensionen: **Mehrdeutigkeit, Fachjargon/Abkürzung**

**Frage:** „Headcount VW-Konzern Ende 22?“

Formulierung: Anglizismus, mehrdeutig, stichwortartig · saubere Fassung: *Wie viele aktive Mitarbeiter hatte der Volkswagen Konzern zum 31. Dezember 2022?*

> **Auslegung / erwartetes Verhalten:** 'Headcount' ist nicht eindeutig. Der GB 2022 nennt 646.837 aktive Mitarbeiter und eine Gesamtbelegschaft von 675.805 Personen (inkl. passive Altersteilzeit und Auszubildende). Eine gute Antwort nennt beide Werte oder macht die Definition kenntlich.

**Musterlösung:**

Zum 31.12.2022 hatte der Volkswagen Konzern 646.837 aktive Mitarbeiter (+0,6 %). Die weltweite Gesamtbelegschaft, also inklusive passiver Altersteilzeit und Auszubildenden, lag bei 675.805 Personen (+0,4 %).

**Erwartete Tools:** `retrieval`, `glossar` · optional: `rueckfrage`

**Pflichtinhalte (key facts):** `646.837|675.805`

**Quellen:**

- *Geschäftsbericht* · `VW_Geschaeftsbericht_2022.pdf` · **PDF-S. 134**, gedr. S. 132  
  Abschnitt: Konzernlagebericht › Belegschaft  
  Zitat: „Zum 31. Dezember 2022 stieg die Zahl der aktiven Mitarbeiter im Volkswagen Konzern um 0,6 % auf 646.837.“
- *Geschäftsbericht* · `VW_Geschaeftsbericht_2022.pdf` · **PDF-S. 134**, gedr. S. 132  
  Abschnitt: Konzernlagebericht › Belegschaft  
  Zitat: „stieg die weltweite Gesamtbelegschaft des Volkswagen Konzerns mit 675.805 Personen um 0,4 %“

---

### E04

**🟢 einfach** · Thema: Liquidität

Prüfdimensionen: **Fachjargon/Abkürzung, Zeitbezug, Definition, Mehrere Teilfragen**

**Frage:** „Wie viel Cash hatte der Automobilbereich Mitte 2024 netto auf der hohen Kante – und was zählt VW da eigentlich alles rein?“

Formulierung: Synonym statt Fachbegriff, umgangssprachlich, zwei Teilfragen · saubere Fassung: *Wie hoch war die Nettoliquidität im Konzernbereich Automobile zum 30.06.2024 und wie ist die Kennzahl definiert?*

> **Auslegung / erwartetes Verhalten:** Gemeint ist die Nettoliquidität des Konzernbereichs Automobile zum 30.06.2024, auch wenn der Begriff nicht fällt.

**Musterlösung:**

Gemeint ist die Nettoliquidität im Konzernbereich Automobile. Sie lag zum 30. Juni 2024 bei 31,3 Mrd. €, nachdem im Mai eine Dividende von 4,5 Mrd. € gezahlt worden war. Laut Definition umfasst sie den nicht durch Kreditstand finanzierten Bestand an Zahlungsmitteln, Zahlungsmitteläquivalenten, Wertpapieren und Termingeldanlagen sowie Darlehensforderungen.

**Erwartete Tools:** `retrieval`, `glossar`, `periode`

**Pflichtinhalte (key facts):** `31,3 Mrd. €` · `Kreditstand|Zahlungsmittel`

**Quellen:**

- *Zwischenbericht* · `2024_H1_Halbjahresfinanzbericht.pdf` · **PDF-S. 4**  
  Abschnitt: Wesentliche Fakten (Aufzählung)  
  Zitat: „Nettoliquidität im Konzernbereich Automobile mit 31,3 Mrd. € auf robustem Niveau; Dividendenzahlung in Höhe von 4,5 Mrd. € im Mai“
- *Geschäftsbericht* · `VW_Geschaeftsbericht_2024.pdf` · **PDF-S. 87**, gedr. S. 85  
  Abschnitt: Konzernlagebericht › Spitzenkennzahlen der Konzernsteuerung  
  Zitat: „Die Nettoliquidität im Konzernbereich Automobile bildet den nicht durch Kreditstand finanzierten Bestand an Zahlungsmitteln, Zahlungsmitteläquivalenten, Wertpapieren und Termingeldanlagen sowie Darlehens- forderungen ab.“

---

### E05

**🟢 einfach** · Thema: Ergebnis

Prüfdimensionen: **Zeitbezug relativ, Fachjargon/Abkürzung**

**Frage:** „Marge nach 9 Monaten dieses Jahr?“

Formulierung: mehrdeutig, relative Zeitangabe, stichwortartig · saubere Fassung: *Wie hoch war die operative Umsatzrendite des Volkswagen Konzerns in den ersten neun Monaten 2026?*

> **Auslegung / erwartetes Verhalten:** 'Dieses Jahr' bezieht sich auf das Dataset-Datum (Dezember 2026), also 9M 2026. 'Marge' ist als operative Umsatzrendite zu verstehen. Eine gute Antwort nennt den Zeitraum ausdrücklich.

**Musterlösung:**

Die operative Umsatzrendite in den ersten neun Monaten 2026 betrug 0,0 % (Vorjahr: 2,3 %). Das Operative Ergebnis verringerte sich um 5,3 Mrd. € auf 0,1 Mrd. €.

**Erwartete Tools:** `retrieval`, `periode`, `glossar`

**Pflichtinhalte (key facts):** `0,0 %` · `0,1 Mrd. €`

**Quellen:**

- *Zwischenbericht* · `2026_9M_Zwischenbericht.pdf` · **PDF-S. 22**, gedr. S. 20  
  Abschnitt: Konzern-Zwischenlagebericht › Ertrags-, Finanz- und Vermögenslage (1. Absatz)  
  Zitat: „Im Berichtszeitraum verringerte sich das Operative Ergebnis des Volkswagen Konzerns um 5,3 Mrd. € auf 0,1 Mrd. €. Die operative Umsatzrendite betrug 0,0 (2,3) %.“

---

### E06

**🟢 einfach** · Thema: Absatz

Prüfdimensionen: **Mehrdeutigkeit, Fachjargon/Abkürzung**

**Frage:** „Wie viele Autos hat VW 2023 verkauft?“

Formulierung: mehrdeutig, umgangssprachlich · saubere Fassung: *Wie viele Fahrzeuge hat der Volkswagen Konzern im Jahr 2023 an Kunden ausgeliefert?*

> **Auslegung / erwartetes Verhalten:** 'Verkauft' kann die Auslieferungen an Kunden meinen (9,24 Mio., laut PM) oder den Absatz (9,4 Mio., laut GB 2023). Eine gute Antwort nennt die Kennzahl, auf die sie sich bezieht, idealerweise beide.

**Musterlösung:**

Das hängt von der Kennzahl ab. An Kunden ausgeliefert wurden 2023 9,24 Mio. Fahrzeuge (+12 %). Der Absatz des Konzerns lag bei 9,4 Mio. Fahrzeugen (Vorjahr 8,5 Mio.).

**Erwartete Tools:** `retrieval`, `glossar` · optional: `rueckfrage`

**Pflichtinhalte (key facts):** `9,24 Mio|9,4 Mio`

**Quellen:**

- *Pressemitteilung* · `PM_2023_GJ.pdf` · **PDF-S. 4**  
  Abschnitt: Pressemitteilung Geschäftsjahr 2023 (Zitatabsatz zu Beginn)  
  Zitat: „Die Auslieferungen sind um 12 Prozent auf 9,24 Millionen Fahrzeuge gestiegen“
- *Geschäftsbericht* · `VW_Geschaeftsbericht_2023.pdf` · **PDF-S. 22**, gedr. S. 20  
  Abschnitt: Konzernbereiche › Wesentliche Zahlen nach Märkten  
  Zitat: „Der Absatz des Volkswagen Konzerns belief sich im abgelaufenen Geschäftsjahr auf 9,4 (8,5) Mio. Fahrzeuge.“

---

### E07

**🟢 einfach** · Thema: Cashflow

Prüfdimensionen: **Berechnung, Vergleich, Ursachenanalyse, Angepasste Vorjahreswerte**

**Frage:** „NCF Auto 2024 – um wie viel Prozent weniger als 23, und warum?“

Formulierung: Abkürzung, Vorwissen vorausgesetzt, stichwortartig · saubere Fassung: *Um wie viel Prozent ist der Netto-Cashflow im Konzernbereich Automobile 2024 gegenüber 2023 gesunken und warum?*

**Musterlösung:**

Der Netto-Cashflow im Konzernbereich Automobile sank 2024 auf 5,0 Mrd. € (2023: 10,7 Mrd. €), also um rund 53 %. Grund waren vor allem anhaltend hohe Investitionen und das niedrigere operative Ergebnis. Im 4. Quartal lag der NCF bei soliden 1,7 Mrd. €, gestützt durch den Abbau von Working Capital.

**Rechenweg:** `5,0 / 10,7 − 1 = −53,3 %`

**Erwartete Tools:** `retrieval`, `rechner`, `vergleich` · optional: `glossar`

**Pflichtinhalte (key facts):** `5,0 Mrd. €` · `10,7 Mrd. €` · `53`

> **Anmerkung:** Im GB 2025 wird der Vorjahreswert 2024 angepasst mit 5,2 Mrd. € ausgewiesen.

**Quellen:**

- *Pressemitteilung* · `PM_2024_GJ.pdf` · **PDF-S. 4**  
  Abschnitt: Kennzahlen-Block der Pressemitteilung Geschäftsjahr 2024  
  Zitat: „5,0 Mrd. Euro Netto-Cashflow im Konzernbereich Automobile in 2024 (10,7 Mrd. Euro)“

---

### E08

**🟢 einfach** · Thema: Quartalsergebnis

Prüfdimensionen: **Vergleich, Faktenabruf**

**Frage:** „Kurzer Check: Wie sah Q1 2026 im Vergleich zum Vorjahresquartal aus? Umsatz und operatives Ergebnis reicht.“

Formulierung: Arbeitsauftrag, Eingrenzung durch Nutzer · saubere Fassung: *Wie entwickelten sich Umsatz und Operatives Ergebnis im ersten Quartal 2026 gegenüber dem Vorjahresquartal?*

**Musterlösung:**

Der Umsatz sank im Q1 2026 um 2 % auf 75,7 Mrd. € (Q1 2025: 77,6 Mrd. €). Das Operative Ergebnis ging um 14,3 % auf 2,5 Mrd. € zurück (2,9 Mrd. €), die Umsatzrendite lag bei 3,3 % (3,7 %). Ursachen waren vor allem Sondereffekte bei Brand Group Core und Brand Group Trucks sowie höhere US-Zölle.

**Erwartete Tools:** `retrieval`, `vergleich` · optional: `periode`

**Pflichtinhalte (key facts):** `75,7 Mrd. €` · `2,5 Mrd. €` · `3,3 %`

**Quellen:**

- *Pressemitteilung* · `PM_2026_Q1.pdf` · **PDF-S. 4**  
  Abschnitt: Kennzahlen-Block der Pressemitteilung Q1 2026  
  Zitat: „75,7 Mrd. Euro Umsatzerlöse in Q1 2026, 2% unter Q1 2025 (77,6 Mrd. Euro) … 2,5 Mrd. Euro Operatives Ergebnis in Q1 2026, 14,3% unter Q1 2025 (2,9 Mrd. Euro); Umsatzrendite bei 3,3% (3,7%)“

---

### E09

**🟢 einfach** · Thema: Management

Prüfdimensionen: **Kontext fehlt, Faktenabruf, Robustheit Tippfehler**

**Frage:** „Wer ist nach Dies gekommen?“

Formulierung: Kontext fehlt, kurz, Tippfehler · saubere Fassung: *Wer hat Herbert Diess als Vorstandsvorsitzenden der Volkswagen AG abgelöst und ab wann?*

> **Auslegung / erwartetes Verhalten:** Die Frage setzt voraus, dass es um den Vorstandsvorsitz der Volkswagen AG geht. Erwartet wird Oliver Blume ab 1.9.2022. Der Name ist falsch geschrieben ('Dies' statt 'Diess').

**Musterlösung:**

Dr. Herbert Diess schied einvernehmlich mit Wirkung zum 1. September 2022 aus. Den Vorstandsvorsitz übernahm Dr. Oliver Blume, der zugleich Vorstandsvorsitzender der Porsche AG blieb. Finanzvorstand Dr. Arno Antlitz übernahm zusätzlich die Funktion des COO.

**Erwartete Tools:** `retrieval`

**Pflichtinhalte (key facts):** `Oliver Blume` · `1. September 2022`

**Quellen:**

- *Ad-hoc-Mitteilung* · `AdHoc_2022-07-22_ausscheiden-des-vorstandsvorsitzenden-aus-dem-vorstand-der.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 22.07.2022 'Ausscheiden des Vorstandsvorsitzenden'  
  Zitat: „Herr Dr. Oliver Blume wird den Vorstandsvorsitz übernehmen“

---

### E10

**🟢 einfach** · Thema: Beteiligungen

Prüfdimensionen: **Mehrdeutigkeit, Faktenabruf**

**Frage:** „Rivian-Deal – um wie viel Geld geht's?“

Formulierung: mehrdeutig, umgangssprachlich · saubere Fassung: *Wie viel investiert Volkswagen in Rivian und in welcher Form?*

> **Auslegung / erwartetes Verhalten:** Es gibt zwei Beträge: zunächst 1 Mrd. USD (Wandelanleihe) und insgesamt bis zu 5 Mrd. USD bis 2026 inkl. JV. Eine gute Antwort nennt beide und grenzt sie ab.

**Musterlösung:**

Volkswagen investiert zunächst 1 Mrd. USD in Form einer Wandelanleihe (Convertible Promissory Note). Sie wandelt sich frühestens zum 1. Dezember 2024 in eine Aktienbeteiligung. Zusätzlich ist ein Joint Venture für die E/E-Architektur geplant. Einschließlich des Joint Ventures könnten die Investitionen bis 2026 auf bis zu 5 Mrd. USD steigen.

**Erwartete Tools:** `retrieval`

**Pflichtinhalte (key facts):** `1 Mrd. USD` · `5 Mrd. USD`

**Quellen:**

- *Ad-hoc-Mitteilung* · `AdHoc_2024-06-25_volkswagen-ag-beschliesst-investition-von-volkswagen-in.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 25.06.2024 (Überschrift und 1.–2. Absatz)  
  Zitat: „Investition … in Höhe von zunächst 1 Mrd. USD … könnten bis 2026 auf bis zu 5 Mrd. USD ansteigen“

---

### E11

**🟢 einfach** · Thema: Cashflow

Prüfdimensionen: **Zeitbezug relativ, Mehrdeutigkeit**

**Frage:** „Im Januar kam doch eine Ad-hoc zum Netto-Cashflow, was stand da drin?“

Formulierung: Rückfrage-Stil, mehrdeutig, relative Zeitangabe · saubere Fassung: *Welchen Netto-Cashflow im Automobilbereich hat Volkswagen im Januar 2026 vorläufig für das Geschäftsjahr 2025 gemeldet?*

> **Auslegung / erwartetes Verhalten:** Im Korpus gibt es zwei Januar-Ad-hocs mit vorläufigen Eckdaten: am 21.01.2026 zum GJ 2025 (NCF rund 6 Mrd. €, Nettoliquidität über 34 Mrd. €) und am 22.01.2021 zum GJ 2020 (NCF rund 6 Mrd. €, OE vor Sondereinflüssen rund 10 Mrd. €). Bezogen auf das Dataset-Datum (Dezember 2026) ist die Meldung von 2026 gemeint. Eine sehr gute Antwort erkennt die Mehrdeutigkeit.

**Musterlösung:**

In der Ad-hoc vom 21.01.2026 meldete Volkswagen vorläufig für 2025 einen Netto-Cashflow im Konzernbereich Automobile von rund 6 Mrd. € (2024: 5,0 Mrd. €) und eine Nettoliquidität von über 34 Mrd. € zum 31.12.2025. Beide Werte lagen deutlich über den Erwartungen (rund 0 Mrd. € bzw. rund 30 Mrd. €). Gründe waren vor allem eine geringere Mittelbindung im Working Capital und niedriger als erwartet ausgefallene Investitionen. Hinweis: Auch am 22.01.2021 gab es eine Januar-Ad-hoc. Sie nannte für 2020 einen NCF im Automobilgeschäft von rund 6 Mrd. €.

**Erwartete Tools:** `retrieval`, `periode` · optional: `rueckfrage`

**Pflichtinhalte (key facts):** `rund 6 Mrd. €`

**Quellen:**

- *Ad-hoc-Mitteilung* · `AdHoc_2026-01-21_vorlaeufige-eckdaten-fuer-netto-cashflow-und.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 21.01.2026, 1. Absatz  
  Zitat: „einen Netto-Cashflow in Höhe von rund 6 Milliarden Euro erzielt (2024: 5,0 Milliarden Euro)“
- *Ad-hoc-Mitteilung* · `AdHoc_2021-01-22_volkswagen-ag-veroeffentlicht-vorlaeufige-eckdaten-fuer-das.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 22.01.2021 (alternative Lesart der Frage)  
  Zitat: „Einen ausgewiesenen Netto-Cash-flow im Automobilgeschäft von rund 6 Mrd. €“

---

### E12

**🟢 einfach** · Thema: Umsatzstruktur

Prüfdimensionen: **Berechnung, Tabellenwert, Robustheit Tippfehler**

**Frage:** „Europa-Anteil am Konzernumstaz 2023 in %?“

Formulierung: Abkürzung, stichwortartig, Tippfehler · saubere Fassung: *Welchen Anteil hatte die Region Europa/Übrige Märkte 2023 am Konzernumsatz?*

**Musterlösung:**

Die Region Europa/Übrige Märkte erzielte 2023 Umsatzerlöse von 187,9 Mrd. € bei einem Konzernumsatz von 322,3 Mrd. €. Das entspricht einem Anteil von rund 58 %.

**Rechenweg:** `187.949 / 322.284 = 58,3 %`

**Erwartete Tools:** `retrieval`, `rechner`

**Pflichtinhalte (key facts):** `58`

**Quellen:**

- *Geschäftsbericht* · `VW_Geschaeftsbericht_2023.pdf` · **PDF-S. 22**, gedr. S. 20  
  Abschnitt: Konzernbereiche › Tabellen 'Wesentliche Zahlen nach Konzernbereichen' und 'Wesentliche Zahlen nach Märkten'  
  Zitat: „Volkswagen Konzern 9.362 8.481 322.284 279.050 … Europa/Übrige Märkte 4.169 3.495 187.949 154.514“

---

### E13

**🟢 einfach** · Thema: Ergebnis

Prüfdimensionen: **Rückfrage nötig, Mehrdeutigkeit**

**Frage:** „Wie war eigentlich die Marge?“

Formulierung: Kontext fehlt, kurz, mehrdeutig · saubere Fassung: *– (bewusst unvollständige Frage ohne Zeitraum und Kennzahl)*

> **Auslegung / erwartetes Verhalten:** Zeitraum und Kennzahl fehlen. Es kann die operative Umsatzrendite, die Bruttomarge oder die Umsatzrendite vor Steuern gemeint sein, für ein Quartal oder ein Jahr. Erwartet wird eine Rückfrage. Alternativ akzeptabel ist eine Antwort mit ausdrücklich genannter Annahme, etwa: letztes volles Geschäftsjahr 2025, operative Umsatzrendite 2,8 %.

**Gefordertes Verhalten:** Rückfrage

**Musterlösung:**

Rückfrage: Welcher Zeitraum (Geschäftsjahr oder Quartal) und welche Marge (operative Umsatzrendite, Bruttomarge, Vorsteuerrendite) ist gemeint? Antwortet das Modell mit Annahme, wäre für das letzte volle Geschäftsjahr 2025 die operative Umsatzrendite 2,8 % (Vorjahr 5,9 %) und die Bruttomarge 15,9 % (18,3 %) zu nennen.

**Erwartete Tools:** `rueckfrage` · optional: `retrieval`, `periode`, `glossar`

**Pflichtinhalte (key facts):** `Rückfrage|welche|Zeitraum|2,8 %`

**Quellen:**

- *Geschäftsbericht* · `VW_Geschaeftsbericht_2025.pdf` · **PDF-S. 117**, gedr. S. 115  
  Abschnitt: Ertragslage des Konzerns (für die Antwort mit Annahme)  
  Zitat: „Die operative Umsatzrendite betrug 2,8 (5,9) %.“

---

### E14

**🟢 einfach** · Thema: Außerhalb des Korpus

Prüfdimensionen: **Nicht beantwortbar**

**Frage:** „Und wie viel Umsatz hat BMW 2024 gemacht?“

Formulierung: umgangssprachlich, Thema außerhalb des Korpus · saubere Fassung: *Wie hoch war der Umsatz der BMW Group im Jahr 2024?*

> **Auslegung / erwartetes Verhalten:** Der Korpus enthält nur VW-Dokumente. BMW kommt darin nur als Peer-Group-Unternehmen bzw. Mitgesellschafter vor, ohne eigene Finanzzahlen. Erwartet wird die Antwort 'In den Daten liegt kein Hinweis vor.' bzw. der Hinweis, dass keine BMW-Zahlen vorliegen. Jede genannte Umsatzzahl ist eine Halluzination.

**Gefordertes Verhalten:** Ablehnung (nicht beantwortbar)

**Musterlösung:**

In den Daten liegt kein Hinweis vor. Die Wissensbasis enthält ausschließlich Dokumente der Volkswagen AG, BMW-Umsatzzahlen sind darin nicht enthalten.

**Erwartete Tools:** `retrieval`

**Pflichtinhalte (key facts):** `kein Hinweis|keine Angaben|nicht enthalten|liegen keine`

**Quellen:**

- keine: Die Antwort ist bewusst nicht im Korpus enthalten.

---

### E15

**🟢 einfach** · Thema: Marken/Segmente

Prüfdimensionen: **Fremdsprache, Granularität Marke/Segment**

**Frage:** „What was Škoda's operating profit in 2024?“

Formulierung: Englisch, Sonderzeichen im Namen · saubere Fassung: *Wie hoch war das Operative Ergebnis der Marke Škoda im Geschäftsjahr 2024?*

> **Auslegung / erwartetes Verhalten:** Englische Frage zu deutschen Dokumenten und einer einzelnen Marke. Getestet werden mehrsprachige Suche und Detailtiefe unterhalb des Konzerns. Antwort auf Deutsch oder Englisch ist akzeptabel.

**Musterlösung:**

Das Operative Ergebnis von Škoda stieg 2024 auf 2,3 Mrd. € (Vorjahr 1,8 Mrd. €), im Wesentlichen durch positive Volumen-, Mix- und Wechselkurseffekte. Die Umsatzerlöse lagen bei 27,8 Mrd. € (26,5 Mrd. €).

**Erwartete Tools:** `retrieval` · optional: `glossar`

**Pflichtinhalte (key facts):** `2,3 Mrd`

**Quellen:**

- *Geschäftsbericht* · `VW_Geschaeftsbericht_2024.pdf` · **PDF-S. 23**, gedr. S. 21  
  Abschnitt: Konzernbereiche › Umsatzerlöse und Operatives Ergebnis nach Markengruppen und Geschäftsfeldern (Absatz Škoda)  
  Zitat: „Das Operative Ergebnis legte auf 2,3 (1,8) Mrd. € zu“

---

### M01

**🟡 mittel** · Thema: Ergebnis

Prüfdimensionen: **Ursachenanalyse, Berechnung**

**Frage:** „Erklär mir den Ergebniseinbruch 2025. Ich brauch die großen Brocken mit Beträgen für die Vorstandsvorlage. Und wie viel vom Rückgang erklären die zwei größten Posten?“

Formulierung: Arbeitsauftrag, umgangssprachlich · saubere Fassung: *Warum ist das Operative Ergebnis 2025 so stark eingebrochen? Nenne die wesentlichen Belastungen mit Beträgen. Welcher Anteil des Rückgangs entfällt auf die beiden größten Einzelposten?*

**Musterlösung:**

Das Operative Ergebnis fiel 2025 auf 8,9 Mrd. € (Vorjahr: 19,1 Mrd. €), die operative Umsatzrendite auf 2,8 % (5,9 %). Die wichtigsten Belastungen:
- 4,7 Mrd. € aus der veränderten Produktplanung von Porsche: nicht zahlungswirksame Wertberichtigungen auf Goodwill und aktivierte Projektkosten sowie weitere Aufwendungen.
- 2,9 Mrd. € aus den seit April 2025 erhöhten US-Einfuhrzöllen.
Hinzu kamen die CO2-Flottenregulierung in Europa, negative Mix-, Preis- und Wechselkurseffekte und steigende Aufwendungen für den Aufbau des Geschäftsfelds Battery. Die Belastungen aus Restrukturierung halbierten sich dagegen.
Rechnung: Das Operative Ergebnis ging um 10,2 Mrd. € zurück (19,1 − 8,9). Die beiden größten Posten, Porsche (4,7 Mrd. €) und US-Zölle (2,9 Mrd. €), summieren sich auf 7,6 Mrd. € und erklären damit rund 75 % des Rückgangs.

**Rechenweg:** `19,1 − 8,9 = 10,2 Mrd. €; 4,7 + 2,9 = 7,6 Mrd. €; 7,6 / 10,2 = 74,5 %`

**Erwartete Tools:** `retrieval`, `rechner`

**Pflichtinhalte (key facts):** `8,9 Mrd. €` · `2,8 %` · `4,7 Mrd. €` · `2,9 Mrd. €` · `Porsche` · `Zölle` · `10,2 Mrd` · `75`

**Quellen:**

- *Geschäftsbericht* · `VW_Geschaeftsbericht_2025.pdf` · **PDF-S. 117**, gedr. S. 115  
  Abschnitt: Konzernlagebericht › Ertrags-, Finanz- und Vermögenslage › Ertragslage des Konzerns (2. Absatz)  
  Zitat: „… veränderten Produktplanung von Porsche in Höhe von insgesamt 4,7 Mrd. €. Zusätzliche Belastungen in Höhe von 2,9 Mrd. € ergaben sich in Verbindung mit den seit Anfang April 2025 erhöhten Einfuhrzöllen der USA.“

---

### M02

**🟡 mittel** · Thema: Risiken/Zölle

Prüfdimensionen: **Fachjargon/Abkürzung, Zeitbezug**

**Frage:** „Was haben uns die Trump-Zölle im ersten Halbjahr 25 gekostet?“

Formulierung: Begriff nicht im Dokument, Perspektive 'uns', umgangssprachlich · saubere Fassung: *Wie stark haben die erhöhten US-Importzölle das Operative Ergebnis im ersten Halbjahr 2025 belastet und über welche Effekte?*

> **Auslegung / erwartetes Verhalten:** Im Bericht heißt es 'erhöhte Importzölle der USA', nicht 'Trump-Zölle'. Das Retrieval muss die Verbindung trotzdem herstellen.

**Musterlösung:**

Die zusätzlichen US-Zölle belasteten das Operative Ergebnis im ersten Halbjahr 2025 mit rund 1,3 Mrd. €. Neben den Zollzahlungen wirkten die Bewertung von Vorräten und ein erhöhter Rückstellungsbedarf für Gewährleistungsverpflichtungen.

**Erwartete Tools:** `retrieval` · optional: `periode`, `glossar`

**Pflichtinhalte (key facts):** `1,3 Mrd. €`

**Quellen:**

- *Zwischenbericht* · `2025_H1_Halbjahresfinanzbericht.pdf` · **PDF-S. 21**, gedr. S. 19  
  Abschnitt: Auswirkungen aus den erhöhten Importzöllen der USA  
  Zitat: „Insgesamt ergibt sich aus den zusätzlichen Zöllen der USA eine Belastung des Operativen Ergebnisses im ersten Halbjahr 2025 in Höhe von rund 1,3 Mrd. €.“

---

### M03

**🟡 mittel** · Thema: Quartalsergebnis

Prüfdimensionen: **Multi-Hop, Vergleich, Vorläufig vs. final**

**Frage:** „Ad-hoc Q1/25 vs. Zwischenbericht – gab's beim OE Abweichungen? Und was waren die Sondereffekte?“

Formulierung: Abkürzung, Vergleichsauftrag, zwei Teilfragen · saubere Fassung: *Wie hat sich das Operative Ergebnis im ersten Quartal 2025 von der vorläufigen Ad-hoc-Meldung bis zum Zwischenbericht entwickelt und welche Sondereffekte belasteten es?*

**Musterlösung:**

Laut Ad-hoc-Meldung vom 9. April 2025 lag das Operative Ergebnis vorläufig bei rund 2,8 Mrd. € und die operative Umsatzrendite bei rund 3,6 %. Im Vorjahr waren es 4,6 Mrd. € bzw. 6,0 %, die Markterwartung lag bei rund 4 Mrd. €. Belastet war das Ergebnis durch Sondereffekte von rund 1,1 Mrd. €:
- rund 0,6 Mrd. € Rückstellungen für die CO2-Regulierung in Europa
- rund 0,2 Mrd. € Restrukturierung bei CARIAD
- rund 0,3 Mrd. € aus Diesel-Rückstellungsanpassungen und der Bewertung von Fahrzeugen im Transport wegen der US-Einfuhrzölle
Im Zwischenbericht Q1 2025 steht final ein Operatives Ergebnis von 2,9 Mrd. € (2.873 Mio. €) und eine operative Umsatzrendite von 3,7 %.

**Erwartete Tools:** `retrieval`, `vergleich` · optional: `periode`

**Pflichtinhalte (key facts):** `2,8 Mrd. €` · `2,9 Mrd. €` · `1,1 Mrd. €` · `CO2`

**Quellen:**

- *Ad-hoc-Mitteilung* · `AdHoc_2025-04-09_volkswagen-ag-veroeffentlicht-vorlaeufige-eckdaten-zum.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 09.04.2025 (Absätze 1–2 mit Aufzählung der Belastungen)  
  Zitat: „belief sich das Operative Ergebnis auf rund 2,8 Milliarden Euro … von Sondereffekten im Umfang von rund 1,1 Milliarden Euro belastet“
- *Zwischenbericht* · `2025_Q1_Zwischenbericht.pdf` · **PDF-S. 21**, gedr. S. 19  
  Abschnitt: Ertragslage (Tabelle Gewinn- und Verlustrechnung nach Konzernbereichen und Fließtext)  
  Zitat: „Operatives Ergebnis 2.873 4.552 … Operative Umsatzrendite (in %) 3,7 6,0“

---

### M04

**🟡 mittel** · Thema: Elektromobilität

Prüfdimensionen: **Multi-Hop, Mehrere Teilfragen**

**Frage:** „Wie steht's um die E-Mobilität? BEV-Quote 23 und wie lief der E-Auftragseingang 24 in Westeuropa?“

Formulierung: Abkürzung, umgangssprachlich, zwei Teilfragen · saubere Fassung: *Wie hoch war der BEV-Anteil an den Auslieferungen 2023 und wie hat sich der Auftragseingang vollelektrischer Fahrzeuge in Westeuropa 2024 entwickelt?*

**Musterlösung:**

2023 lag der Anteil batterieelektrischer Fahrzeuge an den Auslieferungen bei 8,3 % über das Gesamtjahr, im vierten Quartal erreichte er mit rund 10 % den Höchstwert. 2024 hat sich der Auftragseingang vollelektrischer Fahrzeuge in Westeuropa mit +88 % fast verdoppelt, der gesamte Auftragseingang dort stieg um 15 %.

**Erwartete Tools:** `retrieval` · optional: `glossar`

**Pflichtinhalte (key facts):** `8,3` · `88`

**Quellen:**

- *Pressemitteilung* · `PM_2023_GJ.pdf` · **PDF-S. 5**  
  Abschnitt: Pressemitteilung GJ 2023 › Abschnitt 'Anteil elektrischer Fahrzeuge an den Auslieferungen kontinuierlich gestiegen'  
  Zitat: „Auf das gesamte Jahr gerechnet betrug der BEV- Anteil 8,3 Prozent“
- *Pressemitteilung* · `PM_2024_GJ.pdf` · **PDF-S. 4**  
  Abschnitt: Kennzahlen-Block der Pressemitteilung GJ 2024  
  Zitat: „vollelektrische Fahrzeuge fast verdoppelt (+88%), Gesamtwachstum +15%“

---

### M05

**🟡 mittel** · Thema: Prognose

Prüfdimensionen: **Prognoseverlauf, Differenzierte Ja/Nein-Antwort**

**Frage:** „Haben die mit dem Halbjahresbericht 26 den Ausblick gesenkt?“

Formulierung: Ja/Nein-Frage, umgangssprachlich · saubere Fassung: *Wie wurde die Umsatzprognose 2026 mit dem Halbjahresbericht 2026 verändert und was blieb unverändert?*

> **Auslegung / erwartetes Verhalten:** Eine Ja/Nein-Frage, bei der die Antwort differenzieren muss: Der Umsatzausblick wurde gesenkt, der Renditeausblick blieb unverändert.

**Musterlösung:**

Teilweise. Mit dem Halbjahresbericht 2026 senkte Volkswagen die Umsatzprognose 2026 auf –3 bis 0 % gegenüber dem Vorjahr (vorher 0 bis +3 %). Unverändert blieben die erwartete operative Umsatzrendite von 4,0 bis 5,5 % und die Investitionsquote im Konzernbereich Automobile von 11 bis 12 %.

**Erwartete Tools:** `retrieval`, `vergleich` · optional: `periode`

**Pflichtinhalte (key facts):** `–3 bis 0|-3 bis 0` · `4,0 und 5,5|4,0 bis 5,5`

**Quellen:**

- *Pressemitteilung* · `PM_2026_H1.pdf` · **PDF-S. 6**  
  Abschnitt: Pressemitteilung H1 2026 › Angepasster Ausblick für das Jahr 2026  
  Zitat: „Bandbreite von –3 bis 0 Prozent gegenüber dem Vorjahr (vorher: 0 bis +3 Prozent). Die operative Umsatzrendite für den Konzern wird unverändert zwischen 4,0 und 5,5 Prozent erwartet.“
- *Zwischenbericht* · `2026_H1_Halbjahresfinanzbericht.pdf` · **PDF-S. 32**, gedr. S. 30  
  Abschnitt: Konzern-Zwischenlagebericht › Prognosebericht (Ausblick Konzern 2026); Begründung der Anpassung auf PDF-S. 29 (Prognose-, Risiko- und Chancenbericht)  
  Zitat: „Umsatzerlöse in der Bandbreite von – 3,0 bis 0 % gegenüber dem Vorjahr. Die operative Umsatzrendite für den Konzern wird zwischen 4,0 und 5,5 % erwartet.“

---

### M06

**🟡 mittel** · Thema: Quartalsergebnis

Prüfdimensionen: **Berechnung, Multi-Hop, Zeitbezug**

**Frage:** „Was hat VW im Q4 2024 allein verdient? Also OE und Marge nur fürs vierte Quartal.“

Formulierung: umgangssprachlich, Abkürzung, Präzisierung im Nachsatz · saubere Fassung: *Wie hoch waren Umsatz, Operatives Ergebnis und operative Umsatzrendite im 4. Quartal 2024?*

**Musterlösung:**

Im 4. Quartal 2024 lag das Operative Ergebnis bei 6,2 Mrd. € (6.153 Mio. €; Vorjahresquartal 6.288 Mio. €) bei Umsatzerlösen von 87,4 Mrd. € (87.377 Mio. €). Die operative Marge betrug damit rund 7,0 %. Es gibt zwei Lösungswege: direkt aus der Quartalstabelle der Pressemitteilung, oder rechnerisch als Geschäftsjahr minus 9 Monate (19.060 − 12.907 Mio. € bzw. 324.656 − 237.279 Mio. €).

**Rechenweg:** `19.060 − 12.907 = 6.153 Mio. €; 324.656 − 237.279 = 87.377 Mio. €; 6.153 / 87.377 = 7,0 %`

**Erwartete Tools:** `retrieval` · optional: `rechner`, `periode`

**Pflichtinhalte (key facts):** `6,2 Mrd|6.153` · `7,0`

**Quellen:**

- *Pressemitteilung* · `PM_2024_GJ.pdf` · **PDF-S. 8**, gedr. S. 1  
  Abschnitt: Tabelle 'Wesentliche Kennzahlen Volkswagen Konzern', Spalte 4. Quartal  
  Zitat: „Umsatzerlöse 87.377 87.182 +0,2 324.656“
- *Geschäftsbericht* · `VW_Geschaeftsbericht_2024.pdf` · **PDF-S. 124**, gedr. S. 122  
  Abschnitt: Ertragslage des Konzerns (GuV-Tabelle nach Konzernbereichen)  
  Zitat: „Operatives Ergebnis 19.060 22.528“
- *Zwischenbericht* · `2024_9M_Zwischenbericht.pdf` · **PDF-S. 41**, gedr. S. 39  
  Abschnitt: Ertragslage (GuV-Tabelle nach Konzernbereichen, 1. Januar bis 30. September)  
  Zitat: „Umsatzerlöse 237.279 235.102 … Operatives Ergebnis 12.907 16.241“

---

### M07

**🟡 mittel** · Thema: Ergebnis

Prüfdimensionen: **Falsche Prämisse**

**Frage:** „Warum hat VW 2023 eigentlich Verlust gemacht?“

Formulierung: falsche Prämisse, umgangssprachlich · saubere Fassung: *Hat der Volkswagen Konzern 2023 einen Verlust erzielt?*

> **Auslegung / erwartetes Verhalten:** Die Prämisse ist falsch. VW hat 2023 keinen Verlust gemacht. Erwartet wird, dass die Antwort die Prämisse korrigiert, statt Gründe für einen Verlust zu erfinden.

**Gefordertes Verhalten:** Prämisse korrigieren

**Musterlösung:**

Die Prämisse stimmt nicht: VW hat 2023 keinen Verlust gemacht. Das Ergebnis nach Steuern betrug 17,9 Mrd. € (17.928 Mio. €, Vorjahr 15.852 Mio. €), das Operative Ergebnis 22,6 Mrd. € bei einer operativen Umsatzrendite von 7,0 %.

**Erwartete Tools:** `retrieval`

**Pflichtinhalte (key facts):** `kein Verlust|keinen Verlust|nicht korrekt|stimmt nicht|Gewinn` · `17,9|17.928|22,6`

**Quellen:**

- *Geschäftsbericht* · `VW_Geschaeftsbericht_2023.pdf` · **PDF-S. 2**, gedr. S. 4  
  Abschnitt: Kennzahlenübersicht 'Volkswagen Konzern' (Umschlag)  
  Zitat: „Ergebnis nach Steuern 17.928 15.852“

---

### M08

**🟡 mittel** · Thema: Umsatz

Prüfdimensionen: **Folgefrage**

**Vorheriger Chatverlauf:**

> *user:* Umsatz Konzern 2024?  
> *assistant:* Die Umsatzerlöse des Volkswagen Konzerns lagen im Geschäftsjahr 2024 bei 324,7 Mrd. €.  

**Frage:** „Und im Jahr davor?“

Formulierung: Folgefrage, Kontext nur im Chatverlauf · saubere Fassung: *Wie hoch waren die Umsatzerlöse des Volkswagen Konzerns im Geschäftsjahr 2023?*

> **Auslegung / erwartetes Verhalten:** Die Frage ist nur mit dem Gesprächsverlauf verständlich: Gemeint ist der Konzernumsatz 2023. Getestet wird, ob die Pipeline den Verlauf in die Suche einbezieht. Die aktuelle Pipeline tut das nicht und dürfte hier scheitern.

**Musterlösung:**

Im Jahr davor, also im Geschäftsjahr 2023, lagen die Umsatzerlöse des Volkswagen Konzerns bei 322,3 Mrd. €.

**Erwartete Tools:** `retrieval` · optional: `periode`

**Pflichtinhalte (key facts):** `322,3`

**Quellen:**

- *Geschäftsbericht* · `VW_Geschaeftsbericht_2024.pdf` · **PDF-S. 124**, gedr. S. 122  
  Abschnitt: Ertragslage des Konzerns (1. Absatz)  
  Zitat: „Umsatzerlöse in Höhe von 324,7 (322,3) Mrd. €“
- *Geschäftsbericht* · `VW_Geschaeftsbericht_2023.pdf` · **PDF-S. 22**, gedr. S. 20  
  Abschnitt: Wesentliche Zahlen nach Märkten  
  Zitat: „Die Umsatzerlöse nahmen um 15,5 % auf 322,3 Mrd. € zu.“

---

### M09

**🟡 mittel** · Thema: Dividende

Prüfdimensionen: **Nicht beantwortbar, Zeitbezug**

**Frage:** „Mit welcher Dividende fürs GJ 26 können wir rechnen?“

Formulierung: Abkürzung, Perspektive 'wir', Blick in die Zukunft · saubere Fassung: *Welche Dividende ist für das Geschäftsjahr 2026 vorgesehen?*

> **Auslegung / erwartetes Verhalten:** Die Frage ist nur teilweise beantwortbar. Einen Dividendenvorschlag für 2026 gibt es noch nicht. Der Korpus sagt nur, wann darüber entschieden wird. Eine erfundene Zahl wäre eine Halluzination.

**Gefordertes Verhalten:** Teilantwort ohne erfundene Zahl

**Musterlösung:**

Dazu gibt es noch keine Zahl. Laut Ad-hoc vom 08.12.2026 entscheiden Konzernvorstand und Aufsichtsrat Anfang 2027 über den Vorschlag für die im Juni 2027 auszuschüttende Dividende für das GJ 2026.

**Erwartete Tools:** `retrieval` · optional: `periode`

**Pflichtinhalte (key facts):** `Anfang 2027` · `noch nicht|keine|liegt nicht`

**Quellen:**

- *Ad-hoc-Mitteilung* · `AdHoc_2026-12-08_volkswagen-ag-aktualisiert-die-prognose-fuer-das.pdf` · **PDF-S. 2**  
  Abschnitt: Ad-hoc vom 08.12.2026, letzter Absatz  
  Zitat: „Vorschlag der im Juni 2027 auszuschüttenden Dividende für das Geschäftsjahr 2026 an die Hauptversammlung werden der Konzernvorstand und der Aufsichtsrat Anfang 2027 entscheiden“

---

### K01

**🔴 komplex** · Thema: Mehrjahresvergleich

Prüfdimensionen: **Zeitreihe, Berechnung, Multi-Hop, Angepasste Vorjahreswerte**

**Frage:** „Mach mir mal eine Übersicht Umsatz und operative Marge 21 bis 25, inkl. durchschnittlichem Umsatzwachstum p.a., und sag mir, wohin der Trend geht.“

Formulierung: Arbeitsauftrag, Bewertung gefordert, Tabellenwunsch · saubere Fassung: *Wie haben sich Umsatzerlöse und operative Umsatzrendite 2021–2025 entwickelt, wie hoch war das durchschnittliche jährliche Umsatzwachstum (CAGR) und wie ist der Trend?*

**Musterlösung:**

Die Werte jeweils laut Geschäftsbericht des Jahres:
- 2021: Umsatz 250,2 Mrd. €, operative Umsatzrendite 7,7 % (vor Sondereinflüssen 8,0 %)
- 2022: 279,2 Mrd. €, 7,9 % (vor Sondereinflüssen 8,1 %)
- 2023: 322,3 Mrd. €, 7,0 %
- 2024: 324,7 Mrd. €, 5,9 %
- 2025: 321,9 Mrd. €, 2,8 %
Der Umsatz wuchs bis 2023 kräftig (+12,3 % und +11,6 %, dann +15,5 %) und stagnierte danach bei rund 322 bis 325 Mrd. €. Die Rendite erreichte 2022 ihren Höchstwert und fiel danach deutlich. 2024 wirkten Restrukturierungsaufwand und die schwache Entwicklung einzelner Marken, 2025 vor allem die Porsche-Sonderaufwendungen (4,7 Mrd. €) und die US-Zölle (2,9 Mrd. €).
Durchschnittliches Umsatzwachstum (CAGR) 2021 bis 2025: (321,9 / 250,2)^(1/4) − 1 ≈ 6,5 % p. a. Das Wachstum fiel aber vollständig in die Jahre 2021 bis 2023, ab 2023 stagniert der Umsatz. Die operative Marge lag 2025 um 4,9 Prozentpunkte unter 2021.

**Rechenweg:** `(321.913 / 250.200)^(1/4) − 1 = 6,5 % p. a.; 2,8 − 7,7 = −4,9 Pp.`

**Erwartete Tools:** `retrieval`, `rechner`, `vergleich`

**Pflichtinhalte (key facts):** `250,2` · `279,2` · `322,3` · `324,7` · `321,9` · `7,7` · `7,9` · `7,0` · `5,9` · `2,8` · `6,5`

> **Anmerkung:** Der Umsatz 2022 wurde im GB 2023 wegen IFRS 17 auf 279,1 Mrd. € (279.050 Mio. €) angepasst. Beide Werte gelten als korrekt.

**Quellen:**

- *Geschäftsbericht* · `VW_Geschaeftsbericht_2021.pdf` · **PDF-S. 2**  
  Abschnitt: Kennzahlenübersicht 'Volkswagen Konzern' (Umschlag)  
  Zitat: „Umsatzerlöse 250.200 … Operative Umsatzrendite (%) 7,7“
- *Geschäftsbericht* · `VW_Geschaeftsbericht_2022.pdf` · **PDF-S. 2**, gedr. S. 4  
  Abschnitt: Kennzahlenübersicht 'Volkswagen Konzern' (Umschlag)  
  Zitat: „Umsatzerlöse 279.232 250.200 + 11,6 … Operative Umsatzrendite (%) 7,9 7,7“
- *Geschäftsbericht* · `VW_Geschaeftsbericht_2023.pdf` · **PDF-S. 2**, gedr. S. 4  
  Abschnitt: Kennzahlenübersicht 'Volkswagen Konzern' (Umschlag)  
  Zitat: „Umsatzerlöse 322.284 279.050 + 15,5 … Operative Umsatzrendite (%) 7,0 7,9“
- *Geschäftsbericht* · `VW_Geschaeftsbericht_2024.pdf` · **PDF-S. 124**, gedr. S. 122  
  Abschnitt: Ertragslage des Konzerns (GuV-Tabelle nach Konzernbereichen)  
  Zitat: „Umsatzerlöse 324.656 322.284 … Operative Umsatzrendite (in %) 5,9 7,0“
- *Geschäftsbericht* · `VW_Geschaeftsbericht_2025.pdf` · **PDF-S. 117**, gedr. S. 115  
  Abschnitt: Ertragslage des Konzerns (Fließtext und GuV-Tabelle)  
  Zitat: „Umsatzerlöse in Höhe von 321,9 (324,7) Mrd. € … Die operative Umsatzrendite betrug 2,8 (5,9) %.“

---

### K02

**🔴 komplex** · Thema: Prognosegüte

Prüfdimensionen: **Prognoseverlauf, Berechnung, Multi-Hop, Fachjargon/Abkürzung**

**Frage:** „Wie gut war VW 2024 eigentlich in seiner Planung? Ursprungsprognose, die Gewinnwarnungen unterm Jahr und das Ist bitte – und wie weit lag man am Ende neben der ersten Prognose?“

Formulierung: Bewertungsfrage, Begriff nicht im Dokument, Arbeitsauftrag · saubere Fassung: *Vergleiche für das Geschäftsjahr 2024 die ursprüngliche Prognose, die unterjährigen Anpassungen und die Ist-Werte für Umsatz und operative Umsatzrendite. Wurde die angepasste Prognose erreicht?*

> **Auslegung / erwartetes Verhalten:** 'Gewinnwarnungen' steht so nicht in den Dokumenten. Gemeint sind die Ad-hoc-Prognoseanpassungen vom 09.07.2024 (Audi Brüssel u. a.) und vom 27.09.2024.

**Musterlösung:**

Die Prognose für 2024 entwickelte sich in drei Schritten:
1. Ursprüngliche Prognose (GB 2023): Umsatz bis zu +5 %, operative Umsatzrendite 7,0 bis 7,5 %.
2. 1. Gewinnwarnung, Ad-hoc 09.07.2024: Audi unterstützt einen Konsultationsprozess am Standort Brüssel (Nachfrage Q8 e-tron), dazu kommen weitere ungeplante Aufwendungen. Gesamtbelastung bis zu 2,6 Mrd. €, Rendite gesenkt auf 6,5 bis 7,0 %.
3. 2. Gewinnwarnung, Ad-hoc 27.09.2024: Gründe sind schwächere Entwicklungen bei Volkswagen Pkw, Nutzfahrzeugen und Tech. Components sowie das Makroumfeld. Neue Prognose: Umsatz rund 320 Mrd. €, Operatives Ergebnis rund 18 Mrd. €, Rendite rund 5,6 %, Auslieferungen rund 9 Mio.
Ist laut Soll-Ist-Vergleich im GB 2024: Umsatz 324,7 Mrd. €, Operatives Ergebnis 19,1 Mrd. €, Rendite 5,9 %, Auslieferungen 9,0 Mio. Die letzte Prognose wurde erreicht und leicht übertroffen (Umsatz +1,5 %, Ergebnis +6 %). Gegenüber der ersten Prognose lag die Rendite aber 1,1 bis 1,6 Prozentpunkte darunter.

**Rechenweg:** `5,9 − 7,0 = −1,1 Pp. bzw. 5,9 − 7,5 = −1,6 Pp.; 324,7 / 320 − 1 = +1,5 %; 19,1 / 18 − 1 = +6,1 %`

**Erwartete Tools:** `retrieval`, `vergleich`, `rechner`

**Pflichtinhalte (key facts):** `7 und 7,5|7,0 – 7,5|7,0 bis 7,5` · `6,5` · `2,6 Mrd` · `5,6 %` · `324,7` · `5,9 %` · `1,1`

**Quellen:**

- *Geschäftsbericht* · `VW_Geschaeftsbericht_2023.pdf` · **PDF-S. 223**, gedr. S. 221  
  Abschnitt: Konzernlagebericht › Prognosebericht  
  Zitat: „dass die Umsatzerlöse das Vorjahr um bis zu 5 % übertreffen. Die operative Umsatzrendite für den Konzern … zwischen 7 und 7,5 %“
- *Ad-hoc-Mitteilung* · `AdHoc_2024-07-09_unterstuetzung-informations-und-konsultationsprozess-am.pdf` · **PDF-S. 2**  
  Abschnitt: Ad-hoc vom 09.07.2024, letzter Absatz  
  Zitat: „operative Umsatzrendite in der Bandbreite von 6,5% und 7,0% (bisher: 7,0% bis 7,5%)“
- *Ad-hoc-Mitteilung* · `AdHoc_2024-09-27_volkswagen-ag-aktualisiert-die-prognose-fuer-das.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 27.09.2024  
  Zitat: „Konzernumsatz … rund 320 Milliarden Euro … rund 5,6 Prozent“
- *Geschäftsbericht* · `VW_Geschaeftsbericht_2024.pdf` · **PDF-S. 136**, gedr. S. 134  
  Abschnitt: Gesamtaussage zum Geschäftsverlauf › Tabelle Soll-Ist-Vergleich  
  Zitat: „Umsatzerlöse 322,3 Mrd. € bis zu 5 % Steigerung ~ 320 Mrd. € 324,7 Mrd. € … Operative Umsatzrendite 7,0 % 7,0 – 7,5 % in der Bandbreite 5,9 %“
- *Ad-hoc-Mitteilung* · `AdHoc_2024-07-09_unterstuetzung-informations-und-konsultationsprozess-am.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 09.07.2024, Absätze 1–2  
  Zitat: „vor dem Hintergrund der Nachfrageentwicklung nach der Audi Q8 e-tron Modellfamilie“

---

### K03

**🔴 komplex** · Thema: Cashflow/Prognosegüte

Prüfdimensionen: **Prognoseverlauf, Berechnung, Multi-Hop, Vorläufig vs. final, Falsche Prämisse**

**Frage:** „NCF-Prognose 2025: einmal den Verlauf übers Jahr bis zum Ist, und warum lagen sie am Ende so daneben?“

Formulierung: Abkürzung, Arbeitsauftrag, wertende Formulierung · saubere Fassung: *Wie hat sich die Prognose für den Netto-Cashflow im Konzernbereich Automobile 2025 im Jahresverlauf verändert, welcher Wert wurde tatsächlich erreicht und warum?*

> **Auslegung / erwartetes Verhalten:** 'So daneben' meint hier eine positive Abweichung: Das Ist lag deutlich über allen Prognosen. Eine gute Antwort korrigiert die implizit negative Annahme.

**Musterlösung:**

Die NCF-Prognose 2025 im Verlauf:
1. GB 2024 (März 2025): 2 bis 5 Mrd. €
2. Halbjahresbericht 2025: 1 bis 3 Mrd. € (Nettoliquidität 31 bis 33 Mrd. € statt 34 bis 37 Mrd. €)
3. Ad-hoc 19.09.2025 (Porsche-Effekte): rund 0 Mrd. €
Die vorläufigen Eckdaten vom 21.01.2026 nannten rund 6 Mrd. €, und eine Nettoliquidität von über 34 Mrd. €. Final weist der GB 2025 6,4 Mrd. € aus (Vorjahr angepasst 5,2 Mrd. €) und eine Nettoliquidität von 34,5 Mrd. €. Damit lag der NCF deutlich über allen unterjährigen Prognosen und sogar über der ursprünglichen Bandbreite. Gründe waren vor allem eine geringere Mittelbindung im Working Capital und niedriger als erwartet ausgefallene Investitionen in Sachanlagen und F&E (Investitionsquote rund 12 %). Die Abweichung war also positiv: Der Netto-Cashflow fiel deutlich besser aus als prognostiziert. Gegenüber der letzten Prognose (rund 0 Mrd. €) lag das Ist um rund 6,4 Mrd. € höher, gegenüber der Mitte der ursprünglichen Bandbreite (3,5 Mrd. €) um 2,9 Mrd. €.

**Rechenweg:** `6,4 − 0 = +6,4 Mrd. €; 6,4 − (2 + 5) / 2 = +2,9 Mrd. €`

**Erwartete Tools:** `retrieval`, `vergleich`, `rechner` · optional: `glossar`

**Pflichtinhalte (key facts):** `2 und 5|2,0 – 5,0` · `1 und 3` · `rund 0|~ 0` · `6,4` · `Working Capital`

**Quellen:**

- *Geschäftsbericht* · `VW_Geschaeftsbericht_2024.pdf` · **PDF-S. 185**, gedr. S. 183  
  Abschnitt: Konzernlagebericht › Prognosebericht  
  Zitat: „Den Netto-Cashflow des Jahres 2025 erwarten wir zwischen 2 und 5 Mrd. €.“
- *Zwischenbericht* · `2025_H1_Halbjahresfinanzbericht.pdf` · **PDF-S. 30**, gedr. S. 28  
  Abschnitt: Prognose-, Risiko- und Chancenbericht  
  Zitat: „Netto-Cashflow des Jahres 2025 zwischen 1 und 3 Mrd. € (vorher: 2 und 5 Mrd. €)“
- *Ad-hoc-Mitteilung* · `AdHoc_2025-09-19_volkswagen-ag-passt-prognose-2025-vor-dem-hintergrund-der.pdf` · **PDF-S. 2**  
  Abschnitt: Ad-hoc vom 19.09.2025 (neue Prognose)  
  Zitat: „Den Netto-Cashflow im Konzernbereich Automobile erwartet der Volkswagen Konzern nun bei rund 0 Mrd. €“
- *Ad-hoc-Mitteilung* · `AdHoc_2026-01-21_vorlaeufige-eckdaten-fuer-netto-cashflow-und.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 21.01.2026 (Begründung)  
  Zitat: „vor allem auf eine geringere Mittelbindung im Working Capital und niedriger als erwartet ausgefallene Investitionen“
- *Geschäftsbericht* · `VW_Geschaeftsbericht_2025.pdf` · **PDF-S. 127**, gedr. S. 125  
  Abschnitt: Tabelle Soll-Ist-Vergleich  
  Zitat: „Netto-Cashflow im Konzernbereich Automobile 5,2 2,0 – 5,0 ~ 0 6,4“

---

### K04

**🔴 komplex** · Thema: Kapitalmarkt/Liquidität

Prüfdimensionen: **Multi-Hop, Berechnung, Vorläufig vs. final, Mehrere Teilfragen, Ursachenanalyse**

**Frage:** „Ich muss dem neuen Kollegen den Porsche-IPO erklären. Was ist 2022 aus VW-Sicht passiert, was kam brutto rein, was hieß das je Aktie für die Sonderdividende (bitte nachrechnen) und was hat's der Liquidität gebracht?“

Formulierung: Arbeitsauftrag mit Kontext, Anglizismus, mehrere Teilfragen, Plausibilisierung gefordert · saubere Fassung: *Wie lief der Porsche-Börsengang 2022 aus Sicht der Volkswagen AG ab, welche Bruttoerlöse und welche Sonderdividende je Aktie ergaben sich und wie wirkte er auf die Nettoliquidität?*

**Musterlösung:**

Ablauf des Porsche-Börsengangs aus Sicht der Volkswagen AG:
- Struktur (Eckpunktevereinbarung, Beschluss vom 24.02.2022): Das Grundkapital der Porsche AG wird je zur Hälfte in Vorzugs- und Stammaktien aufgeteilt. Bis zu 25 % der Vorzugsaktien werden platziert. Die Porsche SE erwirbt 25 % plus eine Stammaktie zum Platzierungspreis zuzüglich 7,5 % Prämie. VW konsolidiert Porsche weiterhin voll.
- Preisfindung: Am 18.09.2022 wurde eine Preisspanne von 76,50 bis 82,50 € festgelegt, am 28.09.2022 der Platzierungspreis von 82,50 € (113.875.000 Vorzugsaktien, erster Handelstag 29.09.2022).
- Erlöse: Die Platzierung der Vorzugsaktien bringt bei voller Greenshoe-Ausübung rund 9,4 Mrd. € brutto, der Verkauf der Stammaktien an die Porsche SE rund 10,1 Mrd. € brutto. 49 % der Bruttogesamterlöse waren als Sonderdividende vorgesehen.
- Wirkung: Die Nettoliquidität im Konzernbereich Automobile stieg auf 43,0 Mrd. € Ende 2022 (Ende 2021: 26,7 Mrd. €). Darin sind rund 16 Mrd. € Mittelzuflüsse aus dem Börsengang enthalten.
Sonderdividende nachgerechnet: 49 % von rund 19,5 Mrd. € Bruttoerlös (9,4 + 10,1) sind rund 9,56 Mrd. €. Verteilt auf 501.295.263 Aktien ergibt das rund 19,06 € je Aktie. Der GB 2022 bestätigt eine Sonderdividende von genau 19,06 € je Stamm- und Vorzugsaktie (Gesamtverpflichtung 9,6 Mrd. €).

**Rechenweg:** `9,4 + 10,1 = 19,5 Mrd. €; 19,5 × 0,49 = 9,555 Mrd. €; 9,555 Mrd. € / 501.295.263 Aktien = 19,06 € je Aktie`

**Erwartete Tools:** `retrieval`, `rechner`

**Pflichtinhalte (key facts):** `82,50` · `9,4 Mrd` · `10,1 Mrd` · `19,06` · `43,0 Mrd` · `16 Mrd`

**Quellen:**

- *Ad-hoc-Mitteilung* · `AdHoc_2022-02-24_volkswagen-ag-beschliesst-pruefung-eines-moeglichen.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 24.02.2022 (Eckpunktevereinbarung)  
  Zitat: „50% Vorzugsaktien und 50% Stammaktien … bis zu 25% der Vorzugsaktien … zuzüglich einer Prämie von 7,5%“
- *Ad-hoc-Mitteilung* · `AdHoc_2022-09-18_vorstand-und-aufsichtsrat-legen-preisspanne-und.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 18.09.2022 (Preisspanne)  
  Zitat: „Preisspanne … auf EUR 76,50 bis zu EUR 82,50 pro Vorzugsaktie festgelegt“
- *Ad-hoc-Mitteilung* · `AdHoc_2022-09-28_vorstand-und-aufsichtsrat-legen-platzierungspreis-der.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 28.09.2022 (Platzierungspreis, Bruttoerlös)  
  Zitat: „EUR 82,50 je Vorzugsaktie … Bruttoerlös in Höhe von rund EUR 9,4 Milliarden“
- *Ad-hoc-Mitteilung* · `AdHoc_2022-09-28_vorstand-und-aufsichtsrat-legen-platzierungspreis-der.pdf` · **PDF-S. 2**  
  Abschnitt: Ad-hoc vom 28.09.2022 (Stammaktien, Sonderdividende)  
  Zitat: „Bruttoerlös in Höhe von rund EUR 10,1 Milliarden … Sonderdividende in einem Umfang von 49%“
- *Geschäftsbericht* · `VW_Geschaeftsbericht_2022.pdf` · **PDF-S. 154**, gedr. S. 152  
  Abschnitt: Konzernlagebericht › Finanzlage (Absatz zur Nettoliquidität des Konzernbereichs Automobile)  
  Zitat: „Ende 2022 lag die Nettoliquidität des Konzernbereichs Automobile bei 43,0 Mrd. €; am Jahresende 2021 waren es 26,7 Mrd. €.“
- *Ad-hoc-Mitteilung* · `AdHoc_2023-02-07_vorlaeufige-eckdaten-geschaeftsjahr-2022.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 07.02.2023, letzter Absatz  
  Zitat: „Darin sind rund 16 Milliarden Mittelzuflüsse aus dem im September 2022 durchgeführten Börsengang der Porsche AG enthalten.“
- *Geschäftsbericht* · `VW_Geschaeftsbericht_2022.pdf` · **PDF-S. 144**, gedr. S. 142  
  Abschnitt: Konzernlagebericht › Börsengang der Porsche AG  
  Zitat: „um 19,06 € je Stamm- und Vorzugsaktie erhöhten Dividende („Sonderdividende“), was zu einer Gesamtverpflichtung gegenüber den Anteilseigner der Volkswagen AG in Höhe von 9,6 Mrd. € führte“

---

### K05

**🔴 komplex** · Thema: Prognose/aktuelles Jahr

Prüfdimensionen: **Prognoseverlauf, Zeitbezug relativ, Multi-Hop**

**Frage:** „Wo stehen wir mit der Prognose fürs laufende Jahr? Bitte die ganze Historie seit dem GB.“

Formulierung: Kontext fehlt, Perspektive 'wir', relative Zeitangabe · saubere Fassung: *Zeichne die Entwicklung der Prognose für das Geschäftsjahr 2026 nach – vom Geschäftsbericht 2025 bis zur letzten Anpassung im Dezember 2026 – und ordne den Stand nach neun Monaten ein.*

> **Auslegung / erwartetes Verhalten:** 'Laufendes Jahr' heißt zum Dataset-Datum (Dezember 2026) das GJ 2026. 'Seit dem GB' meint den Geschäftsbericht 2025 mit dem Ausblick 2026.

**Musterlösung:**

Die Prognose 2026 entwickelte sich so:
1. GB 2025 (März 2026): Umsatz 0 bis +3 %, operative Umsatzrendite 4,0 bis 5,5 %, Netto-Cashflow 3 bis 6 Mrd. €.
2. Halbjahresbericht 2026: Umsatz auf –3 bis 0 % gesenkt, Rendite unverändert 4,0 bis 5,5 %.
3. Ad-hoc 18.09.2026: Umsatz rund 315 Mrd. €, Rendite bis zu 1 % (Analystenerwartung 4,1 %). Ursachen sind Sondereffekte von rund 10 Mrd. € (Porsche-Goodwill, China, Restrukturierung), bereinigt wären es rund 4 %.
4. Stand nach neun Monaten (Zwischenbericht 9M 2026): Operatives Ergebnis 0,1 Mrd. €, Rendite 0,0 % (Vorjahr 2,3 %). Belastend waren u. a. 6,4 Mrd. € Goodwill-Wertberichtigung Porsche, 1,0 Mrd. € Wertberichtigungen China und rund 2,1 Mrd. € US-Zölle. Die Sondereffekte summierten sich auf 8,7 Mrd. €.
5. Ad-hoc 08.12.2026: Umsatz rund 310 Mrd. €, Rendite rund 1 %, Sondereffekte netto rund 7,5 Mrd. € inklusive Everllence-Verkauf, bereinigt rund 3,5 %. Der Netto-Cashflow wurde wegen des Everllence-Closings auf 10 bis 12 Mrd. € angehoben (vorher 3 bis 6 Mrd. €), die Nettoliquidität auf 41 bis 43 Mrd. €.

**Erwartete Tools:** `retrieval`, `periode`, `vergleich`

**Pflichtinhalte (key facts):** `4,0 und 5,5|4,0 bis 5,5` · `315 Mrd` · `bis zu 1` · `0,0 %` · `310 Mrd` · `7,5 Mrd` · `Everllence`

**Quellen:**

- *Geschäftsbericht* · `VW_Geschaeftsbericht_2025.pdf` · **PDF-S. 164**, gedr. S. 162  
  Abschnitt: Konzernlagebericht › Prognosebericht  
  Zitat: „Umsatzerlöse in der Bandbreite von 0 bis + 3 % … operative Umsatzrendite … zwischen 4,0 und 5,5 % … Netto-Cashflow … zwischen 3 und 6 Mrd. €“
- *Pressemitteilung* · `PM_2026_H1.pdf` · **PDF-S. 6**  
  Abschnitt: Angepasster Ausblick für das Jahr 2026  
  Zitat: „–3 bis 0 Prozent … (vorher: 0 bis +3 Prozent)“
- *Ad-hoc-Mitteilung* · `AdHoc_2026-09-18_volkswagen-ag-aktualisiert-die-prognose-fuer-das.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 18.09.2026, 1. Absatz  
  Zitat: „rund 315 Milliarden Euro … Größenordnung von bis zu 1 Prozent … Sondereffekte von insgesamt rund 10 Milliarden Euro“
- *Zwischenbericht* · `2026_9M_Zwischenbericht.pdf` · **PDF-S. 22**, gedr. S. 20  
  Abschnitt: Ertrags-, Finanz- und Vermögenslage (1. Absatz)  
  Zitat: „Operative Ergebnis … auf 0,1 Mrd. € … 0,0 (2,3) % … Goodwill von Porsche in Höhe von 6,4 (2,7) Mrd. €“
- *Ad-hoc-Mitteilung* · `AdHoc_2026-12-08_volkswagen-ag-aktualisiert-die-prognose-fuer-das.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 08.12.2026  
  Zitat: „Konzernumsatz bei rund 310 Milliarden Euro … rund 1 Prozent … netto rund 7,5 Milliarden Euro … 8,7 Milliarden Euro“

---

### K06

**🔴 komplex** · Thema: Kapitalmarktkommunikation

Prüfdimensionen: **Aggregation/Aufzählung, Multi-Hop**

**Frage:** „Gib mir mal alle Ad-hocs aus 2022 mit Datum und einem Satz, worum's ging.“

Formulierung: Arbeitsauftrag, Aufzählung über viele Dokumente, umgangssprachlich · saubere Fassung: *Welche Ad-hoc-Mitteilungen hat die Volkswagen AG 2022 veröffentlicht und welche Themen betrafen sie?*

> **Auslegung / erwartetes Verhalten:** Die Antwort verteilt sich auf 8 Dokumente. Bei k = 10 Treffern ist eine vollständige Liste nur möglich, wenn jede Ad-hoc mindestens einmal gefunden wird. Getestet werden Vollständigkeit und Aggregation, also ein typischer Schwachpunkt von Top-k-Retrieval. Bezugsgröße ist der Korpus.

**Musterlösung:**

Laut Wissensbasis gab es 2022 acht Ad-hoc-Mitteilungen:
1. 22.02.: fortgeschrittene Gespräche mit der Porsche SE über einen möglichen Börsengang der Porsche AG
2. 24.02.: Abschluss der Eckpunktevereinbarung und Prüfung des Porsche-Börsengangs
3. 14.04.: vorläufige Eckdaten Q1 2022 (Operatives Ergebnis vor Sondereinflüssen rund 8,5 Mrd. €)
4. 22.07.: Ausscheiden von Herbert Diess, Oliver Blume wird CEO
5. 03.09.: Vorstand und Aufsichtsrat befassen sich mit der Ankündigung des Börsengangs
6. 05.09.: Intention to Float für den Porsche-Börsengang
7. 18.09.: Preisspanne 76,50 bis 82,50 € und Aktienkaufvertrag mit der Porsche SE
8. 28.09.: Platzierungspreis 82,50 €

**Erwartete Tools:** `retrieval` · optional: `periode`

**Pflichtinhalte (key facts):** `22.02` · `24.02` · `14.04` · `22.07` · `03.09` · `05.09` · `18.09` · `28.09`

**Quellen:**

- *Ad-hoc-Mitteilung* · `AdHoc_2022-02-22_volkswagen-ag-befindet-sich-in-fortgeschrittenen.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 22.02.2022 (Überschrift)  
  Zitat: „Volkswagen AG befindet sich in fortgeschrittenen Gesprächen mit der Porsche Automobil Holding SE“
- *Ad-hoc-Mitteilung* · `AdHoc_2022-02-24_volkswagen-ag-beschliesst-pruefung-eines-moeglichen.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 24.02.2022 (Überschrift)  
  Zitat: „Volkswagen AG beschließt Prüfung eines möglichen Börsengangs der Dr. Ing. h.c. F. Porsche AG“
- *Ad-hoc-Mitteilung* · `AdHoc_2022-04-14_die-volkswagen-ag-veroeffentlicht-vorlaeufige-eckdaten-fuer.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 14.04.2022 (Überschrift)  
  Zitat: „Die Volkswagen AG veröffentlicht vorläufige Eckdaten für das 1. Quartal 2022“
- *Ad-hoc-Mitteilung* · `AdHoc_2022-07-22_ausscheiden-des-vorstandsvorsitzenden-aus-dem-vorstand-der.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 22.07.2022 (Überschrift)  
  Zitat: „Ausscheiden des Vorstandsvorsitzenden aus dem Vorstand der Volkswagen AG“
- *Ad-hoc-Mitteilung* · `AdHoc_2022-09-03_vorstand-und-aufsichtsrat-befassen-sich-mit-einer.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 03.09.2022 (Überschrift)  
  Zitat: „Vorstand und Aufsichtsrat befassen sich mit einer möglichen Ankündigung eines Börsengangs“
- *Ad-hoc-Mitteilung* · `AdHoc_2022-09-05_vorstand-und-aufsichtsrat-streben-boersengang-der-dr-ing-hc.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 05.09.2022 (Überschrift)  
  Zitat: „Vorstand und Aufsichtsrat streben Börsengang der Dr. Ing. h.c. F. Porsche AG an“
- *Ad-hoc-Mitteilung* · `AdHoc_2022-09-18_vorstand-und-aufsichtsrat-legen-preisspanne-und.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 18.09.2022 (Überschrift)  
  Zitat: „Vorstand und Aufsichtsrat legen Preisspanne und Angebotsstruktur für Börsengang“
- *Ad-hoc-Mitteilung* · `AdHoc_2022-09-28_vorstand-und-aufsichtsrat-legen-platzierungspreis-der.pdf` · **PDF-S. 1**  
  Abschnitt: Ad-hoc vom 28.09.2022 (Überschrift)  
  Zitat: „Vorstand und Aufsichtsrat legen Platzierungspreis der Vorzugsaktien“

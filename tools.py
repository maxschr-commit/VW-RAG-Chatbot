"""Werkzeuge des agentischen Chatbots.

Zwei Arten von Tools:
  Vorverarbeitung (deterministisch, vor dem Retrieval, kein LLM-Aufruf nötig)
    periode    – relative/unscharfe Zeitangaben → konkrete Berichtszeiträume (+ berichtsfilter, Runde 16)
    glossar    – Abkürzungen/Synonyme → Fachbegriffe (Suchanfrage) + Definitionen (Prompt) – abgeschaltet
    vergleich  – mehrere Zeiträume bzw. Prognoseverlauf → je Zeitraum eine eigene Suche
    auflistung – Aufzählungsfragen über Dokumente → Metadatenfilter (Runde 18)
  LLM-Tools (das Modell entscheidet per Function Calling, ob es sie aufruft)
    rechner    – exakte Arithmetik (Differenzen, Anteile, Wachstumsraten) – abgeschaltet
    rueckfrage – gezielte Rückfrage bei nicht auflösbarer Mehrdeutigkeit

Jeder Aufruf wird als dict {"tool", "eingabe", "ergebnis"} protokolliert (answers.jsonl → tool_calls).
"""
from __future__ import annotations

import ast
import json
import operator
import re
from datetime import date

# ---------------------------------------------------------------- periode

MONATE = {"januar": 1, "jänner": 1, "februar": 2, "märz": 3, "maerz": 3, "april": 4, "mai": 5, "juni": 6,
          "juli": 7, "august": 8, "september": 9, "oktober": 10, "november": 11, "dezember": 12}

# Berichte, die zu einem Zeitraum gehören (Hinweis fürs Modell)
BERICHT = {"Q1": "Zwischenbericht Q1 (Januar–März)", "H1": "Halbjahresfinanzbericht H1 (Januar–Juni)",
           "9M": "Zwischenbericht 9M (Januar–September)", "GJ": "Geschäftsbericht (Geschäftsjahr)"}


def _year(tok: str) -> int:
    y = int(tok)
    return 2000 + y if y < 100 else y


# Zahl 21–26 bzw. 2021–2026, nicht Teil eines Betrags (keine Ziffer/Komma/Punkt/% daneben)
_YEAR = r"(?<![\d,.])(20(?:2[0-9])|2[0-9])(?!\d|[,.]\d|\s?(?:%|prozent|mrd|mio|tsd|euro|€))"


def periode(query: str, today: date) -> dict | None:
    """Erkennt Zeitbezüge und löst relative Angaben bezogen auf `today` auf.

    Rückgabe: {"zeitraeume": [{"jahr", "periode", "text"}], "hinweise": [...]} oder None.
    """
    q = query.lower()
    periods: list[dict] = []
    notes: list[str] = []

    def add(year: int, per: str, text: str):
        p = {"jahr": year, "periode": per, "text": text}
        if p not in periods:
            periods.append(p)

    # relative Jahresangaben
    rel = None
    if re.search(r"\b(dieses|diesem|laufende[nms]?|aktuelle[nms]?)\s+(jahr|geschäftsjahr|gj)\b|\bheuer\b", q):
        rel = today.year
        notes.append(f"„dieses/laufende Jahr“ = Geschäftsjahr {today.year} (heute ist der {today:%d.%m.%Y})")
    elif re.search(r"\b(letzte[nms]?|vergangene[nms]?)\s+(jahr|geschäftsjahr|gj)\b", q):
        rel = today.year - 1
        notes.append(f"„letztes Jahr“ = Geschäftsjahr {today.year - 1}")

    # Teilperiode
    per = "GJ"
    if re.search(r"\bq1\b|erste[nms]? quartal|1\. quartal", q):
        per = "Q1"
    elif re.search(r"\bh1\b|halbjahr|mitte\s|\bhj\b", q):
        per = "H1"
    elif re.search(r"\b9m\b|9 monat|neun monat|q3\b|dritte[nms]? quartal", q):
        per = "9M"
    elif re.search(r"\bq4\b|vierte[nms]? quartal|4\. quartal", q):
        per = "Q4"
        notes.append("Q4 wird nicht separat berichtet: Q4 = Geschäftsjahr minus 9 Monate (9M)")

    years = [_year(m.group(1)) for m in re.finditer(_YEAR, q)]
    years = [y for y in years if 2019 <= y <= today.year + 1]
    # "21 bis 25" / "seit 2021" → Zeitreihe
    span = re.search(_YEAR + r"\s*(?:bis|-|–)\s*" + _YEAR, q)
    if span:
        a, b = _year(span.group(1)), _year(span.group(2))
        years = list(range(min(a, b), max(a, b) + 1))
        notes.append(f"Zeitreihe {min(a, b)}–{max(a, b)}")
    if rel and rel not in years:
        years.append(rel)

    for y in dict.fromkeys(years):
        if per == "Q4":
            add(y, "Q4", f"Q4 {y} (= GJ {y} − 9M {y})")
        elif per == "GJ":
            add(y, "GJ", f"Geschäftsjahr {y}")
        else:
            add(y, per, f"{per} {y}")

    # Stichtage
    if re.search(r"\bende\s", q):
        notes.extend(f"„Ende {y}“ = Stichtag 31.12.{y} (Geschäftsbericht {y})" for y in years)
    if re.search(r"\bmitte\s", q):
        notes.extend(f"„Mitte {y}“ = Stichtag 30.06.{y} (Halbjahresfinanzbericht {y})" for y in years)

    # Monat ohne Jahr ("im Januar") → letzter zurückliegender Monat dieses Namens
    for name, m in MONATE.items():
        if re.search(rf"\b(im|ende|anfang|mitte)\s+{name}\b", q) and not years:
            y = today.year if m <= today.month else today.year - 1
            add(y, "Monat", f"{name.capitalize()} {y}")
            notes.append(f"„{name.capitalize()}“ ohne Jahr = {name.capitalize()} {y} (letzter zurückliegender)")
            break

    if not periods and not notes:
        return None
    for p in periods:
        if p["periode"] in BERICHT:
            notes.append(f"{p['text']}: Quelle {BERICHT[p['periode']]} {p['jahr']}")
    return {"zeitraeume": periods, "hinweise": list(dict.fromkeys(notes))}


# ---------------------------------------------------------------- glossar
# Allgemeine Kennzahlen- und Jargonbegriffe aus dem VW-Reporting (nicht fragespezifisch).
# muster: Regex auf die kleingeschriebene Frage · suche: Fachbegriffe für die Suchanfrage · definition: für den Prompt
GLOSSAR = [
    {"muster": r"\bncf\b|netto[- ]?cash[- ]?flow|free cash ?flow|\bfcf\b",
     "suche": "Netto-Cashflow Konzernbereich Automobile",
     "definition": "NCF = Netto-Cashflow (Konzernbereich Automobile): Cashflow aus laufender Geschäftstätigkeit "
                   "abzüglich Investitionstätigkeit des laufenden Geschäfts."},
    {"muster": r"\boe\b|operatives? ergebnis|\bebit\b|operating profit|operating result",
     "suche": "Operatives Ergebnis",
     "definition": "OE = Operatives Ergebnis (bei VW die zentrale Ergebnisgröße vor Finanzergebnis und Steuern)."},
    {"muster": r"\bmarge\b|umsatzrendite|\bmargin\b|\bros\b",
     "suche": "operative Umsatzrendite Operatives Ergebnis Umsatzerlöse",
     "definition": "„Marge“ meint im VW-Reporting die operative Umsatzrendite = Operatives Ergebnis ÷ Umsatzerlöse "
                   "(Konzern, sofern nicht anders genannt)."},
    {"muster": r"nachsteuer|nach steuern|jahresüberschuss|net income|gewinn nach",
     "suche": "Ergebnis nach Steuern",
     "definition": "Nachsteuerergebnis = Ergebnis nach Steuern (Konzern-Gewinn- und Verlustrechnung)."},
    {"muster": r"headcount|mitarbeitende|mitarbeiter|beschäftigte|belegschaft|\bftes?\b",
     "suche": "Belegschaft Beschäftigte Mitarbeiter Konzern",
     "definition": "Headcount = Belegschaft/Beschäftigte des Konzerns (Stichtagswert; Angabe mit/ohne "
                   "nicht konsolidierte Gesellschaften bzw. Auszubildende kann abweichen – Abgrenzung nennen)."},
    {"muster": r"verkauft|absatz|auslieferung|deliveries|zulassung",
     "suche": "Auslieferungen an Kunden Absatz Fahrzeugabsatz",
     "definition": "Achtung Mehrdeutigkeit: Auslieferungen an Kunden ≠ Absatz (Fahrzeugverkäufe des Konzerns, inkl. "
                   "Lieferungen an Händler) ≠ Produktion. Bei „verkauft“ die verwendete Größe ausdrücklich benennen."},
    {"muster": r"vorzüge|vorzugs|stämme|stammaktie|dividende",
     "suche": "Dividende je Vorzugsaktie Stammaktie Dividendenvorschlag",
     "definition": "Dividende: Vorschlag/Beschluss für ein Geschäftsjahr wird im Folgejahr ausgezahlt; "
                   "Vorzugs- und Stammaktien haben unterschiedliche Dividenden – Gattung und Geschäftsjahr nennen."},
    {"muster": r"liquidität|\bcash\b|flüssige mittel",
     "suche": "Nettoliquidität Konzernbereich Automobile",
     "definition": "Nettoliquidität (Konzernbereich Automobile) = Brutto-Liquidität (Zahlungsmittel, Wertpapiere, "
                   "Darlehensforderungen, Termingeldanlagen) abzüglich Finanzschulden des Konzernbereichs Automobile."},
    {"muster": r"umsatz(?!rendite)|revenue|erlöse",
     "suche": "Umsatzerlöse",
     "definition": "Umsatz = Umsatzerlöse."},
    {"muster": r"sondereffekt|sondereinfl|einmaleffekt|einmalaufwend",
     "suche": "Sondereinflüsse",
     "definition": "Sondereffekte = im VW-Reporting „Sondereinflüsse“ (z. B. Restrukturierung, Rechtsrisiken)."},
    {"muster": r"\bbev\b|e-mob|elektro|e-auto|\bev\b|vollelektr",
     "suche": "batterieelektrische Fahrzeuge BEV Anteil Auslieferungen Auftragseingang",
     "definition": "BEV = batterieelektrische Fahrzeuge; BEV-Quote = Anteil BEV an den Auslieferungen."},
    {"muster": r"prognose|ausblick|guidance|gewinnwarnung|erwart",
     "suche": "Prognose Ausblick erwartet Volkswagen Konzern",
     "definition": "Prognose = Ausblick im Geschäftsbericht; unterjährige Anpassungen erfolgen per Ad-hoc-Mitteilung "
                   "oder im Zwischenbericht („Prognose aktualisiert“)."},
    {"muster": r"\bad-?hoc",
     "suche": "Ad-hoc-Mitteilung",
     "definition": "Ad-hoc = Ad-hoc-Mitteilung nach Art. 17 MAR (kursrelevante Insiderinformation, oft vorläufige Eckdaten)."},
    {"muster": r"\bipo\b|börsengang",
     "suche": "Börsengang IPO Platzierung",
     "definition": "IPO = Börsengang."},
    {"muster": r"zöll|zoll|tariff",
     "suche": "Zölle US-Importzölle Belastung Operatives Ergebnis",
     "definition": "Zölle = (US-)Importzölle; Belastungen werden im Operativen Ergebnis berichtet."},
    {"muster": r"\bgj\b", "suche": "Geschäftsjahr", "definition": "GJ = Geschäftsjahr."},
    {"muster": r"capex|sachinvest", "suche": "Sachinvestitionen Investitionsquote",
     "definition": "Capex = Sachinvestitionen (Konzernbereich Automobile)."},
]


def glossar(query: str) -> dict | None:
    q = query.lower()
    hits = [e for e in GLOSSAR if re.search(e["muster"], q)]
    if not hits:
        return None
    return {"begriffe": [e["definition"].split(" = ")[0].split(":")[0] for e in hits],
            "suchzusatz": " ".join(dict.fromkeys(e["suche"] for e in hits)),
            "definitionen": [e["definition"] for e in hits]}


# ---------------------------------------------------------------- Dokumenttypen und Metadatenfilter (berichtsfilter, vergleich, auflistung)

DOKTYPEN = {"Ad-hoc-Mitteilung": r"ad-?hoc", "Zwischenbericht": r"zwischenbericht|quartalsbericht|halbjahresbericht",
            "Geschäftsbericht": r"geschäftsbericht|\bgb\b", "Pressemitteilung": r"pressemitteilung|\bpm\b"}


def _f(year: int | None = None, doc_type: str | None = None) -> dict | None:
    """ChromaDB-Metadatenfilter (year = Berichtsjahr des Dokuments, doc_type = Quellentyp)."""
    conds = ([{"year": year}] if year else []) + ([{"doc_type": doc_type}] if doc_type else [])
    return None if not conds else conds[0] if len(conds) == 1 else {"$and": conds}


def berichtsfilter(per: dict | None, query: str = "") -> list[dict]:
    """Metadatenfilter für die Berichte, in denen die erkannten Zeiträume stehen (Runde 16).

    GJ → Geschäftsbericht des Jahres · Q1/H1/9M → Zwischenberichte des Jahres · Q4 → beides (Q4 = GJ − 9M) ·
    Monat → alle Dokumente des Jahres. Nennt die Frage selbst einen Dokumenttyp („Ad-hoc“, „Zwischenbericht“ …),
    gilt dieser. Die Metadaten kennen nur Typ und Jahr, nicht das Quartal.
    """
    named = [d for d, pat in DOKTYPEN.items() if re.search(pat, query.lower())]
    out = []
    for p in (per or {}).get("zeitraeume", []):
        y, t = p["jahr"], p["periode"]
        types = {"GJ": ["Geschäftsbericht"], "Q4": ["Geschäftsbericht", "Zwischenbericht"],
                 "Monat": [None]}.get(t, ["Zwischenbericht"])
        out += [_f(y, d) for d in (named or types)]
    return list({json.dumps(w, sort_keys=True): w for w in out}.values())


# ---------------------------------------------------------------- vergleich (Runde 5)

PROGNOSE = re.compile(r"prognose|ausblick|guidance|gewinnwarnung|gesenkt|angehoben|planung|ursprungsprognose")


def vergleich(query: str, per: dict | None) -> dict | None:
    """Plant Teilsuchen mit Metadatenfiltern, damit jede Seite eines Vergleichs im passenden Bericht gesucht wird.

    Modi:
      Prognose – Ursprungsprognose (Geschäftsbericht Vorjahr) → Anpassungen (Ad-hoc, Zwischenberichte) → Ist (GB)
      Zeitraum – je genanntem Jahr eine Suche in den Berichten dieses Jahres (Werte aus dem Bericht des jeweiligen Jahres)
      Quelle   – zwei Dokumenttypen genannt (z. B. Ad-hoc vs. Zwischenbericht, vorläufig vs. final) → je Typ eine Suche
    Rückgabe: {"modus", "teilsuchen": [{"suche", "filter"}]} oder None
    """
    q = query.lower()
    years = sorted({p["jahr"] for p in (per or {}).get("zeitraeume", [])})
    types = [d for d, pat in DOKTYPEN.items() if re.search(pat, q)]
    subs: list[dict] = []
    modus = None
    if PROGNOSE.search(q):
        modus = "Prognose"
        for y in years:
            subs += [{"suche": f"Prognose Ausblick {y} Umsatzerlöse operative Umsatzrendite Netto-Cashflow",
                      "filter": _f(y - 1, "Geschäftsbericht")},
                     {"suche": f"Volkswagen AG aktualisiert Prognose {y} angepasst", "filter": _f(y, "Ad-hoc-Mitteilung")},
                     {"suche": f"Prognose {y} Ausblick bestätigt angepasst", "filter": _f(y, "Zwischenbericht")},
                     {"suche": f"Geschäftsjahr {y} Umsatzerlöse operative Umsatzrendite Netto-Cashflow Prognose",
                      "filter": _f(y, "Geschäftsbericht")}]
        if not years:
            subs = [{"suche": f"{query} Prognose angepasst", "filter": _f(doc_type="Ad-hoc-Mitteilung")},
                    {"suche": f"{query} Prognose Ausblick", "filter": _f(doc_type="Zwischenbericht")}]
    elif len(years) >= 2:
        modus = "Zeitraum"
        subs = [{"suche": f"{query} {y}", "filter": _f(y)} for y in years]
    elif years and re.search(r"vorjahr|jahr davor|jahr zuvor", q):
        modus = "Zeitraum"
        subs = [{"suche": f"{query} {y}", "filter": _f(y)} for y in (years[0], years[0] - 1)]
    elif len(types) >= 2 or re.search(r"vorläufig|\bvs\.?\b|abweich", q) and types:
        modus = "Quelle"
        ts = types if len(types) >= 2 else types + [t for t in ("Geschäftsbericht", "Zwischenbericht") if t not in types][:1]
        y = years[0] if years else None
        subs = [{"suche": query, "filter": _f(y, t)} for t in ts]
    if not subs:
        return None
    return {"modus": modus, "teilsuchen": subs}


# ---------------------------------------------------------------- auflistung (Runde 18)
_AUFLISTUNG = r"\b(alle|sämtliche|jede[nrs]?)\b|auflist|aufzähl|\bliste\b|welche .{0,40}gab es|wie viele .{0,20}(mitteilungen|berichte|ad-?hocs)"


def auflistung(query: str, per: dict | None) -> dict | None:
    """Erkennt Aufzählungsfragen über Dokumente („alle Ad-hocs aus 2022“): Dokumenttyp + Aufzählungswort.

    Rückgabe: {"doc_type", "jahre", "filter"} oder None. Die Dokumente selbst holt rag.auflisten über die Metadaten –
    Ähnlichkeitssuche liefert solche Listen grundsätzlich lückenhaft.
    """
    q = query.lower()
    types = [d for d, pat in DOKTYPEN.items() if re.search(pat, q)]
    if len(types) != 1 or not re.search(_AUFLISTUNG, q):
        return None
    years = sorted({p["jahr"] for p in (per or {}).get("zeitraeume", [])})
    filt = [_f(y, types[0]) for y in years] or [_f(None, types[0])]
    return {"doc_type": types[0], "jahre": years, "filter": filt}


# ---------------------------------------------------------------- rechner (LLM-Tool)

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos}


def _eval(node):
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        a, b = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(b) > 10:
            raise ValueError("Exponent zu groß")
        return _OPS[type(node.op)](a, b)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("nur Zahlen und + - * / ** ( ) erlaubt")


def rechner(ausdruck: str) -> str:
    """Wertet einen arithmetischen Ausdruck sicher aus (Dezimalkomma erlaubt)."""
    expr = str(ausdruck).replace("−", "-").replace("×", "*").replace("÷", "/").replace("^", "**")
    expr = re.sub(r"(?<![\d.,])([1-9]\d{0,2}(?:\.\d{3})+)(?!\d)", lambda m: m[1].replace(".", ""), expr)  # 1.234 → 1234, 0.125 bleibt
    expr = re.sub(r"(?<=\d),(?=\d)", ".", expr)               # Dezimalkomma
    expr = expr.replace("%", "/100")
    try:
        val = _eval(ast.parse(expr, mode="eval"))
    except Exception as e:                                    # Fehler zurück ans Modell, nicht abbrechen
        return f"Fehler: {e}"
    return (f"{val:.4f}".rstrip("0").rstrip(".") if abs(val) >= 1 else f"{val:.6g}").replace(".", ",")


LLM_TOOLS = {
    "rechner": {
        "type": "function",
        "function": {
            "name": "rechner",
            "description": "Berechnet einen arithmetischen Ausdruck exakt, z. B. Differenzen, prozentuale "
                           "Veränderungen, Anteile, Durchschnitte oder Wachstumsraten. Nutze das Tool für JEDE "
                           "Rechnung, statt im Kopf zu rechnen. Beispiel: (120,5-98,4)/98,4*100",
            "parameters": {"type": "object",
                           "properties": {"ausdruck": {"type": "string",
                                                       "description": "Ausdruck mit Zahlen und + - * / ** ( )"}},
                           "required": ["ausdruck"]}}},
    "rueckfrage": {
        "type": "function",
        "function": {
            "name": "rueckfrage",
            "description": "Stellt dem Nutzer eine kurze Rückfrage. Nur verwenden, wenn die Frage ohne Klärung "
                           "nicht sinnvoll beantwortbar ist (z. B. kein Zeitraum und mehrere gleich plausible "
                           "Kennzahlen/Zeiträume). Wenn eine naheliegende Annahme möglich ist, stattdessen "
                           "antworten und die Annahme nennen.",
            "parameters": {"type": "object",
                           "properties": {"frage": {"type": "string", "description": "die Rückfrage an den Nutzer"}},
                           "required": ["frage"]}}},
}

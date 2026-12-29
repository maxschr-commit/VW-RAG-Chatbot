"""Werkzeuge des agentischen Chatbots.

Vor der Suche (regelbasiert, ohne LLM-Aufruf):
  periode    – relative und unscharfe Zeitangaben → konkrete Berichtszeiträume und Metadatenfilter
  vergleich  – mehrere Zeiträume oder Prognoseverlauf → je Zeitraum eine eigene Suche
  auflistung – Aufzählungsfragen über Dokumente → Metadatenfilter
Bei der Antwort (das Modell entscheidet per Function Calling):
  rueckfrage – gezielte Rückfrage bei nicht auflösbarer Mehrdeutigkeit
"""
import json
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


# ---------------------------------------------------------------- Dokumenttypen und Metadatenfilter

DOKTYPEN = {"Ad-hoc-Mitteilung": r"ad-?hoc", "Zwischenbericht": r"zwischenbericht|quartalsbericht|halbjahresbericht",
            "Geschäftsbericht": r"geschäftsbericht|\bgb\b", "Pressemitteilung": r"pressemitteilung|\bpm\b"}


def _f(year: int | None = None, doc_type: str | None = None) -> dict | None:
    """ChromaDB-Metadatenfilter (year = Berichtsjahr des Dokuments, doc_type = Quellentyp)."""
    conds = ([{"year": year}] if year else []) + ([{"doc_type": doc_type}] if doc_type else [])
    return None if not conds else conds[0] if len(conds) == 1 else {"$and": conds}


def berichtsfilter(per: dict | None, query: str) -> list[dict]:
    """Metadatenfilter für die Berichte, in denen die erkannten Zeiträume stehen.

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


# ---------------------------------------------------------------- vergleich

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


# ---------------------------------------------------------------- auflistung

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


# ---------------------------------------------------------------- rueckfrage

RUECKFRAGE = {
    "type": "function",
    "function": {
        "name": "rueckfrage",
        "description": "Stellt dem Nutzer eine kurze Rückfrage. Nur verwenden, wenn die Frage ohne Klärung "
                       "nicht sinnvoll beantwortbar ist (z. B. kein Zeitraum und mehrere gleich plausible "
                       "Kennzahlen/Zeiträume). Wenn eine naheliegende Annahme möglich ist, stattdessen "
                       "antworten und die Annahme nennen.",
        "parameters": {"type": "object",
                       "properties": {"frage": {"type": "string", "description": "die Rückfrage an den Nutzer"}},
                       "required": ["frage"]}}}

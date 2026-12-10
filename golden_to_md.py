"""Erzeugt GOLDEN_DATASET.md (Lesefassung zum Gegenchecken) aus golden_dataset.json.

Aufruf:  python golden_to_md.py
"""
import json
from collections import Counter

import config

SRC = config.BASE_DIR / "golden_dataset.json"
OUT = config.BASE_DIR / "GOLDEN_DATASET.md"
LEVEL = {"einfach": "🟢 einfach", "mittel": "🟡 mittel", "komplex": "🔴 komplex"}


def main() -> None:
    g = json.loads(SRC.read_text(encoding="utf-8"))
    items = g["items"]
    diff = Counter(i["difficulty"] for i in items)
    types = Counter(s["doc_type"] for i in items for s in i["sources"])
    need = Counter(t for i in items for t in {s["doc_type"] for s in i["sources"]})

    lines = [
        f"# Golden Dataset – Volkswagen AG ({len(items)} Fragen)",
        "",
        f"Perspektive: {g['meta']['perspektive']}.",
        "",
        "Seitenangaben: **PDF-S.** ist die Seite im PDF und entspricht dem Metadatum `page` im Retrieval. "
        "**gedr.** ist die im Bericht aufgedruckte Seitenzahl. Das Zitat steht wörtlich auf der PDF-Seite und wurde automatisch geprüft.",
        "",
        "| Schwierigkeit | Anzahl |", "|---|---|",
        *[f"| {LEVEL[k]} | {diff[k]} |" for k in ("einfach", "mittel", "komplex")],
        "",
        "| Quellentyp | Fragen, die ihn benötigen | Belegstellen |", "|---|---|---|",
        *[f"| {t} | {need[t]} | {types[t]} |" for t in sorted(types)],
        "",
        "| Formulierungsmerkmal | Fragen |", "|---|---|",
        *[f"| {s} | {n} |" for s, n in Counter(s for i in items for s in i.get("style", [])).most_common()],
        "",
        f"Relative Zeitangaben („dieses Jahr“, „im Januar“) beziehen sich auf das Dataset-Datum {g['meta']['erstellt']}.",
        "",
        "## Prüfdimensionen",
        "",
        "Jede Frage prüft eine oder mehrere Dimensionen. Jede Dimension ist der Pipeline-Komponente zugeordnet, "
        "deren Schwäche sie aufdeckt. Ergebnisse je Dimension zeigen so, wo die Pipeline schwächelt.",
        "",
        "| Prüfdimension | Fragen | Testet vor allem | IDs |", "|---|---|---|---|",
    ]
    dims = Counter(f for i in items for f in i.get("test_focus", []))
    for d, n in dims.most_common():
        ids = ", ".join(i["id"] for i in items if d in i.get("test_focus", []))
        lines.append(f"| {d} | {n} | {g['meta'].get('pruefdimensionen', {}).get(d, '')} | {ids} |")
    tools = g["meta"].get("tools", {})
    req = Counter(t for i in items for t in i.get("expected_tools", []))
    opt = Counter(t for i in items for t in i.get("optional_tools", []))
    only_r = sum(i.get("expected_tools") == ["retrieval"] for i in items)
    lines += ["", "## Erwartete Tools (agentische Iteration)", "",
              f"{only_r} von {len(items)} Fragen sind direkt per Retrieval beantwortbar. "
              "Die Tools sind in der Pipeline noch nicht umgesetzt, die Felder dienen der späteren Auswertung der Tool-Wahl.", "",
              "| Tool | Zweck | erforderlich | optional |", "|---|---|---|---|",
              *[f"| `{t}` | {d} | {req[t]} | {opt[t]} |" for t, d in tools.items()],
              "", "## Übersicht", "",
              "| ID | Stufe | Frage (wie eingetippt) | Prüfdimensionen | Tools | Quellentypen |", "|---|---|---|---|---|---|"]
    for i in items:
        kinds = ", ".join(sorted({s["doc_type"] for s in i["sources"]})) or "– (nicht im Korpus)"
        tl = ", ".join(i.get("expected_tools", []))
        lines.append(f"| [{i['id']}](#{i['id'].lower()}) | {i['difficulty']} | {i['question']} | "
                     f"{', '.join(i.get('test_focus', []))} | {tl} | {kinds} |")

    for i in items:
        lines += ["", "---", "", f"### {i['id']}", "",
                  f"**{LEVEL[i['difficulty']]}** · Thema: {i['topic']}", "",
                  f"Prüfdimensionen: **{', '.join(i.get('test_focus', []))}**", ""]
        if i.get("history"):
            lines += ["**Vorheriger Chatverlauf:**", "",
                      *[f"> *{m['role']}:* {m['content']}  " for m in i["history"]], ""]
        lines += [f"**Frage:** „{i['question']}“", "",
                  f"Formulierung: {', '.join(i.get('style', []))} · saubere Fassung: *{i.get('question_formal', '–')}*", ""]
        if i.get("ambiguity"):
            lines += [f"> **Auslegung / erwartetes Verhalten:** {i['ambiguity']}", ""]
        if i.get("expected_behavior"):
            lines += [f"**Gefordertes Verhalten:** {i['expected_behavior']}", ""]
        lines += ["**Musterlösung:**", "", i["reference_answer"], ""]
        if i.get("calculation"):
            lines += [f"**Rechenweg:** `{i['calculation']}`", ""]
        tl = ", ".join(f"`{t}`" for t in i.get("expected_tools", []))
        ot = ", ".join(f"`{t}`" for t in i.get("optional_tools", []))
        lines += [f"**Erwartete Tools:** {tl}" + (f" · optional: {ot}" if ot else ""), "",
                  "**Pflichtinhalte (key facts):** " + " · ".join(f"`{k}`" for k in i["key_facts"]), ""]
        if i.get("anmerkung"):
            lines += [f"> **Anmerkung:** {i['anmerkung']}", ""]
        lines += ["**Quellen:**", ""]
        if not i["sources"]:
            lines.append("- keine: Die Antwort ist bewusst nicht im Korpus enthalten.")
        for s in i["sources"]:
            pr = f", gedr. S. {s['printed_page']}" if s.get("printed_page") else ""
            lines.append(f"- *{s['doc_type']}* · `{s['file']}` · **PDF-S. {s['pdf_page']}**{pr}  \n"
                         f"  Abschnitt: {s['section']}  \n"
                         f"  Zitat: „{s['quote']}“")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{OUT.name} geschrieben ({len(items)} Fragen)")


if __name__ == "__main__":
    main()

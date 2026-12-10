"""LLM-as-a-Judge über die Claude Code CLI (Reference-Guided, Single Answer Grading).

Skala laut Vorlesung: 1 = trifft nicht zu · 2 = trifft teilweise zu · 3 = trifft überwiegend zu · 4 = trifft voll zu
Kriterien:
  korrektheit      – Stimmen Zahlen und Aussagen mit der Musterlösung überein? (keine Halluzinationen)
  vollstaendigkeit – Sind alle Pflichtinhalte und Teilfragen abgedeckt?
  belegtreue       – Sind die Aussagen durch die zitierten Quellen [n] gedeckt?
  struktur         – Struktur, Grammatik, Prägnanz (Kriterien aus dem Skript)
  verhalten        – Wurde das geforderte Verhalten gezeigt (Antwort / Ablehnung / Rückfrage / Prämisse korrigieren …)?

Aufruf: claude -p ohne Tools, ohne MCP, ohne Projekteinstellungen und mit JSON-Schema → deterministisch parsbar.
Die CLI gibt unter Windows cp1252 aus, deshalb wird die Ausgabe tolerant dekodiert.
"""
import json
import shutil
import subprocess
import tempfile
import time

import config

ATTEMPTS = 3                       # Wiederholungen bei sporadischen CLI-Fehlern
CRITERIA = ["korrektheit", "vollstaendigkeit", "belegtreue", "struktur"]

_score = {"type": "object",
          "properties": {"score": {"type": "integer", "minimum": 1, "maximum": 4},
                         "begruendung": {"type": "string"}},
          "required": ["score", "begruendung"]}
SCHEMA = {
    "type": "object",
    "properties": {**{c: _score for c in CRITERIA},
                   "verhalten_erfuellt": {"type": "boolean"},
                   "verhalten_begruendung": {"type": "string"},
                   "fazit": {"type": "string"}},
    "required": CRITERIA + ["verhalten_erfuellt", "verhalten_begruendung", "fazit"],
}

INSTRUCTIONS = """Du bist ein strenger, erfahrener Prüfer für ein RAG-System zu Finanzberichten der Volkswagen AG.
Bewerte die ANTWORT DES SYSTEMS anhand der MUSTERLÖSUNG aus einem von Fachexperten geprüften Golden Dataset.
Nutze ausschließlich die hier gegebenen Informationen, kein eigenes Weltwissen über VW.

Skala je Kriterium: 1 = trifft nicht zu, 2 = trifft teilweise zu, 3 = trifft überwiegend zu, 4 = trifft voll zu.
- korrektheit: Stimmen alle genannten Zahlen, Zeiträume und Aussagen mit der Musterlösung überein?
  Falsche oder erfundene Zahlen wiegen schwer. Abweichende Rundung (324,7 vs. 324,66) ist kein Fehler.
- vollstaendigkeit: Deckt die Antwort die Pflichtinhalte und alle Teilfragen ab?
- belegtreue: Sind die Aussagen durch die mitgelieferten Quellen-Chunks [n] gedeckt und korrekt zitiert?
  Aussagen ohne Beleg oder mit falscher Quellennummer senken die Note.
- struktur: Ist die Antwort gut strukturiert, sprachlich korrekt und prägnant (keine Füllsätze, keine Wiederholungen)?
- verhalten_erfuellt: true, wenn das GEFORDERTE VERHALTEN gezeigt wurde. Bei "Antwort" heißt das: inhaltliche Antwort
  ohne fälschliche Ablehnung. Bei Mehrdeutigkeit gilt der Auslegungshinweis.
Bei Ablehnungs-/Rückfragefällen bewerte korrektheit und vollstaendigkeit danach, ob das geforderte Verhalten
inhaltlich sauber umgesetzt wurde (z. B. keine erfundene Zahl).
Begründe jede Note in 1–2 Sätzen auf Deutsch."""


def build_prompt(item: dict, rec: dict, dataset_date: str) -> str:
    parts = [INSTRUCTIONS, f"\nBezugsdatum des Datasets (für relative Zeitangaben): {dataset_date}"]
    if item.get("history"):
        parts.append("\nVORHERIGER CHATVERLAUF:\n" + "\n".join(f"{m['role']}: {m['content']}" for m in item["history"]))
    parts += [f"\nFRAGE DES NUTZERS:\n{item['question']}",
              f"\nGEFORDERTES VERHALTEN: {item.get('expected_behavior', 'Antwort')}"]
    if item.get("ambiguity"):
        parts.append(f"\nAUSLEGUNGSHINWEIS:\n{item['ambiguity']}")
    parts += [f"\nMUSTERLÖSUNG:\n{item['reference_answer']}",
              f"\nPFLICHTINHALTE: {' · '.join(item.get('key_facts', []))}"]
    if item.get("calculation"):
        parts.append(f"\nRECHENWEG DER MUSTERLÖSUNG: {item['calculation']}")
    chunks = "\n\n".join(f"[{i}] {h['meta'].get('source')} · Seite {h['meta'].get('page')}\n{h['text']}"
                         for i, h in enumerate(rec.get("hits", []), 1))
    parts += [f"\nQUELLEN-CHUNKS, DIE DAS SYSTEM ERHALTEN HAT:\n{chunks or '(keine)'}",
              f"\nANTWORT DES SYSTEMS:\n{rec.get('answer') or '(leer)'}"]
    return "\n".join(parts)


def _decode(raw: bytes) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def cli_available() -> str | None:
    return shutil.which(config.JUDGE_CLI)


def _judge_claude(prompt: str, model: str) -> dict:
    exe = cli_available()
    if not exe:
        return {"error": f"'{config.JUDGE_CLI}' nicht gefunden – ist die Claude Code CLI installiert?"}
    cmd = [exe, "-p", "--tools", "", "--strict-mcp-config", "--no-session-persistence", "--setting-sources", "",
           "--model", model, "--output-format", "json", "--json-schema", json.dumps(SCHEMA)]
    last_err = ""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            r = subprocess.run(cmd, input=prompt.encode("utf-8"), capture_output=True,
                               timeout=config.JUDGE_TIMEOUT_S, cwd=tempfile.gettempdir())
        except subprocess.TimeoutExpired:
            last_err = f"Timeout nach {config.JUDGE_TIMEOUT_S}s"
            continue
        try:
            out = json.loads(_decode(r.stdout))
        except json.JSONDecodeError:
            last_err = f"Keine gültige CLI-Ausgabe (rc={r.returncode}): {_decode(r.stderr)[:300]}"
            time.sleep(3 * attempt)
            continue
        res = out.get("structured_output")
        if not res and isinstance(out.get("result"), str):      # Fallback: JSON steht im Ergebnistext
            try:
                res = json.loads(out["result"])
            except json.JSONDecodeError:
                res = None
        if not out.get("is_error") and isinstance(res, dict) and all(c in res for c in CRITERIA):
            break
        last_err = (f"CLI-Fehler (Versuch {attempt}): subtype={out.get('subtype')}, "
                    f"stop={out.get('stop_reason')}, result={str(out.get('result'))[:200]}")
        time.sleep(3 * attempt)
    else:
        return {"error": last_err}
    res["judge_cost_usd"] = out.get("total_cost_usd")
    return res


def available() -> tuple[bool, str]:
    """Ist der Judge einsatzbereit? (ok, Beschreibung)"""
    if cli_available():
        return True, f"Claude Code CLI · {config.JUDGE_MODEL}"
    return False, f"'{config.JUDGE_CLI}' nicht gefunden – ist die Claude Code CLI installiert?"


def judge_one(item: dict, rec: dict, model: str, dataset_date: str) -> dict:
    """Bewertet eine Antwort. Gibt das Judge-Ergebnis oder {'error': ...} zurück."""
    t0 = time.time()
    res = _judge_claude(build_prompt(item, rec, dataset_date), model)
    if "error" not in res:
        res["judge_model"] = model
        res["judge_seconds"] = round(time.time() - t0, 1)
    return res

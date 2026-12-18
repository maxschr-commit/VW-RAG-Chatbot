"""Basic-Frontend für den VW-RAG-Chatbot (Gradio).

Start:  python app.py   ->  http://localhost:7860
"""
import html

import gradio as gr

import benchmark_ui
import config
import rag

EXAMPLES = [
    "Wie hoch waren die Umsatzerlöse des Volkswagen Konzerns im Geschäftsjahr 2024?",
    "Zu welchem Preis wurden die Porsche-Vorzugsaktien beim Börsengang platziert?",
    "Wie hat Volkswagen die Prognose für das Geschäftsjahr 2025 im September 2025 angepasst?",
    "Wie viel investiert Volkswagen in Rivian?",
]


def render_sources(hits: list[dict]) -> str:
    if not hits:
        return "_Noch keine Quellen._"
    parts = []
    for i, h in enumerate(hits, 1):
        m = h["meta"]
        snippet = html.escape(h["text"][:1200])
        parts.append(
            f"<details><summary><b>[{i}]</b> {m['doc_type']} · {html.escape(m['source'])} · "
            f"S. {m['page']} <small>({'Stichworttreffer' if h['distance'] is None else f'Distanz {h["distance"]:.3f}'})</small></summary>"
            f"<div style='white-space:pre-wrap;font-size:0.85em'>{snippet}</div></details>"
        )
    return "\n".join(parts)


EMBEDDING_LABELS = {"bge-m3": "bge-m3 (mehrsprachig)", "minilm": "all-MiniLM-L6-v2 (Baseline, englisch)"}


def resolve(strategy: str, embedding: str) -> dict | None:
    return rag.collection_index().get((strategy, embedding))


def selection_info(strategy: str, embedding: str) -> str:
    c = resolve(strategy, embedding)
    if c is None:
        flags = (" --headers" if config.CHUNK_HEADERS else "") + (" --context data/kontexte.jsonl" if config.CHUNK_CONTEXT else "")
        return (f"⚠️ Für **{config.STRATEGIES[strategy]}** + **{embedding}** gibt es noch keine Collection.  \n"
                f"Bauen mit: `python ingest.py --strategy {strategy} --embedding {embedding}{flags}`")
    return f"✅ Collection `{c['name']}` · {c['count']:,} Chunks".replace(",", ".")


def respond(message: str, history: list, strategy: str, embedding: str, k: int):
    message = (message or "").strip()
    if not message:
        yield history, gr.update(), ""
        return
    prior = list(history)                                   # Verlauf vor dieser Frage (für Folgefragen)
    history = history + [{"role": "user", "content": message},
                         {"role": "assistant", "content": "_Suche in den Dokumenten …_"}]
    yield history, gr.update(), ""

    coll = resolve(strategy, embedding)
    if coll is None:
        history[-1]["content"] = "⚠️ Für diese Kombination aus Chunking und Embedding gibt es noch keine Collection."
        yield history, gr.update(), ""
        return

    answer, thought_chars, sources_md, tool_calls = "", 0, gr.update(), []
    try:
        for kind, val in rag.run(message, coll["name"], int(k), history=prior):
            if kind == "tool":
                tool_calls.append(val)
                continue
            if kind == "hits":
                tools_info = (" · Tools: " + ", ".join(dict.fromkeys(c["tool"] for c in tool_calls))) if tool_calls else ""
                sources_md = (f"<p><small>Chunking: <b>{config.STRATEGIES[strategy]}</b> · "
                              f"Embedding: <b>{embedding}</b> · k = {int(k)}{tools_info}</small></p>"
                              + render_sources(val))
                yield history, sources_md, ""
                continue
            if kind == "thinking":
                thought_chars += len(val)
                if thought_chars % 200 < len(val):   # Status nur gelegentlich aktualisieren
                    history[-1]["content"] = f"_🤔 Denkt nach … ({thought_chars} Zeichen)_"
                    yield history, sources_md, ""
                continue
            answer += val
            history[-1]["content"] = answer.lstrip()
            yield history, sources_md, ""
    except Exception as e:  # z. B. Ollama läuft nicht
        history[-1]["content"] = f"⚠️ Fehler (läuft Ollama?): {e}"
        yield history, sources_md, ""


def build_ui() -> gr.Blocks:
    with gr.Blocks(title="VW RAG-Chatbot") as demo:
        gr.Markdown("## Volkswagen AG – RAG-Chatbot\n"
                    f"Antworten ausschließlich auf Basis von Geschäftsberichten, Zwischenberichten, "
                    f"Ad-hoc-Mitteilungen und Pressemitteilungen 2021–2026 · LLM: `{config.llm_name()}`")
        with gr.Tab("Chat"):
            with gr.Row():
                with gr.Column(scale=3):
                    chatbot = gr.Chatbot(height=520, label="Chat")  # Gradio 6: Messages-Format ist Standard
                    with gr.Row():
                        msg = gr.Textbox(placeholder="Frage zur Volkswagen AG …", show_label=False, scale=5)
                        send = gr.Button("Senden", variant="primary", scale=1)
                    gr.Examples(EXAMPLES, inputs=msg)
                    clear = gr.Button("Chat leeren")
                with gr.Column(scale=2):
                    with gr.Group():
                        strategy = gr.Radio([(label, key) for key, label in config.STRATEGIES.items()],
                                            value=config.DEFAULT_STRATEGY, label="Chunking-Strategie")
                        embedding = gr.Radio([(EMBEDDING_LABELS[e], e) for e in config.EMBEDDINGS],
                                             value=config.DEFAULT_EMBEDDING, label="Embedding-Modell")
                        k = gr.Slider(1, 20, value=config.N_RESULTS, step=1, label="Anzahl Treffer (k)")
                        info = gr.Markdown()
                    gr.Markdown("### Quellen der letzten Antwort")
                    sources = gr.HTML("<i>Noch keine Quellen.</i>")

            for trigger in (msg.submit, send.click):
                trigger(respond, [msg, chatbot, strategy, embedding, k], [chatbot, sources, msg])
            for ctrl in (strategy, embedding):
                ctrl.change(selection_info, [strategy, embedding], info)
            demo.load(selection_info, [strategy, embedding], info)   # neu gebaute Collections ohne Neustart
            clear.click(lambda: ([], "<i>Noch keine Quellen.</i>"), None, [chatbot, sources])
        with gr.Tab("Benchmark (Admin)"):
            benchmark_ui.build_tab(EMBEDDING_LABELS)
    return demo


if __name__ == "__main__":
    config.RUNS_PATH.mkdir(exist_ok=True)
    build_ui().launch(server_name="127.0.0.1", server_port=7860, allowed_paths=[str(config.RUNS_PATH)])

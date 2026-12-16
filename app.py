"""Gradio demo for the Dataset RAG KUHP snapshot, with an optional legacy pilot mode."""

from __future__ import annotations

import argparse
import html
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from kuhp_assistant.engine import Assistant as PilotAssistant  # noqa: E402
from kuhp_assistant.snapshot_engine import SnapshotAssistant  # noqa: E402


LOCAL_QWEN = ROOT / ".models" / "Qwen3-4B"
DEFAULT_MODEL = str(LOCAL_QWEN) if LOCAL_QWEN.is_dir() else "Qwen/Qwen3-4B"


def render(answer) -> str:
    safe = lambda value: html.escape(str(value))
    parts = [f"**Status:** {safe(answer.status)}  ", f"**Korpus diperiksa:** {safe(answer.snapshot_date)}  ",
             f"**Mode:** {safe(answer.model_mode)}\n", safe(answer.summary)]
    if answer.reason:
        parts.append(f"\n**Alasan:** {safe(answer.reason)}")
    if answer.missing_facts:
        parts.append("\n**Hal yang perlu dipastikan:**\n" + "\n".join(f"- {safe(item)}" for item in answer.missing_facts))
    for source in answer.sources:
        label = getattr(source, "citation_label", f"{source.law_id} Pasal {source.article}")
        pages = ", ".join(map(str, getattr(source, "pdf_pages", ()))) or "tidak berlaku untuk catatan putusan"
        urls = getattr(source, "official_urls", ()) or ((getattr(source, "official_url", ""),) if getattr(source, "official_url", "") else ())
        links = " · ".join(f"[Sumber resmi {index + 1}]({safe(url)})" for index, url in enumerate(urls))
        locator = getattr(source, "locator_label", "Pasal")
        legal_status = getattr(source, "legal_status", "")
        legal_status_label = {
            "in_force_as_of_snapshot": "berlaku menurut cakupan snapshot",
            "not_in_force_as_of_snapshot": "tidak mempunyai kekuatan hukum mengikat pada snapshot",
            "operative_as_of_snapshot": "catatan efek hukum berlaku pada snapshot",
        }.get(legal_status, legal_status or "tidak dicantumkan")
        if getattr(source, "related_effects", ()) and legal_status == "in_force_as_of_snapshot":
            legal_status_label += "; tunduk pada efek putusan terkait di bawah"
        parts.append(
            f"\n### {safe(label)}\n"
            f"{safe(source.law_id)} · Pasal {safe(source.article)} · {safe(locator)} · "
            f"Status record: {safe(legal_status_label)} · Halaman PDF: {safe(pages)} · {links}\n\n"
            f"> {safe(source.text)}"
        )
        for effect in getattr(source, "related_effects", ()):
            effect_links = " · ".join(
                f"[Sumber putusan {index + 1}]({safe(url)})"
                for index, url in enumerate(effect.official_urls)
            )
            parts.append(
                f"\n**Efek putusan {safe(effect.decision_number)}**\n"
                f"{safe(effect.text)}\n\n{effect_links}"
            )
    return "\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--source-only", action="store_true", help="Preview sources without loading the LLM")
    parser.add_argument("--semantic-threshold", type=float, default=0.82)
    parser.add_argument("--index-dir", type=Path, help="Override the local v2 vector-index directory")
    parser.add_argument("--pilot-corpus", action="store_true", help="Use the older eight-article pilot corpus")
    args = parser.parse_args()

    import gradio as gr

    if args.source_only:
        generator = None
        modes = ["source_only"]
    else:
        from kuhp_assistant.model import HFGenerator

        generator = HFGenerator(args.model, args.adapter)
        modes = ["base", "finetuned"] if args.adapter else ["base"]
    if args.pilot_corpus:
        assistant = PilotAssistant(generator, semantic_threshold=args.semantic_threshold)
    else:
        assistant = SnapshotAssistant(generator, vector_path=args.index_dir)

    def respond(question: str, mode: str) -> str:
        answer = assistant.ask(question, "base" if mode == "source_only" else mode)
        return render(answer)

    with gr.Blocks(title="Asisten Hukum KUHP Lokal") as demo:
        corpus_label = "korpus pilot lama" if args.pilot_corpus else "KUHP Snapshot v2"
        intro = (
            "Snapshot memuat materi dalam Dataset RAG KUHP sampai tanggal snapshot, termasuk metadata status hukum "
            "dan catatan efek yang dicatat. Pertanyaan topik apa pun dalam snapshot dapat dicari; model hanya menjawab "
            "jika bukti cukup relevan. Jika bukti tidak mendukung atau aturan berada di luar snapshot, sistem menyatakan "
            "keterbatasannya."
            if not args.pilot_corpus else "Korpus pilot lama hanya mencakup pencurian, penggelapan, dan penipuan."
        )
        gr.Markdown(f"# Asisten Hukum KUHP Lokal\nSumber: {corpus_label}. {intro} Snapshot bertanggal {assistant.date}.")
        question = gr.Textbox(label="Pertanyaan", placeholder="Contoh: Apa aturan KUHP tentang pembunuhan?")
        mode = gr.Radio(modes, value=modes[-1], label="Mode model")
        button = gr.Button("Cari jawaban")
        output = gr.Markdown(label="Jawaban dan sumber")
        button.click(respond, inputs=[question, mode], outputs=output)
        question.submit(respond, inputs=[question, mode], outputs=output)
        gr.Examples(
            examples=[
                ["Apa aturan KUHP tentang pembunuhan?"],
                ["Apa isi Pasal 492?"],
                ["Kalau saya membuang sampah di sungai, kena apa?"],
                ["Kejadian tahun 2024; aturan KUHP mana yang berlaku?"],
            ],
            inputs=question,
        )
    demo.launch(server_name="127.0.0.1", share=False)


if __name__ == "__main__":
    main()

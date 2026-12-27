import { useEffect, useRef, useState } from "react";
import type { AnswerDTO, MessageDTO, TurnDTO, TurnPhase } from "../types/api";
import {
  ANSWER_STATUS_LABELS,
  LEGAL_STATUS_LABELS,
  MODE_LABELS,
  TURN_ERROR_LABELS,
  fineCategoriesOf,
  formatCopyableAnswer,
  legalBasisOf,
  parseValidAnswer,
  statuteQuotesOf,
} from "../utils/format";
import { CheckIcon, ChevronDownIcon, CopyIcon } from "./Icons";
import styles from "./MessageList.module.css";
import { SourcePanel } from "./SourcePanel";

interface MessageListProps {
  conversationKey: string | null;
  messages: MessageDTO[];
  activeTurn: TurnDTO | null;
  activeSnapshotDate: string | null;
  loadingDetail: boolean;
}

function answerBadgeClass(status: AnswerDTO["status"]): string {
  if (status === "supported") {
    return styles.statusSupported;
  }
  if (status === "needs_facts" || status === "source_only" || status === "validation_failed") {
    return styles.statusWarn;
  }
  if (status === "invalid_input") {
    return styles.statusError;
  }
  return styles.statusMuted;
}

function AssistantTurn({
  answer: rawAnswer,
  activeSnapshotDate,
}: {
  answer: unknown;
  activeSnapshotDate: string | null;
}) {
  const answer = parseValidAnswer(rawAnswer);
  const [sourcesExpanded, setSourcesExpanded] = useState<boolean>(
    () => answer?.status === "source_only" || answer?.status === "validation_failed",
  );
  const [copyState, setCopyState] = useState<"idle" | "copied" | "failed">("idle");
  const copyTimerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (copyTimerRef.current !== null) {
        window.clearTimeout(copyTimerRef.current);
      }
    };
  }, []);

  if (answer === null) {
    return (
      <article className={styles.assistantTurn}>
        <div className={styles.statusBar}>
          <span className={`${styles.statusBadge} ${styles.statusError}`}>
            Payload tidak dapat dibaca
          </span>
        </div>
        <p className={styles.summaryText}>Jawaban tersimpan tidak dapat dibaca</p>
      </article>
    );
  }

  const basis = legalBasisOf(answer);
  const fines = fineCategoriesOf(basis);
  const statuteQuotes = statuteQuotesOf(answer);
  const isArchivedSnapshot =
    activeSnapshotDate !== null &&
    answer.snapshot_date &&
    answer.snapshot_date !== activeSnapshotDate;

  const handleCopy = async () => {
    if (copyTimerRef.current !== null) {
      window.clearTimeout(copyTimerRef.current);
      copyTimerRef.current = null;
    }
    const formatted = formatCopyableAnswer(answer);
    try {
      await navigator.clipboard.writeText(formatted);
      setCopyState("copied");
      copyTimerRef.current = window.setTimeout(() => {
        setCopyState("idle");
        copyTimerRef.current = null;
      }, 2000);
    } catch {
      setCopyState("failed");
    }
  };

  return (
    <article className={styles.assistantTurn}>
      <div className={styles.statusBar}>
        <span className={`${styles.statusBadge} ${answerBadgeClass(answer.status)}`}>
          {ANSWER_STATUS_LABELS[answer.status]}
        </span>
        <span className={styles.metaText}>
          {answer.status === "small_talk" || answer.status === "assistant_info"
            ? `Dijawab model · Mode ${answer.model_mode}`
            : `Snapshot ${answer.snapshot_date} · Mode ${answer.model_mode}`}
        </span>
      </div>

      {answer.status === "source_only" && (
        <div className={styles.callout}>
          Kandidat sumber hasil retrieval — belum menjalankan LLM dan belum menilai relevansi jawaban.
        </div>
      )}

      {answer.status === "validation_failed" && (
        <div className={styles.callout}>
          {answer.sources.length > 0
            ? "Jawaban AI ditahan karena tidak lolos pemeriksaan bukti. Periksa kandidat sumber di bawah."
            : "Jawaban AI ditahan karena belum cukup terverifikasi. Coba perjelas pertanyaan atau tanyakan materi dalam snapshot KUHP."}
        </div>
      )}

      {answer.context_truncated && (
        <div className={styles.callout}>
          Sebagian riwayat tidak digunakan untuk jawaban ini.
        </div>
      )}

      {isArchivedSnapshot && (
        <div className={styles.callout}>
          Jawaban memakai snapshot arsip {answer.snapshot_date} (berbeda dari snapshot aktif).
        </div>
      )}

      <p className={styles.summaryText}>{answer.summary}</p>

      {statuteQuotes.length > 0 && (
        <div className={styles.sectionBlock}>
          <h3 className={styles.sectionHeading}>Bunyi pasal menurut teks KUHP</h3>
          <div className={styles.quoteList}>
            {statuteQuotes.map((quote) => (
              <blockquote key={quote.evidence_id} className={styles.statuteQuoteCard}>
                <div className={styles.statuteQuoteHeader}>
                  <span className={styles.statuteQuoteTitle}>{quote.citation_label}</span>
                  {quote.legal_status === "not_in_force_as_of_snapshot" && (
                    <span className={styles.statuteQuoteWarn}>
                      {LEGAL_STATUS_LABELS[quote.legal_status]}
                    </span>
                  )}
                </div>
                <p className={styles.statuteQuoteText}>{quote.text}</p>
              </blockquote>
            ))}
          </div>
          <p className={styles.basisNote}>
            Disalin langsung dari snapshot KUHP aktif ({answer.snapshot_date}), bukan parafrase model.
          </p>
        </div>
      )}

      {answer.reason.trim() !== "" && (
        <div className={styles.sectionBlock}>
          <h3 className={styles.sectionHeading}>Alasan</h3>
          <p className={styles.sectionBody}>{answer.reason}</p>
        </div>
      )}

      {answer.missing_facts.length > 0 && (
        <div className={styles.sectionBlock}>
          <h3 className={styles.sectionHeading}>Yang perlu dipastikan</h3>
          <ul className={styles.factList}>
            {answer.missing_facts.map((fact) => (
              <li key={fact}>{fact}</li>
            ))}
          </ul>
        </div>
      )}

      {basis.length > 0 && (
        <div className={styles.sectionBlock}>
          <h3 className={styles.sectionHeading}>Ancaman pidana menurut teks pasal</h3>
          <ul className={styles.factList}>
            {basis.flatMap((item) =>
              item.sanctions.map((sanction, index) => (
                <li key={`${item.evidence_id}-${index}`}>
                  <strong className={styles.basisLabel}>{sanction.label}.</strong> {sanction.text}
                  {sanction.condition && (
                    <span className={styles.basisCondition}>Berlaku untuk: {sanction.condition}</span>
                  )}
                </li>
              )),
            )}
          </ul>
          <p className={styles.basisNote}>
            {fines.map((fine) => `${fine.text} (${fine.source_label}). `)}
            Disalin dari teks pasal yang dikutip. Ini batas ancaman menurut undang-undang, bukan
            putusan untuk kasus Anda.
          </p>
        </div>
      )}

      <div className={styles.actionsRow}>
        <button
          type="button"
          className={styles.actionButton}
          onClick={() => void handleCopy()}
        >
          {copyState === "copied" ? <CheckIcon /> : <CopyIcon />}
          <span>{copyState === "copied" ? "Tersalin" : "Salin"}</span>
        </button>

        {answer.sources.length > 0 && (
          <button
            type="button"
            className={styles.actionButton}
            aria-expanded={sourcesExpanded}
            onClick={() => setSourcesExpanded((prev) => !prev)}
          >
            <span className={`${styles.chevron} ${sourcesExpanded ? styles.chevronOpen : ""}`}>
              <ChevronDownIcon />
            </span>
            <span>
              {sourcesExpanded
                ? `Tutup sumber pasal (${answer.sources.length})`
                : `Sumber pasal (${answer.sources.length})`}
            </span>
          </button>
        )}

        {copyState === "copied" && (
          <span className={styles.srOnly} role="status" aria-live="polite">
            {answer.status === "small_talk" || answer.status === "assistant_info"
              ? "Balasan tersalin."
              : "Jawaban dan sitasi tersalin."}
          </span>
        )}

        {copyState === "failed" && (
          <span className={styles.copyErrorNote} role="status" aria-live="polite">
            Clipboard tidak tersedia di browser ini; salin teks langsung dari kartu jawaban.
          </span>
        )}
      </div>

      {sourcesExpanded && answer.sources.length > 0 && (
        <SourcePanel sources={answer.sources} />
      )}
    </article>
  );
}

const PHASE_LABELS: Record<TurnPhase, string> = {
  preparing: "Menyiapkan pemrosesan",
  understanding: "Memahami pertanyaan",
  retrieving: "Mencari sumber KUHP",
  generating: "Menyusun jawaban",
  validating: "Memeriksa bukti dan jawaban",
};

function ProcessingIndicator({ turn }: { turn: TurnDTO }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  const start = Date.parse(turn.started_at ?? turn.created_at);
  const elapsed = Number.isFinite(start) ? Math.max(0, Math.floor((now - start) / 1000)) : 0;
  const duration = `${Math.floor(elapsed / 60).toString().padStart(2, "0")}:${(elapsed % 60).toString().padStart(2, "0")}`;
  const phase = turn.progress_phase ?? "preparing";

  return (
    <section className={styles.processingCard} aria-label="Pemrosesan pertanyaan">
      <div className={styles.processingHeader}>
        <span className={styles.processingEyebrow}>
          <span className={styles.processingDots} aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
          {turn.mode === "source_only" ? "Pencarian berlangsung" : "AI sedang bekerja"}
        </span>
        <span
          className={styles.processingTimer}
          role="timer"
          aria-live="off"
          aria-label={`Waktu berjalan ${duration}`}
        >
          {duration}
        </span>
      </div>
      <p className={styles.processingTitle} role="status" aria-live="polite" aria-atomic="true">
        {PHASE_LABELS[phase]}
        <span aria-hidden="true">…</span>
      </p>
      <div className={styles.processingLines} aria-hidden="true">
        <span />
        <span />
        <span />
      </div>
      <div className={styles.processingFooter}>
        <span>{MODE_LABELS[turn.mode]}</span>
        <span>
          {turn.mode === "source_only"
            ? "Mencari kandidat sumber"
            : "Jawaban tampil setelah pemeriksaan selesai"}
        </span>
      </div>
      {elapsed >= 45 && (
        <p className={styles.processingHint}>
          Pemrosesan masih berlangsung. Pertanyaan kompleks pada model lokal dapat memerlukan waktu
          lebih lama.
        </p>
      )}
    </section>
  );
}

export function MessageList({
  conversationKey,
  messages,
  activeTurn,
  activeSnapshotDate,
  loadingDetail,
}: MessageListProps) {
  if (loadingDetail && messages.length === 0) {
    return (
      <div className={styles.inner}>
        <div className={styles.emptyNotice} role="status" aria-live="polite">
          Memuat percakapan...
        </div>
      </div>
    );
  }

  if (messages.length === 0) {
    return (
      <div className={styles.inner}>
        {conversationKey !== null && (
          <div className={styles.emptyNotice}>
            Percakapan ini belum memiliki pesan. Ajukan pertanyaan untuk memulai pencarian pada snapshot.
          </div>
        )}
      </div>
    );
  }

  return (
    <div className={styles.inner}>
      {messages.map((msg) => {
        if (msg.role === "user") {
          const errorText =
            msg.turn_state === "failed"
              ? TURN_ERROR_LABELS[msg.turn_error_code ?? ""] ??
                "Pemrosesan pertanyaan ini gagal."
              : null;
          return (
            <div key={msg.id} className={styles.userRow}>
              <div className={styles.userBubble}>{msg.content ?? ""}</div>
              {errorText && (
                <span className={styles.userFailedNote} role="status">
                  {errorText}
                </span>
              )}
            </div>
          );
        }
        return (
          <AssistantTurn
            key={msg.id}
            answer={msg.answer}
            activeSnapshotDate={activeSnapshotDate}
          />
        );
      })}

      {activeTurn?.state === "pending" && (
        <ProcessingIndicator key={activeTurn.id} turn={activeTurn} />
      )}
    </div>
  );
}

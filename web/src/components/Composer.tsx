import { useEffect, useRef, type KeyboardEvent } from "react";
import { codePointLength } from "../utils/format";
import { ArrowUpIcon } from "./Icons";
import styles from "./Composer.module.css";

const MAX_CODE_POINTS = 1000;

interface ComposerProps {
  draft: string;
  onDraftChange: (value: string) => void;
  onSubmit: () => void;
  disabled: boolean;
  submitting: boolean;
  variant?: "dock" | "hero";
  suggestions?: readonly string[];
  onPickSuggestion?: (promptText: string) => void;
}

export function Composer({
  draft,
  onDraftChange,
  onSubmit,
  disabled,
  submitting,
  variant = "dock",
  suggestions = [],
  onPickSuggestion,
}: ComposerProps) {
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const trimmedCount = codePointLength(draft.trim());
  const overLimit = trimmedCount > MAX_CODE_POINTS;
  const canSend = !disabled && !submitting && trimmedCount >= 1 && !overLimit;

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) {
      return;
    }
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [draft]);

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.nativeEvent.isComposing || event.keyCode === 229) {
      return;
    }
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      if (canSend) {
        onSubmit();
      }
    }
  };

  return (
    <div className={variant === "hero" ? styles.heroWrapper : styles.dockWrapper}>
      <div className={styles.inner}>
        <div className={styles.pillBox}>
          <span className={styles.lensLayer} aria-hidden="true" />
          <span className={styles.lensBevel} aria-hidden="true" />
          <textarea
            ref={textareaRef}
            className={styles.textarea}
            rows={1}
            aria-label="Tulis pertanyaan KUHP"
            aria-describedby="composer-hint"
            aria-invalid={overLimit}
            placeholder="Tulis pertanyaan KUHP atau nomor pasal..."
            value={draft}
            onChange={(event) => onDraftChange(event.target.value)}
            onKeyDown={handleKeyDown}
          />
          <button
            type="button"
            className={styles.sendButton}
            disabled={!canSend}
            aria-busy={submitting}
            aria-label={submitting ? "Mengirim..." : "Kirim"}
            title={submitting ? "Mengirim..." : "Kirim pertanyaan"}
            onClick={onSubmit}
          >
            <ArrowUpIcon />
          </button>
        </div>

        <div id="composer-hint" className={styles.hintRow}>
          <span>
            {overLimit
              ? "Melebihi batas 1.000 karakter (code point). Kurangi teks sebelum mengirim."
              : "Enter kirim · Shift+Enter baris baru · Jangan masukkan data pribadi"}
          </span>
          {(trimmedCount >= 850 || overLimit) && (
            <span
              className={overLimit ? styles.overLimit : undefined}
              role={overLimit ? "status" : undefined}
              aria-live={overLimit ? "polite" : undefined}
            >
              {trimmedCount} / {MAX_CODE_POINTS} karakter
            </span>
          )}
        </div>

        {variant === "hero" && suggestions.length > 0 && onPickSuggestion && (
          <div className={styles.chipsRow} aria-label="Contoh pertanyaan KUHP">
            {suggestions.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                className={styles.categoryChip}
                onClick={() => {
                  onPickSuggestion(suggestion);
                  textareaRef.current?.focus();
                }}
              >
                {suggestion}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

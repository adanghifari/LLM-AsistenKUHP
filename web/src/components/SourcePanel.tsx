import type { SourceDTO } from "../types/api";
import { LEGAL_STATUS_LABELS, sanitizeHttpsUrls } from "../utils/format";
import { ExternalArrowIcon } from "./Icons";
import styles from "./SourcePanel.module.css";

interface SourcePanelProps {
  sources: SourceDTO[];
}

function legalStatusClass(status: string): string {
  if (status === "in_force_as_of_snapshot") {
    return styles.legalInForce;
  }
  if (status === "not_in_force_as_of_snapshot") {
    return styles.legalNotInForce;
  }
  return styles.legalOperative;
}

export function SourcePanel({ sources }: SourcePanelProps) {
  return (
    <div className={styles.panel}>
      {sources.map((source) => {
        const safeUrls = sanitizeHttpsUrls(source.official_urls);
        const pagesText =
          source.pdf_pages.length > 0
            ? source.pdf_pages.join(", ")
            : "tidak berlaku";
        const legalLabel =
          LEGAL_STATUS_LABELS[source.legal_status] ?? source.legal_status;

        return (
          <article key={source.id} className={styles.card}>
            <div className={styles.cardHeader}>
              <h4 className={styles.citationTitle}>{source.citation_label}</h4>
              <span className={`${styles.legalBadge} ${legalStatusClass(source.legal_status)}`}>
                {legalLabel}
              </span>
            </div>

            <p className={styles.metaLine}>
              {source.law_id} · Pasal {source.article} · {source.locator_label} · Halaman PDF:{" "}
              {pagesText}
            </p>

            {source.related_legal_effects.length > 0 && (
              <p className={styles.effectNote}>
                Catatan: terdapat {source.related_legal_effects.length} efek hukum putusan terkait di bawah.
              </p>
            )}

            <blockquote className={styles.quote}>{source.text}</blockquote>

            {source.related_legal_effects.map((effect) => {
              const effectUrls = sanitizeHttpsUrls(effect.official_urls);
              return (
                <div key={effect.id} className={styles.effectSection}>
                  <p className={styles.effectHeading}>
                    Efek putusan {effect.decision_number} ({effect.legal_effect})
                    {effect.citation_label ? ` — ${effect.citation_label}` : ""}
                  </p>
                  <p className={styles.effectText}>{effect.text}</p>
                  {effectUrls.length > 0 && (
                    <div className={styles.urlRow}>
                      {effectUrls.map((url, idx) => (
                        <a
                          key={url}
                          className={styles.urlLink}
                          href={url}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          <span>Sumber putusan {idx + 1}</span>
                          <ExternalArrowIcon />
                        </a>
                      ))}
                      <span className={styles.externalNote}>(membuka situs eksternal resmi)</span>
                    </div>
                  )}
                </div>
              );
            })}

            {safeUrls.length > 0 && (
              <div className={styles.urlRow}>
                {safeUrls.map((url, idx) => (
                  <a
                    key={url}
                    className={styles.urlLink}
                    href={url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    <span>Sumber resmi {idx + 1}</span>
                    <ExternalArrowIcon />
                  </a>
                ))}
                <span className={styles.externalNote}>(membuka situs eksternal resmi)</span>
              </div>
            )}
          </article>
        );
      })}
    </div>
  );
}

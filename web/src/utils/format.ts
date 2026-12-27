import type {
  AnswerDTO,
  AnswerStatus,
  ComponentStatus,
  FineCategoryDTO,
  LegalBasisDTO,
  Mode,
  SourceDTO,
  StatuteQuoteDTO,
} from "../types/api";

const VALID_ANSWER_STATUSES: ReadonlySet<string> = new Set<AnswerStatus>([
  "supported",
  "needs_facts",
  "out_of_scope",
  "unsupported_time",
  "source_only",
  "validation_failed",
  "invalid_input",
  "small_talk",
  "assistant_info",
]);

const VALID_MODES: ReadonlySet<string> = new Set<Mode>(["base", "finetuned", "source_only"]);

export function parseValidAnswer(raw: unknown): AnswerDTO | null {
  if (typeof raw !== "object" || raw === null || Array.isArray(raw)) {
    return null;
  }
  const obj = raw as Record<string, unknown>;
  if ("answer_schema_version" in obj && obj.answer_schema_version !== undefined) {
    if (obj.answer_schema_version !== 1 && obj.answer_schema_version !== "v1") {
      return null;
    }
  }
  if (typeof obj.status !== "string" || !VALID_ANSWER_STATUSES.has(obj.status)) {
    return null;
  }
  if (
    typeof obj.summary !== "string" ||
    typeof obj.reason !== "string" ||
    !Array.isArray(obj.missing_facts) ||
    !Array.isArray(obj.sources) ||
    typeof obj.snapshot_date !== "string" ||
    typeof obj.model_mode !== "string" ||
    !VALID_MODES.has(obj.model_mode)
  ) {
    return null;
  }
  return raw as AnswerDTO;
}

export const ANSWER_STATUS_LABELS: Record<AnswerStatus, string> = {
  supported: "Sumber pendukung ditemukan",
  needs_facts: "Perlu diperjelas",
  out_of_scope: "Bukti dalam snapshot belum cukup",
  unsupported_time: "Waktu kejadian belum didukung",
  source_only: "Kandidat sumber — belum menjalankan AI",
  validation_failed: "Jawaban AI ditahan",
  invalid_input: "Pertanyaan perlu diperbaiki",
  small_talk: "Percakapan",
  assistant_info: "Tentang asisten",
};

export const MODE_LABELS: Record<Mode, string> = {
  base: "Model dasar (Base)",
  finetuned: "Model terlatih (Finetuned)",
  source_only: "Kandidat sumber saja (tanpa LLM)",
};

export const COMPONENT_STATUS_LABELS: Record<ComponentStatus, string> = {
  ready: "Siap",
  loading: "Memuat",
  error: "Gangguan / belum tersedia",
  disabled: "Nonaktif",
};

export const LEGAL_STATUS_LABELS: Record<string, string> = {
  in_force_as_of_snapshot: "Berlaku menurut cakupan snapshot",
  not_in_force_as_of_snapshot: "Tidak mempunyai kekuatan hukum mengikat pada snapshot",
  operative_as_of_snapshot: "Catatan efek hukum berlaku pada snapshot",
};

export const TURN_ERROR_LABELS: Record<string, string> = {
  generation_failed: "Pemrosesan jawaban model gagal.",
  retrieval_failed: "Pencarian sumber pada snapshot gagal.",
  context_budget_exceeded: "Pertanyaan dan bukti melebihi batas konteks model.",
  timeout: "Pemrosesan melebihi batas waktu.",
  interrupted: "Pemrosesan terhenti saat server dimulai ulang.",
  persistence_failed: "Gagal menyimpan hasil ke database lokal.",
};

export function codePointLength(value: string): number {
  return Array.from(value).length;
}

export function sanitizeHttpsUrls(urls: readonly string[]): string[] {
  const safe: string[] = [];
  for (const raw of urls) {
    try {
      const parsed = new URL(raw);
      if (parsed.protocol === "https:" && !parsed.username && !parsed.password) {
        safe.push(parsed.toString());
      }
    } catch {
      // Ignore invalid URLs.
    }
  }
  return safe;
}

export function formatLocalDateTime(isoUtc: string): string {
  const date = new Date(isoUtc);
  if (Number.isNaN(date.getTime())) {
    return isoUtc;
  }
  return new Intl.DateTimeFormat("id-ID", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export function formatSourceCitationLine(source: SourceDTO): string {
  const pages =
    source.pdf_pages.length > 0 ? `hlm. ${source.pdf_pages.join(", ")}` : "hlm. tidak berlaku";
  const urls = sanitizeHttpsUrls(source.official_urls);
  const urlPart = urls.length > 0 ? ` — ${urls.join(", ")}` : "";
  return `- ${source.citation_label} (${source.locator_label}, ${pages})${urlPart}`;
}

export function legalBasisOf(answer: AnswerDTO): LegalBasisDTO[] {
  return Array.isArray(answer.legal_basis) ? answer.legal_basis : [];
}

export function statuteQuotesOf(answer: AnswerDTO): StatuteQuoteDTO[] {
  return Array.isArray(answer.statute_quotes) ? answer.statute_quotes : [];
}

/** Each fine category once, even when several cited articles use it. */
export function fineCategoriesOf(basis: readonly LegalBasisDTO[]): FineCategoryDTO[] {
  const byCategory = new Map<string, FineCategoryDTO>();
  for (const item of basis) {
    for (const fine of item.fines) {
      byCategory.set(fine.category, fine);
    }
  }
  return Array.from(byCategory.values());
}

export function formatCopyableAnswer(answer: AnswerDTO): string {
  if (answer.status === "small_talk" || answer.status === "assistant_info") {
    return answer.summary;
  }
  const lines: string[] = [
    `[${ANSWER_STATUS_LABELS[answer.status]} | Snapshot ${answer.snapshot_date} | Mode ${answer.model_mode}]`,
    "",
    answer.summary,
  ];
  const quotes = statuteQuotesOf(answer);
  if (quotes.length > 0) {
    lines.push("", "Bunyi pasal:");
    for (const quote of quotes) {
      lines.push(`[${quote.citation_label}]`, quote.text);
    }
  }
  if (answer.reason.trim()) {
    lines.push("", `Alasan: ${answer.reason}`);
  }
  if (answer.missing_facts.length > 0) {
    lines.push("", "Yang perlu dipastikan:");
    for (const item of answer.missing_facts) {
      lines.push(`- ${item}`);
    }
  }
  const basis = legalBasisOf(answer);
  if (basis.length > 0) {
    lines.push("", "Ancaman pidana menurut teks pasal:");
    for (const sanction of basis.flatMap((item) => item.sanctions)) {
      const condition = sanction.condition ? ` (${sanction.condition})` : "";
      lines.push(`- ${sanction.label}: ${sanction.text}${condition}`);
    }
    for (const fine of fineCategoriesOf(basis)) {
      lines.push(`- ${fine.text} (${fine.source_label})`);
    }
  }
  if (answer.sources.length > 0) {
    lines.push("", "Sumber:");
    for (const source of answer.sources) {
      lines.push(formatSourceCitationLine(source));
    }
  }
  return lines.join("\n");
}

export function generateUuid(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

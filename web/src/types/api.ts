export type ComponentStatus = "loading" | "ready" | "error" | "disabled";
export type Mode = "base" | "finetuned" | "source_only";
export type TurnState = "pending" | "completed" | "failed";
export type TurnPhase = "preparing" | "understanding" | "retrieving" | "generating" | "validating";
export type MessageRole = "user" | "assistant";
export type ClarificationOrigin = "application" | "model" | null;

export type AnswerStatus =
  | "supported"
  | "needs_facts"
  | "out_of_scope"
  | "unsupported_time"
  | "source_only"
  | "validation_failed"
  | "invalid_input"
  | "small_talk"
  | "assistant_info";

export interface HealthDTO {
  api_version: "v1";
  ready: boolean;
  components: {
    database: ComponentStatus;
    retrieval: ComponentStatus;
    model: ComponentStatus;
  };
  available_modes: Mode[];
  inference_busy: boolean;
  snapshot_date: string | null;
  message: string;
}

export interface LegalEffectDTO {
  id: string;
  decision_number: string;
  legal_effect: string;
  text: string;
  citation_label: string;
  official_urls: string[];
}

export interface SourceDTO {
  id: string;
  record_type: string;
  law_id: string;
  article: string;
  citation_label: string;
  locator: Record<string, unknown>;
  locator_label: string;
  text: string;
  pdf_pages: number[];
  official_urls: string[];
  review_status: string;
  legal_status: string;
  related_legal_effects: LegalEffectDTO[];
}

/** One penalty clause copied by the backend from the text of a cited article. */
export interface SanctionDTO {
  label: string;
  paragraph: number | null;
  text: string;
  /** When the penalty applies; empty if the source has only one penalty. */
  condition: string;
}

export interface FineCategoryDTO {
  category: string;
  maximum: string;
  text: string;
  source_label: string;
  source_evidence_id: string;
}

export interface LegalBasisDTO {
  evidence_id: string;
  article: string;
  citation_label: string;
  legal_status: string;
  sanctions: SanctionDTO[];
  fines: FineCategoryDTO[];
}

/** Verbatim statute text copied by the backend when the user asks for an article's wording. */
export interface StatuteQuoteDTO {
  evidence_id: string;
  article: string;
  citation_label: string;
  locator_label: string;
  legal_status: string;
  text: string;
}

export interface AnswerDTO {
  status: AnswerStatus;
  summary: string;
  reason: string;
  missing_facts: string[];
  sources: SourceDTO[];
  /** Missing in answers stored before chat-v11. */
  legal_basis?: LegalBasisDTO[];
  /** Present when the user asks for the wording/text of cited statute articles. */
  statute_quotes?: StatuteQuoteDTO[];
  snapshot_date: string;
  model_mode: Mode;
  model_revision: string | null;
  adapter_id: string | null;
  prompt_version: string;
  corpus_chunks_sha256: string;
  context_truncated: boolean;
  clarification_origin: ClarificationOrigin;
}

export interface TurnErrorDTO {
  code: string;
  message: string;
}

export interface TurnDTO {
  id: string;
  conversation_id: string;
  client_request_id: string;
  state: TurnState;
  mode: Mode;
  user_message_id: string | null;
  assistant_message_id: string | null;
  answer: AnswerDTO | null;
  error: TurnErrorDTO | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  progress_phase?: TurnPhase | null;
}

export interface MessageDTO {
  id: string;
  conversation_id: string;
  turn_id: string;
  sequence: number;
  role: MessageRole;
  content: string | null;
  answer: AnswerDTO | null;
  created_at: string;
  turn_state?: TurnState | null;
  turn_error_code?: string | null;
}

export interface ConversationSummaryDTO {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationListDTO {
  items: ConversationSummaryDTO[];
  next_cursor: string | null;
}

export interface ConversationDetailDTO extends ConversationSummaryDTO {
  messages: MessageDTO[];
  active_turn: TurnDTO | null;
}

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
    request_id?: string;
  };
}

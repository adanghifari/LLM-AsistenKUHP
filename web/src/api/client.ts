import type {
  ApiErrorEnvelope,
  ConversationDetailDTO,
  ConversationListDTO,
  ConversationSummaryDTO,
  HealthDTO,
  Mode,
  TurnDTO,
} from "../types/api";

export class ApiClientError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId?: string;
  readonly isNetworkError: boolean;

  constructor(
    status: number,
    code: string,
    message: string,
    requestId?: string,
    isNetworkError: boolean = false,
  ) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
    this.isNetworkError = isNetworkError;
  }
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, {
      ...init,
      headers: {
        Accept: "application/json",
        ...init?.headers,
      },
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw error;
    }
    throw new ApiClientError(
      0,
      "network_error",
      "Koneksi ke server lokal terputus. Periksa apakah backend sedang berjalan.",
      undefined,
      true,
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  let payload: unknown;
  try {
    payload = await response.json();
  } catch {
    if (!response.ok) {
      throw new ApiClientError(
        response.status,
        "http_error",
        `Permintaan gagal dengan status HTTP ${response.status}.`,
      );
    }
    throw new ApiClientError(
      response.status,
      "invalid_response",
      "Respons server tidak berformat JSON.",
    );
  }

  if (!response.ok) {
    const errObj = (payload as Partial<ApiErrorEnvelope> | null)?.error;
    throw new ApiClientError(
      response.status,
      errObj?.code ?? "http_error",
      errObj?.message ?? `Permintaan gagal dengan status HTTP ${response.status}.`,
      errObj?.request_id,
    );
  }

  return payload as T;
}

export function fetchHealth(signal?: AbortSignal): Promise<HealthDTO> {
  return requestJson<HealthDTO>("/api/v1/health", { signal });
}

export function fetchConversations(
  limit: number = 30,
  cursor?: string | null,
  signal?: AbortSignal,
): Promise<ConversationListDTO> {
  const params = new URLSearchParams({ limit: String(limit) });
  if (cursor) {
    params.set("cursor", cursor);
  }
  return requestJson<ConversationListDTO>(`/api/v1/conversations?${params.toString()}`, { signal });
}

export function createConversation(clientRequestId: string): Promise<ConversationSummaryDTO> {
  return requestJson<ConversationSummaryDTO>("/api/v1/conversations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ client_request_id: clientRequestId }),
  });
}

export function fetchConversationDetail(
  conversationId: string,
  signal?: AbortSignal,
): Promise<ConversationDetailDTO> {
  return requestJson<ConversationDetailDTO>(
    `/api/v1/conversations/${encodeURIComponent(conversationId)}`,
    { signal },
  );
}

export function deleteConversation(conversationId: string): Promise<void> {
  return requestJson<void>(`/api/v1/conversations/${encodeURIComponent(conversationId)}`, {
    method: "DELETE",
    headers: { "Content-Type": "application/json" },
  });
}

export function submitTurn(
  conversationId: string,
  clientRequestId: string,
  content: string,
  mode: Mode,
): Promise<TurnDTO> {
  return requestJson<TurnDTO>(
    `/api/v1/conversations/${encodeURIComponent(conversationId)}/turns`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        client_request_id: clientRequestId,
        content,
        mode,
      }),
    },
  );
}

export function fetchTurn(turnId: string, signal?: AbortSignal): Promise<TurnDTO> {
  return requestJson<TurnDTO>(`/api/v1/turns/${encodeURIComponent(turnId)}`, { signal });
}

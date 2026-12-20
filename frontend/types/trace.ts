export type TraceStatus = "running" | "success" | "error" | "cancelled" | string;

export interface TraceSession {
  id?: number;
  traceId: string;
  conversationId?: string | null;
  requestMessage?: string | null;
  agentType?: string | null;
  provider?: string | null;
  modelName?: string | null;
  baseUrl?: string | null;
  status?: TraceStatus | null;
  totalDurationMs?: number | null;
  errorMessage?: string | null;
  startedAt?: string | null;
  endedAt?: string | null;
}

export interface TraceLlmCall {
  id?: number;
  traceId: string;
  callId: string;
  agentName?: string | null;
  callType?: "call" | "stream" | "raw_stream" | string | null;
  provider?: string | null;
  modelName?: string | null;
  baseUrl?: string | null;
  promptJson?: string | null;
  responseText?: string | null;
  requestChars?: number | null;
  responseChars?: number | null;
  durationMs?: number | null;
  status?: TraceStatus | null;
  errorMessage?: string | null;
  startedAt?: string | null;
  endedAt?: string | null;
}

export interface TraceToolCall {
  id?: number;
  traceId: string;
  toolCallId?: string | null;
  toolName?: string | null;
  argumentsJson?: string | null;
  resultJson?: string | null;
  durationMs?: number | null;
  status?: TraceStatus | null;
  errorMessage?: string | null;
  startedAt?: string | null;
  endedAt?: string | null;
}

export interface TraceDetail {
  session: TraceSession;
  llmCalls: TraceLlmCall[];
  toolCalls: TraceToolCall[];
}

export interface TraceDisabledResponse {
  enabled: false;
  items?: TraceSession[];
}

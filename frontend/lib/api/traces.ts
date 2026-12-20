import { TraceDetail, TraceDisabledResponse, TraceSession } from "@/types/trace";

const API_BASE_URL = "/api";

async function readError(response: Response, fallback: string): Promise<string> {
  try {
    const text = await response.text();
    return text || fallback;
  } catch {
    return fallback;
  }
}

export async function getTraces(params?: {
  conversationId?: string;
  limit?: number;
}): Promise<TraceSession[] | TraceDisabledResponse> {
  const search = new URLSearchParams();
  if (params?.conversationId?.trim()) {
    search.set("conversationId", params.conversationId.trim());
  }
  if (params?.limit) {
    search.set("limit", String(params.limit));
  }

  const suffix = search.toString() ? `?${search.toString()}` : "";
  const response = await fetch(`${API_BASE_URL}/monitoring/traces${suffix}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(await readError(response, "加载 Trace 列表失败"));
  }

  return response.json();
}

export async function getTraceDetail(traceId: string): Promise<TraceDetail | TraceDisabledResponse> {
  const response = await fetch(`${API_BASE_URL}/monitoring/traces/${encodeURIComponent(traceId)}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(await readError(response, "加载 Trace 详情失败"));
  }

  return response.json();
}

export async function deleteExpiredTraces(): Promise<{ deleted: number }> {
  const response = await fetch(`${API_BASE_URL}/monitoring/traces/expired`, {
    method: "DELETE",
  });

  if (!response.ok) {
    throw new Error(await readError(response, "清理过期 Trace 失败"));
  }

  return response.json();
}

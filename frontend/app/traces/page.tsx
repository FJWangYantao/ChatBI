"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { deleteExpiredTraces, getTraceDetail, getTraces } from "@/lib/api/traces";
import { TraceDetail, TraceLlmCall, TraceSession, TraceStatus, TraceToolCall } from "@/types/trace";

type StatusFilter = "all" | "running" | "success" | "error" | "cancelled";

type TimelineItem =
  | { kind: "llm"; startedAt?: string | null; durationMs?: number | null; data: TraceLlmCall }
  | { kind: "tool"; startedAt?: string | null; durationMs?: number | null; data: TraceToolCall };

const statusLabels: Record<string, string> = {
  running: "运行中",
  success: "成功",
  error: "错误",
  cancelled: "已取消",
};

function isDisabledResponse(value: unknown): value is { enabled: false } {
  return Boolean(value && typeof value === "object" && "enabled" in value && (value as { enabled?: boolean }).enabled === false);
}

function formatDate(value?: string | null) {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString("zh-CN", { hour12: false });
}

function formatDuration(value?: number | null) {
  if (value === null || value === undefined) return "-";
  if (value < 1000) return `${value} ms`;
  return `${(value / 1000).toFixed(value < 10000 ? 2 : 1)} s`;
}

function shortText(value?: string | null, length = 96) {
  if (!value) return "-";
  const compact = value.replace(/\s+/g, " ").trim();
  return compact.length > length ? `${compact.slice(0, length)}...` : compact;
}

function statusClass(status?: TraceStatus | null) {
  switch (status) {
    case "success":
      return "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800";
    case "error":
      return "bg-red-50 text-red-700 border-red-200 dark:bg-red-950/40 dark:text-red-300 dark:border-red-800";
    case "cancelled":
      return "bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-800";
    case "running":
      return "bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-950/40 dark:text-blue-300 dark:border-blue-800";
    default:
      return "bg-gray-50 text-gray-700 border-gray-200 dark:bg-gray-900 dark:text-gray-300 dark:border-gray-700";
  }
}

function durationClass(value?: number | null) {
  if (value === null || value === undefined) return "text-gray-500 dark:text-gray-400";
  if (value >= 10000) return "text-red-600 dark:text-red-400";
  if (value >= 5000) return "text-amber-600 dark:text-amber-400";
  return "text-gray-700 dark:text-gray-300";
}

function StatusBadge({ status }: { status?: TraceStatus | null }) {
  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-xs font-medium border rounded ${statusClass(status)}`}>
      {statusLabels[String(status || "")] || status || "未知"}
    </span>
  );
}

function Metric({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="min-w-0">
      <div className="text-xs text-gray-500 dark:text-gray-400">{label}</div>
      <div className="mt-1 text-sm font-medium text-gray-900 dark:text-gray-100 truncate">{value}</div>
    </div>
  );
}

function TextBlock({ title, value }: { title: string; value?: string | null }) {
  return (
    <details className="border border-gray-200 dark:border-gray-800 rounded-md bg-white dark:bg-gray-950">
      <summary className="cursor-pointer select-none px-3 py-2 text-sm font-medium text-gray-800 dark:text-gray-100">
        {title}
        <span className="ml-2 text-xs text-gray-500 dark:text-gray-400">{value ? `${value.length} 字符` : "空"}</span>
      </summary>
      <pre className="max-h-96 overflow-auto whitespace-pre-wrap break-words border-t border-gray-200 dark:border-gray-800 p-3 text-xs leading-5 text-gray-800 dark:text-gray-200 scrollbar-thin">
        {value || ""}
      </pre>
    </details>
  );
}

function SessionOverview({ session }: { session: TraceSession }) {
  return (
    <section className="border border-gray-200 dark:border-gray-800 rounded-lg bg-white dark:bg-gray-900 p-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-gray-100">Session</h2>
            <StatusBadge status={session.status} />
          </div>
          <div className="mt-1 font-mono text-xs text-gray-500 dark:text-gray-400 break-all">{session.traceId}</div>
        </div>
        <div className={`text-sm font-semibold ${durationClass(session.totalDurationMs)}`}>
          {formatDuration(session.totalDurationMs)}
        </div>
      </div>

      <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-4">
        <Metric label="Conversation" value={session.conversationId || "-"} />
        <Metric label="Agent" value={session.agentType || "-"} />
        <Metric label="Provider" value={session.provider || "-"} />
        <Metric label="Model" value={session.modelName || "-"} />
        <Metric label="Base URL" value={session.baseUrl || "-"} />
        <Metric label="Started" value={formatDate(session.startedAt)} />
        <Metric label="Ended" value={formatDate(session.endedAt)} />
        <Metric label="Duration" value={formatDuration(session.totalDurationMs)} />
      </div>

      <div className="mt-4 space-y-3">
        <TextBlock title="用户请求" value={session.requestMessage} />
        {session.errorMessage ? <TextBlock title="错误信息" value={session.errorMessage} /> : null}
      </div>
    </section>
  );
}

function LlmCallCard({ call, index }: { call: TraceLlmCall; index: number }) {
  return (
    <article className="border border-gray-200 dark:border-gray-800 rounded-lg bg-white dark:bg-gray-900 p-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-blue-600 dark:text-blue-300">LLM #{index + 1}</span>
            <h3 className="text-sm font-semibold text-gray-900 dark:text-gray-100">{call.agentName || "unknown-agent"}</h3>
            <span className="px-2 py-0.5 rounded border border-gray-200 dark:border-gray-700 text-xs text-gray-600 dark:text-gray-300">
              {call.callType || "call"}
            </span>
            <StatusBadge status={call.status} />
          </div>
          <div className="mt-1 text-xs text-gray-500 dark:text-gray-400">
            {formatDate(call.startedAt)} · {call.modelName || "-"}
          </div>
        </div>
        <div className={`text-sm font-semibold ${durationClass(call.durationMs)}`}>{formatDuration(call.durationMs)}</div>
      </div>

      <div className="mt-3 grid grid-cols-2 md:grid-cols-4 gap-3">
        <Metric label="Provider" value={call.provider || "-"} />
        <Metric label="Request chars" value={call.requestChars ?? "-"} />
        <Metric label="Response chars" value={call.responseChars ?? "-"} />
        <Metric label="Call ID" value={call.callId || "-"} />
      </div>

      <div className="mt-4 space-y-3">
        <TextBlock title="Prompt" value={call.promptJson} />
        <TextBlock title="Response" value={call.responseText} />
        {call.errorMessage ? <TextBlock title="Error" value={call.errorMessage} /> : null}
      </div>
    </article>
  );
}

function ToolCallCard({ call, index }: { call: TraceToolCall; index: number }) {
  return (
    <article className="border border-gray-200 dark:border-gray-800 rounded-lg bg-white dark:bg-gray-900 p-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-violet-600 dark:text-violet-300">Tool #{index + 1}</span>
            <h3 className="text-sm font-semibold text-gray-900 dark:text-gray-100">{call.toolName || "unknown-tool"}</h3>
            <StatusBadge status={call.status} />
          </div>
          <div className="mt-1 font-mono text-xs text-gray-500 dark:text-gray-400 break-all">{call.toolCallId || "-"}</div>
        </div>
        <div className={`text-sm font-semibold ${durationClass(call.durationMs)}`}>{formatDuration(call.durationMs)}</div>
      </div>

      <div className="mt-4 space-y-3">
        <TextBlock title="Arguments" value={call.argumentsJson} />
        <TextBlock title="Result" value={call.resultJson} />
        {call.errorMessage ? <TextBlock title="Error" value={call.errorMessage} /> : null}
      </div>
    </article>
  );
}

function TraceListItem({
  session,
  selected,
  onSelect,
}: {
  session: TraceSession;
  selected: boolean;
  onSelect: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onSelect}
      className={`w-full text-left border rounded-lg p-3 transition-colors ${
        selected
          ? "border-blue-500 bg-blue-50 dark:bg-blue-950/30 dark:border-blue-500"
          : "border-gray-200 bg-white hover:border-gray-300 dark:bg-gray-900 dark:border-gray-800 dark:hover:border-gray-700"
      }`}
    >
      <div className="flex items-center justify-between gap-3">
        <span className="font-mono text-xs text-gray-600 dark:text-gray-300 truncate">{session.traceId}</span>
        <StatusBadge status={session.status} />
      </div>
      <div className="mt-2 text-sm font-medium text-gray-900 dark:text-gray-100 truncate">
        {session.agentType || "UNKNOWN"} · {session.modelName || "-"}
      </div>
      <div className="mt-1 text-xs text-gray-500 dark:text-gray-400 truncate">{shortText(session.requestMessage, 84)}</div>
      <div className="mt-3 flex items-center justify-between gap-3 text-xs">
        <span className="text-gray-500 dark:text-gray-400 truncate">{formatDate(session.startedAt)}</span>
        <span className={`font-semibold ${durationClass(session.totalDurationMs)}`}>{formatDuration(session.totalDurationMs)}</span>
      </div>
    </button>
  );
}

export default function TracePage() {
  const [sessions, setSessions] = useState<TraceSession[]>([]);
  const [detail, setDetail] = useState<TraceDetail | null>(null);
  const [selectedTraceId, setSelectedTraceId] = useState<string | null>(null);
  const [conversationId, setConversationId] = useState("");
  const [limit, setLimit] = useState(50);
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [enabled, setEnabled] = useState(true);
  const [cleanupMessage, setCleanupMessage] = useState<string | null>(null);

  const filteredSessions = useMemo(() => {
    if (statusFilter === "all") return sessions;
    return sessions.filter((item) => item.status === statusFilter);
  }, [sessions, statusFilter]);

  const stats = useMemo(() => {
    const total = sessions.length;
    const errors = sessions.filter((item) => item.status === "error").length;
    const running = sessions.filter((item) => item.status === "running").length;
    const slow = sessions.filter((item) => (item.totalDurationMs || 0) >= 5000).length;
    return { total, errors, running, slow };
  }, [sessions]);

  const timeline = useMemo<TimelineItem[]>(() => {
    if (!detail) return [];
    return [
      ...detail.llmCalls.map((item) => ({ kind: "llm" as const, startedAt: item.startedAt, durationMs: item.durationMs, data: item })),
      ...detail.toolCalls.map((item) => ({ kind: "tool" as const, startedAt: item.startedAt, durationMs: item.durationMs, data: item })),
    ].sort((a, b) => {
      const at = a.startedAt ? new Date(a.startedAt).getTime() : 0;
      const bt = b.startedAt ? new Date(b.startedAt).getTime() : 0;
      return at - bt;
    });
  }, [detail]);

  const loadList = useCallback(async () => {
    setLoadingList(true);
    setError(null);
    try {
      const data = await getTraces({ conversationId, limit });
      if (isDisabledResponse(data)) {
        setEnabled(false);
        setSessions([]);
        setDetail(null);
        return;
      }
      setEnabled(true);
      setSessions(data);
      if (!selectedTraceId && data.length > 0) {
        setSelectedTraceId(data[0].traceId);
      }
      if (selectedTraceId && !data.some((item) => item.traceId === selectedTraceId)) {
        setSelectedTraceId(data[0]?.traceId || null);
        setDetail(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载 Trace 列表失败");
    } finally {
      setLoadingList(false);
    }
  }, [conversationId, limit, selectedTraceId]);

  const loadDetail = useCallback(async (traceId: string) => {
    setLoadingDetail(true);
    setError(null);
    try {
      const data = await getTraceDetail(traceId);
      if (isDisabledResponse(data)) {
        setEnabled(false);
        setDetail(null);
        return;
      }
      setEnabled(true);
      setDetail(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载 Trace 详情失败");
      setDetail(null);
    } finally {
      setLoadingDetail(false);
    }
  }, []);

  useEffect(() => {
    loadList();
  }, [loadList]);

  useEffect(() => {
    if (selectedTraceId) {
      loadDetail(selectedTraceId);
    }
  }, [loadDetail, selectedTraceId]);

  const handleCleanup = async () => {
    if (!confirm("确认清理超过保留天数的 Trace 数据？")) return;
    setCleanupMessage(null);
    setError(null);
    try {
      const result = await deleteExpiredTraces();
      setCleanupMessage(`已删除 ${result.deleted} 条过期记录`);
      await loadList();
    } catch (err) {
      setError(err instanceof Error ? err.message : "清理失败");
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950">
      <header className="bg-white dark:bg-gray-900 border-b border-gray-200 dark:border-gray-800">
        <div className="max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-4 min-w-0">
              <Link
                href="/"
                className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-gray-200 text-gray-600 hover:text-gray-900 hover:bg-gray-50 dark:border-gray-800 dark:text-gray-400 dark:hover:text-gray-100 dark:hover:bg-gray-800"
                aria-label="返回首页"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7-7m0 0l7-7m-7 7h18" />
                </svg>
              </Link>
              <div className="min-w-0">
                <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">Trace 监控</h1>
                <p className="text-sm text-gray-500 dark:text-gray-400">查看聊天请求、模型调用、工具调用和耗时明细</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={loadList}
                className="inline-flex items-center gap-2 rounded-md border border-gray-200 bg-white px-3 py-2 text-sm text-gray-700 hover:bg-gray-50 dark:border-gray-800 dark:bg-gray-900 dark:text-gray-200 dark:hover:bg-gray-800"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v6h6M20 20v-6h-6M20 9A8 8 0 006.3 4.3L4 6m0 9a8 8 0 0013.7 4.7L20 18" />
                </svg>
                刷新
              </button>
              <button
                type="button"
                onClick={handleCleanup}
                className="inline-flex items-center gap-2 rounded-md border border-red-200 bg-white px-3 py-2 text-sm text-red-700 hover:bg-red-50 dark:border-red-900 dark:bg-gray-900 dark:text-red-300 dark:hover:bg-red-950/30"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.9 12.1A2 2 0 0116.1 21H7.9a2 2 0 01-2-1.9L5 7m5 4v6m4-6v6M9 7V4h6v3m-8 0h10" />
                </svg>
                清理过期
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <section className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <div className="border border-gray-200 dark:border-gray-800 rounded-lg bg-white dark:bg-gray-900 p-4">
            <div className="text-xs text-gray-500 dark:text-gray-400">当前列表</div>
            <div className="mt-1 text-2xl font-semibold text-gray-900 dark:text-gray-100">{stats.total}</div>
          </div>
          <div className="border border-gray-200 dark:border-gray-800 rounded-lg bg-white dark:bg-gray-900 p-4">
            <div className="text-xs text-gray-500 dark:text-gray-400">错误</div>
            <div className="mt-1 text-2xl font-semibold text-red-600 dark:text-red-400">{stats.errors}</div>
          </div>
          <div className="border border-gray-200 dark:border-gray-800 rounded-lg bg-white dark:bg-gray-900 p-4">
            <div className="text-xs text-gray-500 dark:text-gray-400">运行中</div>
            <div className="mt-1 text-2xl font-semibold text-blue-600 dark:text-blue-400">{stats.running}</div>
          </div>
          <div className="border border-gray-200 dark:border-gray-800 rounded-lg bg-white dark:bg-gray-900 p-4">
            <div className="text-xs text-gray-500 dark:text-gray-400">慢调用</div>
            <div className="mt-1 text-2xl font-semibold text-amber-600 dark:text-amber-400">{stats.slow}</div>
          </div>
        </section>

        <section className="mb-6 border border-gray-200 dark:border-gray-800 rounded-lg bg-white dark:bg-gray-900 p-4">
          <div className="grid grid-cols-1 md:grid-cols-[minmax(0,1fr)_120px_180px] gap-3">
            <label className="block">
              <span className="text-xs font-medium text-gray-600 dark:text-gray-300">Conversation ID</span>
              <input
                value={conversationId}
                onChange={(event) => setConversationId(event.target.value)}
                placeholder="conv_xxx"
                className="mt-1 w-full rounded-md border border-gray-200 bg-white px-3 py-2 text-sm text-gray-900 outline-none focus:border-blue-500 dark:border-gray-700 dark:bg-gray-950 dark:text-gray-100"
              />
            </label>
            <label className="block">
              <span className="text-xs font-medium text-gray-600 dark:text-gray-300">Limit</span>
              <input
                type="number"
                min={1}
                max={200}
                value={limit}
                onChange={(event) => setLimit(Math.max(1, Math.min(200, Number(event.target.value) || 50)))}
                className="mt-1 w-full rounded-md border border-gray-200 bg-white px-3 py-2 text-sm text-gray-900 outline-none focus:border-blue-500 dark:border-gray-700 dark:bg-gray-950 dark:text-gray-100"
              />
            </label>
            <label className="block">
              <span className="text-xs font-medium text-gray-600 dark:text-gray-300">状态</span>
              <select
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value as StatusFilter)}
                className="mt-1 w-full rounded-md border border-gray-200 bg-white px-3 py-2 text-sm text-gray-900 outline-none focus:border-blue-500 dark:border-gray-700 dark:bg-gray-950 dark:text-gray-100"
              >
                <option value="all">全部</option>
                <option value="success">成功</option>
                <option value="error">错误</option>
                <option value="running">运行中</option>
                <option value="cancelled">已取消</option>
              </select>
            </label>
          </div>
        </section>

        {error ? (
          <div className="mb-6 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/30 dark:text-red-300">
            {error}
          </div>
        ) : null}

        {cleanupMessage ? (
          <div className="mb-6 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950/30 dark:text-emerald-300">
            {cleanupMessage}
          </div>
        ) : null}

        {!enabled ? (
          <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-6 text-sm text-amber-800 dark:border-amber-900 dark:bg-amber-950/30 dark:text-amber-200">
            Trace 当前已禁用。请检查 `CHATBI_TRACE_ENABLED` 或 `chatbi.trace.enabled` 配置。
          </div>
        ) : (
          <div className="grid grid-cols-1 xl:grid-cols-[420px_minmax(0,1fr)] gap-6">
            <aside className="min-h-[520px]">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-sm font-semibold text-gray-900 dark:text-gray-100">Trace 列表</h2>
                <span className="text-xs text-gray-500 dark:text-gray-400">{filteredSessions.length} / {sessions.length}</span>
              </div>
              <div className="space-y-3 max-h-[calc(100vh-310px)] min-h-[520px] overflow-auto pr-1 scrollbar-thin">
                {loadingList ? (
                  <div className="rounded-lg border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-6 text-sm text-gray-500 dark:text-gray-400">
                    正在加载 Trace 列表...
                  </div>
                ) : filteredSessions.length === 0 ? (
                  <div className="rounded-lg border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-6 text-sm text-gray-500 dark:text-gray-400">
                    暂无 Trace 记录
                  </div>
                ) : (
                  filteredSessions.map((session) => (
                    <TraceListItem
                      key={session.traceId}
                      session={session}
                      selected={selectedTraceId === session.traceId}
                      onSelect={() => setSelectedTraceId(session.traceId)}
                    />
                  ))
                )}
              </div>
            </aside>

            <section className="min-w-0">
              {loadingDetail ? (
                <div className="rounded-lg border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-6 text-sm text-gray-500 dark:text-gray-400">
                  正在加载 Trace 详情...
                </div>
              ) : detail ? (
                <div className="space-y-6">
                  <SessionOverview session={detail.session} />

                  <section className="border border-gray-200 dark:border-gray-800 rounded-lg bg-white dark:bg-gray-900 p-4">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <h2 className="text-lg font-semibold text-gray-900 dark:text-gray-100">调用时间线</h2>
                      <div className="text-sm text-gray-500 dark:text-gray-400">
                        {detail.llmCalls.length} LLM · {detail.toolCalls.length} Tool
                      </div>
                    </div>
                    <div className="mt-4 space-y-3">
                      {timeline.length === 0 ? (
                        <div className="text-sm text-gray-500 dark:text-gray-400">暂无调用明细</div>
                      ) : (
                        timeline.map((item, index) => {
                          const title = item.kind === "llm"
                            ? `${item.data.agentName || "unknown-agent"} · ${item.data.callType || "call"}`
                            : item.data.toolName || "unknown-tool";
                          return (
                            <div key={`${item.kind}-${index}`} className="flex items-center gap-3 text-sm">
                              <div className={`h-2.5 w-2.5 rounded-full ${item.kind === "llm" ? "bg-blue-500" : "bg-violet-500"}`} />
                              <div className="min-w-0 flex-1 truncate text-gray-900 dark:text-gray-100">{title}</div>
                              <div className="text-xs text-gray-500 dark:text-gray-400">{formatDate(item.startedAt)}</div>
                              <div className={`w-20 text-right text-xs font-semibold ${durationClass(item.durationMs)}`}>{formatDuration(item.durationMs)}</div>
                            </div>
                          );
                        })
                      )}
                    </div>
                  </section>

                  <section>
                    <div className="mb-3 flex items-center justify-between">
                      <h2 className="text-lg font-semibold text-gray-900 dark:text-gray-100">LLM 调用</h2>
                      <span className="text-sm text-gray-500 dark:text-gray-400">{detail.llmCalls.length}</span>
                    </div>
                    <div className="space-y-4">
                      {detail.llmCalls.length === 0 ? (
                        <div className="rounded-lg border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-6 text-sm text-gray-500 dark:text-gray-400">
                          暂无 LLM 调用
                        </div>
                      ) : (
                        detail.llmCalls.map((call, index) => (
                          <LlmCallCard key={call.id ?? call.callId ?? index} call={call} index={index} />
                        ))
                      )}
                    </div>
                  </section>

                  <section>
                    <div className="mb-3 flex items-center justify-between">
                      <h2 className="text-lg font-semibold text-gray-900 dark:text-gray-100">工具调用</h2>
                      <span className="text-sm text-gray-500 dark:text-gray-400">{detail.toolCalls.length}</span>
                    </div>
                    <div className="space-y-4">
                      {detail.toolCalls.length === 0 ? (
                        <div className="rounded-lg border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-6 text-sm text-gray-500 dark:text-gray-400">
                          暂无工具调用
                        </div>
                      ) : (
                        detail.toolCalls.map((call, index) => (
                          <ToolCallCard key={call.id ?? call.toolCallId ?? index} call={call} index={index} />
                        ))
                      )}
                    </div>
                  </section>
                </div>
              ) : (
                <div className="rounded-lg border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-6 text-sm text-gray-500 dark:text-gray-400">
                  请选择一条 Trace 查看详情
                </div>
              )}
            </section>
          </div>
        )}
      </main>
    </div>
  );
}

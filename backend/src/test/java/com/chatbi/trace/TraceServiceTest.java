package com.chatbi.trace;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

class TraceServiceTest {

    @Test
    void recordLlmCallWithoutTraceContextIsNoop() {
        InMemoryTraceRepository repository = new InMemoryTraceRepository();
        TraceService service = new TraceService(repository, new TraceSanitizer(10_000), true, 7);

        TraceContext.clear();
        service.recordLlmCall("agent", "call", "prompt", "response", 12, "success", null);

        assertEquals(0, repository.llmCalls);
    }

    @Test
    void startAndFinishSessionPersistsLifecycle() {
        InMemoryTraceRepository repository = new InMemoryTraceRepository();
        TraceService service = new TraceService(repository, new TraceSanitizer(10_000), true, 7);

        try {
            TraceContext.set("trace-test");
            service.startSession("trace-test", "conv-1", "hello", "DATA_ANALYSIS", "openrouter", "model-a", "https://example.test");
            service.finishSession("trace-test", "success", 42, null);
        } finally {
            TraceContext.clear();
        }

        assertEquals(1, repository.sessionsStarted);
        assertEquals("success", repository.lastStatus);
        assertEquals(42, repository.lastDurationMs);
        assertNull(repository.lastErrorMessage);
    }

    @Test
    void errorSessionPersistsSanitizedErrorMessage() {
        InMemoryTraceRepository repository = new InMemoryTraceRepository();
        TraceService service = new TraceService(repository, new TraceSanitizer(10_000), true, 7);

        service.finishSession("trace-error", "error", 31, "Authorization: Bearer abc.def");

        assertEquals("error", repository.lastStatus);
        assertEquals(31, repository.lastDurationMs);
        assertEquals("Authorization: ***REDACTED***", repository.lastErrorMessage);
    }

    @Test
    void disabledServiceDoesNotWriteSessionOrCalls() {
        InMemoryTraceRepository repository = new InMemoryTraceRepository();
        TraceService service = new TraceService(repository, new TraceSanitizer(10_000), false, 7);

        try {
            TraceContext.set("trace-disabled");
            service.startSession("trace-disabled", "conv", "hello", "chat", null, null, null);
            service.recordLlmCall("agent", "call", "prompt", "response", 1, "success", null);
            service.recordToolCall("tool-id", "query_database", "{}", "{}", 1, "success", null);
            service.finishSession("trace-disabled", "success", 1, null);
        } finally {
            TraceContext.clear();
        }

        assertEquals(0, repository.sessionsStarted);
        assertEquals(0, repository.llmCalls);
        assertEquals(0, repository.toolCalls);
        assertNull(repository.lastStatus);
    }

    @Test
    void recordToolCallRequiresTraceContext() {
        InMemoryTraceRepository repository = new InMemoryTraceRepository();
        TraceService service = new TraceService(repository, new TraceSanitizer(10_000), true, 7);

        TraceContext.clear();
        service.recordToolCall("tool-id", "query_database", "{\"token\":\"secret\"}", "{\"rows\":1}", 8, "success", null);

        assertEquals(0, repository.toolCalls);

        try {
            TraceContext.set("trace-tool");
            service.recordToolCall("tool-id", "query_database", "{\"token\":\"secret\"}", "{\"rows\":1}", 8, "success", null);
        } finally {
            TraceContext.clear();
        }

        assertEquals(1, repository.toolCalls);
        assertEquals("{\"token\":\"***REDACTED***\"}", repository.lastToolArguments);
    }

    private static class InMemoryTraceRepository extends TraceRepository {
        int sessionsStarted;
        int llmCalls;
        int toolCalls;
        String lastStatus;
        long lastDurationMs;
        String lastErrorMessage;
        String lastToolArguments;

        InMemoryTraceRepository() {
            super(null, false, true);
        }

        @Override
        public void saveSession(TraceSessionDTO session) {
            sessionsStarted++;
        }

        @Override
        public void finishSession(String traceId, String status, Long totalDurationMs, String errorMessage) {
            lastStatus = status;
            lastDurationMs = totalDurationMs;
            lastErrorMessage = errorMessage;
        }

        @Override
        public void saveLlmCall(TraceLlmCallDTO call) {
            llmCalls++;
        }

        @Override
        public void saveToolCall(TraceToolCallDTO call) {
            toolCalls++;
            lastToolArguments = call.getArgumentsJson();
        }
    }
}

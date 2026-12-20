package com.chatbi.trace;

import org.springframework.stereotype.Service;

import java.util.function.Supplier;

@Service
public class TracedChatClientService {
    private final TraceService traceService;

    public TracedChatClientService(TraceService traceService) {
        this.traceService = traceService;
    }

    public String call(String agentName, String promptText, Supplier<String> invoker) {
        return trace("call", agentName, promptText, invoker);
    }

    public String stream(String agentName, String promptText, Supplier<String> invoker) {
        return trace("stream", agentName, promptText, invoker);
    }

    public void recordRawStream(String agentName, String promptJson, String responseText,
                                long durationMs, String status, String errorMessage) {
        traceService.recordLlmCall(agentName, "raw_stream", promptJson, responseText, durationMs, status, errorMessage);
    }

    private String trace(String callType, String agentName, String promptText, Supplier<String> invoker) {
        long start = System.currentTimeMillis();
        try {
            String response = invoker.get();
            traceService.recordLlmCall(agentName, callType, promptText, response,
                    System.currentTimeMillis() - start, "success", null);
            return response;
        } catch (RuntimeException e) {
            traceService.recordLlmCall(agentName, callType, promptText, null,
                    System.currentTimeMillis() - start, "error", e.getMessage());
            throw e;
        }
    }
}

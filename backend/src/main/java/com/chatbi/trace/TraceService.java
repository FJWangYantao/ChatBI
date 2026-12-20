package com.chatbi.trace;

import com.chatbi.context.LLMConfigContext;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
public class TraceService {
    private final TraceRepository repository;
    private final TraceSanitizer sanitizer;
    private final boolean enabled;
    private final int retentionDays;

    public TraceService(
            TraceRepository repository,
            TraceSanitizer sanitizer,
            @Value("${chatbi.trace.enabled:true}") boolean enabled,
            @Value("${chatbi.trace.retention-days:7}") int retentionDays) {
        this.repository = repository;
        this.sanitizer = sanitizer;
        this.enabled = enabled;
        this.retentionDays = retentionDays;
    }

    public boolean isEnabled() {
        return enabled;
    }

    public int getRetentionDays() {
        return retentionDays;
    }

    public void startSession(String traceId, String conversationId, String requestMessage, String agentType,
                             String provider, String modelName, String baseUrl) {
        if (!enabled || traceId == null || traceId.isBlank()) return;
        repository.saveSession(TraceSessionDTO.builder()
                .traceId(traceId)
                .conversationId(conversationId)
                .requestMessage(sanitizer.sanitize(requestMessage))
                .agentType(agentType)
                .provider(provider)
                .modelName(modelName)
                .baseUrl(baseUrl)
                .status("running")
                .startedAt(LocalDateTime.now())
                .build());
    }

    public void finishSession(String traceId, String status, long totalDurationMs, String errorMessage) {
        if (!enabled || traceId == null || traceId.isBlank()) return;
        repository.finishSession(traceId, status, totalDurationMs, sanitizer.sanitize(errorMessage));
    }

    public void recordLlmCall(String agentName, String callType, String prompt, String response,
                              long durationMs, String status, String errorMessage) {
        String traceId = TraceContext.get();
        if (!enabled || traceId == null || traceId.isBlank()) return;

        LLMConfigContext.LLMConfig config = LLMConfigContext.get();
        String sanitizedPrompt = sanitizer.sanitize(prompt);
        String sanitizedResponse = sanitizer.sanitize(response);
        repository.saveLlmCall(TraceLlmCallDTO.builder()
                .traceId(traceId)
                .callId("llm_" + UUID.randomUUID().toString().replace("-", "").substring(0, 12))
                .agentName(agentName)
                .callType(callType)
                .provider(config != null ? config.getProvider() : null)
                .modelName(config != null ? config.getModelName() : null)
                .baseUrl(config != null ? config.getBaseUrl() : null)
                .promptJson(sanitizedPrompt)
                .responseText(sanitizedResponse)
                .requestChars(prompt != null ? prompt.length() : 0)
                .responseChars(response != null ? response.length() : 0)
                .durationMs(durationMs)
                .status(status)
                .errorMessage(sanitizer.sanitize(errorMessage))
                .startedAt(LocalDateTime.now().minusNanos(durationMs * 1_000_000L))
                .endedAt(LocalDateTime.now())
                .build());
    }

    public void recordToolCall(String toolCallId, String toolName, String argumentsJson, String resultJson,
                               long durationMs, String status, String errorMessage) {
        String traceId = TraceContext.get();
        if (!enabled || traceId == null || traceId.isBlank()) return;

        repository.saveToolCall(TraceToolCallDTO.builder()
                .traceId(traceId)
                .toolCallId(toolCallId)
                .toolName(toolName)
                .argumentsJson(sanitizer.sanitize(argumentsJson))
                .resultJson(sanitizer.sanitize(resultJson))
                .durationMs(durationMs)
                .status(status)
                .errorMessage(sanitizer.sanitize(errorMessage))
                .startedAt(LocalDateTime.now().minusNanos(durationMs * 1_000_000L))
                .endedAt(LocalDateTime.now())
                .build());
    }

    public List<TraceSessionDTO> findSessions(String conversationId, int limit) {
        if (!enabled) return List.of();
        return repository.findSessions(conversationId, limit);
    }

    public Optional<TraceDetailDTO> findDetail(String traceId) {
        if (!enabled) return Optional.empty();
        return repository.findSession(traceId).map(session -> TraceDetailDTO.builder()
                .session(session)
                .llmCalls(repository.findLlmCalls(traceId))
                .toolCalls(repository.findToolCalls(traceId))
                .build());
    }

    public int deleteExpired() {
        if (!enabled) return 0;
        return repository.deleteExpired(retentionDays);
    }
}

package com.chatbi.trace;

import java.time.LocalDateTime;

public class TraceSessionDTO {
    private Long id;
    private String traceId;
    private String conversationId;
    private String requestMessage;
    private String agentType;
    private String provider;
    private String modelName;
    private String baseUrl;
    private String status;
    private Long totalDurationMs;
    private String errorMessage;
    private LocalDateTime startedAt;
    private LocalDateTime endedAt;

    public static Builder builder() {
        return new Builder();
    }

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public String getTraceId() { return traceId; }
    public void setTraceId(String traceId) { this.traceId = traceId; }
    public String getConversationId() { return conversationId; }
    public void setConversationId(String conversationId) { this.conversationId = conversationId; }
    public String getRequestMessage() { return requestMessage; }
    public void setRequestMessage(String requestMessage) { this.requestMessage = requestMessage; }
    public String getAgentType() { return agentType; }
    public void setAgentType(String agentType) { this.agentType = agentType; }
    public String getProvider() { return provider; }
    public void setProvider(String provider) { this.provider = provider; }
    public String getModelName() { return modelName; }
    public void setModelName(String modelName) { this.modelName = modelName; }
    public String getBaseUrl() { return baseUrl; }
    public void setBaseUrl(String baseUrl) { this.baseUrl = baseUrl; }
    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }
    public Long getTotalDurationMs() { return totalDurationMs; }
    public void setTotalDurationMs(Long totalDurationMs) { this.totalDurationMs = totalDurationMs; }
    public String getErrorMessage() { return errorMessage; }
    public void setErrorMessage(String errorMessage) { this.errorMessage = errorMessage; }
    public LocalDateTime getStartedAt() { return startedAt; }
    public void setStartedAt(LocalDateTime startedAt) { this.startedAt = startedAt; }
    public LocalDateTime getEndedAt() { return endedAt; }
    public void setEndedAt(LocalDateTime endedAt) { this.endedAt = endedAt; }

    public static class Builder {
        private final TraceSessionDTO value = new TraceSessionDTO();
        public Builder id(Long id) { value.setId(id); return this; }
        public Builder traceId(String traceId) { value.setTraceId(traceId); return this; }
        public Builder conversationId(String conversationId) { value.setConversationId(conversationId); return this; }
        public Builder requestMessage(String requestMessage) { value.setRequestMessage(requestMessage); return this; }
        public Builder agentType(String agentType) { value.setAgentType(agentType); return this; }
        public Builder provider(String provider) { value.setProvider(provider); return this; }
        public Builder modelName(String modelName) { value.setModelName(modelName); return this; }
        public Builder baseUrl(String baseUrl) { value.setBaseUrl(baseUrl); return this; }
        public Builder status(String status) { value.setStatus(status); return this; }
        public Builder totalDurationMs(Long totalDurationMs) { value.setTotalDurationMs(totalDurationMs); return this; }
        public Builder errorMessage(String errorMessage) { value.setErrorMessage(errorMessage); return this; }
        public Builder startedAt(LocalDateTime startedAt) { value.setStartedAt(startedAt); return this; }
        public Builder endedAt(LocalDateTime endedAt) { value.setEndedAt(endedAt); return this; }
        public TraceSessionDTO build() { return value; }
    }
}

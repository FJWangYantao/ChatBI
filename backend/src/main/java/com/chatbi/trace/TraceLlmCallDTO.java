package com.chatbi.trace;

import java.time.LocalDateTime;

public class TraceLlmCallDTO {
    private Long id;
    private String traceId;
    private String callId;
    private String agentName;
    private String callType;
    private String provider;
    private String modelName;
    private String baseUrl;
    private String promptJson;
    private String responseText;
    private Integer requestChars;
    private Integer responseChars;
    private Long durationMs;
    private String status;
    private String errorMessage;
    private LocalDateTime startedAt;
    private LocalDateTime endedAt;

    public static Builder builder() { return new Builder(); }
    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public String getTraceId() { return traceId; }
    public void setTraceId(String traceId) { this.traceId = traceId; }
    public String getCallId() { return callId; }
    public void setCallId(String callId) { this.callId = callId; }
    public String getAgentName() { return agentName; }
    public void setAgentName(String agentName) { this.agentName = agentName; }
    public String getCallType() { return callType; }
    public void setCallType(String callType) { this.callType = callType; }
    public String getProvider() { return provider; }
    public void setProvider(String provider) { this.provider = provider; }
    public String getModelName() { return modelName; }
    public void setModelName(String modelName) { this.modelName = modelName; }
    public String getBaseUrl() { return baseUrl; }
    public void setBaseUrl(String baseUrl) { this.baseUrl = baseUrl; }
    public String getPromptJson() { return promptJson; }
    public void setPromptJson(String promptJson) { this.promptJson = promptJson; }
    public String getResponseText() { return responseText; }
    public void setResponseText(String responseText) { this.responseText = responseText; }
    public Integer getRequestChars() { return requestChars; }
    public void setRequestChars(Integer requestChars) { this.requestChars = requestChars; }
    public Integer getResponseChars() { return responseChars; }
    public void setResponseChars(Integer responseChars) { this.responseChars = responseChars; }
    public Long getDurationMs() { return durationMs; }
    public void setDurationMs(Long durationMs) { this.durationMs = durationMs; }
    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }
    public String getErrorMessage() { return errorMessage; }
    public void setErrorMessage(String errorMessage) { this.errorMessage = errorMessage; }
    public LocalDateTime getStartedAt() { return startedAt; }
    public void setStartedAt(LocalDateTime startedAt) { this.startedAt = startedAt; }
    public LocalDateTime getEndedAt() { return endedAt; }
    public void setEndedAt(LocalDateTime endedAt) { this.endedAt = endedAt; }

    public static class Builder {
        private final TraceLlmCallDTO value = new TraceLlmCallDTO();
        public Builder id(Long id) { value.setId(id); return this; }
        public Builder traceId(String traceId) { value.setTraceId(traceId); return this; }
        public Builder callId(String callId) { value.setCallId(callId); return this; }
        public Builder agentName(String agentName) { value.setAgentName(agentName); return this; }
        public Builder callType(String callType) { value.setCallType(callType); return this; }
        public Builder provider(String provider) { value.setProvider(provider); return this; }
        public Builder modelName(String modelName) { value.setModelName(modelName); return this; }
        public Builder baseUrl(String baseUrl) { value.setBaseUrl(baseUrl); return this; }
        public Builder promptJson(String promptJson) { value.setPromptJson(promptJson); return this; }
        public Builder responseText(String responseText) { value.setResponseText(responseText); return this; }
        public Builder requestChars(Integer requestChars) { value.setRequestChars(requestChars); return this; }
        public Builder responseChars(Integer responseChars) { value.setResponseChars(responseChars); return this; }
        public Builder durationMs(Long durationMs) { value.setDurationMs(durationMs); return this; }
        public Builder status(String status) { value.setStatus(status); return this; }
        public Builder errorMessage(String errorMessage) { value.setErrorMessage(errorMessage); return this; }
        public Builder startedAt(LocalDateTime startedAt) { value.setStartedAt(startedAt); return this; }
        public Builder endedAt(LocalDateTime endedAt) { value.setEndedAt(endedAt); return this; }
        public TraceLlmCallDTO build() { return value; }
    }
}

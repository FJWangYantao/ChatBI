package com.chatbi.trace;

import java.time.LocalDateTime;

public class TraceToolCallDTO {
    private Long id;
    private String traceId;
    private String toolCallId;
    private String toolName;
    private String argumentsJson;
    private String resultJson;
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
    public String getToolCallId() { return toolCallId; }
    public void setToolCallId(String toolCallId) { this.toolCallId = toolCallId; }
    public String getToolName() { return toolName; }
    public void setToolName(String toolName) { this.toolName = toolName; }
    public String getArgumentsJson() { return argumentsJson; }
    public void setArgumentsJson(String argumentsJson) { this.argumentsJson = argumentsJson; }
    public String getResultJson() { return resultJson; }
    public void setResultJson(String resultJson) { this.resultJson = resultJson; }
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
        private final TraceToolCallDTO value = new TraceToolCallDTO();
        public Builder id(Long id) { value.setId(id); return this; }
        public Builder traceId(String traceId) { value.setTraceId(traceId); return this; }
        public Builder toolCallId(String toolCallId) { value.setToolCallId(toolCallId); return this; }
        public Builder toolName(String toolName) { value.setToolName(toolName); return this; }
        public Builder argumentsJson(String argumentsJson) { value.setArgumentsJson(argumentsJson); return this; }
        public Builder resultJson(String resultJson) { value.setResultJson(resultJson); return this; }
        public Builder durationMs(Long durationMs) { value.setDurationMs(durationMs); return this; }
        public Builder status(String status) { value.setStatus(status); return this; }
        public Builder errorMessage(String errorMessage) { value.setErrorMessage(errorMessage); return this; }
        public Builder startedAt(LocalDateTime startedAt) { value.setStartedAt(startedAt); return this; }
        public Builder endedAt(LocalDateTime endedAt) { value.setEndedAt(endedAt); return this; }
        public TraceToolCallDTO build() { return value; }
    }
}

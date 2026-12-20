package com.chatbi.trace;

import java.util.List;

public class TraceDetailDTO {
    private TraceSessionDTO session;
    private List<TraceLlmCallDTO> llmCalls;
    private List<TraceToolCallDTO> toolCalls;

    public static Builder builder() { return new Builder(); }
    public TraceSessionDTO getSession() { return session; }
    public void setSession(TraceSessionDTO session) { this.session = session; }
    public List<TraceLlmCallDTO> getLlmCalls() { return llmCalls; }
    public void setLlmCalls(List<TraceLlmCallDTO> llmCalls) { this.llmCalls = llmCalls; }
    public List<TraceToolCallDTO> getToolCalls() { return toolCalls; }
    public void setToolCalls(List<TraceToolCallDTO> toolCalls) { this.toolCalls = toolCalls; }

    public static class Builder {
        private final TraceDetailDTO value = new TraceDetailDTO();
        public Builder session(TraceSessionDTO session) { value.setSession(session); return this; }
        public Builder llmCalls(List<TraceLlmCallDTO> llmCalls) { value.setLlmCalls(llmCalls); return this; }
        public Builder toolCalls(List<TraceToolCallDTO> toolCalls) { value.setToolCalls(toolCalls); return this; }
        public TraceDetailDTO build() { return value; }
    }
}

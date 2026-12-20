package com.chatbi.trace;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.stereotype.Repository;

import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

@Repository
public class TraceRepository {
    private final JdbcTemplate jdbcTemplate;
    private final boolean enabled;

    @Autowired
    public TraceRepository(
            @Qualifier("conversationJdbcTemplate") JdbcTemplate jdbcTemplate,
            @Value("${chatbi.trace.enabled:true}") boolean enabled) {
        this.jdbcTemplate = jdbcTemplate;
        this.enabled = enabled;
        initTables();
    }

    protected TraceRepository(JdbcTemplate jdbcTemplate, boolean enabled, boolean skipInit) {
        this.jdbcTemplate = jdbcTemplate;
        this.enabled = enabled;
        if (!skipInit) {
            initTables();
        }
    }

    private void initTables() {
        if (!enabled || jdbcTemplate == null) {
            return;
        }
        jdbcTemplate.execute("""
            CREATE TABLE IF NOT EXISTS trace_sessions (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                trace_id VARCHAR(64) NOT NULL UNIQUE,
                conversation_id VARCHAR(100),
                request_message TEXT,
                agent_type VARCHAR(50),
                provider VARCHAR(50),
                model_name VARCHAR(200),
                base_url VARCHAR(500),
                status VARCHAR(30),
                total_duration_ms BIGINT,
                error_message TEXT,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                ended_at TIMESTAMP NULL,
                INDEX idx_conversation_started (conversation_id, started_at),
                INDEX idx_started_at (started_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Trace sessions'
            """);
        jdbcTemplate.execute("""
            CREATE TABLE IF NOT EXISTS trace_llm_calls (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                trace_id VARCHAR(64) NOT NULL,
                call_id VARCHAR(64) NOT NULL,
                agent_name VARCHAR(80),
                call_type VARCHAR(30),
                provider VARCHAR(50),
                model_name VARCHAR(200),
                base_url VARCHAR(500),
                prompt_json LONGTEXT,
                response_text LONGTEXT,
                request_chars INT,
                response_chars INT,
                duration_ms BIGINT,
                status VARCHAR(30),
                error_message TEXT,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                ended_at TIMESTAMP NULL,
                INDEX idx_trace_started (trace_id, started_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Trace LLM calls'
            """);
        jdbcTemplate.execute("""
            CREATE TABLE IF NOT EXISTS trace_tool_calls (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                trace_id VARCHAR(64) NOT NULL,
                tool_call_id VARCHAR(100),
                tool_name VARCHAR(100),
                arguments_json LONGTEXT,
                result_json LONGTEXT,
                duration_ms BIGINT,
                status VARCHAR(30),
                error_message TEXT,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                ended_at TIMESTAMP NULL,
                INDEX idx_trace_started (trace_id, started_at),
                INDEX idx_tool_started (tool_name, started_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Trace tool calls'
            """);
    }

    public void saveSession(TraceSessionDTO session) {
        if (!enabled || jdbcTemplate == null) return;
        jdbcTemplate.update("""
            INSERT INTO trace_sessions
            (trace_id, conversation_id, request_message, agent_type, provider, model_name, base_url, status, total_duration_ms, error_message, started_at, ended_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON DUPLICATE KEY UPDATE
              conversation_id = VALUES(conversation_id),
              request_message = VALUES(request_message),
              agent_type = VALUES(agent_type),
              provider = VALUES(provider),
              model_name = VALUES(model_name),
              base_url = VALUES(base_url),
              status = VALUES(status)
            """,
                session.getTraceId(), session.getConversationId(), session.getRequestMessage(),
                session.getAgentType(), session.getProvider(), session.getModelName(), session.getBaseUrl(),
                session.getStatus(), session.getTotalDurationMs(), session.getErrorMessage(),
                toTimestamp(session.getStartedAt()), toTimestamp(session.getEndedAt()));
    }

    public void finishSession(String traceId, String status, Long totalDurationMs, String errorMessage) {
        if (!enabled || jdbcTemplate == null) return;
        jdbcTemplate.update("""
            UPDATE trace_sessions
            SET status = ?, total_duration_ms = ?, error_message = ?, ended_at = CURRENT_TIMESTAMP
            WHERE trace_id = ?
            """, status, totalDurationMs, errorMessage, traceId);
    }

    public void saveLlmCall(TraceLlmCallDTO call) {
        if (!enabled || jdbcTemplate == null) return;
        jdbcTemplate.update("""
            INSERT INTO trace_llm_calls
            (trace_id, call_id, agent_name, call_type, provider, model_name, base_url, prompt_json, response_text, request_chars, response_chars, duration_ms, status, error_message, started_at, ended_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                call.getTraceId(), call.getCallId(), call.getAgentName(), call.getCallType(),
                call.getProvider(), call.getModelName(), call.getBaseUrl(), call.getPromptJson(),
                call.getResponseText(), call.getRequestChars(), call.getResponseChars(), call.getDurationMs(),
                call.getStatus(), call.getErrorMessage(), toTimestamp(call.getStartedAt()), toTimestamp(call.getEndedAt()));
    }

    public void saveToolCall(TraceToolCallDTO call) {
        if (!enabled || jdbcTemplate == null) return;
        jdbcTemplate.update("""
            INSERT INTO trace_tool_calls
            (trace_id, tool_call_id, tool_name, arguments_json, result_json, duration_ms, status, error_message, started_at, ended_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                call.getTraceId(), call.getToolCallId(), call.getToolName(), call.getArgumentsJson(),
                call.getResultJson(), call.getDurationMs(), call.getStatus(), call.getErrorMessage(),
                toTimestamp(call.getStartedAt()), toTimestamp(call.getEndedAt()));
    }

    public List<TraceSessionDTO> findSessions(String conversationId, int limit) {
        if (!enabled || jdbcTemplate == null) return List.of();
        int safeLimit = Math.max(1, Math.min(limit, 200));
        if (conversationId == null || conversationId.isBlank()) {
            return jdbcTemplate.query("SELECT * FROM trace_sessions ORDER BY started_at DESC LIMIT ?",
                    sessionMapper, safeLimit);
        }
        return jdbcTemplate.query("SELECT * FROM trace_sessions WHERE conversation_id = ? ORDER BY started_at DESC LIMIT ?",
                sessionMapper, conversationId, safeLimit);
    }

    public Optional<TraceSessionDTO> findSession(String traceId) {
        if (!enabled || jdbcTemplate == null) return Optional.empty();
        List<TraceSessionDTO> rows = jdbcTemplate.query("SELECT * FROM trace_sessions WHERE trace_id = ?",
                sessionMapper, traceId);
        return rows.isEmpty() ? Optional.empty() : Optional.of(rows.get(0));
    }

    public List<TraceLlmCallDTO> findLlmCalls(String traceId) {
        if (!enabled || jdbcTemplate == null) return List.of();
        return jdbcTemplate.query("SELECT * FROM trace_llm_calls WHERE trace_id = ? ORDER BY started_at ASC, id ASC",
                llmMapper, traceId);
    }

    public List<TraceToolCallDTO> findToolCalls(String traceId) {
        if (!enabled || jdbcTemplate == null) return List.of();
        return jdbcTemplate.query("SELECT * FROM trace_tool_calls WHERE trace_id = ? ORDER BY started_at ASC, id ASC",
                toolMapper, traceId);
    }

    public int deleteExpired(int retentionDays) {
        if (!enabled || jdbcTemplate == null) return 0;
        int safeDays = Math.max(1, retentionDays);
        Integer callDeleted = jdbcTemplate.update(
                "DELETE FROM trace_llm_calls WHERE trace_id IN (SELECT trace_id FROM trace_sessions WHERE started_at < DATE_SUB(NOW(), INTERVAL ? DAY))",
                safeDays);
        Integer toolDeleted = jdbcTemplate.update(
                "DELETE FROM trace_tool_calls WHERE trace_id IN (SELECT trace_id FROM trace_sessions WHERE started_at < DATE_SUB(NOW(), INTERVAL ? DAY))",
                safeDays);
        Integer sessionDeleted = jdbcTemplate.update(
                "DELETE FROM trace_sessions WHERE started_at < DATE_SUB(NOW(), INTERVAL ? DAY)",
                safeDays);
        return callDeleted + toolDeleted + sessionDeleted;
    }

    private final RowMapper<TraceSessionDTO> sessionMapper = (rs, rowNum) -> TraceSessionDTO.builder()
            .id(rs.getLong("id"))
            .traceId(rs.getString("trace_id"))
            .conversationId(rs.getString("conversation_id"))
            .requestMessage(rs.getString("request_message"))
            .agentType(rs.getString("agent_type"))
            .provider(rs.getString("provider"))
            .modelName(rs.getString("model_name"))
            .baseUrl(rs.getString("base_url"))
            .status(rs.getString("status"))
            .totalDurationMs((Long) rs.getObject("total_duration_ms"))
            .errorMessage(rs.getString("error_message"))
            .startedAt(toLocalDateTime(rs.getTimestamp("started_at")))
            .endedAt(toLocalDateTime(rs.getTimestamp("ended_at")))
            .build();

    private final RowMapper<TraceLlmCallDTO> llmMapper = (rs, rowNum) -> TraceLlmCallDTO.builder()
            .id(rs.getLong("id"))
            .traceId(rs.getString("trace_id"))
            .callId(rs.getString("call_id"))
            .agentName(rs.getString("agent_name"))
            .callType(rs.getString("call_type"))
            .provider(rs.getString("provider"))
            .modelName(rs.getString("model_name"))
            .baseUrl(rs.getString("base_url"))
            .promptJson(rs.getString("prompt_json"))
            .responseText(rs.getString("response_text"))
            .requestChars((Integer) rs.getObject("request_chars"))
            .responseChars((Integer) rs.getObject("response_chars"))
            .durationMs((Long) rs.getObject("duration_ms"))
            .status(rs.getString("status"))
            .errorMessage(rs.getString("error_message"))
            .startedAt(toLocalDateTime(rs.getTimestamp("started_at")))
            .endedAt(toLocalDateTime(rs.getTimestamp("ended_at")))
            .build();

    private final RowMapper<TraceToolCallDTO> toolMapper = (rs, rowNum) -> TraceToolCallDTO.builder()
            .id(rs.getLong("id"))
            .traceId(rs.getString("trace_id"))
            .toolCallId(rs.getString("tool_call_id"))
            .toolName(rs.getString("tool_name"))
            .argumentsJson(rs.getString("arguments_json"))
            .resultJson(rs.getString("result_json"))
            .durationMs((Long) rs.getObject("duration_ms"))
            .status(rs.getString("status"))
            .errorMessage(rs.getString("error_message"))
            .startedAt(toLocalDateTime(rs.getTimestamp("started_at")))
            .endedAt(toLocalDateTime(rs.getTimestamp("ended_at")))
            .build();

    private static Timestamp toTimestamp(LocalDateTime value) {
        return value == null ? null : Timestamp.valueOf(value);
    }

    private static LocalDateTime toLocalDateTime(Timestamp value) {
        return value == null ? null : value.toLocalDateTime();
    }
}

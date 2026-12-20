package com.chatbi.service.planning.tool;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.Arrays;
import java.util.stream.Collectors;

/**
 * 工具响应瘦身器（论文对齐）。
 *
 * <p>对应论文第六章（七）工具注册与执行实现中的描述：
 * 在工具执行过程中，PlanningToolRuntime 从注册表中查找工具定义并调用回调函数执行操作。
 * <b>执行结果通过 PlanningToolResponseReducer 裁剪冗余数据后生成面向模型的结果摘要，
 * 控制回传给模型的上下文长度。</b>
 *
 * <p>针对不同工具类型实施差异化裁剪：
 * <ul>
 *   <li>{@code execute_code}：去掉 images 的 base64 数据（已通过 SSE 发送到前端）、截断超长 stdout</li>
 *   <li>{@code query_database}：data_preview 缩减到 10 行</li>
 *   <li>{@code dispatch_parallel_tasks}：子任务结果去 code / 截断大块 result</li>
 * </ul>
 *
 * <p>与 {@code PlanningAgent.slimToolResponse} 等价实现，作为论文对齐的独立组件可独立复用。
 */
@Slf4j
@Component
public class PlanningToolResponseReducer {

    private static final int STDOUT_MAX = 2000;
    private static final int PREVIEW_MAX_LINES = 12;
    private static final int SUBTASK_RESULT_MAX = 500;
    private static final int ERROR_MAX = 200;

    private final ObjectMapper objectMapper = new ObjectMapper();

    /**
     * 按工具类型裁剪工具执行结果。
     *
     * @param toolName 工具名
     * @param toolResult 原始执行结果 JSON
     * @return 裁剪后的 JSON；异常时返回原文保底
     */
    public String reduce(String toolName, String toolResult) {
        if (toolResult == null || toolResult.isBlank()) {
            return toolResult;
        }
        try {
            JsonNode node = objectMapper.readTree(toolResult);
            if (!(node instanceof ObjectNode obj)) {
                return toolResult;
            }

            if ("execute_code".equals(toolName)) {
                reduceExecuteCode(obj);
            } else if ("query_database".equals(toolName)) {
                reduceQueryDatabase(obj);
            } else if ("dispatch_parallel_tasks".equals(toolName)) {
                reduceDispatchParallelTasks(obj);
            }

            return objectMapper.writeValueAsString(obj);
        } catch (Exception e) {
            log.debug("[PlanningToolResponseReducer] 瘦身失败，返回原文: {}", e.getMessage());
            return toolResult;
        }
    }

    private void reduceExecuteCode(ObjectNode obj) {
        if (obj.has("images")) {
            JsonNode images = obj.get("images");
            if (images.isArray() && !images.isEmpty()) {
                obj.put("images", "[已发送到前端，共" + images.size() + "张图]");
            }
        }
        if (obj.has("stdout")) {
            String stdout = obj.get("stdout").asText();
            if (stdout.length() > STDOUT_MAX) {
                obj.put("stdout", stdout.substring(0, STDOUT_MAX)
                        + "\n...[截断，原始长度" + stdout.length() + "字符]");
            }
        }
    }

    private void reduceQueryDatabase(ObjectNode obj) {
        if (obj.has("data_preview")) {
            String preview = obj.get("data_preview").asText();
            String[] lines = preview.split("\n");
            if (lines.length > PREVIEW_MAX_LINES) {
                String trimmed = Arrays.stream(lines, 0, PREVIEW_MAX_LINES)
                        .collect(Collectors.joining("\n"))
                        + "\n...[共" + (lines.length - 2) + "行，已截断]";
                obj.put("data_preview", trimmed);
            }
        }
    }

    private void reduceDispatchParallelTasks(ObjectNode obj) {
        if (!obj.has("results") || !obj.get("results").isArray()) {
            return;
        }
        ArrayNode slim = objectMapper.createArrayNode();
        for (JsonNode item : (ArrayNode) obj.get("results")) {
            ObjectNode s = objectMapper.createObjectNode();
            s.put("title", item.has("title") ? item.get("title").asText() : "子任务");
            s.put("success", item.has("success") && item.get("success").asBoolean());
            if (item.has("error") && !item.get("error").isNull()) {
                String err = item.get("error").asText();
                s.put("error", err.length() > ERROR_MAX ? err.substring(0, ERROR_MAX) + "..." : err);
            }
            if (item.has("result")) {
                String r = item.get("result").asText();
                s.put("result", r.length() > SUBTASK_RESULT_MAX
                        ? r.substring(0, SUBTASK_RESULT_MAX) + "...[已截断]"
                        : r);
            }
            slim.add(s);
        }
        obj.set("results", slim);
    }
}

package com.chatbi.service.planning.tool;

import com.chatbi.trace.TraceService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.chat.messages.AssistantMessage;
import org.springframework.ai.model.function.FunctionCallback;
import org.springframework.stereotype.Component;

/**
 * 规划工具执行运行时（论文对齐）。
 *
 * <p>对应论文第六章（七）描述：
 * 在工具执行过程中，PlanningToolRuntime 从注册表中查找工具定义并调用回调函数执行操作。
 * 若工具执行异常，运行时将错误信息封装为标准格式返回，使模型能够据此决定是否重试或调整策略。
 *
 * <p>从 {@code PlanningAgent.executeToolManually} L802-827 完整迁移，保留 trace 记录。
 */
@Slf4j
@Component
public class PlanningToolRuntime {

    private final PlanningToolRegistry registry;
    private final TraceService traceService;

    public PlanningToolRuntime(PlanningToolRegistry registry, TraceService traceService) {
        this.registry = registry;
        this.traceService = traceService;
    }

    /**
     * 执行单个工具调用。
     *
     * @param toolCall LLM 产出的工具调用（含工具名 + JSON 参数）
     * @return 工具执行结果的 JSON 字符串
     */
    public String execute(AssistantMessage.ToolCall toolCall) {
        String name = toolCall.name();
        String args = toolCall.arguments();
        log.info("[PlanningToolRuntime] 调用工具: {} with args length: {}",
                name, args != null ? args.length() : 0);

        FunctionCallback callback = registry.getTool(name);
        if (callback == null) {
            log.warn("[PlanningToolRuntime] Unknown tool: {}", name);
            return "{\"error\": \"未知工具: " + name + "\"}";
        }

        long start = System.currentTimeMillis();
        try {
            String result = callback.call(args);
            traceService.recordToolCall(toolCall.id(), name, args, result,
                    System.currentTimeMillis() - start, "success", null);
            return result;
        } catch (Exception e) {
            traceService.recordToolCall(toolCall.id(), name, args, null,
                    System.currentTimeMillis() - start, "error", e.getMessage());
            log.error("[PlanningToolRuntime] Tool {} failed: {}",
                    name, e.getMessage(), e);
            return "{\"error\": \"工具执行失败: " + e.getMessage() + "\"}";
        }
    }
}

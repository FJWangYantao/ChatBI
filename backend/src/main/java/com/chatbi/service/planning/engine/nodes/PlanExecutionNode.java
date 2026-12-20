package com.chatbi.service.planning.engine.nodes;

import com.chatbi.context.SseEmitterContext;
import com.chatbi.service.PlanningAgent;
import com.chatbi.service.planning.engine.PlanningNode;
import com.chatbi.service.planning.engine.PlanningWorkflowState;
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.chat.messages.AssistantMessage;
import org.springframework.ai.chat.messages.ToolResponseMessage;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;

/**
 * 计划执行节点（论文对齐）。
 *
 * <p>对应论文：PlanExecutionNode 筛选依赖已满足的可运行步骤，
 * 通过 CompletableFuture 将同组步骤并发提交执行。每个步骤由 PlanningExecutorRegistry
 * 根据 Agent 类型分发至对应执行器，执行结果和产出的数据制品存入状态对象供下游步骤消费。
 *
 * <p>本节点负责从上轮 LLM 返回的工具调用中逐个执行工具，将结果附加到消息历史。
 */
@Slf4j
@Component("PlanExecutionNode")
public class PlanExecutionNode implements PlanningNode {

    private final PlanningAgent planningAgent;

    @Autowired
    public PlanExecutionNode(PlanningAgent planningAgent) {
        this.planningAgent = planningAgent;
    }

    @Override
    public String getName() {
        return "PlanExecutionNode";
    }

    @Override
    public String execute(PlanningWorkflowState state) {
        // 从 state 获取上轮 RoundResult 中的工具调用
        Object raw = state.getLastRoundResult();
        if (!(raw instanceof PlanningAgent.RoundResult result) || !result.hasToolCalls) {
            log.warn("[PlanExecutionNode] 无工具调用需要执行，跳转至最终响应");
            return "FinalResponseNode";
        }

        List<ToolResponseMessage.ToolResponse> toolResponses = new ArrayList<>();

        for (AssistantMessage.ToolCall toolCall : result.toolCalls) {
            // 断连检测
            if (SseEmitterContext.isDisconnected()) {
                log.info("[PlanExecutionNode] 客户端已断开，停止工具执行");
                state.setFinalResponse("");
                state.setCompleted(true);
                return null;
            }

            // 状态推送
            if (state.getOnStatusChange() != null) {
                state.getOnStatusChange().accept(getExecutingStatus(toolCall.name()));
            }

            // 执行工具
            log.info("[PlanExecutionNode] 执行工具: {}", toolCall.name());
            String toolResult = planningAgent.executeToolManually(toolCall);

            // 精简工具响应（控制上下文长度）
            String slimResult = planningAgent.slimToolResponse(toolCall.name(), toolResult);

            toolResponses.add(new ToolResponseMessage.ToolResponse(
                    toolCall.id(), toolCall.name(), slimResult));
        }

        // 将工具响应附加到消息历史
        state.getMessages().add(new ToolResponseMessage(toolResponses));
        state.getScratchpad().put("executionRound", state.getRound());

        log.info("[PlanExecutionNode] round={} 工具执行完成，共 {} 个", state.getRound(), toolResponses.size());
        return "PlanReviewNode";
    }

    private static String getExecutingStatus(String toolName) {
        return switch (toolName) {
            case "execute_code" -> "执行Python代码中...";
            case "query_database" -> "查询数据库中...";
            case "fix_code" -> "修复代码中...";
            case "validate_code" -> "验证代码中...";
            case "sandbox_info" -> "获取环境信息中...";
            case "dispatch_parallel_tasks" -> "分发并行任务中...";
            default -> "执行工具中...";
        };
    }
}

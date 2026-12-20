package com.chatbi.service.planning.engine.nodes;

import com.chatbi.context.SseEmitterContext;
import com.chatbi.service.PlanningAgent;
import com.chatbi.service.planning.engine.PlanningNode;
import com.chatbi.service.planning.engine.PlanningWorkflowState;
import com.chatbi.service.planning.gateway.PlanningModelGateway;
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.chat.messages.AssistantMessage;
import org.springframework.ai.chat.messages.ToolResponseMessage;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 简单查询快速节点（论文对齐）。
 *
 * <p>对应论文第六章（五）描述：
 * PlanningStartNode 根据问题复杂度进行路由：简单查询直接进入 SimplePlanNode 快速生成 SQL，
 * 复杂分析则进入 EnvironmentScanNode 扫描数据环境。
 *
 * <p>简单查询只需少量 LLM 调用即可返回结果。
 * 本节点执行最多 2 轮 LLM 调用（1 轮工具调用 + 1 轮最终回复），然后直接终结。
 */
@Slf4j
@Component("SimplePlanNode")
public class SimplePlanNode implements PlanningNode {

    private final PlanningModelGateway modelGateway;
    private final PlanningAgent planningAgent;

    @Autowired
    public SimplePlanNode(PlanningModelGateway modelGateway, PlanningAgent planningAgent) {
        this.modelGateway = modelGateway;
        this.planningAgent = planningAgent;
    }

    @Override
    public String getName() {
        return "SimplePlanNode";
    }

    @Override
    public String execute(PlanningWorkflowState state) {
        log.info("[SimplePlanNode] 简单查询路径，快速处理");
        state.getScratchpad().put("simplePath", true);

        // 第 1 轮：LLM 调用
        PlanningAgent.RoundResult result = modelGateway.streamOneRound(
                state.getMessages(), state.getOptions(),
                state.getOnTextDelta(), state.getOnTagEvent(), state.getOnStatusChange());

        if (!result.hasToolCalls) {
            // 无工具调用，直接返回
            state.setFinalResponse(result.fullText);
            return "FinalResponseNode";
        }

        // 有工具调用 → 执行
        PlanningAgent.addReasoningContent(result.reasoningContent);
        Map<String, Object> metadata = new HashMap<>();
        if (result.reasoningContent != null) {
            metadata.put("reasoningContent", result.reasoningContent);
        }
        state.getMessages().add(new AssistantMessage(result.fullText, metadata, result.toolCalls));
        List<ToolResponseMessage.ToolResponse> toolResponses = new ArrayList<>();
        for (AssistantMessage.ToolCall toolCall : result.toolCalls) {
            if (SseEmitterContext.isDisconnected()) {
                state.setFinalResponse("");
                state.setCompleted(true);
                return null;
            }
            String toolResult = planningAgent.executeToolManually(toolCall);
            String slimResult = planningAgent.slimToolResponse(toolCall.name(), toolResult);
            toolResponses.add(new ToolResponseMessage.ToolResponse(toolCall.id(), toolCall.name(), slimResult));
        }
        state.getMessages().add(new ToolResponseMessage(toolResponses));

        // 第 2 轮：获取最终回复
        PlanningAgent.RoundResult result2 = modelGateway.streamOneRound(
                state.getMessages(), state.getOptions(),
                state.getOnTextDelta(), state.getOnTagEvent(), state.getOnStatusChange());

        state.setFinalResponse(result2.fullText);
        return "FinalResponseNode";
    }
}

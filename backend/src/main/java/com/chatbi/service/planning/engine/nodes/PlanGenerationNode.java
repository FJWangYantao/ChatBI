package com.chatbi.service.planning.engine.nodes;

import com.chatbi.context.SseEmitterContext;
import com.chatbi.service.PlanningAgent;
import com.chatbi.service.planning.engine.PlanningNode;
import com.chatbi.service.planning.engine.PlanningWorkflowState;
import com.chatbi.service.planning.gateway.PlanningModelGateway;
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.chat.messages.AssistantMessage;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

import java.util.HashMap;
import java.util.Map;

/**
 * 计划生成节点（论文对齐）。
 *
 * <p>对应论文：PlanGenerationNode 通过 PlanningModelGateway 调用大模型生成计划文本，
 * 依次经解析、语义校验、编译为可执行步骤序列。
 *
 * <p>本节点负责单轮 LLM 流式调用。若模型返回最终文本（无工具调用），直接进入 FinalResponseNode；
 * 若模型返回工具调用，则将 AssistantMessage 附加到消息历史后进入 PlanExecutionNode。
 */
@Slf4j
@Component("PlanGenerationNode")
public class PlanGenerationNode implements PlanningNode {

    private final PlanningModelGateway modelGateway;

    @Autowired
    public PlanGenerationNode(PlanningModelGateway modelGateway) {
        this.modelGateway = modelGateway;
    }

    @Override
    public String getName() {
        return "PlanGenerationNode";
    }

    @Override
    public String execute(PlanningWorkflowState state) {
        int round = state.getRound() + 1;
        state.setRound(round);
        log.info("[PlanGenerationNode] 进入第 {} 轮 LLM 调用", round);

        // 断连检测
        if (SseEmitterContext.isDisconnected()) {
            log.warn("[PlanGenerationNode] 客户端已断开连接，终止");
            state.setFinalResponse("");
            state.setCompleted(true);
            return null;
        }

        // 状态推送 + 轮次标记
        if (state.getOnStatusChange() != null) {
            state.getOnStatusChange().accept("思考中...");
        }
        if (state.getOnTextDelta() != null) {
            state.getOnTextDelta().accept("<!-- ROUND_" + round + " -->");
        }

        // Token 管理：必要时压缩消息历史
        PlanningAgent agent = null; // 不直接注入，通过 gateway 间接使用
        // trimMessagesIfNeeded 通过 planningAgent 暴露，但 gateway 不包含该方法
        // 因此暂时跳过此步骤，后续可通过 Gateway 暴露

        // 核心：调用 LLM 单轮流式推理
        PlanningAgent.RoundResult result = modelGateway.streamOneRound(
                state.getMessages(),
                state.getOptions(),
                state.getOnTextDelta(),
                state.getOnTagEvent(),
                state.getOnStatusChange()
        );

        state.getProducedText().append(result.fullText);

        if (!result.hasToolCalls) {
            // 无工具调用 → 最终文本回复
            log.info("[PlanGenerationNode] 第 {} 轮 LLM 返回最终回复，长度={}", round, result.fullText.length());
            state.setFinalResponse(result.fullText);
            return "FinalResponseNode";
        }

        // 有工具调用 → 附加 AssistantMessage 到消息历史，并记录 reasoning_content
        log.info("[PlanGenerationNode] 第 {} 轮 LLM 返回 {} 个工具调用", round, result.toolCalls.size());
        PlanningAgent.addReasoningContent(result.reasoningContent);
        Map<String, Object> metadata = new HashMap<>();
        if (result.reasoningContent != null) {
            metadata.put("reasoningContent", result.reasoningContent);
        }
        state.getMessages().add(new AssistantMessage(result.fullText, metadata, result.toolCalls));

        // 存储结果供 PlanExecutionNode 读取
        state.setLastRoundResult(result);
        state.getScratchpad().put("generationRound", round);

        return "PlanExecutionNode";
    }
}

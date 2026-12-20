package com.chatbi.service.planning.engine.nodes;

import com.chatbi.service.planning.engine.PlanningNode;
import com.chatbi.service.planning.engine.PlanningWorkflowState;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

/**
 * 最终响应节点（论文对齐）。
 *
 * <p>对应论文：FinalResponseNode 由大模型汇总生成最终回答，
 * 模型调用失败时通过 PlanningFallbackResponseBuilder 构建降级回答。
 *
 * <p>标记工作流完成并写入 finalResponse。若上游节点未产出内容，使用累积流式文本或兜底文案。
 */
@Slf4j
@Component("FinalResponseNode")
public class FinalResponseNode implements PlanningNode {

    @Override
    public String getName() {
        return "FinalResponseNode";
    }

    @Override
    public String execute(PlanningWorkflowState state) {
        if (state.getFinalResponse() == null || state.getFinalResponse().isEmpty()) {
            // 优先使用累积的流式文本
            if (state.getProducedText() != null && state.getProducedText().length() > 0) {
                state.setFinalResponse(state.getProducedText().toString());
            } else {
                Object produced = state.getScratchpad().get("producedText");
                if (produced instanceof String s && !s.isEmpty()) {
                    state.setFinalResponse(s);
                } else {
                    state.setFinalResponse("分析完成，但未生成有效结果。请尝试重新描述您的问题。");
                }
            }
        }
        state.setCompleted(true);
        log.info("[FinalResponseNode] 工作流结束, 最终响应长度={}",
                state.getFinalResponse().length());
        return null;
    }
}

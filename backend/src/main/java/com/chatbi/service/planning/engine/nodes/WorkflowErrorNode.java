package com.chatbi.service.planning.engine.nodes;

import com.chatbi.service.planning.engine.PlanningNode;
import com.chatbi.service.planning.engine.PlanningWorkflowState;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

/**
 * 工作流异常节点（论文对齐）。
 *
 * <p>对应论文：WorkflowErrorNode 处理各类异常，将错误信息格式化后返回用户。
 * 是三层防护机制的最终收敛点——断连、守卫计数器超限、Token 超限等异常都会路由至此。
 *
 * <p>输出用户友好的降级文案，标记工作流完成（防止 Engine 继续循环）。
 */
@Slf4j
@Component("WorkflowErrorNode")
public class WorkflowErrorNode implements PlanningNode {

    private static final String FALLBACK_MESSAGE =
            "分析过程遇到异常。请尝试：\n1. 简化您的问题\n2. 将复杂问题拆分为多个小问题分别提问";

    @Override
    public String getName() {
        return "WorkflowErrorNode";
    }

    @Override
    public String execute(PlanningWorkflowState state) {
        Object err = state.getScratchpad().get("lastError");
        if (err instanceof Throwable t) {
            log.warn("[WorkflowErrorNode] 输出降级文案, 最近异常: {}", t.getMessage());
        } else {
            log.warn("[WorkflowErrorNode] 输出降级文案");
        }
        if (state.getFinalResponse() == null || state.getFinalResponse().isEmpty()) {
            state.setFinalResponse(FALLBACK_MESSAGE);
        }
        state.setCompleted(true);
        return null;
    }
}

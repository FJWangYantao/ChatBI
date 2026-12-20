package com.chatbi.service.planning.engine.nodes;

import com.chatbi.service.planning.engine.PlanningNode;
import com.chatbi.service.planning.engine.PlanningWorkflowState;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

/**
 * 重规划节点（论文对齐）。
 *
 * <p>对应论文：ReplanNode 在上限内回到 PlanGenerationNode 发起下一轮规划。
 *
 * <p>记录重规划次数到 scratchpad 并清除 needsReplan 标记，避免 PlanReviewNode 再次误触发。
 */
@Slf4j
@Component("ReplanNode")
public class ReplanNode implements PlanningNode {

    @Override
    public String getName() {
        return "ReplanNode";
    }

    @Override
    public String execute(PlanningWorkflowState state) {
        int replanCount = (int) state.getScratchpad().getOrDefault("replanCount", 0) + 1;
        state.getScratchpad().put("replanCount", replanCount);
        state.getScratchpad().remove("needsReplan");
        log.debug("[ReplanNode] 第 {} 次重规划，回到 PlanGenerationNode", replanCount);
        return "PlanGenerationNode";
    }
}

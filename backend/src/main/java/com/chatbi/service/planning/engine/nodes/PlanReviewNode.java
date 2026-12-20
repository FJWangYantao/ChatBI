package com.chatbi.service.planning.engine.nodes;

import com.chatbi.service.planning.engine.PlanningNode;
import com.chatbi.service.planning.engine.PlanningWorkflowState;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

/**
 * 计划审查节点（论文对齐）。
 *
 * <p>对应论文：PlanReviewNode 在每批次步骤执行后进行审查：
 * 失败且建议重规划的步骤触发 ReplanNode（上限 2 次），全部完成则进入 FinalResponseNode。
 *
 * <p>审查规则：
 * <ul>
 *   <li>若轮次超过 maxRounds，跳至 FinalResponseNode（由兜底文案收尾）；</li>
 *   <li>若标记为需要重规划且未超限，跳至 ReplanNode；</li>
 *   <li>否则继续下一轮 LLM 调用（回到 PlanGenerationNode），实现多轮工具调用循环。</li>
 * </ul>
 */
@Slf4j
@Component("PlanReviewNode")
public class PlanReviewNode implements PlanningNode {

    /** 重规划次数上限，对应论文"上限 2 次" */
    private static final int REPLAN_LIMIT = 2;

    @Override
    public String getName() {
        return "PlanReviewNode";
    }

    @Override
    public String execute(PlanningWorkflowState state) {
        int round = state.getRound();
        if (round >= state.getMaxRounds()) {
            log.info("[PlanReviewNode] 轮次达到上限 ({}/{}), 进入最终响应",
                    round, state.getMaxRounds());
            return "FinalResponseNode";
        }

        int replanCount = (int) state.getScratchpad().getOrDefault("replanCount", 0);
        boolean needsReplan = Boolean.TRUE.equals(state.getScratchpad().get("needsReplan"));

        if (needsReplan && replanCount < REPLAN_LIMIT) {
            log.info("[PlanReviewNode] 触发重规划 ({}/{})", replanCount + 1, REPLAN_LIMIT);
            return "ReplanNode";
        }

        // 默认：继续下一轮 LLM 调用（模型决定是否继续调用工具或返回最终文本）
        log.debug("[PlanReviewNode] 轮次 {}/{}, 继续下一轮计划生成", round, state.getMaxRounds());
        return "PlanGenerationNode";
    }
}

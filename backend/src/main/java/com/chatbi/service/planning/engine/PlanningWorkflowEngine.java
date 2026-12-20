package com.chatbi.service.planning.engine;

import com.chatbi.context.SseEmitterContext;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.Map;

/**
 * 规划工作流引擎（论文对齐）。
 *
 * <p>对应论文第六章（四）规划工作流执行过程中的描述：
 * PlanningWorkflowEngine 参考复杂推理任务中的分步求解思想，并结合 ReAct 的推理-行动协同机制
 * （Yao et al., 2023），将分析任务建模为节点之间的状态转移。每个节点封装一个独立的处理阶段。
 *
 * <p>引擎设置了三层防护机制防止失控：
 * <ol>
 *   <li>客户端断连检测：SSE 连接断开时提前终止执行；</li>
 *   <li>全局守卫计数器：限制节点转移总次数，避免无限循环；</li>
 *   <li>最大轮次限制：在超时或 Token 超限时强制跳转至错误处理节点。</li>
 * </ol>
 *
 * <p>Spring 通过 {@code Map<String, PlanningNode>} 注入，以每个 Node 的 bean 名为键，
 * 使新增节点无需修改引擎核心逻辑。
 */
@Slf4j
@Component
public class PlanningWorkflowEngine {

    /** 全局守卫计数器：节点转移总次数上限（区别于 state.maxRounds 的 LLM 轮次限制） */
    private static final int GLOBAL_TRANSITION_GUARD = 64;

    private final Map<String, PlanningNode> nodes;

    public PlanningWorkflowEngine(Map<String, PlanningNode> nodes) {
        this.nodes = nodes;
        log.info("[PlanningWorkflowEngine] 已注册 {} 个节点: {}",
                nodes.size(), nodes.keySet());
    }

    /**
     * 驱动工作流从 PlanningStartNode 开始，依次执行直到 FinalResponseNode 或 WorkflowErrorNode。
     *
     * @param state 工作流状态对象
     * @return 最终响应文本（取自 state.finalResponse）
     */
    public String run(PlanningWorkflowState state) {
        String next = "PlanningStartNode";
        int transitions = 0;
        log.info("[PlanningWorkflowEngine] 工作流启动, question length={}",
                state.getQuestion() != null ? state.getQuestion().length() : 0);

        while (next != null && !state.isCompleted()) {
            // 第 1 层防护：客户端断连检测
            if (SseEmitterContext.isDisconnected()) {
                log.warn("[PlanningWorkflowEngine] 客户端已断开，终止工作流");
                state.setFinalResponse("");
                state.setCompleted(true);
                break;
            }

            // 第 2 层防护：全局守卫计数器
            if (++transitions > GLOBAL_TRANSITION_GUARD) {
                log.error("[PlanningWorkflowEngine] 节点转移次数超限 (>{}), 强制终止",
                        GLOBAL_TRANSITION_GUARD);
                next = "WorkflowErrorNode";
            }

            PlanningNode node = nodes.get(next);
            if (node == null) {
                log.error("[PlanningWorkflowEngine] 未知节点名: {}", next);
                next = "WorkflowErrorNode";
                continue;
            }

            state.setCurrentNodeName(next);
            log.info("[PlanningWorkflowEngine] {} → (执行)", next);
            try {
                next = node.execute(state);
            } catch (Exception e) {
                // 第 3 层防护：异常统一收敛到 WorkflowErrorNode
                log.error("[PlanningWorkflowEngine] 节点 {} 执行异常: {}",
                        node.getName(), e.getMessage(), e);
                state.getScratchpad().put("lastError", e);
                next = "WorkflowErrorNode";
            }
            log.info("[PlanningWorkflowEngine] {} → (下一节点: {})", state.getCurrentNodeName(), next);
        }

        log.info("[PlanningWorkflowEngine] 工作流结束, 转移次数={}, 最终响应长度={}",
                transitions, state.getFinalResponse() != null ? state.getFinalResponse().length() : 0);
        return state.getFinalResponse() != null ? state.getFinalResponse() : "";
    }
}

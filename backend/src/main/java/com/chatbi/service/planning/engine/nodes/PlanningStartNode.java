package com.chatbi.service.planning.engine.nodes;

import com.chatbi.context.SseEmitterContext;
import com.chatbi.service.PlanningAgent;
import com.chatbi.service.planning.SemanticGroundingService;
import com.chatbi.service.planning.engine.PlanningNode;
import com.chatbi.service.planning.engine.PlanningWorkflowState;
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.chat.messages.SystemMessage;
import org.springframework.ai.chat.messages.UserMessage;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

/**
 * 规划起始节点（论文对齐）。
 *
 * <p>对应论文第六章（五）工作流节点执行描述：
 * PlanningStartNode 根据问题复杂度进行路由：简单查询直接进入 SimplePlanNode 快速生成 SQL，
 * 复杂分析则进入 EnvironmentScanNode 扫描数据环境。
 *
 * <p>本节点负责初始化工作流状态：执行语义锚定、构建系统提示词与用户消息、注册工具选项。
 */
@Slf4j
@Component("PlanningStartNode")
public class PlanningStartNode implements PlanningNode {

    /** 简单查询长度阈值（字符数） */
    private static final int SIMPLE_LENGTH_THRESHOLD = 25;

    /** 触发"复杂分析"路径的关键词 */
    private static final String[] COMPLEX_KEYWORDS = {
            "趋势", "对比", "原因", "归因", "分布", "同比", "环比", "占比", "排名"
    };

    private final PlanningAgent planningAgent;
    private final SemanticGroundingService semanticGroundingService;

    @Autowired
    public PlanningStartNode(PlanningAgent planningAgent, SemanticGroundingService semanticGroundingService) {
        this.planningAgent = planningAgent;
        this.semanticGroundingService = semanticGroundingService;
    }

    @Override
    public String getName() {
        return "PlanningStartNode";
    }

    @Override
    public String execute(PlanningWorkflowState state) {
        String question = state.getQuestion() == null ? "" : state.getQuestion();
        state.setRound(0);
        state.getScratchpad().put("workflowStarted", true);
        PlanningAgent.clearReasoningContents();

        // 1. 语义锚定：调用 MCP 知识库进行业务术语消歧
        try {
            String grounded = semanticGroundingService.ground(question);
            state.setGroundedQuestion(grounded);
            log.debug("[PlanningStartNode] 语义锚定完成, groundedLen={}",
                    grounded != null ? grounded.length() : 0);
        } catch (Exception e) {
            log.warn("[PlanningStartNode] 语义锚定失败，使用原始问题: {}", e.getMessage());
            state.setGroundedQuestion(question);
        }

        // 2. 构建系统提示词（含 Schema、ReAct 规则、工具指南）
        String systemPrompt = planningAgent.buildSystemPrompt();
        state.setSystemPrompt(systemPrompt);

        // 3. 构建用户消息（含 NER 实体识别）
        String userContent = planningAgent.buildUserContent(state.getGroundedQuestion());
        state.setUserContent(userContent);

        // 4. 初始化消息历史
        state.getMessages().add(new SystemMessage(systemPrompt));
        state.getMessages().add(new UserMessage(userContent));

        // 5. 构建工具选项
        state.setOptions(planningAgent.buildToolOptions());

        // 6. 复杂度路由
        boolean complex = question.length() > SIMPLE_LENGTH_THRESHOLD;
        if (!complex) {
            for (String kw : COMPLEX_KEYWORDS) {
                if (question.contains(kw)) {
                    complex = true;
                    break;
                }
            }
        }

        log.info("[PlanningStartNode] question length={}, routed={}",
                question.length(), complex ? "EnvironmentScanNode" : "SimplePlanNode");
        return complex ? "EnvironmentScanNode" : "SimplePlanNode";
    }
}

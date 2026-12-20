package com.chatbi.service.planning;

import com.chatbi.dto.MessageTag;
import com.chatbi.service.ChatStreamService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.io.IOException;
import java.util.List;
import java.util.Map;

/**
 * 数据分析流编排服务（论文对齐）。
 *
 * <p>对应论文第六章（八）Agent 协同执行流程中的描述：
 * ChatDataAnalysisStreamService 作为数据分析类请求的编排中心，按照
 * "澄清确认 → 规划执行 → 数据校验 → 后续建议"四个阶段依次协调各 Agent 的执行。
 *
 * <p>当前以 Facade 模式委派给 {@link ChatStreamService#handleDataAnalysisStream}，
 * 内部 4 阶段由 ChatStreamService 的实现承担：
 * <ol>
 *   <li>Stage 1: Clarification - ClarificationAgent 澄清检查</li>
 *   <li>Stage 2: Planning - PlanningAgent.planWithToolsStreaming 规划执行</li>
 *   <li>Stage 3: Validation - PlanningToolRuntime / SQLCorrectionAgent 数据校验</li>
 *   <li>Stage 4: Suggestion - SuggestionAgent 后续建议</li>
 * </ol>
 */
@Slf4j
@Service
public class ChatDataAnalysisStreamService {

    private final ChatStreamService chatStreamService;
    private final QueryFeasibilityService queryFeasibilityService;
    private final SemanticGroundingService semanticGroundingService;

    public ChatDataAnalysisStreamService(ChatStreamService chatStreamService,
                                         QueryFeasibilityService queryFeasibilityService,
                                         SemanticGroundingService semanticGroundingService) {
        this.chatStreamService = chatStreamService;
        this.queryFeasibilityService = queryFeasibilityService;
        this.semanticGroundingService = semanticGroundingService;
    }

    /**
     * 数据分析请求编排入口（对应论文 4 阶段）。
     */
    public String handle(SseEmitter emitter,
                         String promptToUse,
                         String originalQuestion,
                         List<MessageTag> tags,
                         List<Map<String, Object>> collectedSteps) throws IOException {

        // 前置观测：可行性判断（语义锚定已由 PlanningStartNode 在工作流引擎内执行）
        try {
            boolean feasible = queryFeasibilityService.isFeasible(originalQuestion);
            log.debug("[ChatDataAnalysisStreamService] feasible={}", feasible);
        } catch (Exception e) {
            log.debug("[ChatDataAnalysisStreamService] 前置观测异常（不影响主链路）: {}",
                    e.getMessage());
        }

        return chatStreamService.handleDataAnalysisStream(
                emitter, promptToUse, originalQuestion, tags, collectedSteps);
    }
}

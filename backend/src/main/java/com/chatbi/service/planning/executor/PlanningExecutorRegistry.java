package com.chatbi.service.planning.executor;

import com.chatbi.service.ChartRecommendationAgent;
import com.chatbi.service.ClarificationAgent;
import com.chatbi.service.PlanningAgent;
import com.chatbi.service.ReportAgent;
import com.chatbi.service.SQLCorrectionAgent;
import com.chatbi.service.SuggestionAgent;
import com.chatbi.service.Text2SQLAgent;
import jakarta.annotation.PostConstruct;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;

/**
 * 规划执行器注册表（论文对齐）。
 *
 * <p>对应论文第六章（八）Agent 协同执行流程中的描述：
 * 在规划执行阶段，PlanningAgent 内部的工作流引擎进一步通过 PlanningExecutorRegistry
 * 将具体执行步骤分发给 Text2SQLAgent、Python 执行器和图表执行器等下游组件。
 *
 * <p>注册 7 个一级 Agent（对应论文表 11）：
 * <ul>
 *   <li>PlanningAgent        —— 规划执行阶段</li>
 *   <li>Text2SQLAgent        —— SQL 生成</li>
 *   <li>SQLCorrectionAgent   —— 两阶段 SQL 纠错</li>
 *   <li>ClarificationAgent   —— 澄清确认阶段</li>
 *   <li>ChartRecommendationAgent —— 图表推荐</li>
 *   <li>SuggestionAgent      —— 后续建议阶段</li>
 *   <li>ReportAgent          —— 结论汇总</li>
 * </ul>
 *
 * <p>CodeAgent 与 FormattingAgent 作为 PlanningAgent 内部执行器，不在本注册表中。
 */
@Slf4j
@Component
public class PlanningExecutorRegistry {

    private final Map<String, Object> executors = new LinkedHashMap<>();

    public PlanningExecutorRegistry(PlanningAgent planningAgent,
                                    Text2SQLAgent text2SQLAgent,
                                    SQLCorrectionAgent sqlCorrectionAgent,
                                    ClarificationAgent clarificationAgent,
                                    ChartRecommendationAgent chartRecommendationAgent,
                                    SuggestionAgent suggestionAgent,
                                    ReportAgent reportAgent) {
        executors.put("planning", planningAgent);
        executors.put("text2sql", text2SQLAgent);
        executors.put("sql_correction", sqlCorrectionAgent);
        executors.put("clarification", clarificationAgent);
        executors.put("chart_recommendation", chartRecommendationAgent);
        executors.put("suggestion", suggestionAgent);
        executors.put("report", reportAgent);
    }

    @PostConstruct
    void logRegistered() {
        log.info("[PlanningExecutorRegistry] 已注册 {} 个一级 Agent: {}",
                executors.size(), executors.keySet());
    }

    /**
     * @param agentType Agent 类型键
     * @return 对应的 Agent bean；未知类型返回 null
     */
    public Object getExecutor(String agentType) {
        return executors.get(agentType);
    }

    /** @return 全部已注册 Agent 类型 */
    public Set<String> listTypes() {
        return executors.keySet();
    }

    /**
     * 按 Agent 类型分发（占位）。当前仅返回 Agent 实例，具体调用方法由节点实现决定。
     */
    public Object dispatch(String agentType, Object context) {
        Object agent = executors.get(agentType);
        if (agent == null) {
            throw new IllegalArgumentException("未知 Agent 类型: " + agentType);
        }
        log.debug("[PlanningExecutorRegistry] dispatch type={}", agentType);
        return agent;
    }
}

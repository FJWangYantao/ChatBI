package com.chatbi.service.planning;

import com.chatbi.service.ClarificationAgent;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.List;

/**
 * 查询可行性判断服务（论文对齐）。
 *
 * <p>对应论文第六章（一）意图路由实现中的描述：在意图路由之前，根据当前数据源的 Schema 信息
 * 和知识库内容，判断用户问题是否可在现有数据环境下得到有效回答。若评估不可行，系统直接返回
 * 说明信息并给出调整建议，避免后续无效的 SQL 生成操作。
 *
 * <p>以 Facade 模式委派给 {@link ClarificationAgent}：若 ClarificationAgent 提出澄清问题，
 * 认为可行性不足；否则视为可行。
 */
@Slf4j
@Service
public class QueryFeasibilityService {

    private final ClarificationAgent clarificationAgent;

    public QueryFeasibilityService(ClarificationAgent clarificationAgent) {
        this.clarificationAgent = clarificationAgent;
    }

    /**
     * 判断用户问题是否可在当前数据源与知识库下回答。
     *
     * @param question 用户原始问题
     * @return 可行返回 true；需要澄清返回 false
     */
    public boolean isFeasible(String question) {
        try {
            List<String> clarifications = clarificationAgent.clarify(question);
            boolean feasible = clarifications == null || clarifications.isEmpty();
            log.debug("[QueryFeasibilityService] question='{}' feasible={}",
                    question, feasible);
            return feasible;
        } catch (Exception e) {
            log.warn("[QueryFeasibilityService] 可行性判断异常，默认视为可行: {}", e.getMessage());
            return true;
        }
    }
}

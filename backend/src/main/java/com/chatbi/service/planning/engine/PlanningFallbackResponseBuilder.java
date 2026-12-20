package com.chatbi.service.planning.engine;

import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

/**
 * 降级回答构造器（论文对齐）。
 *
 * <p>对应论文第六章（五）描述：
 * PlanReviewNode 全部完成则进入 FinalResponseNode 由大模型汇总生成最终回答，
 * <b>模型调用失败时通过 PlanningFallbackResponseBuilder 构建降级回答</b>。
 *
 * <p>根据异常类型构造用户友好的降级文案，兼顾 Token 超限、通用异常、空结果三种场景。
 */
@Slf4j
@Component
public class PlanningFallbackResponseBuilder {

    private static final String TOKEN_LIMIT_HINT =
            "抱歉，本次分析过程中产生的上下文信息过多，超出了模型处理能力。请尝试：\n"
                    + "1. 简化您的问题，减少分析步骤\n"
                    + "2. 将复杂问题拆分为多个小问题分别提问";

    private static final String GENERIC_FAILURE_HINT =
            "分析过程遇到异常，请简化问题后重试。";

    private static final String EMPTY_RESULT_HINT =
            "分析未返回结果，请重新描述您的问题。";

    /** Token 超限降级文案 */
    public String onTokenLimit() {
        return TOKEN_LIMIT_HINT;
    }

    /** 通用异常降级文案 */
    public String onException(Throwable t) {
        log.debug("[PlanningFallbackResponseBuilder] 构造降级文案, err={}",
                t != null ? t.getMessage() : "unknown");
        return GENERIC_FAILURE_HINT;
    }

    /** 模型返回空结果时的降级文案 */
    public String onEmptyResult() {
        return EMPTY_RESULT_HINT;
    }
}

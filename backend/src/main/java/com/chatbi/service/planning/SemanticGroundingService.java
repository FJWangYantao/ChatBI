package com.chatbi.service.planning;

import com.chatbi.service.MCPKnowledgeService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;

/**
 * 语义锚定服务（论文对齐）。
 *
 * <p>对应论文第六章（二）查询预处理实现中的语义锚定步骤：
 * 调用 MCP 业务术语知识库，对用户问题中出现的业务术语进行识别和消歧。
 * 例如"S3"被锚定为"产品系列 IdeaPad Slim 3"，从而消除术语歧义，
 * 为后续 SQL 生成提供更准确的语义输入。
 *
 * <p>以 Facade 模式委派给 {@link MCPKnowledgeService#enrichQueryContext(String)}。
 */
@Slf4j
@Service
public class SemanticGroundingService {

    private final MCPKnowledgeService mcpKnowledgeService;

    public SemanticGroundingService(MCPKnowledgeService mcpKnowledgeService) {
        this.mcpKnowledgeService = mcpKnowledgeService;
    }

    /**
     * 对用户问题中的业务术语进行识别和消歧，返回展开后的问题。
     *
     * @param question 原始问题
     * @return 展开业务术语后的问题；若 MCP 无命中，返回原文
     */
    @SuppressWarnings("unchecked")
    public String ground(String question) {
        if (question == null || question.isBlank()) {
            return question;
        }
        try {
            Map<String, Object> context = mcpKnowledgeService.enrichQueryContext(question);
            Object terms = context.get("identified_terms");
            if (!(terms instanceof List<?>) || ((List<?>) terms).isEmpty()) {
                return question;
            }
            StringBuilder grounded = new StringBuilder(question);
            grounded.append("\n\n【业务术语消歧】");
            for (Object item : (List<Object>) terms) {
                if (item instanceof Map<?, ?> m) {
                    Object raw = m.get("term");
                    Object canonical = m.get("canonical_name");
                    Object category = m.get("category");
                    if (raw != null && canonical != null) {
                        grounded.append(String.format(" %s → %s%s;",
                                raw,
                                category != null ? (category + " ") : "",
                                canonical));
                    }
                }
            }
            return grounded.toString();
        } catch (Exception e) {
            log.warn("[SemanticGroundingService] 语义锚定异常，使用原问题: {}", e.getMessage());
            return question;
        }
    }
}

package com.chatbi.service.planning;

import com.chatbi.dto.CorrectionResult;
import com.chatbi.dto.Entity;
import com.chatbi.service.SQLCorrectionAgent;
import com.chatbi.service.SQLValidationService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.model.function.FunctionCallback;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.stereotype.Component;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 数据校验 Agent（论文对齐，对应论文表 11 中第三阶段"数据校验"）。
 *
 * <p>聚合 SQL 层和代码层的校验能力：
 * <ul>
 *   <li>SQL 语法/逻辑/业务规则校验 - 委派给 {@link SQLValidationService}</li>
 *   <li>SQL 两阶段纠错（规则修正 + AI 纠错）- 委派给 {@link SQLCorrectionAgent}</li>
 *   <li>Python 代码安全预检 - 委派给 {@code validateCodeFunction}</li>
 * </ul>
 */
@Slf4j
@Component
public class DataValidationAgent {

    private final SQLValidationService sqlValidationService;
    private final SQLCorrectionAgent sqlCorrectionAgent;
    private final FunctionCallback validateCodeFunction;

    public DataValidationAgent(SQLValidationService sqlValidationService,
                               SQLCorrectionAgent sqlCorrectionAgent,
                               @Qualifier("validateCodeFunction") FunctionCallback validateCodeFunction) {
        this.sqlValidationService = sqlValidationService;
        this.sqlCorrectionAgent = sqlCorrectionAgent;
        this.validateCodeFunction = validateCodeFunction;
    }

    /**
     * SQL 规则校验，返回校验错误列表（空表示通过）。
     */
    public List<CorrectionResult.ValidationError> validateSQL(String sql) {
        return sqlValidationService.validate(sql);
    }

    /**
     * 两阶段 SQL 纠错：规则修正 + AI 纠错。
     */
    public CorrectionResult correctSQL(String originalSQL, String userQuery, List<Entity> entities) {
        return sqlCorrectionAgent.correctSQL(originalSQL, userQuery, entities);
    }

    /**
     * Python 代码安全预检（委派给沙盒 validate_code 工具）。
     */
    public Map<String, Object> validateCode(String code) {
        try {
            Map<String, Object> args = new HashMap<>();
            args.put("code", code);
            String result = validateCodeFunction.call(new com.fasterxml.jackson.databind.ObjectMapper().writeValueAsString(args));
            return new com.fasterxml.jackson.databind.ObjectMapper().readValue(result, Map.class);
        } catch (Exception e) {
            log.warn("[DataValidationAgent] validateCode 异常: {}", e.getMessage());
            Map<String, Object> error = new HashMap<>();
            error.put("valid", false);
            error.put("error", e.getMessage());
            return error;
        }
    }
}

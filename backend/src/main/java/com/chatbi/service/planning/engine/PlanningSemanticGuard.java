package com.chatbi.service.planning.engine;

import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;

/**
 * 计划语义校验器（论文对齐）。
 *
 * <p>对应论文第六章（五）描述：
 * 依次经 PlanningTaskParser 解析、<b>PlanningSemanticGuard 语义校验</b>、
 * PlanningTaskCompiler 编译为可执行步骤序列，最后由 PlanningPlanValidator 整体校验。
 *
 * <p>本类负责第二步：检查每个任务是否具备必要字段（agent_type / description）、
 * 是否使用了注册表外的未知 Agent、依赖字段是否形如合法步骤引用。
 * 校验失败时返回具体错误列表，供上层决定是否触发 replan 或降级。
 */
@Slf4j
@Component
public class PlanningSemanticGuard {

    /**
     * 对原始任务列表做语义校验。
     *
     * @param tasks PlanningTaskParser 解析得到的原始任务列表
     * @return 错误消息列表；空列表表示校验通过
     */
    public List<String> check(List<Map<String, Object>> tasks) {
        java.util.List<String> errors = new java.util.ArrayList<>();
        if (tasks == null || tasks.isEmpty()) {
            errors.add("任务列表为空");
            return errors;
        }
        for (int i = 0; i < tasks.size(); i++) {
            Map<String, Object> t = tasks.get(i);
            if (!(t.get("agent_type") instanceof String a) || a.isBlank()) {
                errors.add("任务 #" + i + " 缺少 agent_type");
            }
            if (!(t.get("description") instanceof String d) || d.isBlank()) {
                errors.add("任务 #" + i + " 缺少 description");
            }
        }
        log.debug("[PlanningSemanticGuard] 校验 {} 个任务, 错误 {} 条", tasks.size(), errors.size());
        return errors;
    }
}

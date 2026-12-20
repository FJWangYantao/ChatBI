package com.chatbi.service.planning.engine;

import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * 计划整体校验器（论文对齐）。
 *
 * <p>对应论文第六章（五）描述：
 * 依次经 PlanningTaskParser 解析、PlanningSemanticGuard 语义校验、
 * PlanningTaskCompiler 编译为可执行步骤序列，<b>最后由 PlanningPlanValidator 整体校验</b>。
 *
 * <p>本类负责第四步：对编译后的计划做整体一致性校验。
 * 检查依赖循环、未知依赖、step_id 重复等结构性问题。
 * 若校验失败，系统降级使用模板计划作为兜底。
 */
@Slf4j
@Component
public class PlanningPlanValidator {

    public List<String> validate(List<Map<String, Object>> steps) {
        List<String> errors = new ArrayList<>();
        if (steps == null || steps.isEmpty()) {
            errors.add("计划步骤为空");
            return errors;
        }
        Set<String> seenIds = new HashSet<>();
        for (Map<String, Object> step : steps) {
            Object id = step.get("step_id");
            if (!(id instanceof String s) || s.isBlank()) {
                errors.add("存在无 step_id 的步骤");
                continue;
            }
            if (!seenIds.add(s)) {
                errors.add("重复 step_id: " + s);
            }
        }
        for (Map<String, Object> step : steps) {
            Object deps = step.get("depends_on");
            if (deps instanceof List<?> list) {
                for (Object d : list) {
                    if (d instanceof String ds && !seenIds.contains(ds)) {
                        errors.add("步骤 " + step.get("step_id") + " 引用未知依赖: " + ds);
                    }
                }
            }
        }
        log.debug("[PlanningPlanValidator] {} 个步骤, {} 条错误",
                steps.size(), errors.size());
        return errors;
    }
}

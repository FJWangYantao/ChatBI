package com.chatbi.service.planning.engine;

import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 计划步骤编译器（论文对齐）。
 *
 * <p>对应论文第六章（五）描述：
 * 依次经 PlanningTaskParser 解析、PlanningSemanticGuard 语义校验、
 * <b>PlanningTaskCompiler 编译为可执行步骤序列</b>，最后由 PlanningPlanValidator 整体校验。
 *
 * <p>本类负责第三步：将原始任务定义转换为可执行步骤形式，补全缺省字段
 * （step_id / status / retry_count 等），使下游执行节点能够一致性消费。
 */
@Slf4j
@Component
public class PlanningTaskCompiler {

    /**
     * 把原始任务列表编译为可执行步骤列表。
     *
     * @param tasks 通过 PlanningSemanticGuard 校验的任务列表
     * @return 编译后的步骤列表
     */
    public List<Map<String, Object>> compile(List<Map<String, Object>> tasks) {
        if (tasks == null) {
            return new ArrayList<>();
        }
        List<Map<String, Object>> steps = new ArrayList<>(tasks.size());
        for (int i = 0; i < tasks.size(); i++) {
            Map<String, Object> raw = tasks.get(i);
            Map<String, Object> step = new LinkedHashMap<>(raw);
            step.putIfAbsent("step_id", "step_" + (i + 1));
            step.putIfAbsent("status", "pending");
            step.putIfAbsent("retry_count", 0);
            if (!step.containsKey("depends_on")) {
                step.put("depends_on", List.of());
            }
            steps.add(step);
        }
        log.debug("[PlanningTaskCompiler] 编译出 {} 个可执行步骤", steps.size());
        return steps;
    }
}

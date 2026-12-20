package com.chatbi.service.planning.engine;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 计划文本解析器（论文对齐）。
 *
 * <p>对应论文第六章（五）描述：
 * PlanGenerationNode 通过 PlanningModelGateway 调用大模型生成计划文本，
 * 依次经 PlanningTaskParser 解析、PlanningSemanticGuard 语义校验、
 * PlanningTaskCompiler 编译为可执行步骤序列，最后由 PlanningPlanValidator 整体校验。
 *
 * <p>本类负责第一步：将大模型产出的计划文本（通常为 JSON 或带 JSON code block 的 Markdown）
 * 解析为 Map 列表形式的原始任务定义。
 */
@Slf4j
@Component
public class PlanningTaskParser {

    private final ObjectMapper objectMapper = new ObjectMapper();

    /**
     * 解析大模型生成的计划文本为任务列表。
     *
     * @param rawText 计划原文
     * @return 任务定义列表（每项包含 agent_type / description / depends_on 等字段）
     */
    public List<Map<String, Object>> parse(String rawText) {
        if (rawText == null || rawText.isBlank()) {
            return new ArrayList<>();
        }
        try {
            String json = extractJsonPayload(rawText);
            JsonNode root = objectMapper.readTree(json);
            JsonNode tasksNode = root.has("tasks") ? root.get("tasks") : root;
            List<Map<String, Object>> tasks = new ArrayList<>();
            if (tasksNode.isArray()) {
                for (JsonNode node : tasksNode) {
                    Map<String, Object> task = objectMapper.convertValue(node, LinkedHashMap.class);
                    tasks.add(task);
                }
            }
            log.debug("[PlanningTaskParser] 解析到 {} 个任务", tasks.size());
            return tasks;
        } catch (Exception e) {
            log.warn("[PlanningTaskParser] 解析失败，返回空列表: {}", e.getMessage());
            return new ArrayList<>();
        }
    }

    /** 从可能混杂 markdown 包裹的文本中抽取 JSON 负载 */
    private String extractJsonPayload(String text) {
        String trimmed = text.trim();
        int fenceIdx = trimmed.indexOf("```");
        if (fenceIdx >= 0) {
            int start = trimmed.indexOf('\n', fenceIdx);
            int end = trimmed.lastIndexOf("```");
            if (start > 0 && end > start) {
                return trimmed.substring(start + 1, end).trim();
            }
        }
        return trimmed;
    }
}

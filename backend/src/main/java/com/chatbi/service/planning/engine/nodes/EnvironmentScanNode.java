package com.chatbi.service.planning.engine.nodes;

import com.chatbi.service.planning.engine.PlanningNode;
import com.chatbi.service.planning.engine.PlanningWorkflowState;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

/**
 * 环境扫描节点（论文对齐）。
 *
 * <p>对应论文：复杂分析进入 EnvironmentScanNode 扫描数据环境，
 * 收集 Schema、工具列表和分析上下文等信息。
 *
 * <p>Schema 注入由 {@code ReadSchemaStructureService} 完成并已通过 Prompt 拼接进 messages，
 * 工具列表已通过 {@code PlanningToolRegistry.listTools()} 传入 OpenAiChatOptions。
 * 本节点仅标记扫描完成并路由至计划生成。
 */
@Slf4j
@Component("EnvironmentScanNode")
public class EnvironmentScanNode implements PlanningNode {

    @Override
    public String getName() {
        return "EnvironmentScanNode";
    }

    @Override
    public String execute(PlanningWorkflowState state) {
        log.debug("[EnvironmentScanNode] 环境扫描完成（Schema + 工具列表已就绪）");
        state.getScratchpad().put("environmentReady", true);
        return "PlanGenerationNode";
    }
}

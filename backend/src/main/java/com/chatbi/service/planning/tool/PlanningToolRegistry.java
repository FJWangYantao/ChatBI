package com.chatbi.service.planning.tool;

import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.ai.model.function.FunctionCallback;
import org.springframework.stereotype.Component;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 规划工具注册表（论文对齐）。
 *
 * <p>对应论文第六章（七）工具注册与执行实现中的描述：
 * 系统通过 PlanningToolRegistry 和 PlanningToolRuntime 实现了工具的注册管理与执行调度。
 * 采用注册表模式管理工具集合，支持工具的动态注册与按名查找，
 * 使新增工具无需修改引擎核心逻辑。
 *
 * <p>已注册的 6 个工具：query_database / execute_code / fix_code / validate_code /
 * sandbox_info / dispatch_parallel_tasks。
 */
@Slf4j
@Component
public class PlanningToolRegistry {

    private final Map<String, FunctionCallback> toolMap;
    private final List<FunctionCallback> tools;

    public PlanningToolRegistry(
            @Qualifier("executeCodeFunction") FunctionCallback executeCodeFunction,
            @Qualifier("fixCodeFunction") FunctionCallback fixCodeFunction,
            @Qualifier("validateCodeFunction") FunctionCallback validateCodeFunction,
            @Qualifier("sandboxInfoFunction") FunctionCallback sandboxInfoFunction,
            @Qualifier("queryDatabaseFunction") FunctionCallback queryDatabaseFunction,
            @Qualifier("dispatchParallelTasksFunction") FunctionCallback dispatchParallelTasksFunction) {

        this.toolMap = new HashMap<>();
        toolMap.put("query_database", queryDatabaseFunction);
        toolMap.put("execute_code", executeCodeFunction);
        toolMap.put("fix_code", fixCodeFunction);
        toolMap.put("validate_code", validateCodeFunction);
        toolMap.put("sandbox_info", sandboxInfoFunction);
        toolMap.put("dispatch_parallel_tasks", dispatchParallelTasksFunction);

        this.tools = List.of(
                queryDatabaseFunction, executeCodeFunction, fixCodeFunction,
                validateCodeFunction, sandboxInfoFunction, dispatchParallelTasksFunction);

        log.info("[PlanningToolRegistry] 已注册工具: {}", toolMap.keySet());
    }

    /**
     * @return 全部已注册工具列表（传给 OpenAiChatOptions.withFunctionCallbacks）
     */
    public List<FunctionCallback> listTools() {
        return tools;
    }

    /**
     * @param name 工具名（query_database / execute_code 等）
     * @return 对应的 FunctionCallback，未知工具返回 null
     */
    public FunctionCallback getTool(String name) {
        return toolMap.get(name);
    }
}

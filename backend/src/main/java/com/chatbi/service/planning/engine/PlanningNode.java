package com.chatbi.service.planning.engine;

/**
 * 工作流节点通用契约（论文对齐）。
 *
 * <p>对应论文第六章（五）工作流节点执行中的描述：
 * 工作流引擎对节点接口 PlanningNode 进行了统一定义，每个节点实现 execute 方法，
 * 接收当前状态和执行上下文，返回下一节点名称和终止标志。
 */
public interface PlanningNode {

    /**
     * @return 节点唯一名称，用作 Engine 中节点路由键
     */
    String getName();

    /**
     * 执行当前节点逻辑。
     *
     * @param state 贯穿流程的状态对象
     * @return 下一个要执行的节点名；返回 null 表示流程结束
     */
    String execute(PlanningWorkflowState state);
}

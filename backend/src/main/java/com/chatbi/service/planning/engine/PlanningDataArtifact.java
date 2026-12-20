package com.chatbi.service.planning.engine;

/**
 * 数据制品通用接口（论文对齐）。
 *
 * <p>对应论文第四章（三）系统核心类设计描述：
 * 核心智能体层遵循单一职责原则，将分析过程拆分为多个专门化的 Agent 组件。
 * <b>各 Agent 通过统一的数据制品接口传递中间结果，形成声明式的数据依赖关系，
 * 而非硬编码的调用顺序。</b>
 *
 * <p>以及论文第六章（八）Agent 协同执行流程描述：
 * 各 Agent 之间通过结构化的数据制品传递中间结果，上游制品可被下游声明式地消费，
 * 形成清晰的数据流转链路。
 *
 * <p>本接口作为类型标签（marker interface）存在。实现此接口的 DTO 可被
 * {@link PlanningWorkflowState#getScratchpad()} 记录，供下游节点按类型查找消费。
 * 典型实现：Schema 上下文 / MCP 知识 / 生成 SQL / 查询结果 / 图表规格 等。
 */
public interface PlanningDataArtifact {

    /**
     * @return 制品类型标识（用于在 scratchpad 中按类型定位；默认使用实现类名）
     */
    default String artifactType() {
        return getClass().getSimpleName();
    }
}

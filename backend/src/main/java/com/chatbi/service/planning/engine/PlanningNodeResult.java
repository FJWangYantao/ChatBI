package com.chatbi.service.planning.engine;

/**
 * 节点执行结果（论文对齐）。
 *
 * <p>对应论文第六章（四）描述：
 * 引擎在每次循环中执行当前节点的处理逻辑，根据节点返回的 PlanningNodeResult
 * 决定下一个要执行的节点，直到遇到终止条件。
 *
 * <p>封装节点执行后的两个关键信息：
 * <ul>
 *   <li>{@code nextNodeName} —— 下一个要执行的节点名；null 表示流程结束</li>
 *   <li>{@code terminal} —— 终止标志；true 表示不再继续执行后续节点</li>
 * </ul>
 *
 * <p>用工厂方法构造以提高可读性：
 * <pre>
 *   PlanningNodeResult.next("PlanExecutionNode")
 *   PlanningNodeResult.terminate()
 * </pre>
 */
public final class PlanningNodeResult {

    private final String nextNodeName;
    private final boolean terminal;

    private PlanningNodeResult(String nextNodeName, boolean terminal) {
        this.nextNodeName = nextNodeName;
        this.terminal = terminal;
    }

    public static PlanningNodeResult next(String nodeName) {
        return new PlanningNodeResult(nodeName, false);
    }

    public static PlanningNodeResult terminate() {
        return new PlanningNodeResult(null, true);
    }

    public String getNextNodeName() {
        return nextNodeName;
    }

    public boolean isTerminal() {
        return terminal;
    }
}

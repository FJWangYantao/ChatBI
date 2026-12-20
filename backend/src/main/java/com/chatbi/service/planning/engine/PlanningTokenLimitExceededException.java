package com.chatbi.service.planning.engine;

/**
 * Token 上下文超限异常（论文对齐）。
 *
 * <p>对应论文第六章（四）描述：
 * 当模型调用累计消耗的 Token 超出上下文窗口限制时，引擎捕获
 * PlanningTokenLimitExceededException 异常并优雅降级。
 * 以及第六章（六）描述：
 * 网关对模型返回的 HTTP 状态码进行检查，当检测到上下文长度超限错误时，
 * 抛出 PlanningTokenLimitExceededException 异常，由工作流引擎捕获并执行相应的降级处理。
 *
 * <p>继承 {@link RuntimeException} 以便在流式处理链路中无侵入地向上抛出。
 * {@code PlanningAgent} 内部仍有同语义的私有异常类，此处提供论文对齐的外部类型，
 * 供 {@code PlanningModelGateway} 和 {@code PlanningWorkflowEngine} 使用。
 */
public class PlanningTokenLimitExceededException extends RuntimeException {

    public PlanningTokenLimitExceededException(String message) {
        super(message);
    }

    public PlanningTokenLimitExceededException(String message, Throwable cause) {
        super(message, cause);
    }
}

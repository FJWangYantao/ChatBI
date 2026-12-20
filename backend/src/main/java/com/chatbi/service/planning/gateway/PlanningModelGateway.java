package com.chatbi.service.planning.gateway;

import com.chatbi.context.LLMConfigContext;
import com.chatbi.dto.StreamingTagEvent;
import com.chatbi.factory.DynamicChatClientFactory;
import com.chatbi.service.PlanningAgent;
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.chat.messages.Message;
import org.springframework.ai.openai.OpenAiChatOptions;
import org.springframework.stereotype.Component;

import java.util.function.Consumer;

/**
 * 规划模型调用网关（论文对齐）。
 *
 * <p>对应论文第六章（六）LLM 流式调用与工具调用机制中的描述：
 * PlanningModelGateway 封装了 HTTP 流式请求的发送、SSE 响应解析、工具调用信息提取和
 * Token 用量统计等能力，为上层工作流节点提供标准化的模型交互接口。
 *
 * <p>网关支持多个模型供应商的自动切换（OpenAI / DeepSeek / OpenRouter），
 * 当流式调用因网络异常或 API 错误失败时，自动降级至基于 Spring AI ChatClient 的同步调用模式。
 *
 * <p>内部委派给 {@link PlanningAgent} 完成实际的 HTTP SSE 流式调用与响应解析。
 */
@Slf4j
@Component
public class PlanningModelGateway {

    private final DynamicChatClientFactory chatClientFactory;
    private final PlanningAgent planningAgent;

    public PlanningModelGateway(DynamicChatClientFactory chatClientFactory, PlanningAgent planningAgent) {
        this.chatClientFactory = chatClientFactory;
        this.planningAgent = planningAgent;
    }

    /**
     * 根据 Agent 名构建 ChatClient（供应商由 {@link LLMConfigContext} 决定）。
     *
     * @param agentName Agent 名称（planning / text2sql / chart 等）
     * @return 绑定当前请求 LLM 配置的 ChatClient
     */
    public ChatClient createChatClient(String agentName) {
        return chatClientFactory.createChatClient(agentName);
    }

    /**
     * @return 当前请求生效的 LLM 供应商标识（openai / deepseek / openrouter / ...）
     */
    public String currentProvider() {
        var config = LLMConfigContext.get();
        return config != null ? config.getProvider() : "default";
    }

    /**
     * 执行单轮流式 LLM 调用，委派给 PlanningAgent 的流式实现。
     *
     * <p>对应论文：网关逐行读取 SSE 响应流，解析每个数据块中的文本增量和工具调用信息。
     * 文本增量通过事件发射器实时推送至前端；工具调用参数在流式传输过程中逐步拼接。
     *
     * @param messages 对话消息历史
     * @param options 工具定义与模型参数
     * @param onTextDelta 文本增量回调
     * @param onTagEvent 流式 tag 事件回调
     * @param onStatusChange 状态变更回调
     * @return 本轮调用结果（含文本和工具调用信息）
     */
    public PlanningAgent.RoundResult streamOneRound(
            java.util.List<Message> messages,
            OpenAiChatOptions options,
            Consumer<String> onTextDelta,
            Consumer<StreamingTagEvent> onTagEvent,
            Consumer<String> onStatusChange) {
        return planningAgent.streamOneRound(messages, options, onTextDelta, onTagEvent, onStatusChange);
    }
}

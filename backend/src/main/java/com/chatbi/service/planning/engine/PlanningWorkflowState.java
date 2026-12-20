package com.chatbi.service.planning.engine;

import com.chatbi.dto.StreamingTagEvent;
import lombok.Data;
import org.springframework.ai.chat.messages.Message;
import org.springframework.ai.openai.OpenAiChatOptions;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;

/**
 * 规划工作流状态对象（论文对齐）。
 *
 * <p>对应论文第六章（五）中的描述：
 * 工作流状态对象 PlanningWorkflowState 贯穿整个执行过程，
 * 记录了当前节点名称、执行轮次、重规划次数、环境摘要、计划步骤列表
 * 和步骤执行结果等完整运行时状态，各节点通过读写该对象实现信息传递。
 */
@Data
public class PlanningWorkflowState {

    /** LLM 对话消息历史 */
    private List<Message> messages = new ArrayList<>();

    /** 当前执行轮次 */
    private int round = 0;

    /** 最大轮次限制（守卫计数器） */
    private int maxRounds = 10;

    /** 工具定义与调用选项 */
    private OpenAiChatOptions options;

    /** 用户原始问题 */
    private String question;

    /** 当前节点名 */
    private String currentNodeName;

    /** 终止标志 */
    private boolean completed = false;

    /** 最终输出文本 */
    private String finalResponse;

    /** SSE 发射器（透传） */
    private SseEmitter emitter;

    /** 文本增量回调 */
    private Consumer<String> onTextDelta;

    /** 流式 tag 事件回调 */
    private Consumer<StreamingTagEvent> onTagEvent;

    /** 状态变更回调 */
    private Consumer<String> onStatusChange;

    /** 节点间共享上下文 */
    private Map<String, Object> scratchpad = new HashMap<>();

    // ─── 新增字段：委托模式所需运行时上下文 ─────────────────

    /** buildSystemPrompt() 产出的系统提示词 */
    private String systemPrompt;

    /** buildUserContent() 产出的用户消息内容 */
    private String userContent;

    /** SemanticGroundingService 语义锚定后的用户问题 */
    private String groundedQuestion;

    /** 累积的流式文本（所有轮次 LLM 产出的拼接） */
    private StringBuilder producedText = new StringBuilder();

    /** 上一次 streamOneRound 的返回结果，供 PlanExecutionNode 读取 toolCalls */
    private Object lastRoundResult;
}

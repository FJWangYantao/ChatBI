package com.chatbi.service.planning;

import com.chatbi.dto.MessageDTO;
import lombok.Data;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.List;

/**
 * 会话上下文资产服务（论文对齐）。
 *
 * <p>对应论文第六章（二）查询预处理实现描述：
 * QueryRewriteService 在接收到用户消息后，首先通过 ContextAssetService
 * 从会话历史中提取上下文资产，包括历史消息摘要和工具调用结果等信息。
 *
 * <p>本服务作为 Facade，从 {@code List<MessageDTO>} 中抽取两类"资产"：
 * <ul>
 *   <li>{@code historySummary} —— 最近若干轮用户/助手消息拼接成的摘要</li>
 *   <li>{@code toolResults} —— 从助手消息里解析出的工具调用结果片段</li>
 * </ul>
 *
 * <p>供 QueryRewriteService 等预处理组件按需调用。
 */
@Slf4j
@Service
public class ContextAssetService {

    private static final int RECENT_ROUNDS = 6;

    /**
     * 从会话历史中抽取上下文资产。
     *
     * @param history 完整对话历史
     * @return 资产对象；若 history 为 null 或仅含当前消息，返回空资产
     */
    public ContextAssets extract(List<MessageDTO> history) {
        ContextAssets assets = new ContextAssets();
        if (history == null || history.size() <= 1) {
            return assets;
        }
        StringBuilder sb = new StringBuilder();
        List<String> tools = new ArrayList<>();
        int rounds = 0;
        for (int i = history.size() - 2; i >= 0 && rounds < RECENT_ROUNDS; i--) {
            MessageDTO msg = history.get(i);
            if (msg == null) continue;
            String role = msg.getRole();
            String content = msg.getContent();
            if (content == null || content.isBlank()) continue;
            sb.insert(0, role + ": " + content + "\n");
            if ("assistant".equalsIgnoreCase(role) && content.contains("tool")) {
                tools.add(content);
            }
            rounds++;
        }
        assets.setHistorySummary(sb.toString());
        assets.setToolResults(tools);
        log.debug("[ContextAssetService] 提取资产: 历史 {} 轮, 工具结果 {} 条",
                rounds, tools.size());
        return assets;
    }

    /** 会话上下文资产 DTO。 */
    @Data
    public static class ContextAssets {
        /** 拼接的最近对话摘要 */
        private String historySummary = "";
        /** 工具调用结果片段列表 */
        private List<String> toolResults = new ArrayList<>();

        public boolean isEmpty() {
            return (historySummary == null || historySummary.isBlank())
                    && (toolResults == null || toolResults.isEmpty());
        }
    }
}

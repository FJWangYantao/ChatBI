package com.chatbi.service;

import com.chatbi.config.ModelOptionsProvider;
import com.chatbi.dto.SchemaResponse;
import com.chatbi.factory.DynamicChatClientFactory;
import com.chatbi.service.planning.tool.PlanningToolRuntime;
import com.chatbi.trace.TraceService;
import com.chatbi.trace.TracedChatClientService;
import org.junit.jupiter.api.Test;
import org.springframework.ai.model.function.FunctionCallback;

import java.lang.reflect.Method;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class PlanningAgentPromptPolicyTest {

    @Test
    void queryDatabaseInstructionsTellPlannerToKeepOriginalTermsForMcp() throws Exception {
        ReadSchemaStructureService schemaService = mock(ReadSchemaStructureService.class);
        when(schemaService.getDatabaseSchema()).thenReturn(new SchemaResponse("shipment_data", List.of(), "SCHEMA"));

        PlanningAgent agent = new PlanningAgent(
                mock(DynamicChatClientFactory.class),
                mock(ModelOptionsProvider.class),
                mock(NERService.class),
                schemaService,
                mock(FunctionCallback.class),
                mock(FunctionCallback.class),
                mock(FunctionCallback.class),
                mock(FunctionCallback.class),
                mock(FunctionCallback.class),
                mock(FunctionCallback.class),
                mock(TraceService.class),
                mock(TracedChatClientService.class),
                mock(PlanningToolRuntime.class)
        );

        Method method = PlanningAgent.class.getDeclaredMethod("buildSystemPrompt");
        method.setAccessible(true);
        String prompt = (String) method.invoke(agent);

        assertThat(prompt).contains("data_description 尽量保留用户原表达式");
        assertThat(prompt).contains("Text2SQL 会通过 MCP 知识库自动解析");
        assertThat(prompt).contains("volume（出货）/forecast（预测）/order（订单）");
    }
}

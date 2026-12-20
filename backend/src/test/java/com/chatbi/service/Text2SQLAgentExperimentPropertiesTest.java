package com.chatbi.service;

import com.chatbi.config.ExperimentProperties;
import com.chatbi.config.ModelOptionsProvider;
import com.chatbi.factory.DynamicChatClientFactory;
import com.chatbi.trace.TracedChatClientService;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

class Text2SQLAgentExperimentPropertiesTest {

    @Test
    void skipsMcpAndSchemaWhenAllExperimentContextSwitchesAreOff() {
        MCPKnowledgeService mcpKnowledgeService = mock(MCPKnowledgeService.class);
        ExperimentProperties exp = new ExperimentProperties();
        exp.setEnableSchemaContext(false);
        exp.setEnableMcpTerms(false);
        exp.setEnableMcpTime(false);
        exp.setEnableMcpColMapping(false);
        exp.setEnableMcpStrict(false);

        Text2SQLAgent agent = newAgent(mcpKnowledgeService, exp);

        String prompt = agent.buildSqlPromptWithMCP("FY23 消费NB 出货量", "SCHEMA_SHOULD_NOT_APPEAR");

        assertThat(prompt).contains("用户需求：FY23 消费NB 出货量");
        assertThat(prompt).doesNotContain("SCHEMA_SHOULD_NOT_APPEAR");
        assertThat(prompt).doesNotContain("【业务上下文增强】");
        verifyNoInteractions(mcpKnowledgeService);
    }

    @Test
    void includesOnlyEnabledMcpSectionsAndStrictTimeInstruction() {
        MCPKnowledgeService mcpKnowledgeService = mock(MCPKnowledgeService.class);
        when(mcpKnowledgeService.isHealthy()).thenReturn(true);
        when(mcpKnowledgeService.enrichQueryContext("FY23 消费NB 出货量")).thenReturn(Map.of(
                "identified_terms", List.of(Map.of(
                        "term", "消费NB",
                        "category", "产品",
                        "definition", "Consumer Notebook"
                )),
                "time_expressions", List.of(Map.of(
                        "expression", "FY23",
                        "description", "FY2023",
                        "type", "fiscal_year",
                        "sql_condition", "FiscalYear = 2023"
                )),
                "column_mappings", List.of(Map.of(
                        "term", Map.of("term", "出货量"),
                        "mappings", List.of(Map.of(
                                "table_name", "statshipmentboxai",
                                "column_name", "Volume",
                                "description", "出货数量",
                                "sample_values", List.of("1000")
                        ))
                ))
        ));

        ExperimentProperties exp = new ExperimentProperties();
        exp.setEnableSchemaContext(true);
        exp.setEnableMcpTerms(false);
        exp.setEnableMcpTime(true);
        exp.setEnableMcpColMapping(false);
        exp.setEnableMcpStrict(true);

        Text2SQLAgent agent = newAgent(mcpKnowledgeService, exp);

        String prompt = agent.buildSqlPromptWithMCP("FY23 消费NB 出货量", "TABLE statshipmentboxai");

        assertThat(prompt).contains("TABLE statshipmentboxai");
        assertThat(prompt).contains("时间表达式解析");
        assertThat(prompt).contains("SQL条件: FiscalYear = 2023");
        assertThat(prompt).contains("【强制】");
        assertThat(prompt).doesNotContain("Consumer Notebook");
        assertThat(prompt).doesNotContain("数据库列映射");
    }

    @Test
    void includesMcpRecommendedFilterConditionForColumnMapping() {
        MCPKnowledgeService mcpKnowledgeService = mock(MCPKnowledgeService.class);
        when(mcpKnowledgeService.isHealthy()).thenReturn(true);
        when(mcpKnowledgeService.enrichQueryContext("2024年第一季度所有NB产品的出货量多少")).thenReturn(Map.of(
                "identified_terms", List.of(),
                "time_expressions", List.of(),
                "column_mappings", List.of(Map.of(
                        "term", Map.of("term", "NB"),
                        "mappings", List.of(Map.of(
                                "table_name", "statshipmentboxai",
                                "column_name", "PRODUCT_CATEGORY",
                                "description", "所有 NB 产品应匹配 Notebook 类别",
                                "sample_values", List.of("Consumer Notebook", "Commercial Notebook"),
                                "filter_condition", "PRODUCT_CATEGORY LIKE '%Notebook%'"
                        ))
                ))
        ));

        ExperimentProperties exp = new ExperimentProperties();
        exp.setEnableSchemaContext(false);
        exp.setEnableMcpTerms(false);
        exp.setEnableMcpTime(false);
        exp.setEnableMcpColMapping(true);
        exp.setEnableMcpStrict(false);

        Text2SQLAgent agent = newAgent(mcpKnowledgeService, exp);

        String prompt = agent.buildSqlPromptWithMCP("2024年第一季度所有NB产品的出货量多少", "TABLE statshipmentboxai");

        assertThat(prompt).contains("推荐过滤条件: PRODUCT_CATEGORY LIKE '%Notebook%'");
        assertThat(prompt).contains("请优先直接使用该推荐过滤条件");
    }

    @Test
    void doesNotIncludeOverBroadBenchmarkConventionPromptRules() {
        MCPKnowledgeService mcpKnowledgeService = mock(MCPKnowledgeService.class);
        ExperimentProperties exp = new ExperimentProperties();
        exp.setEnableSchemaContext(false);
        exp.setEnableMcpTerms(false);
        exp.setEnableMcpTime(false);
        exp.setEnableMcpColMapping(false);
        exp.setEnableMcpStrict(false);

        Text2SQLAgent agent = newAgent(mcpKnowledgeService, exp);

        String prompt = agent.buildSqlPromptWithMCP(
                "FY23/24年Q3各个FF的出货量和占比",
                "TABLE statshipmentboxai"
        );

        assertThat(prompt).doesNotContain("11. 【占比/Mix 输出约定】");
        assertThat(prompt).doesNotContain("SELECT 必须同时输出原始聚合值和百分比列");
        assertThat(prompt).doesNotContain("12. 【存在性判断约定】");
        assertThat(prompt).doesNotContain("SELECT 必须含一列 Y/N 判断");
        assertThat(prompt).doesNotContain("13. 【多结果需求识别】");
        assertThat(prompt).doesNotContain("###SQL_SEPARATOR###");
        assertThat(prompt).doesNotContain("FYx/y 或 FYx/yy 是双财年简写");
        assertThat(prompt).doesNotContain("如果 GROUP BY 含 Month/FiscalMonth 且问题未明确限定单一年份");
    }

    @Test
    void shortProductFilterUsesRecommendedConditionPromptInsteadOfExactMatchInstruction() {
        MCPKnowledgeService mcpKnowledgeService = mock(MCPKnowledgeService.class);
        when(mcpKnowledgeService.isHealthy()).thenReturn(true);
        when(mcpKnowledgeService.enrichQueryContext("FY23Q4 Quanta 的C990产品到PRC的出货量是多少？")).thenReturn(Map.of(
                "identified_products", List.of(Map.of(
                        "product_name", "C990",
                        "filter_condition", "(s.PRODUCT_NAME LIKE '%C990%' OR s.PRODUCT_SERIES LIKE '%C990%')",
                        "match_type", "short_product_filter"
                )),
                "identified_terms", List.of(),
                "time_expressions", List.of(),
                "column_mappings", List.of()
        ));

        ExperimentProperties exp = new ExperimentProperties();
        exp.setEnableSchemaContext(false);
        exp.setEnableMcpTerms(true);
        exp.setEnableMcpTime(false);
        exp.setEnableMcpColMapping(false);
        exp.setEnableMcpStrict(false);

        Text2SQLAgent agent = newAgent(mcpKnowledgeService, exp);

        String prompt = agent.buildSqlPromptWithMCP(
                "FY23Q4 Quanta 的C990产品到PRC的出货量是多少？",
                "TABLE statshipmentboxai"
        );

        assertThat(prompt).contains("(s.PRODUCT_NAME LIKE '%C990%' OR s.PRODUCT_SERIES LIKE '%C990%')");
        assertThat(prompt).contains("请优先直接使用该推荐过滤条件");
        assertThat(prompt).doesNotContain("必须优先使用 PRODUCT_NAME 精确匹配");
    }

    private Text2SQLAgent newAgent(MCPKnowledgeService mcpKnowledgeService, ExperimentProperties exp) {
        return new Text2SQLAgent(
                mock(DynamicChatClientFactory.class),
                mock(ModelOptionsProvider.class),
                mock(ReadSchemaStructureService.class),
                mock(SQLCorrectionAgent.class),
                mock(DynamicJdbcTemplateProvider.class),
                mcpKnowledgeService,
                mock(TracedChatClientService.class),
                exp
        );
    }
}

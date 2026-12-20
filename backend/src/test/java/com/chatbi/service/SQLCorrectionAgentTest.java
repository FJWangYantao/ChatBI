package com.chatbi.service;

import com.chatbi.dto.CorrectionResult;
import com.chatbi.config.ModelOptionsProvider;
import com.chatbi.factory.DynamicChatClientFactory;
import com.chatbi.trace.TracedChatClientService;
import org.junit.jupiter.api.Test;
import org.springframework.test.util.ReflectionTestUtils;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class SQLCorrectionAgentTest {

    @Test
    void correctsKnownShipmentTableNameTyposWithoutValidationErrors() {
        SQLValidationService validationService = mock(SQLValidationService.class);
        when(validationService.isSelectStatement("SELECT SUM(Volume) FROM stat_shipment_box_ai WHERE Year = 2024"))
                .thenReturn(true);
        when(validationService.validate("SELECT SUM(Volume) FROM stat_shipment_box_ai WHERE Year = 2024"))
                .thenReturn(List.of());

        SQLCorrectionAgent agent = newAgent(validationService);

        CorrectionResult result = agent.correctSQL(
                "SELECT SUM(Volume) FROM stat_shipment_box_ai WHERE Year = 2024",
                "2024年出货量",
                null
        );

        assertThat(result.isCorrected()).isTrue();
        assertThat(result.getCorrectedSQL()).contains("FROM statshipmentboxai");
        assertThat(result.getCorrectedSQL()).doesNotContain("stat_shipment_box_ai");
    }

    @Test
    void rewritesWindowFunctionFilterIntoOuterQuery() {
        String sql = """
                WITH product_series_volume AS (
                    SELECT PRODUCT_SERIES, SUM(Volume) AS total_volume
                    FROM statshipmentboxai
                    WHERE FiscalYear = 2023 AND PANEL_TYPE = 'OLED'
                    GROUP BY PRODUCT_SERIES
                )
                SELECT PRODUCT_SERIES, total_volume, ROW_NUMBER() OVER (ORDER BY total_volume DESC) AS ranking
                FROM product_series_volume
                WHERE ROW_NUMBER() OVER (ORDER BY total_volume DESC) <= 3
                """;
        SQLValidationService validationService = mock(SQLValidationService.class);
        when(validationService.isSelectStatement(sql.trim())).thenReturn(true);
        when(validationService.validate(sql.trim())).thenReturn(List.of());

        SQLCorrectionAgent agent = newAgent(validationService);

        CorrectionResult result = agent.correctSQL(sql, "FY23 OLED出货量排名前3的产品系列是什么？", null);

        assertThat(result.isCorrected()).isTrue();
        assertThat(result.getCorrectedSQL()).contains("FROM (");
        assertThat(result.getCorrectedSQL()).contains("WHERE ranking <= 3");
        assertThat(result.getCorrectedSQL()).doesNotContain("WHERE ROW_NUMBER() OVER");
    }

    private SQLCorrectionAgent newAgent(SQLValidationService validationService) {
        SQLCorrectionAgent agent = new SQLCorrectionAgent(
                mock(DynamicChatClientFactory.class),
                mock(ModelOptionsProvider.class),
                validationService,
                mock(TracedChatClientService.class)
        );
        ReflectionTestUtils.setField(agent, "enabled", true);
        ReflectionTestUtils.setField(agent, "ruleBasedCorrectionEnabled", true);
        ReflectionTestUtils.setField(agent, "aiCorrectionEnabled", false);
        return agent;
    }
}

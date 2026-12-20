package com.chatbi.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "chatbi.experiment")
public class ExperimentProperties {

    private boolean enableSchemaContext = true;
    private boolean enableMcpTerms = true;
    private boolean enableMcpTime = true;
    private boolean enableMcpColMapping = true;
    private boolean enableMcpStrict = true;
    private boolean enableSqlCorrection = true;

    public boolean isEnableSchemaContext() {
        return enableSchemaContext;
    }

    public void setEnableSchemaContext(boolean enableSchemaContext) {
        this.enableSchemaContext = enableSchemaContext;
    }

    public boolean isEnableMcpTerms() {
        return enableMcpTerms;
    }

    public void setEnableMcpTerms(boolean enableMcpTerms) {
        this.enableMcpTerms = enableMcpTerms;
    }

    public boolean isEnableMcpTime() {
        return enableMcpTime;
    }

    public void setEnableMcpTime(boolean enableMcpTime) {
        this.enableMcpTime = enableMcpTime;
    }

    public boolean isEnableMcpColMapping() {
        return enableMcpColMapping;
    }

    public void setEnableMcpColMapping(boolean enableMcpColMapping) {
        this.enableMcpColMapping = enableMcpColMapping;
    }

    public boolean isEnableMcpStrict() {
        return enableMcpStrict;
    }

    public void setEnableMcpStrict(boolean enableMcpStrict) {
        this.enableMcpStrict = enableMcpStrict;
    }

    public boolean isEnableSqlCorrection() {
        return enableSqlCorrection;
    }

    public void setEnableSqlCorrection(boolean enableSqlCorrection) {
        this.enableSqlCorrection = enableSqlCorrection;
    }
}

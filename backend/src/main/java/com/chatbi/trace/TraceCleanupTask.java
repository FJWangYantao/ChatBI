package com.chatbi.trace;

import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Slf4j
@Component
public class TraceCleanupTask {
    private final TraceService traceService;

    public TraceCleanupTask(TraceService traceService) {
        this.traceService = traceService;
    }

    @Scheduled(cron = "0 0 3 * * *")
    public void cleanupExpiredTraces() {
        int deleted = traceService.deleteExpired();
        if (deleted > 0) {
            log.info("[TraceCleanup] deleted {} expired trace rows", deleted);
        }
    }
}

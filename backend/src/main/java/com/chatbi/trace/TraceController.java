package com.chatbi.trace;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/monitoring/traces")
public class TraceController {
    private final TraceService traceService;

    public TraceController(TraceService traceService) {
        this.traceService = traceService;
    }

    @GetMapping
    public ResponseEntity<?> list(
            @RequestParam(required = false) String conversationId,
            @RequestParam(defaultValue = "50") int limit) {
        if (!traceService.isEnabled()) {
            return ResponseEntity.ok(Map.of("enabled", false, "items", List.of()));
        }
        return ResponseEntity.ok(traceService.findSessions(conversationId, limit));
    }

    @GetMapping("/{traceId}")
    public ResponseEntity<?> detail(@PathVariable String traceId) {
        if (!traceService.isEnabled()) {
            return ResponseEntity.ok(Map.of("enabled", false));
        }
        return traceService.findDetail(traceId)
                .<ResponseEntity<?>>map(ResponseEntity::ok)
                .orElseGet(() -> ResponseEntity.notFound().build());
    }

    @DeleteMapping("/expired")
    public ResponseEntity<Map<String, Object>> deleteExpired() {
        int deleted = traceService.deleteExpired();
        return ResponseEntity.ok(Map.of("deleted", deleted));
    }
}

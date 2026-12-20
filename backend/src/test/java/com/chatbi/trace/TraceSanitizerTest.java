package com.chatbi.trace;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class TraceSanitizerTest {

    @Test
    void sanitizeJsonRedactsSensitiveKeysAndBearerTokens() {
        TraceSanitizer sanitizer = new TraceSanitizer(10_000);

        String sanitized = sanitizer.sanitize("""
                {"apiKey":"sk-secret123","nested":{"Authorization":"Bearer abc.def","normal":"keep"},"password":"pw"}
                """);

        assertTrue(sanitized.contains("\"normal\":\"keep\""));
        assertTrue(sanitized.contains("***REDACTED***"));
        assertFalse(sanitized.contains("sk-secret123"));
        assertFalse(sanitized.contains("Bearer abc.def"));
        assertFalse(sanitized.contains("\"pw\""));
    }

    @Test
    void sanitizeTextTruncatesOversizedPayloads() {
        TraceSanitizer sanitizer = new TraceSanitizer(20);

        String sanitized = sanitizer.sanitize("abcdefghijklmnopqrstuvwxyz");

        assertTrue(sanitized.startsWith("abcdefghijklmnopqrst"));
        assertTrue(sanitized.contains("[TRUNCATED originalLength=26]"));
    }
}

package com.chatbi.trace;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import java.util.Iterator;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Pattern;

@Component
public class TraceSanitizer {
    private static final String REDACTED = "***REDACTED***";
    private static final Set<String> SENSITIVE_KEYS = Set.of(
            "apikey", "api_key", "authorization", "password", "token", "secret", "key"
    );
    private static final Pattern BEARER_PATTERN = Pattern.compile("(?i)Bearer\\s+[^\\s\"']+");
    private static final Pattern OPENAI_KEY_PATTERN = Pattern.compile("sk-[A-Za-z0-9_\\-]{8,}");
    private static final Pattern ENV_KEY_PATTERN = Pattern.compile("(?i)(OPENROUTER_API_KEY|DEEPSEEK_API_KEY|OPENAI_API_KEY)\\s*[:=]\\s*[^\\s\"']+");

    private final ObjectMapper objectMapper = new ObjectMapper();
    private final int maxFieldChars;

    public TraceSanitizer(@Value("${chatbi.trace.max-field-chars:1048576}") int maxFieldChars) {
        this.maxFieldChars = maxFieldChars;
    }

    public String sanitize(String value) {
        if (value == null) {
            return null;
        }
        String sanitized = trySanitizeJson(value);
        if (sanitized == null) {
            sanitized = sanitizeText(value);
        }
        return truncate(sanitized);
    }

    private String trySanitizeJson(String value) {
        String trimmed = value.trim();
        if (!trimmed.startsWith("{") && !trimmed.startsWith("[")) {
            return null;
        }
        try {
            JsonNode root = objectMapper.readTree(value);
            sanitizeNode(root);
            return objectMapper.writeValueAsString(root);
        } catch (Exception ignored) {
            return null;
        }
    }

    private void sanitizeNode(JsonNode node) {
        if (node == null) {
            return;
        }
        if (node.isObject()) {
            ObjectNode objectNode = (ObjectNode) node;
            Iterator<String> fields = objectNode.fieldNames();
            while (fields.hasNext()) {
                String field = fields.next();
                if (SENSITIVE_KEYS.contains(field.toLowerCase(Locale.ROOT))) {
                    objectNode.put(field, REDACTED);
                } else {
                    JsonNode child = objectNode.get(field);
                    if (child != null && child.isTextual()) {
                        objectNode.put(field, sanitizeText(child.asText()));
                    } else {
                        sanitizeNode(child);
                    }
                }
            }
            return;
        }
        if (node.isArray()) {
            ArrayNode arrayNode = (ArrayNode) node;
            for (JsonNode child : arrayNode) {
                sanitizeNode(child);
            }
        }
    }

    private String sanitizeText(String value) {
        String result = BEARER_PATTERN.matcher(value).replaceAll(REDACTED);
        result = OPENAI_KEY_PATTERN.matcher(result).replaceAll(REDACTED);
        result = ENV_KEY_PATTERN.matcher(result).replaceAll("$1=" + REDACTED);
        return result;
    }

    private String truncate(String value) {
        if (value == null || maxFieldChars <= 0 || value.length() <= maxFieldChars) {
            return value;
        }
        return value.substring(0, maxFieldChars) + "\n[TRUNCATED originalLength=" + value.length() + "]";
    }
}

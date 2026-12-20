package com.chatbi;

import com.chatbi.config.ExperimentProperties;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.ai.autoconfigure.chat.client.ChatClientAutoConfiguration;
import org.springframework.ai.autoconfigure.openai.OpenAiAutoConfiguration;
import org.springframework.boot.context.properties.EnableConfigurationProperties;

@SpringBootApplication(exclude = {
        OpenAiAutoConfiguration.class,
        ChatClientAutoConfiguration.class
})
@EnableConfigurationProperties(ExperimentProperties.class)
public class ChatBiApplication {

    public static void main(String[] args) {
        SpringApplication.run(ChatBiApplication.class, args);
        System.out.println("""
            =====================================
            ChatBI 后端启动成功！
            访问地址: http://localhost:8080/api
            =====================================
            """);
    }
}

# ChatBI - 智能数据分析平台

基于 Spring AI + Next.js 的智能商业智能（BI）对话系统，通过自然语言与数据库交互，实现智能数据查询和分析。

## 📋 项目简介

ChatBI 是一个现代化的智能数据分析平台，允许用户通过自然语言对话的方式查询和分析数据。系统集成了 AI 大模型、意图识别、SQL 生成、代码执行等功能，提供流畅的数据分析体验。

### 核心功能

- 🤖 **自然语言交互** - 使用日常语言提问，无需学习 SQL
- 🧠 **智能意图识别** - 基于深度学习的意图分类和实体识别
- 📊 **数据可视化** - 自动生成图表展示查询结果
- 💻 **代码沙箱** - 安全的 Python 代码执行环境
- 📚 **知识库管理** - MCP 协议集成的知识图谱系统
- 🔄 **实时响应** - 流式输出，即时反馈

## 🏗️ 技术架构

### 后端技术栈

- **Spring Boot 3.3.0** - 核心框架
- **Spring AI 1.0.0-M4** - AI 集成框架
- **Java 17** - 开发语言
- **MySQL** - 数据存储
- **Python 3.x** - 意图识别和代码执行服务

### 前端技术栈

- **Next.js 14** - React 框架（App Router）
- **React 18** - UI 库
- **TypeScript** - 类型安全
- **Tailwind CSS** - 样式框架
- **Recharts** - 数据可视化

## 🚀 快速开始

### 前置要求

- **Node.js** 18+
- **Java** 17+ & Maven 3.6+
- **Python** 3.8+
- **MySQL** 8.0+
- 网络代理（默认 127.0.0.1:7890，可在启动脚本中修改）

### 1. 启动后端（一键脚本）

双击运行：

```
backend\start-all-services.bat
```

脚本会自动启动以下全部服务：

| 服务               | 端口 | 说明                     |
| ------------------ | ---- | ------------------------ |
| 意图识别服务       | 8001 | 需加载模型，约30秒       |
| 实体识别服务       | 8002 | 需加载模型，约30秒       |
| 沙箱执行服务       | 8003 | 首次启动自动创建虚拟环境 |
| MCP 知识库服务     | 8004 | 首次启动自动创建虚拟环境 |
| Spring Boot 主服务 | 8080 | Java 后端 API            |

### 2. 启动前端

```bash
cd frontend
npm install    # 首次启动需要安装依赖
npm run dev    # 启动开发服务器
```

访问 http://localhost:3000 即可使用

## 📁 项目结构

```
ChatBI/
├── backend/                    # 后端服务
│   ├── src/                    # Spring Boot 主服务
│   │   └── main/
│   │       ├── java/com/chatbi/
│   │       │   ├── controller/ # REST API 控制器
│   │       │   ├── service/    # 业务逻辑
│   │       │   ├── model/      # 数据模型
│   │       │   └── config/     # 配置类
│   │       └── resources/
│   │           └── application.properties
│   ├── intent-service/         # 意图识别服务（Python）
│   │   ├── intent_api.py       # 意图分类 API
│   │   ├── ner_api.py          # 命名实体识别 API
│   │   └── requirements.txt
│   ├── sandbox-service/        # 代码沙箱服务（Python）
│   │   ├── main.py             # 主服务
│   │   ├── executor.py         # 代码执行器
│   │   ├── validator.py        # 代码验证器
│   │   └── requirements.txt
│   ├── mcp-knowledge-server/   # 知识库服务
│   └── pom.xml                 # Maven 配置
├── frontend/                   # 前端应用
│   ├── app/                    # Next.js 页面
│   │   ├── layout.tsx          # 根布局
│   │   ├── page.tsx            # 主页（聊天界面）
│   │   └── globals.css         # 全局样式
│   ├── components/             # React 组件
│   │   └── Chat/               # 聊天相关组件
│   ├── lib/                    # 工具函数
│   ├── types/                  # TypeScript 类型定义
│   └── package.json            # 依赖配置
├── docs/                       # 文档
├── tests/                      # 测试文件
├── scripts/                    # 脚本工具
└── README.md                   # 项目说明
```

## 🔧 开发指南

### 环境变量配置

创建 `.env` 文件（不要提交到 Git）：

```bash
# 后端配置
SPRING_DATASOURCE_URL=jdbc:mysql://localhost:3306/chatbi
SPRING_DATASOURCE_USERNAME=your_username
SPRING_DATASOURCE_PASSWORD=your_password

# AI 配置
在前端配置，后端读取应用前端配置结果

# 服务端口
INTENT_SERVICE_PORT=5000
SANDBOX_SERVICE_PORT=5001
```

# 知情同意书通读认证系统

将知情同意从「签字即完成」改为「测试通过才有效」。

## 项目简介

患者阅读知情同意书后须回答3道理解测试题，全部通过才算有效知情。本系统生成哪些条款最容易让患者误解的统计报告，帮助医务科优化知情同意书文本。

核心功能：
- 知情同意书解析引擎：解析条款结构
- LLM测试题生成器：自动生成理解测试题
- 答题认证流程：验证患者是否真正理解
- Web界面：Streamlit患者端/医务科端
- FastAPI后端：API服务
- 统计分析报告：误解条款排行

## 技术栈

- **后端**：FastAPI + SQLAlchemy + SQLite
- **前端**：Streamlit
- **AI**：DeepSeek / Anthropic API（生成测试题和误解分析）
- **测试**：pytest

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 初始化数据库

```bash
python scripts/init_database.py
```

### 启动Web应用

```bash
streamlit run app.py
```

### 启动API服务

```bash
uvicorn api.main:app --reload
```

## 目录结构

```
consent-attestation-portal/
├── app.py              # Streamlit主应用
├── api/                # FastAPI后端
│   ├── main.py         # API主入口
│   ├── models.py       # Pydantic模型
│   ├── database.py     # 数据库依赖
│   └── health.py       # 健康检查
├── src/                # 核心模块
│   ├── consent_parser.py      # 知情同意书解析引擎
│   ├── question_generator.py   # LLM测试题生成器
│   ├── attestation_engine.py   # 答题认证引擎
│   ├── database.py            # 数据存储层
│   ├── analytics.py          # 统计分析模块
│   └── logging_config.py     # 日志配置
├── cli/                # 命令行工具
│   ├── report_tool.py       # 知情认证报告工具
│   └── generate_tool.py     # 测试题生成工具
├── data/               # 数据目录
│   ├── *.txt           # 知情同意书模板
│   └── pregenerated_questions.json  # 预生成测试题
├── templates/          # HTML模板
│   └── consent_viewer.html   # 患者端查看页面
├── scripts/            # 脚本
│   ├── init_database.py     # 数据库初始化
│   └── cleanup.py           # 清理脚本
└── tests/              # 测试目录
    ├── test_consent_parser.py
    ├── test_question_generator.py
    ├── test_attestation_engine.py
    ├── test_analytics.py
    └── test_patient_flow.py
```

## 使用说明

### 患者端

1. 选择知情同意书类型（手术/麻醉/输血）
2. 阅读条款内容（需滚动到底）
3. 回答测试题（每条款3题）
4. 查看认证结果

### 医务科端

1. 输入密码访问（默认：`admin` / `admin123`）
2. 查看误解统计报表
3. 导出CSV报告
4. 重新生成测试题

## API文档

### 基础信息

- **Base URL**: `http://localhost:8000`
- **认证**: 医务科端点需要HTTP Bearer认证（密码：`admin123`）

### 端点列表

#### 1. 创建知情流程
```
POST /consent/start
Body: {"patient_id": "P001", "patient_name": "张三", "template_name": "Surgery_consent_template.txt"}
Response: {"consent_id": 1, "status": "started"}
```

#### 2. 获取条款
```
GET /consent/{consent_id}/template
Response: {"clauses": [{"id": 1, "title": "手术目的", "content": "..."}]}
```

#### 3. 验证答案
```
POST /consent/{consent_id}/verify
Body: {"answers": [{"question_id": 1, "answer": "A"}, ...]}
Response: {"passed": true, "score": 9, "total": 9}
```

#### 4. 获取认证结果
```
GET /consent/{consent_id}/result
Response: {"passed": true, "score": 9, "total": 9, "timestamp": "..."}
```

#### 5. 获取误解统计（需认证）
```
GET /stats/misunderstanding
Headers: Authorization: Bearer admin123
Response: {"misunderstandings": [{"clause_id": 1, "misunderstanding_rate": 0.33, "total_attempts": 100}]}
```

#### 6. 生成文本报告（需认证）
```
GET /stats/report
Headers: Authorization: Bearer admin123
Response: {"report": "误解率最高的条款：...\n"}
```

### 健康检查
```
GET /health
Response: {"status": "healthy", "timestamp": "..."}
```

## CLI工具

### 报告工具

```bash
# 查看误解统计摘要
python -m cli.report_tool --stats

# 导出CSV报告
python -m cli.report_tool --export-csv

# 导出HTML报告
python -m cli.report_tool --export-html
```

### 测试题生成工具

```bash
# 生成测试题
python -m cli.generate_tool --template Surgery_consent_template.txt --n 3

# 指定输出文件
python -m cli.generate_tool --template Surgery_consent_template.txt --n 3 --output data/questions.json
```

## 贡献指南

欢迎提交Issue和Pull Request！

1. Fork本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建Pull Request

## 许可证

本项目仅供研究和学习使用。

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAUqvbWW92zabJdCmN3CSwpsVM6sd` |
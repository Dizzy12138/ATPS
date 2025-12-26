# ATPS Platform - 高分子相分离知识平台

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/docker-required-blue.svg)](https://www.docker.com/)

> 从文献中提取数据，构建知识图谱，实现智能实验推理的高分子材料科学平台

---

## 📋 项目概述

ATPS Platform（水性两相系统知识平台）是一个创新的材料信息学系统，通过AI技术从海量高分子文献中提取实验数据，构建知识图谱，并实现智能推理，帮助科研人员：

- 🔍 **快速检索**: 多属性组合查询，精准定位候选材料
- 🧠 **智能推理**: 预测未知物质组合的相互作用可能性
- 🌉 **知识发现**: 通过"岛屿搭桥"算法发现隐藏关联
- 🔄 **跨领域迁移**: 推荐材料的创新应用场景

### 核心功能

#### 1. 数据提取Agent
- PDF文献自动解析（OCR + LLM）
- 实体识别（物质、属性、实验条件）
- 数据清洗（同义词归一化、单位标准化）
- 相图数据数字化

#### 2. 对话推理Agent
- 自然语言查询
- 多维度属性匹配
- 基于知识图谱的复杂推理
- 可解释的证据链生成

#### 3. 三大创新点
- **多属性交叉查询**: 向量化编码 + 相似度检索
- **岛屿搭桥算法**: Node2Vec + 链接预测
- **跨领域迁移**: 协同过滤 + 知识迁移

---

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────┐
│              前端 (Next.js)                      │
│  - 知识图谱可视化 (D3.js/Three.js)               │
│  - 对话界面 (WebSocket)                          │
│  - 相图展示 (ECharts)                            │
└─────────────────────────────────────────────────┘
                     ↓ REST API / WebSocket
┌─────────────────────────────────────────────────┐
│           后端 (FastAPI + Celery)                │
│  - 提取Agent (Gemini 2.0 Flash)                  │
│  - 对话Agent (Gemini 2.0 Pro)                   │
│  - 推理引擎 (Node2Vec + 图算法)                  │
└─────────────────────────────────────────────────┘
           ↓                           ↓
┌──────────────────┐       ┌──────────────────────┐
│  PostgreSQL      │       │  Neo4j               │
│  - 结构化数据    │       │  - 知识图谱          │
│  - 相图数据      │       │  - GDS算法引擎       │
│  - pgvector      │       │  - APOC扩展          │
└──────────────────┘       └──────────────────────┘
```

---

## 🚀 快速开始

### 前置要求

- Docker Desktop >= 20.10
- Python >= 3.11
- 至少 8GB RAM

### 一键启动

```bash
# 1. 克隆项目
git clone <repository-url>
cd ATPS

# 2. 启动基础设施
docker-compose up -d

# 3. 安装Python依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env，设置 GEMINI_API_KEY

# 5. 验证环境
python scripts/verify_environment.py

# 6. 启动API服务器
uvicorn main:app --reload
```

访问：
- **API文档**: http://localhost:8000/docs
- **Neo4j Browser**: http://localhost:7474
- **pgAdmin**: http://localhost:5050

详细步骤请参考 [**QUICKSTART.md**](docs/QUICKSTART.md)

---

## 📚 文档

- [**技术架构设计**](docs/implementation_plan.md) - 完整架构方案
- [**API接口规范**](docs/api-specification.md) - RESTful API文档
- [**前端设计规范**](docs/frontend-design.md) - UI/UX设计
- [**数据标注指南**](docs/data-annotation-guidelines.md) - 标注规范
- [**专利技术方案**](docs/patent-technical-proposals.md) - 三大创新点
- [**快速启动指南**](docs/QUICKSTART.md) - 环境搭建

---

## 🗂️ 项目结构

```
ATPS/
├── docs/                    # 文档
│   ├── implementation_plan.md
│   ├── api-specification.md
│   ├── frontend-design.md
│   └── ...
├── scripts/                 # 脚本
│   ├── init-postgres.sql
│   ├── init-neo4j.cypher
│   └── verify_environment.py
├── src/                     # 源代码 (待创建)
│   ├── api/                 # FastAPI路由
│   ├── agents/              # AI Agents
│   ├── models/              # 数据模型
│   ├── services/            # 业务逻辑
│   └── utils/               # 工具函数
├── tests/                   # 测试
├── data/                    # 数据存储
│   ├── uploads/
│   ├── pdfs/
│   └── markdowns/
├── docker-compose.yml       # Docker编排
├── requirements.txt         # Python依赖
├── .env.example             # 环境配置模板
└── README.md                # 本文件
```

---

## 🧪 API示例

### 1. 上传PDF文献

```bash
curl -X POST "http://localhost:8000/api/v1/papers/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@paper.pdf" \
  -F 'metadata={"title":"Phase separation in PEG-Dextran","year":2023}'
```

### 2. 智能对话查询

```bash
curl -X POST "http://localhost:8000/api/v1/chat/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "我有高分子A（耐酸），帮我找个能形成ATPS的B",
    "context": {"substance_a_properties": {"acid_resistant": true}}
  }'
```

### 3. 知识图谱查询

```cypher
// 在Neo4j Browser中执行
MATCH (a:Substance)-[r:FORMS_ATPS_WITH]->(b:Substance)
WHERE r.experiment_count > 10
RETURN a.name, b.name, r.avg_temperature, r.avg_ph
ORDER BY r.experiment_count DESC
LIMIT 20;
```

---

## 🔬 开发路线图

### Phase 1: MVP (3个月) ✅ 设计完成
- [x] 技术架构设计
- [x] API接口规范
- [x] 数据库Schema
- [x] 环境搭建
- [ ] 提取Agent开发
- [ ] 基础对话功能

### Phase 2: 推理增强 (2个月)
- [ ] 知识图谱集成
- [ ] Node2Vec链接预测
- [ ] 复杂推理机制
- [ ] Web界面开发

### Phase 3: 产业化 (持续)
- [ ] 跨领域推荐系统
- [ ] 多子领域扩展
- [ ] 专利申请
- [ ] 产品化部署

---

## 🤝 贡献指南

欢迎贡献！请遵循以下步骤：

1. Fork本仓库
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送分支 (`git push origin feature/AmazingFeature`)
5. 提交Pull Request

### 代码规范

```bash
# 格式化代码
black src/ tests/

# 类型检查
mypy src/

# 运行测试
pytest tests/ -v --cov
```

---

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 🙏 致谢

- **Google Gemini API** - LLM推理引擎
- **Neo4j** - 图数据库
- **PostgreSQL** - 关系型数据库
- **PubChem** - 化学物质数据库

---

## 📧 联系方式

- **项目负责人**: ATPS Platform Team
- **邮箱**: team@atps-platform.org
- **官网**: https://atps-platform.org (待上线)

---

<div align="center">
  <sub>Built with ❤️ by the ATPS Platform Team</sub>
</div>

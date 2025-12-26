# ATPS平台 - 快速启动指南

## 概述

本指南将帮助您快速搭建ATPS平台的开发环境并进行首次验证。

---

## 前置要求

### 必需软件

- **Docker Desktop**: 版本 >= 20.10
- **Python**: 版本 >= 3.11
- **Git**: 用于克隆代码库

### 系统要求

- **内存**: 至少 8GB RAM（推荐 16GB）
- **磁盘**: 至少 20GB 可用空间
- **操作系统**: macOS / Linux / Windows (WSL2)

---

## 快速启动步骤

### 1. 启动基础设施服务

```bash
# 进入项目目录
cd /Users/edy/ATPS

# 启动所有Docker服务
docker-compose up -d

# 查看服务状态
docker-compose ps
```

**预期输出**：
```
NAME                COMMAND                  STATUS         PORTS
atps-postgres       "docker-entrypoint.s…"   Up (healthy)   0.0.0.0:5432->5432/tcp
atps-neo4j          "tini -g -- /startup…"   Up (healthy)   0.0.0.0:7474->7474/tcp, 0.0.0.0:7687->7687/tcp
atps-redis          "docker-entrypoint.s…"   Up (healthy)   0.0.0.0:6379->6379/tcp
atps-rabbitmq       "docker-entrypoint.s…"   Up (healthy)   0.0.0.0:5672->5672/tcp, 0.0.0.0:15672->15672/tcp
atps-pgadmin        "/entrypoint.sh"         Up             0.0.0.0:5050->80/tcp
```

### 2. 等待服务健康检查通过

```bash
# 查看日志（确保初始化完成）
docker-compose logs -f postgres neo4j

# 按 Ctrl+C 退出日志查看
```

**关键日志**：
- PostgreSQL: `ATPS Platform Database Initialized!`
- Neo4j: `Started.`

### 3. 设置环境变量

```bash
# 复制环境配置模板
cp .env.example .env

# 编辑配置文件
nano .env  # 或使用其他编辑器
```

**必须修改的配置**：
```bash
# 在 .env 文件中设置您的Gemini API密钥
GEMINI_API_KEY=YOUR_ACTUAL_API_KEY_HERE
```

### 4. 安装Python依赖

```bash
# 创建虚拟环境（推荐）
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

**requirements.txt 内容**：
```txt
# Web框架
fastapi==0.109.0
uvicorn[standard]==0.27.0
pydantic==2.5.0
pydantic-settings==2.1.0

# 数据库
psycopg2-binary==2.9.9
sqlalchemy==2.0.25
neo4j==5.16.0
redis==5.0.1

# 任务队列
celery==5.3.6
pika==1.3.2

# LLM
google-generativeai==0.3.2

# OCR
paddleocr==2.7.0
pytesseract==0.3.10

# 化学计算
rdkit==2023.9.4

# 工具库
python-dotenv==1.0.0
colorama==0.4.6
requests==2.31.0
```

### 5. 验证环境

```bash
# 运行环境验证脚本
python scripts/verify_environment.py
```

**成功输出示例**：
```
============================================================
  ATPS Platform Environment Verification
============================================================

正在检查基础设施服务...

✓ PostgreSQL数据库............................. OK
  → PostgreSQL 15.5, 14个表
✓ Neo4j图数据库................................. OK
  → Neo4j 5.15.0, 13个节点, 267个GDS过程
✓ Redis缓存..................................... OK
  → Redis 7.2.3, 内存使用: 1.2M
✓ RabbitMQ消息队列.............................. OK
  → RabbitMQ 3.12.10

正在检查应用环境...

✓ 目录结构...................................... OK
  → 5个必要目录已就绪
✓ Python依赖包.................................. OK
  → 9个核心包已安装

============================================================
  ✓ 所有检查通过！(6/6)

  🚀 环境已就绪，可以开始开发！

  下一步：
    1. 复制 .env.example 为 .env 并配置Gemini API密钥
    2. 运行 'python -m pytest tests/' 执行单元测试
    3. 运行 'python main.py' 启动API服务器
============================================================
```

---

## 访问管理界面

### PostgreSQL - pgAdmin

- **URL**: http://localhost:5050
- **邮箱**: admin@atps.com
- **密码**: atps_admin_2025

**添加服务器连接**：
1. 右键 "Servers" → "Register" → "Server"
2. 名称: ATPS Production
3. Connection标签:
   - Host: postgres（Docker网络内）或 localhost（本地）
   - Port: 5432
   - Database: atps_db
   - Username: atps_user
   - Password: atps_password_2025

### Neo4j Browser

- **URL**: http://localhost:7474
- **用户名**: neo4j
- **密码**: atps_neo4j_2025

**测试查询**：
```cypher
// 查看所有物质节点
MATCH (s:Substance)
RETURN s LIMIT 10;

// 查看ATPS伙伴关系
MATCH (s1:Substance)-[r:FORMS_ATPS_WITH]->(s2:Substance)
RETURN s1.name, s2.name, r.experiment_count;
```

### RabbitMQ Management

- **URL**: http://localhost:15672
- **用户名**: atps_user
- **密码**: atps_rabbitmq_2025

---

## 初始化Neo4j（手动执行Cypher脚本）

```bash
# 方法1: 通过Neo4j Browser执行
# 1. 打开 http://localhost:7474
# 2. 复制 scripts/init-neo4j.cypher 的内容
# 3. 粘贴到查询框执行

# 方法2: 使用cypher-shell命令行
docker exec -it atps-neo4j cypher-shell -u neo4j -p atps_neo4j_2025 < scripts/init-neo4j.cypher
```

---

## 常见问题排查

### 问题1: Docker服务启动失败

**症状**: `docker-compose up -d` 报错

**解决方案**：
```bash
# 检查Docker是否运行
docker info

# 检查端口占用
lsof -i :5432  # PostgreSQL
lsof -i :7474  # Neo4j HTTP
lsof -i :7687  # Neo4j Bolt

# 如果端口被占用，修改docker-compose.yml中的端口映射
```

### 问题2: PostgreSQL健康检查失败

**症状**: `docker-compose ps` 显示postgres为unhealthy

**解决方案**：
```bash
# 查看详细日志
docker-compose logs postgres

# 检查初始化脚本是否执行
docker exec -it atps-postgres psql -U atps_user -d atps_db -c "\dt"

# 如果表未创建，手动执行初始化
docker exec -i atps-postgres psql -U atps_user -d atps_db < scripts/init-postgres.sql
```

### 问题3: Neo4j内存不足

**症状**: Neo4j启动缓慢或崩溃

**解决方案**：
```bash
# 在docker-compose.yml中调整内存设置
# 修改这两行：
NEO4J_dbms_memory_heap_max__size: 1G  # 从2G降至1G
NEO4J_dbms_memory_pagecache_size: 512M  # 从1G降至512M

# 重启服务
docker-compose restart neo4j
```

### 问题4: Python包安装失败

**症状**: `pip install rdkit` 失败

**解决方案**：
```bash
# rdkit需要conda安装（推荐）
conda install -c conda-forge rdkit

# 或者使用预编译wheel
pip install rdkit-pypi
```

### 问题5: Gemini API调用失败

**症状**: 环境验证通过，但API调用报错

**检查清单**：
1. 确认 `.env` 文件中 `GEMINI_API_KEY` 已正确设置
2. 测试API密钥：
   ```bash
   curl -H "Content-Type: application/json" \
        -d '{"contents":[{"parts":[{"text":"Hello"}]}]}' \
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key=YOUR_API_KEY"
   ```
3. 检查网络连接和代理设置

---

## 停止和清理环境

```bash
# 停止所有服务（保留数据）
docker-compose stop

# 停止并删除容器（保留数据卷）
docker-compose down

# 完全清理（包括数据卷，谨慎使用！）
docker-compose down -v

# 查看数据卷占用
docker volume ls
docker system df
```

---

## 下一步

环境搭建完成后，您可以：

1. **运行测试**: 确保核心功能正常
   ```bash
   python -m pytest tests/ -v
   ```

2. **启动开发服务器**: 开始API开发
   ```bash
   python main.py
   # 或使用热重载
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

3. **浏览API文档**: 
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

4. **开始数据导入**: 上传测试PDF文献
   ```bash
   curl -X POST "http://localhost:8000/api/v1/papers/upload" \
        -H "Content-Type: multipart/form-data" \
        -F "file=@test_paper.pdf"
   ```

---

## 技术支持

如遇到其他问题，请：

1. 查看完整日志: `docker-compose logs`
2. 参考文档: `/docs` 目录
3. 提交Issue: （项目GitHub链接）

---

**文档版本**: v1.0  
**最后更新**: 2025-12-26  
**维护者**: ATPS Platform Team

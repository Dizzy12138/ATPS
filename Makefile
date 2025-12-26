# ATPS Platform Makefile
# 便捷命令集合

.PHONY: help setup start stop restart logs clean verify test

# 默认目标：显示帮助
help:
	@echo "ATPS Platform - 可用命令:"
	@echo ""
	@echo "  make setup      - 初始化项目环境"
	@echo "  make start      - 启动所有服务"
	@echo "  make stop       - 停止所有服务"
	@echo "  make restart    - 重启所有服务"
	@echo "  make logs       - 查看服务日志"
	@echo "  make verify     - 验证环境配置"
	@echo "  make test       - 运行测试"
	@echo "  make clean      - 清理环境（保留数据）"
	@echo "  make clean-all  - 完全清理（删除数据）"
	@echo "  make shell-pg   - 进入PostgreSQL shell"
	@echo "  make shell-neo  - 进入Neo4j shell"
	@echo "  make format     - 格式化代码"
	@echo ""

# 初始化项目
setup:
	@echo "🚀 初始化ATPS Platform环境..."
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "✓ 已创建 .env 文件"; \
		echo "⚠️  请编辑 .env 并设置 GEMINI_API_KEY"; \
	fi
	@echo "📦 安装Python依赖..."
	@pip install -r requirements.txt
	@echo "🐳 启动Docker服务..."
	@docker-compose up -d
	@echo "⏳ 等待服务启动（30秒）..."
	@sleep 30
	@echo "✓ 环境初始化完成！"
	@echo ""
	@echo "下一步: 运行 'make verify' 验证环境"

# 启动服务
start:
	@echo "🐳 启动所有Docker服务..."
	@docker-compose up -d
	@echo "✓ 服务已启动"
	@docker-compose ps

# 停止服务
stop:
	@echo "🛑 停止所有服务..."
	@docker-compose stop
	@echo "✓ 服务已停止"

# 重启服务
restart:
	@echo "🔄 重启所有服务..."
	@docker-compose restart
	@echo "✓ 服务已重启"

# 查看日志
logs:
	@docker-compose logs -f

# 查看特定服务日志
logs-pg:
	@docker-compose logs -f postgres

logs-neo:
	@docker-compose logs -f neo4j

logs-redis:
	@docker-compose logs -f redis

# 验证环境
verify:
	@echo "🔍 验证环境配置..."
	@python scripts/verify_environment.py

# 运行测试
test:
	@echo "🧪 运行测试..."
	@python -m pytest tests/ -v --cov

# 进入PostgreSQL shell
shell-pg:
	@docker exec -it atps-postgres psql -U atps_user -d atps_db

# 进入Neo4j shell
shell-neo:
	@docker exec -it atps-neo4j cypher-shell -u neo4j -p atps_neo4j_2025

# 进入Redis CLI
shell-redis:
	@docker exec -it atps-redis redis-cli -a atps_redis_2025

# 代码格式化
format:
	@echo "🎨 格式化代码..."
	@black src/ tests/
	@isort src/ tests/
	@echo "✓ 代码格式化完成"

# 类型检查
typecheck:
	@echo "🔍 类型检查..."
	@mypy src/

# 清理（保留数据）
clean:
	@echo "🧹 清理环境（保留数据）..."
	@docker-compose down
	@echo "✓ 容器已删除，数据卷保留"

# 完全清理（删除数据）
clean-all:
	@echo "⚠️  警告：此操作将删除所有数据！"
	@read -p "确认继续？(yes/no): " confirm; \
	if [ "$$confirm" = "yes" ]; then \
		docker-compose down -v; \
		rm -rf data/uploads/* data/pdfs/* data/markdowns/*; \
		echo "✓ 完全清理完成"; \
	else \
		echo "已取消"; \
	fi

# 备份数据库
backup:
	@echo "💾 备份数据库..."
	@mkdir -p backups
	@docker exec atps-postgres pg_dump -U atps_user atps_db > backups/postgres_backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "✓ PostgreSQL备份完成"
	@docker exec atps-neo4j neo4j-admin dump --database=neo4j --to=/backups/neo4j_backup_$$(date +%Y%m%d_%H%M%S).dump
	@echo "✓ Neo4j备份完成"

# 查看系统资源使用
stats:
	@echo "📊 Docker资源使用:"
	@docker stats --no-stream

# 构建文档
docs:
	@echo "📚 生成API文档..."
	@echo "访问 http://localhost:8000/docs 查看Swagger文档"

# 开发模式（热重载）
dev:
	@echo "🔥 启动开发服务器（热重载）..."
	@uvicorn main:app --reload --host 0.0.0.0 --port 8000

# 生产模式
prod:
	@echo "🚀 启动生产服务器..."
	@gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

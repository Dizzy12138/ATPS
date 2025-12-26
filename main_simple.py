"""
ATPS Platform - 简化版主应用入口（无数据库依赖）
FastAPI应用程序
"""

from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import time
import uuid

from src.config import settings


# ===========================================
# 生命周期管理
# ===========================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    print("🚀 ATPS Platform 启动中（简化模式）...")
    print(f"环境: {settings.environment}")
    print(f"调试模式: {settings.debug}")
    print("✓ ATPS Platform 已启动")
    
    yield
    
    # 关闭时执行
    print("🛑 ATPS Platform 关闭中...")
    print("✓ ATPS Platform 已关闭")


# ===========================================
# 创建FastAPI应用
# ===========================================

app = FastAPI(
    title=settings.app_name,
    description="高分子相分离知识平台 API（简化模式）",
    version="1.0.0",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    lifespan=lifespan
)


# ===========================================
# 中间件配置
# ===========================================

# CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 请求日志中间件
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """记录所有请求"""
    request_id = str(uuid.uuid4())
    start_time = time.time()
    
    # 添加request_id到请求状态
    request.state.request_id = request_id
    
    # 处理请求
    response = await call_next(request)
    
    # 计算处理时间
    process_time = (time.time() - start_time) * 1000  # 转换为毫秒
    
    # 添加自定义头
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = f"{process_time:.2f}ms"
    
    # 打印日志
    if settings.debug:
        print(
            f"[{request.method}] {request.url.path} "
            f"- {response.status_code} - {process_time:.2f}ms"
        )
    
    return response


# ===========================================
# 基础路由
# ===========================================

@app.get("/", include_in_schema=False)
async def root():
    """根路径"""
    return {
        "message": "欢迎使用 ATPS Platform API",
        "version": "1.0.0",
        "mode": "simplified",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", tags=["System"])
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "mode": "simplified",
        "services": {
            "api": True,
            "database": False,
            "neo4j": False,
            "redis": False
        },
        "timestamp": datetime.utcnow()
    }


@app.get("/ping", tags=["System"])
async def ping():
    """简单的ping端点"""
    return {"message": "pong"}


# ===========================================
# 启动脚本
# ===========================================

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main_simple:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )

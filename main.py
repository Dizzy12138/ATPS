"""
ATPS Platform - 主应用入口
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
from src.database import check_db_connection, close_db_connections, init_db
from src.models.schema import HealthCheckResponse, ErrorResponse


# ===========================================
# 生命周期管理
# ===========================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    print("🚀 ATPS Platform 启动中...")
    print(f"环境: {settings.environment}")
    print(f"调试模式: {settings.debug}")
    
    # 检查数据库连接
    if not check_db_connection():
        print("⚠️  数据库连接失败，请检查配置")
    
    # 如果需要，初始化数据库表
    if settings.environment == "development":
        try:
            init_db()
        except Exception as e:
            print(f"数据库初始化跳过: {e}")
    
    print("✓ ATPS Platform 已启动")
    
    yield
    
    # 关闭时执行
    print("🛑 ATPS Platform 关闭中...")
    close_db_connections()
    print("✓ ATPS Platform 已关闭")


# ===========================================
# 创建FastAPI应用
# ===========================================

app = FastAPI(
    title=settings.app_name,
    description="高分子相分离知识平台 API",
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
# 异常处理
# ===========================================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """处理请求验证错误"""
    errors = exc.errors()
    first_error = errors[0] if errors else {}
    
    error_response = ErrorResponse(
        code="VALIDATION_ERROR",
        message="请求参数验证失败",
        details={
            "field": ".".join(str(x) for x in first_error.get("loc", [])),
            "expected": first_error.get("type", ""),
        },
        request_id=request.state.request_id,
        timestamp=datetime.utcnow()
    )
    
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=error_response.model_dump()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """处理通用异常"""
    error_response = ErrorResponse(
        code="INTERNAL_ERROR",
        message=str(exc) if settings.debug else "服务器内部错误",
        request_id=getattr(request.state, "request_id", "unknown"),
        timestamp=datetime.utcnow()
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_response.model_dump()
    )


# ===========================================
# 路由导入
# ===========================================

from src.api.routes import substances, papers, chat

app.include_router(
    substances.router,
    prefix="/api/v1/substances",
    tags=["Substances"]
)

app.include_router(
    papers.router,
    prefix="/api/v1/papers",
    tags=["Papers"]
)

app.include_router(
    chat.router,
    prefix="/api/v1/chat",
    tags=["Chat"]
)

# 待实现的路由（后续添加）
# from src.api.routes import graph
# app.include_router(graph.router, prefix="/api/v1/graph", tags=["Graph"])


# ===========================================
# 基础路由
# ===========================================

@app.get("/", include_in_schema=False)
async def root():
    """根路径"""
    return {
        "message": "欢迎使用 ATPS Platform API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", response_model=HealthCheckResponse, tags=["System"])
async def health_check():
    """健康检查"""
    from src.database import neo4j_conn, redis_conn
    
    services = {
        "database": True,  # PostgreSQL
        "neo4j": False,
        "redis": False,
    }
    
    # 检查Neo4j
    try:
        services["neo4j"] = neo4j_conn.verify_connectivity()
    except Exception:
        pass
    
    # 检查Redis
    try:
        services["redis"] = redis_conn.ping()
    except Exception:
        pass
    
    overall_status = "healthy" if all(services.values()) else "degraded"
    
    return HealthCheckResponse(
        status=overall_status,
        version="1.0.0",
        services=services,
        timestamp=datetime.utcnow()
    )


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
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )

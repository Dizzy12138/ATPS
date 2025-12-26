"""
ATPS Platform 配置管理
使用 pydantic-settings 管理环境变量
"""

from typing import List, Union
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator


class Settings(BaseSettings):
    """应用配置"""
    
    # 应用基础配置
    app_name: str = "ATPS Platform"
    environment: str = Field(default="development", env="ENVIRONMENT")
    debug: bool = Field(default=True, env="DEBUG")
    
    # API配置
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    api_workers: int = Field(default=4, env="API_WORKERS")
    
    # 数据库配置
    database_url: str = Field(
        default="postgresql://atps_user:atps_password_2025@localhost:5432/atps_db",
        env="DATABASE_URL"
    )
    db_pool_size: int = Field(default=20, env="DB_POOL_SIZE")
    db_max_overflow: int = Field(default=10, env="DB_MAX_OVERFLOW")
    
    # Neo4j配置
    neo4j_uri: str = Field(default="bolt://localhost:7687", env="NEO4J_URI")
    neo4j_user: str = Field(default="neo4j", env="NEO4J_USER")
    neo4j_password: str = Field(default="atps_neo4j_2025", env="NEO4J_PASSWORD")
    
    # Redis配置
    redis_host: str = Field(default="localhost", env="REDIS_HOST")
    redis_port: int = Field(default=6379, env="REDIS_PORT")
    redis_password: str = Field(default="atps_redis_2025", env="REDIS_PASSWORD")
    redis_db: int = Field(default=0, env="REDIS_DB")
    
    # Gemini API配置
    gemini_api_key: str = Field(default="", env="GEMINI_API_KEY")
    gemini_flash_model: str = Field(
        default="gemini-2.0-flash-exp",
        env="GEMINI_FLASH_MODEL"
    )
    gemini_pro_model: str = Field(
        default="gemini-2.0-pro-exp",
        env="GEMINI_PRO_MODEL"
    )
    gemini_max_retries: int = Field(default=3, env="GEMINI_MAX_RETRIES")
    gemini_timeout: int = Field(default=60, env="GEMINI_TIMEOUT")
    
    # 本地/远程模型配置（Ollama兼容API）
    # 支持配置多个模型服务器，用逗号分隔
    ollama_enabled: bool = Field(default=True, env="OLLAMA_ENABLED")
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        env="OLLAMA_BASE_URL",
        description="Ollama API地址，支持远程部署"
    )
    ollama_model_name: str = Field(default="qwen2.5:14b", env="OLLAMA_MODEL_NAME")
    ollama_embedding_model: str = Field(default="nomic-embed-text", env="OLLAMA_EMBEDDING_MODEL")
    ollama_timeout: int = Field(default=120, env="OLLAMA_TIMEOUT")
    
    # 额外的模型API端点（可选，用于负载均衡或多模型支持）
    # 格式: name1=url1,name2=url2
    extra_model_endpoints: str = Field(
        default="",
        env="EXTRA_MODEL_ENDPOINTS",
        description="额外的模型API端点，格式: extraction=http://192.168.1.100:11434,reasoning=http://192.168.1.101:8000"
    )
    
    # vLLM配置（可选，高性能推理）
    vllm_enabled: bool = Field(default=False, env="VLLM_ENABLED")
    vllm_base_url: str = Field(
        default="http://localhost:8000",
        env="VLLM_BASE_URL",
        description="vLLM API地址，支持远程部署"
    )
    vllm_model_name: str = Field(default="Qwen/Qwen2.5-14B-Instruct", env="VLLM_MODEL_NAME")
    vllm_timeout: int = Field(default=120, env="VLLM_TIMEOUT")
    
    # LLM路由策略
    default_extraction_provider: str = Field(default="ollama", env="DEFAULT_EXTRACTION_PROVIDER")
    default_reasoning_provider: str = Field(default="gemini", env="DEFAULT_REASONING_PROVIDER")
    default_embedding_provider: str = Field(default="ollama", env="DEFAULT_EMBEDDING_PROVIDER")
    
    # 安全配置
    secret_key: str = Field(
        default="your-secret-key-please-change-in-production",
        env="SECRET_KEY"
    )
    jwt_secret: str = Field(
        default="your-jwt-secret-please-change-in-production",
        env="JWT_SECRET"
    )
    jwt_algorithm: str = Field(default="HS256", env="JWT_ALGORITHM")
    jwt_expiration_hours: int = Field(default=24, env="JWT_EXPIRATION_HOURS")
    
    # CORS配置
    cors_allowed_origins: str = Field(
        default="http://localhost:3000,http://localhost:8000",
        env="CORS_ALLOWED_ORIGINS"
    )
    
    # 文件存储配置
    upload_dir: str = Field(default="./data/uploads", env="UPLOAD_DIR")
    pdf_storage_dir: str = Field(default="./data/pdfs", env="PDF_STORAGE_DIR")
    markdown_storage_dir: str = Field(
        default="./data/markdowns",
        env="MARKDOWN_STORAGE_DIR"
    )
    max_upload_size_mb: int = Field(default=50, env="MAX_UPLOAD_SIZE_MB")
    
    # OCR配置
    ocr_engine: str = Field(default="paddleocr", env="OCR_ENGINE")
    paddleocr_lang: str = Field(default="ch", env="PADDLEOCR_LANG")
    
    # Celery配置
    celery_broker_url: str = Field(
        default="amqp://atps_user:atps_rabbitmq_2025@localhost:5672//",
        env="CELERY_BROKER_URL"
    )
    celery_result_backend: str = Field(
        default="redis://:atps_redis_2025@localhost:6379/1",
        env="CELERY_RESULT_BACKEND"
    )
    task_timeout: int = Field(default=3600, env="TASK_TIMEOUT")
    task_max_retries: int = Field(default=3, env="TASK_MAX_RETRIES")
    
    # 日志配置
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: str = Field(default="./logs/atps.log", env="LOG_FILE")
    log_max_bytes: int = Field(default=10485760, env="LOG_MAX_BYTES")
    log_backup_count: int = Field(default=5, env="LOG_BACKUP_COUNT")
    
    # 缓存配置
    pubchem_cache_ttl: int = Field(default=86400, env="PUBCHEM_CACHE_TTL")
    query_cache_ttl: int = Field(default=3600, env="QUERY_CACHE_TTL")
    
    # 性能配置
    max_concurrent_uploads: int = Field(default=5, env="MAX_CONCURRENT_UPLOADS")
    max_concurrent_extractions: int = Field(
        default=3,
        env="MAX_CONCURRENT_EXTRACTIONS"
    )
    
    def get_cors_origins_list(self) -> List[str]:
        """获取CORS origins列表"""
        if isinstance(self.cors_allowed_origins, str):
            return [origin.strip() for origin in self.cors_allowed_origins.split(',') if origin.strip()]
        return []
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"  # 忽略额外的字段


# 全局配置实例
settings = Settings()

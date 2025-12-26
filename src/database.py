"""
数据库连接管理
"""

from contextlib import contextmanager
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from neo4j import GraphDatabase
import redis

from src.config import settings


# ===========================================
# PostgreSQL连接
# ===========================================

# 创建数据库引擎
engine = create_engine(
    settings.database_url,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_pre_ping=True,  # 连接前测试可用性
    echo=settings.debug,  # 开发环境显示SQL
)

# 创建Session工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    获取数据库会话（依赖注入）
    
    用法：
    @app.get("/")
    def read_root(db: Session = Depends(get_db)):
        ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_context():
    """
    获取数据库会话（上下文管理器）
    
    用法：
    with get_db_context() as db:
        ...
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# ===========================================
# Neo4j连接
# ===========================================

class Neo4jConnection:
    """Neo4j数据库连接管理"""
    
    def __init__(self):
        self.driver = None
        self.connect()
    
    def connect(self):
        """建立连接"""
        self.driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password)
        )
    
    def close(self):
        """关闭连接"""
        if self.driver:
            self.driver.close()
    
    def verify_connectivity(self):
        """验证连接"""
        with self.driver.session() as session:
            result = session.run("RETURN 1 AS num")
            return result.single()["num"] == 1
    
    def session(self):
        """获取会话"""
        return self.driver.session()
    
    @contextmanager
    def get_session(self):
        """获取会话上下文管理器"""
        session = self.driver.session()
        try:
            yield session
        finally:
            session.close()


# 全局Neo4j连接实例
neo4j_conn = Neo4jConnection()


def get_neo4j():
    """获取Neo4j会话（依赖注入）"""
    with neo4j_conn.get_session() as session:
        yield session


# ===========================================
# Redis连接
# ===========================================

class RedisConnection:
    """Redis连接管理"""
    
    def __init__(self):
        self.client = None
        self.connect()
    
    def connect(self):
        """建立连接"""
        self.client = redis.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            password=settings.redis_password,
            db=settings.redis_db,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
        )
    
    def close(self):
        """关闭连接"""
        if self.client:
            self.client.close()
    
    def ping(self) -> bool:
        """测试连接"""
        try:
            return self.client.ping()
        except Exception:
            return False
    
    def get(self, key: str) -> str:
        """获取值"""
        return self.client.get(key)
    
    def set(self, key: str, value: str, ex: int = None):
        """设置值"""
        return self.client.set(key, value, ex=ex)
    
    def delete(self, key: str):
        """删除键"""
        return self.client.delete(key)


# 全局Redis连接实例
redis_conn = RedisConnection()


def get_redis():
    """获取Redis客户端（依赖注入）"""
    return redis_conn.client


# ===========================================
# 数据库初始化
# ===========================================

def init_db():
    """初始化数据库（创建所有表）"""
    from src.models.database import Base
    Base.metadata.create_all(bind=engine)
    print("✓ 数据库表已创建")


def check_db_connection():
    """检查数据库连接"""
    try:
        # 测试PostgreSQL
        with get_db_context() as db:
            db.execute("SELECT 1")
        print("✓ PostgreSQL连接正常")
        
        # 测试Neo4j
        if neo4j_conn.verify_connectivity():
            print("✓ Neo4j连接正常")
        else:
            print("✗ Neo4j连接失败")
        
        # 测试Redis
        if redis_conn.ping():
            print("✓ Redis连接正常")
        else:
            print("✗ Redis连接失败")
        
        return True
    except Exception as e:
        print(f"✗ 数据库连接失败: {e}")
        return False


# ===========================================
# 清理函数
# ===========================================

def close_db_connections():
    """关闭所有数据库连接"""
    neo4j_conn.close()
    redis_conn.close()
    print("✓ 数据库连接已关闭")

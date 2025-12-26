"""
测试配置
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 设置测试环境变量
os.environ["ENVIRONMENT"] = "testing"
os.environ["DEBUG"] = "true"
os.environ["DATABASE_URL"] = "sqlite:///./test.db"  # 使用SQLite进行测试
os.environ["GEMINI_API_KEY"] = "test_key"  # 测试用假密钥
os.environ["OLLAMA_ENABLED"] = "false"  # 测试时禁用外部服务

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.models.database import Base
from src.database import get_db
from main import app


# 创建测试数据库引擎
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session")
def db_engine():
    """创建测试数据库引擎"""
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(db_engine):
    """创建测试数据库会话"""
    connection = db_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(scope="function")
def client(db_session):
    """创建测试客户端"""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest.fixture
def sample_substance_data():
    """示例物质数据"""
    return {
        "name": "Polyethylene glycol 6000",
        "smiles": "C(CO)O",
        "category": "polymer",
        "molecular_weight": 6000,
        "synonyms": ["PEG 6000", "PEO 6000"],
        "manufacturer": "Sigma-Aldrich"
    }


@pytest.fixture
def sample_property_data():
    """示例属性数据"""
    return {
        "property_type": "ph_responsive",
        "property_value": {"range": [6.0, 8.0]},
        "confidence_score": 0.92,
        "evidence_text": "PEG exhibits pH-dependent behavior in aqueous solutions."
    }

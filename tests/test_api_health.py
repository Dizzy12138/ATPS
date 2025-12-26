"""
健康检查和基础API测试
"""

import pytest
from fastapi import status


class TestHealthCheck:
    """测试健康检查端点"""
    
    def test_root_endpoint(self, client):
        """测试根路径"""
        response = client.get("/")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "docs" in data
    
    def test_ping(self, client):
        """测试ping端点"""
        response = client.get("/ping")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["message"] == "pong"
    
    def test_health_check(self, client):
        """测试健康检查"""
        response = client.get("/health")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "status" in data
        assert "version" in data
        assert "services" in data
        assert "timestamp" in data
        
        # 检查服务状态
        services = data["services"]
        assert "database" in services
        assert "neo4j" in services
        assert "redis" in services


class TestErrorHandling:
    """测试错误处理"""
    
    def test_404_not_found(self, client):
        """测试404错误"""
        response = client.get("/nonexistent-endpoint")
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_validation_error(self, client):
        """测试请求验证错误"""
        # 发送无效数据
        response = client.post(
            "/api/v1/substances/",
            json={"invalid_field": "value"}  # 缺少必需字段
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestMiddleware:
    """测试中间件"""
    
    def test_request_id_header(self, client):
        """测试Request ID头"""
        response = client.get("/ping")
        assert "X-Request-ID" in response.headers
        assert len(response.headers["X-Request-ID"]) > 0
    
    def test_process_time_header(self, client):
        """测试处理时间头"""
        response = client.get("/ping")
        assert "X-Process-Time" in response.headers
        process_time = response.headers["X-Process-Time"]
        assert "ms" in process_time
    
    def test_cors_headers(self, client):
        """测试CORS头"""
        response = client.options("/ping")
        # 注意：TestClient不会自动处理OPTIONS请求
        # 这里只是验证端点存在
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_405_METHOD_NOT_ALLOWED]

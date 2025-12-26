"""
物质管理API测试
"""

import pytest
from fastapi import status


class TestSubstancesAPI:
    """测试物质管理API"""
    
    def test_create_substance(self, client, sample_substance_data):
        """测试创建物质"""
        response = client.post(
            "/api/v1/substances/",
            json=sample_substance_data
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["name"] == sample_substance_data["name"]
        assert data["smiles"] == sample_substance_data["smiles"]
        assert data["category"] == sample_substance_data["category"]
        assert "id" in data
        assert "created_at" in data
    
    def test_create_duplicate_smiles(self, client, sample_substance_data):
        """测试创建重复SMILES的物质"""
        # 第一次创建
        client.post("/api/v1/substances/", json=sample_substance_data)
        
        # 第二次创建（应该失败）
        response = client.post("/api/v1/substances/", json=sample_substance_data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "已存在" in response.json()["detail"]
    
    def test_get_substance(self, client, sample_substance_data):
        """测试获取物质详情"""
        # 先创建
        create_response = client.post(
            "/api/v1/substances/",
            json=sample_substance_data
        )
        substance_id = create_response.json()["id"]
        
        # 获取
        response = client.get(f"/api/v1/substances/{substance_id}")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == substance_id
        assert data["name"] == sample_substance_data["name"]
    
    def test_get_nonexistent_substance(self, client):
        """测试获取不存在的物质"""
        response = client.get("/api/v1/substances/99999")
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_search_substances(self, client, sample_substance_data):
        """测试搜索物质"""
        # 先创建
        client.post("/api/v1/substances/", json=sample_substance_data)
        
        # 搜索
        response = client.get("/api/v1/substances/search/?q=PEG&limit=10")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "total" in data
        assert "results" in data
        assert data["total"] > 0
        assert len(data["results"]) > 0
        assert "PEG" in data["results"][0]["name"]
    
    def test_add_property(self, client, sample_substance_data, sample_property_data):
        """测试添加属性"""
        # 先创建物质
        create_response = client.post(
            "/api/v1/substances/",
            json=sample_substance_data
        )
        substance_id = create_response.json()["id"]
        
        # 添加属性
        response = client.post(
            f"/api/v1/substances/{substance_id}/properties",
            json=sample_property_data
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["substance_id"] == substance_id
        assert data["property_type"] == sample_property_data["property_type"]
    
    def test_get_properties(self, client, sample_substance_data, sample_property_data):
        """测试获取物质的所有属性"""
        # 创建物质
        create_response = client.post(
            "/api/v1/substances/",
            json=sample_substance_data
        )
        substance_id = create_response.json()["id"]
        
        # 添加属性
        client.post(
            f"/api/v1/substances/{substance_id}/properties",
            json=sample_property_data
        )
        
        # 获取属性列表
        response = client.get(f"/api/v1/substances/{substance_id}/properties")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        assert data[0]["property_type"] == sample_property_data["property_type"]

"""
LLM服务测试（使用mock）
"""

import pytest
from unittest.mock import Mock, patch
from src.services.llm import TaskType
from src.services.llm_factory import LLMFactory


class TestLLMRouter:
    """测试LLM路由器"""
    
    @pytest.fixture(autouse=True)
    def reset_factory(self):
        """每次测试前重置工厂"""
        LLMFactory.reset()
        yield
        LLMFactory.reset()
    
    @patch('src.services.llm.GeminiService')
    def test_router_initialization(self, mock_gemini):
        """测试路由器初始化"""
        # Mock Gemini服务
        mock_gemini.return_value.is_available.return_value = True
        
        router = LLMFactory.initialize()
        
        assert router is not None
        assert len(router.services) > 0
    
    @patch('src.services.llm.GeminiService')
    def test_task_routing(self, mock_gemini):
        """测试任务路由"""
        # Mock Gemini服务
        mock_service = Mock()
        mock_service.is_available.return_value = True
        mock_service.generate_text.return_value = "Test response"
        mock_gemini.return_value = mock_service
        
        router = LLMFactory.initialize()
        
        # 测试推理任务应该路由到Gemini
        result = router.generate_text(
            prompt="Test",
            task_type=TaskType.REASONING
        )
        
        assert result == "Test response"
        mock_service.generate_text.assert_called_once()


class TestTaskType:
    """测试任务类型枚举"""
    
    def test_task_types_exist(self):
        """测试所有任务类型存在"""
        assert TaskType.SMALL_SAMPLE_VALIDATION
        assert TaskType.SCHEMA_DEFINITION
        assert TaskType.BULK_EXTRACTION
        assert TaskType.DATA_CLEANING
        assert TaskType.REASONING
        assert TaskType.EMBEDDING

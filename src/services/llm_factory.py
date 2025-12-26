"""
LLM服务工厂
根据配置初始化和管理LLM服务
"""

from typing import Dict, Optional
from src.config import settings
from src.services.llm import (
    BaseLLMService,
    GeminiService,
    OllamaService,
    VLLMService,
    LLMRouter,
    ModelProvider,
    TaskType
)


class LLMFactory:
    """LLM服务工厂"""
    
    _router: Optional[LLMRouter] = None
    
    @classmethod
    def initialize(cls) -> LLMRouter:
        """
        初始化LLM路由器
        
        根据配置文件创建所有启用的LLM服务，并返回路由器实例
        """
        if cls._router is not None:
            return cls._router
        
        services: Dict[ModelProvider, BaseLLMService] = {}
        
        # 初始化Gemini服务
        if settings.gemini_api_key:
            try:
                gemini_config = {
                    'api_key': settings.gemini_api_key,
                    'flash_model': settings.gemini_flash_model,
                    'pro_model': settings.gemini_pro_model,
                    'max_retries': settings.gemini_max_retries,
                    'timeout': settings.gemini_timeout,
                }
                services[ModelProvider.GEMINI] = GeminiService(gemini_config)
                print("✓ Gemini服务已初始化")
            except Exception as e:
                print(f"⚠️  Gemini服务初始化失败: {e}")
        else:
            print("⚠️  Gemini API密钥未配置，跳过初始化")
        
        # 初始化Ollama服务
        if settings.ollama_enabled:
            try:
                ollama_config = {
                    'base_url': settings.ollama_base_url,
                    'model_name': settings.ollama_model_name,
                    'embedding_model': settings.ollama_embedding_model,
                    'timeout': settings.ollama_timeout,
                }
                services[ModelProvider.OLLAMA] = OllamaService(ollama_config)
                print("✓ Ollama服务已初始化")
            except Exception as e:
                print(f"⚠️  Ollama服务初始化失败: {e}")
        
        # 初始化vLLM服务（可选）
        if settings.vllm_enabled:
            try:
                vllm_config = {
                    'base_url': settings.vllm_base_url,
                    'model_name': settings.vllm_model_name,
                    'timeout': settings.vllm_timeout,
                }
                services[ModelProvider.VLLM] = VLLMService(vllm_config)
                print("✓ vLLM服务已初始化")
            except Exception as e:
                print(f"⚠️  vLLM服务初始化失败: {e}")
        
        if not services:
            raise RuntimeError("至少需要配置一个LLM服务（Gemini或Ollama或vLLM）")
        
        # 创建路由器
        cls._router = LLMRouter(services)
        
        print(f"\n🚀 LLM路由器已就绪，可用服务: {[p.value for p in services.keys()]}")
        print(f"   提取任务默认使用: {settings.default_extraction_provider}")
        print(f"   推理任务默认使用: {settings.default_reasoning_provider}")
        print(f"   嵌入任务默认使用: {settings.default_embedding_provider}\n")
        
        return cls._router
    
    @classmethod
    def get_router(cls) -> LLMRouter:
        """获取LLM路由器实例"""
        if cls._router is None:
            return cls.initialize()
        return cls._router
    
    @classmethod
    def reset(cls):
        """重置路由器（用于测试）"""
        cls._router = None


# 全局访问函数
def get_llm_router() -> LLMRouter:
    """获取全局LLM路由器"""
    return LLMFactory.get_router()


# 便捷函数
def generate_text_for_task(
    prompt: str,
    task_type: TaskType,
    **kwargs
) -> str:
    """
    为特定任务生成文本
    
    示例:
        # 使用本地模型进行批量提取
        result = generate_text_for_task(
            prompt="提取以下文本中的物质...",
            task_type=TaskType.BULK_EXTRACTION
        )
        
        # 使用Gemini进行小样本验证
        result = generate_text_for_task(
            prompt="验证以下提取结果...",
            task_type=TaskType.SMALL_SAMPLE_VALIDATION
        )
    """
    router = get_llm_router()
    return router.generate_text(prompt, task_type=task_type, **kwargs)


def generate_json_for_task(
    prompt: str,
    task_type: TaskType,
    schema: Optional[Dict] = None,
    **kwargs
) -> Dict:
    """
    为特定任务生成JSON
    
    示例:
        # 使用Gemini定义表结构
        schema_def = generate_json_for_task(
            prompt="分析这篇论文，定义提取所需的JSON schema...",
            task_type=TaskType.SCHEMA_DEFINITION
        )
        
        # 使用本地模型批量提取数据
        extracted = generate_json_for_task(
            prompt="提取实体...",
            task_type=TaskType.BULK_EXTRACTION,
            schema=schema_def
        )
    """
    router = get_llm_router()
    return router.generate_json(prompt, task_type=task_type, schema=schema, **kwargs)

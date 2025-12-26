"""
LLM服务抽象层
支持多种模型提供商：Gemini、Ollama、vLLM等
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from enum import Enum
import json


class ModelProvider(str, Enum):
    """模型提供商"""
    GEMINI = "gemini"
    OLLAMA = "ollama"
    VLLM = "vllm"
    OPENAI = "openai"  # 保留兼容性


class TaskType(str, Enum):
    """任务类型"""
    SMALL_SAMPLE_VALIDATION = "small_sample_validation"  # 小样本验证
    SCHEMA_DEFINITION = "schema_definition"  # 表结构确定
    BULK_EXTRACTION = "bulk_extraction"  # 批量提取
    DATA_CLEANING = "data_cleaning"  # 数据清洗
    REASONING = "reasoning"  # 复杂推理
    EMBEDDING = "embedding"  # 向量嵌入


class BaseLLMService(ABC):
    """LLM服务基类"""
    
    def __init__(self, provider: ModelProvider, config: Dict[str, Any]):
        self.provider = provider
        self.config = config
    
    @abstractmethod
    def generate_text(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs
    ) -> str:
        """生成文本"""
        pass
    
    @abstractmethod
    def generate_json(
        self,
        prompt: str,
        schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """生成JSON格式响应"""
        pass
    
    @abstractmethod
    def embed_text(self, text: str) -> List[float]:
        """生成文本嵌入向量"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """检查服务是否可用"""
        pass


class GeminiService(BaseLLMService):
    """Gemini API服务"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(ModelProvider.GEMINI, config)
        
        import google.generativeai as genai
        from tenacity import retry, stop_after_attempt, wait_exponential
        
        genai.configure(api_key=config['api_key'])
        
        self.flash_model = genai.GenerativeModel(config.get('flash_model', 'gemini-2.0-flash-exp'))
        self.pro_model = genai.GenerativeModel(config.get('pro_model', 'gemini-2.0-pro-exp'))
        self.retry_decorator = retry(
            stop=stop_after_attempt(config.get('max_retries', 3)),
            wait=wait_exponential(multiplier=1, min=2, max=10)
        )
    
    def generate_text(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        use_pro: bool = False,
        **kwargs
    ) -> str:
        """生成文本"""
        import google.generativeai as genai
        
        model = self.pro_model if use_pro else self.flash_model
        
        generation_config = genai.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
            **kwargs
        )
        
        @self.retry_decorator
        def _generate():
            response = model.generate_content(prompt, generation_config=generation_config)
            return response.text
        
        return _generate()
    
    def generate_json(
        self,
        prompt: str,
        schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """生成JSON格式响应"""
        json_prompt = f"{prompt}\n\n请以JSON格式返回结果。"
        if schema:
            json_prompt += f"\n\nJSON Schema:\n{json.dumps(schema, indent=2)}"
        
        response_text = self.generate_text(json_prompt, temperature=0.3, **kwargs)
        
        # 提取JSON
        json_text = response_text.strip()
        if json_text.startswith("```json"):
            json_text = json_text[7:]
        if json_text.startswith("```"):
            json_text = json_text[3:]
        if json_text.endswith("```"):
            json_text = json_text[:-3]
        
        return json.loads(json_text.strip())
    
    def embed_text(self, text: str) -> List[float]:
        """生成文本嵌入向量"""
        import google.generativeai as genai
        
        result = genai.embed_content(
            model="models/embedding-001",
            content=text,
            task_type="retrieval_document"
        )
        return result['embedding']
    
    def is_available(self) -> bool:
        """检查服务是否可用"""
        try:
            # 简单测试
            self.flash_model.generate_content("Hello")
            return True
        except Exception:
            return False


class OllamaService(BaseLLMService):
    """Ollama本地模型服务"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(ModelProvider.OLLAMA, config)
        
        import requests
        self.base_url = config.get('base_url', 'http://localhost:11434')
        self.model_name = config.get('model_name', 'qwen2.5:14b')
        self.embedding_model = config.get('embedding_model', 'nomic-embed-text')
        self.timeout = config.get('timeout', 60)
    
    def generate_text(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs
    ) -> str:
        """生成文本"""
        import requests
        
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                **kwargs
            }
        }
        
        response = requests.post(url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        
        return response.json()['response']
    
    def generate_json(
        self,
        prompt: str,
        schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """生成JSON格式响应"""
        json_prompt = f"{prompt}\n\n请严格按照JSON格式返回结果，不要添加任何解释文字。"
        if schema:
            json_prompt += f"\n\nJSON Schema:\n{json.dumps(schema, indent=2, ensure_ascii=False)}"
        
        response_text = self.generate_text(json_prompt, temperature=0.2, **kwargs)
        
        # 提取JSON
        json_text = response_text.strip()
        if json_text.startswith("```json"):
            json_text = json_text[7:]
        if json_text.startswith("```"):
            json_text = json_text[3:]
        if json_text.endswith("```"):
            json_text = json_text[:-3]
        
        return json.loads(json_text.strip())
    
    def embed_text(self, text: str) -> List[float]:
        """生成文本嵌入向量"""
        import requests
        
        url = f"{self.base_url}/api/embeddings"
        payload = {
            "model": self.embedding_model,
            "prompt": text
        }
        
        response = requests.post(url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        
        return response.json()['embedding']
    
    def is_available(self) -> bool:
        """检查服务是否可用"""
        import requests
        
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except Exception:
            return False


class VLLMService(BaseLLMService):
    """vLLM本地模型服务"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(ModelProvider.VLLM, config)
        
        self.base_url = config.get('base_url', 'http://localhost:8000')
        self.model_name = config.get('model_name', 'Qwen/Qwen2.5-14B-Instruct')
        self.timeout = config.get('timeout', 120)
    
    def generate_text(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs
    ) -> str:
        """生成文本（OpenAI兼容API）"""
        import requests
        
        url = f"{self.base_url}/v1/completions"
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "temperature": temperature,
            "max_tokens": max_tokens,
            **kwargs
        }
        
        response = requests.post(url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        
        return response.json()['choices'][0]['text']
    
    def generate_json(
        self,
        prompt: str,
        schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """生成JSON格式响应"""
        json_prompt = f"{prompt}\n\n输出JSON格式。"
        if schema:
            json_prompt += f"\n\nSchema:\n{json.dumps(schema, ensure_ascii=False)}"
        
        response_text = self.generate_text(json_prompt, temperature=0.2, **kwargs)
        
        # 提取JSON
        json_text = response_text.strip()
        if "```json" in json_text:
            json_text = json_text.split("```json")[1].split("```")[0]
        elif "```" in json_text:
            json_text = json_text.split("```")[1].split("```")[0]
        
        return json.loads(json_text.strip())
    
    def embed_text(self, text: str) -> List[float]:
        """生成文本嵌入向量（需要单独的embedding服务）"""
        raise NotImplementedError("vLLM embedding需要单独部署embedding模型")
    
    def is_available(self) -> bool:
        """检查服务是否可用"""
        import requests
        
        try:
            response = requests.get(f"{self.base_url}/v1/models", timeout=5)
            return response.status_code == 200
        except Exception:
            return False


class LLMRouter:
    """LLM路由器 - 根据任务类型选择合适的模型"""
    
    # 任务类型到模型的映射策略
    TASK_MODEL_STRATEGY = {
        TaskType.SMALL_SAMPLE_VALIDATION: ModelProvider.GEMINI,  # 高质量验证用Gemini
        TaskType.SCHEMA_DEFINITION: ModelProvider.GEMINI,  # 结构定义用Gemini
        TaskType.BULK_EXTRACTION: ModelProvider.OLLAMA,  # 批量提取用本地模型
        TaskType.DATA_CLEANING: ModelProvider.OLLAMA,  # 数据清洗用本地模型
        TaskType.REASONING: ModelProvider.GEMINI,  # 复杂推理用Gemini Pro
        TaskType.EMBEDDING: ModelProvider.OLLAMA,  # 向量嵌入用本地模型（性价比高）
    }
    
    def __init__(self, services: Dict[ModelProvider, BaseLLMService]):
        """
        初始化路由器
        
        Args:
            services: 可用的LLM服务字典
        """
        self.services = services
        self._check_availability()
    
    def _check_availability(self):
        """检查服务可用性"""
        for provider, service in self.services.items():
            available = service.is_available()
            status = "✓" if available else "✗"
            print(f"{status} {provider.value} 服务: {'可用' if available else '不可用'}")
    
    def get_service(
        self,
        task_type: TaskType,
        prefer_provider: Optional[ModelProvider] = None
    ) -> BaseLLMService:
        """
        根据任务类型获取合适的LLM服务
        
        Args:
            task_type: 任务类型
            prefer_provider: 首选提供商（可选）
        
        Returns:
            LLM服务实例
        """
        # 如果指定了首选提供商且可用，则使用
        if prefer_provider and prefer_provider in self.services:
            service = self.services[prefer_provider]
            if service.is_available():
                return service
        
        # 否则根据任务类型选择
        recommended_provider = self.TASK_MODEL_STRATEGY.get(task_type)
        
        if recommended_provider and recommended_provider in self.services:
            service = self.services[recommended_provider]
            if service.is_available():
                return service
        
        # 降级策略：使用任何可用服务
        for provider, service in self.services.items():
            if service.is_available():
                print(f"⚠️  首选服务不可用，降级使用 {provider.value}")
                return service
        
        raise RuntimeError("没有可用的LLM服务")
    
    def generate_text(
        self,
        prompt: str,
        task_type: TaskType,
        prefer_provider: Optional[ModelProvider] = None,
        **kwargs
    ) -> str:
        """生成文本（自动路由）"""
        service = self.get_service(task_type, prefer_provider)
        return service.generate_text(prompt, **kwargs)
    
    def generate_json(
        self,
        prompt: str,
        task_type: TaskType,
        schema: Optional[Dict[str, Any]] = None,
        prefer_provider: Optional[ModelProvider] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """生成JSON（自动路由）"""
        service = self.get_service(task_type, prefer_provider)
        return service.generate_json(prompt, schema=schema, **kwargs)
    
    def embed_text(
        self,
        text: str,
        prefer_provider: Optional[ModelProvider] = None
    ) -> List[float]:
        """生成嵌入向量（自动路由）"""
        service = self.get_service(TaskType.EMBEDDING, prefer_provider)
        return service.embed_text(text)

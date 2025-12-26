"""
Gemini API集成
封装Google Generative AI调用
"""

import json
from typing import List, Dict, Any, Optional
import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import settings


class GeminiClient:
    """Gemini API客户端"""
    
    def __init__(self):
        """初始化Gemini客户端"""
        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY未设置，请在.env文件中配置")
        
        gen ai.configure(api_key=settings.gemini_api_key)
        
        # 初始化模型
        self.flash_model = genai.GenerativeModel(settings.gemini_flash_model)
        self.pro_model = genai.GenerativeModel(settings.gemini_pro_model)
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def generate_text(
        self,
        prompt: str,
        model: str = "flash",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs
    ) -> str:
        """
        生成文本
        
        Args:
            prompt: 提示词
            model: 使用的模型 (flash/pro)
            temperature: 温度参数 (0-1)
            max_tokens: 最大token数
        
        Returns:
            生成的文本
        """
        selected_model = self.flash_model if model == "flash" else self.pro_model
        
        generation_config = genai.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
            **kwargs
        )
        
        response = selected_model.generate_content(
            prompt,
            generation_config=generation_config
        )
        
        return response.text
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def generate_json(
        self,
        prompt: str,
        model: str = "flash",
        schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成JSON格式响应
        
        Args:
            prompt: 提示词
            model: 使用的模型
            schema: JSON schema定义
        
        Returns:
            解析后的JSON对象
        """
        # 在prompt中强调JSON格式
        json_prompt = f"{prompt}\n\n请以JSON格式返回结果。"
        
        if schema:
            json_prompt += f"\n\nJSON Schema:\n{json.dumps(schema, indent=2)}"
        
        response_text = self.generate_text(
            json_prompt,
            model=model,
            temperature=0.3,  # 降低温度以获得更结构化的输出
            **kwargs
        )
        
        # 提取JSON（处理可能的markdown代码块）
        json_text = response_text.strip()
        if json_text.startswith("```json"):
            json_text = json_text[7:]
        if json_text.startswith("```"):
            json_text = json_text[3:]
        if json_text.endswith("```"):
            json_text = json_text[:-3]
        
        return json.loads(json_text.strip())
    
    def embed_text(self, text: str) -> List[float]:
        """
        生成文本嵌入向量
        
        Args:
            text: 输入文本
        
        Returns:
            768维嵌入向量
        """
        result = genai.embed_content(
            model="models/embedding-001",
            content=text,
            task_type="retrieval_document"
        )
        
        return result['embedding']
    
    def embed_query(self, query: str) -> List[float]:
        """
        生成查询嵌入向量
        
        Args:
            query: 查询文本
        
        Returns:
            768维嵌入向量
        """
        result = genai.embed_content(
            model="models/embedding-001",
            content=query,
            task_type="retrieval_query"
        )
        
        return result['embedding']


# 全局Gemini客户端实例
try:
    gemini_client = GeminiClient()
except ValueError as e:
    print(f"警告: Gemini客户端初始化失败 - {e}")
    gemini_client = None


def get_gemini_client() -> GeminiClient:
    """获取Gemini客户端（依赖注入）"""
    if gemini_client is None:
        raise ValueError("Gemini客户端未初始化，请检查API密钥配置")
    return gemini_client

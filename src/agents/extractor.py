"""
数据提取Agent
从文献中提取结构化数据
"""

from typing import Dict, List, Any, Optional
import json
from dataclasses import dataclass

from src.services.llm_factory import get_llm_router, TaskType
from src.models.database import SubstanceCategory, PropertyType


@dataclass
class ExtractionResult:
    """提取结果"""
    substances: List[Dict[str, Any]]
    properties: List[Dict[str, Any]]
    experiments: List[Dict[str, Any]]
    phase_diagrams: List[Dict[str, Any]]
    confidence: float
    raw_response: Dict[str, Any]


class DataExtractor:
    """数据提取Agent"""
    
    def __init__(self):
        self.llm_router = get_llm_router()
        self.extraction_schema = self._get_extraction_schema()
    
    def _get_extraction_schema(self) -> Dict[str, Any]:
        """
        生成提取schema
        
        可以使用Gemini分析论文样本来动态生成，
        这里先使用预定义schema
        """
        return {
            "type": "object",
            "properties": {
                "substances": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "smiles": {"type": "string"},
                            "cas_number": {"type": "string"},
                            "molecular_weight": {"type": "number"},
                            "category": {"type": "string", "enum": ["polymer", "salt", "solvent", "protein", "other"]},
                            "synonyms": {"type": "array", "items": {"type": "string"}},
                            "manufacturer": {"type": "string"}
                        },
                        "required": ["name", "category"]
                    }
                },
                "properties": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "substance_name": {"type": "string"},
                            "property_type": {"type": "string"},
                            "property_value": {"type": "object"},
                            "confidence_score": {"type": "number"},
                            "evidence_text": {"type": "string"}
                        }
                    }
                },
                "experiments": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "experiment_type": {"type": "string"},
                            "conditions": {"type": "object"},
                            "success": {"type": "boolean"},
                            "notes": {"type": "string"}
                        }
                    }
                },
                "phase_diagrams": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "substance_a": {"type": "string"},
                            "substance_b": {"type": "string"},
                            "concentration_a": {"type": "number"},
                            "concentration_b": {"type": "number"},
                            "temperature": {"type": "number"},
                            "ph_value": {"type": "number"},
                            "phase_type": {"type": "string", "enum": ["two-phase", "single-phase", "boundary"]}
                        }
                    }
                }
            }
        }
    
    def define_schema_from_samples(self, sample_papers: List[str]) -> Dict[str, Any]:
        """
        使用Gemini分析样本论文，生成提取schema
        
        Args:
            sample_papers: 样本论文列表（Markdown文本）
        
        Returns:
            JSON Schema定义
        """
        combined_samples = "\n\n---\n\n".join(sample_papers[:3])  # 最多3篇
        
        prompt = f"""
        分析以下高分子相分离领域的论文样本，定义数据提取所需的JSON Schema。
        
        需要包含以下实体类型：
        1. substances（物质实体）- 聚合物、盐、溶剂等
        2. properties（功能属性）- pH响应性、温度响应性等
        3. experiments（实验记录）- 实验类型、条件、结果
        4. phase_diagrams（相图数据）- 双物质组成、浓度、温度、pH、相态
        
        论文样本：
        {combined_samples}
        
        请生成详细的JSON Schema，包含每个字段的类型、必填性、枚举值等。
        """
        
        schema = self.llm_router.generate_json(
            prompt=prompt,
            task_type=TaskType.SCHEMA_DEFINITION  # 使用Gemini
        )
        
        # 保存schema供后续使用
        self.extraction_schema = schema
        
        return schema
    
    def extract_from_paper(
        self,
        markdown_text: str,
        use_local_model: bool = True
    ) -> ExtractionResult:
        """
        从文献中提取结构化数据
        
        Args:
            markdown_text: 文献的Markdown文本
            use_local_model: 是否使用本地模型（批量处理时推荐）
        
        Returns:
            提取结果
        """
        prompt = f"""
        从以下高分子相分离论文中提取结构化数据。
        
        提取内容：
        1. 物质实体（substances）：聚合物、盐、溶剂等，包含名称、SMILES、CAS号、分子量、类别等
        2. 功能属性（properties）：pH响应性、温度响应性等，包含属性类型、数值、证据文本
        3. 实验记录（experiments）：实验类型、条件（温度、pH、浓度）、成功与否
        4. 相图数据（phase_diagrams）：物质A、物质B、浓度、温度、pH、相态类型
        
        注意事项：
        - SMILES式需要准确，如果文中没有请留空
        - 浓度单位统一为wt%
        - 温度单位统一为摄氏度
        - pH范围0-14
        - 尽可能提取同义词（synonyms）
        
        论文内容：
        {markdown_text[:10000]}  # 限制长度避免超token
        
        请以JSON格式返回提取结果。
        """
        
        # 根据是否批量处理选择模型
        task_type = TaskType.BULK_EXTRACTION if use_local_model else TaskType.SMALL_SAMPLE_VALIDATION
        
        extracted_data = self.llm_router.generate_json(
            prompt=prompt,
            task_type=task_type,
            schema=self.extraction_schema
        )
        
        # 计算置信度
        confidence = self._calculate_confidence(extracted_data)
        
        return ExtractionResult(
            substances=extracted_data.get('substances', []),
            properties=extracted_data.get('properties', []),
            experiments=extracted_data.get('experiments', []),
            phase_diagrams=extracted_data.get('phase_diagrams', []),
            confidence=confidence,
            raw_response=extracted_data
        )
    
    def validate_extraction(
        self,
        extraction_result: ExtractionResult,
        original_text: str
    ) -> Dict[str, Any]:
        """
        使用Gemini验证提取结果的准确性
        
        Args:
            extraction_result: 提取结果
            original_text: 原始文本
        
        Returns:
            验证报告
        """
        prompt = f"""
        验证以下数据提取结果的准确性。
        
        原始文本片段：
        {original_text[:5000]}
        
        提取结果：
        {json.dumps(extraction_result.raw_response, indent=2, ensure_ascii=False)}
        
        请评估：
        1. 实体识别准确性（是否有遗漏或错误）
        2. 属性值正确性（数值、单位是否正确）
        3. 关系准确性（相图数据中的物质对应关系）
        
        返回JSON格式的验证报告，包含：
        - accuracy_score: 准确性评分（0-1）
        - errors: 发现的错误列表
        - suggestions: 改进建议
        """
        
        validation_report = self.llm_router.generate_json(
            prompt=prompt,
            task_type=TaskType.SMALL_SAMPLE_VALIDATION  # 使用Gemini验证
        )
        
        return validation_report
    
    def _calculate_confidence(self, extracted_data: Dict[str, Any]) -> float:
        """计算提取结果的置信度"""
        # 简单评分：根据提取到的实体数量
        total_items = (
            len(extracted_data.get('substances', [])) +
            len(extracted_data.get('properties', [])) +
            len(extracted_data.get('experiments', [])) +
            len(extracted_data.get('phase_diagrams', []))
        )
        
        if total_items == 0:
            return 0.0
        elif total_items < 5:
            return 0.5
        elif total_items < 10:
            return 0.7
        else:
            return 0.9


class DataCleaner:
    """数据清洗Agent"""
    
    def __init__(self):
        self.llm_router = get_llm_router()
    
    def normalize_substance_name(
        self,
        substance_name: str,
        use_pubchem: bool = True
    ) -> Dict[str, Any]:
        """
        归一化物质名称
        
        Args:
            substance_name: 物质名称
            use_pubchem: 是否使用PubChem API查询
        
        Returns:
            归一化结果（标准名称、SMILES、同义词等）
        """
        if use_pubchem:
            # 尝试从PubChem获取标准信息
            pubchem_data = self._query_pubchem(substance_name)
            if pubchem_data:
                return pubchem_data
        
        # 降级：使用LLM进行归一化
        prompt = f"""
        归一化以下化学物质名称，提供标准名称和可能的同义词。
        
        物质名称: {substance_name}
        
        返回JSON格式：
        {{
            "standard_name": "标准化学名称",
            "smiles": "SMILES化学式（如果知道）",
            "synonyms": ["同义词1", "同义词2"],
            "cas_number": "CAS号（如果知道）"
        }}
        """
        
        result = self.llm_router.generate_json(
            prompt=prompt,
            task_type=TaskType.DATA_CLEANING  # 使用本地模型
        )
        
        return result
    
    def _query_pubchem(self, substance_name: str) -> Optional[Dict[str, Any]]:
        """查询PubChem API"""
        try:
            import requests
            from src.database import redis_conn
            
            # 检查缓存
            cache_key = f"pubchem:{substance_name}"
            cached = redis_conn.get(cache_key)
            if cached:
                return json.loads(cached)
            
            # 查询PubChem
            url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{substance_name}/property/IUPACName,MolecularFormula,MolecularWeight,CanonicalSMILES/JSON"
            
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                properties = data['PropertyTable']['Properties'][0]
                
                result = {
                    "standard_name": properties.get('IUPACName', substance_name),
                    "smiles": properties.get('CanonicalSMILES'),
                    "molecular_weight": properties.get('MolecularWeight'),
                    "molecular_formula": properties.get('MolecularFormula')
                }
                
                # 缓存结果
                from src.config import settings
                redis_conn.set(cache_key, json.dumps(result), ex=settings.pubchem_cache_ttl)
                
                return result
        except Exception:
            pass
        
        return None
    
    def standardize_units(self, value: str, value_type: str) -> Dict[str, Any]:
        """
        标准化单位
        
        Args:
            value: 原始值（如"10 wt%", "25°C"）
            value_type: 值类型（concentration, temperature, time等）
        
        Returns:
            标准化结果
        """
        prompt = f"""
        将以下值标准化为统一单位。
        
        原始值: {value}
        值类型: {value_type}
        
        标准化规则：
        - 浓度：统一为 wt%（质量百分比）
        - 温度：统一为 摄氏度（celsius）
        - 时间：统一为 秒（seconds）
        - 压力：统一为 Pa（帕斯卡）
        
        返回JSON格式：
        {{
            "numeric_value": 数值,
            "unit": "单位",
            "original_value": "原始值"
        }}
        """
        
        result = self.llm_router.generate_json(
            prompt=prompt,
            task_type=TaskType.DATA_CLEANING
        )
        
        return result

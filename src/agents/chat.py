"""
对话Agent - 智能查询和推理
处理用户自然语言查询，进行意图识别和智能推理
"""

from typing import Dict, List, Any, Optional
from enum import Enum
from dataclasses import dataclass
import json

from src.services.llm_factory import get_llm_router, TaskType
from src.database import get_db_context, neo4j_conn
from src.models.database import Substance, PolymerProperty, PhaseDiagram


class QueryIntent(str, Enum):
    """查询意图类型"""
    DIRECT_SEARCH = "direct_search"  # 直接搜索（查找特定物质）
    PROPERTY_MATCHING = "property_matching"  # 属性匹配（找具有某属性的物质）
    ATPS_RECOMMENDATION = "atps_recommendation"  # ATPS伙伴推荐（给定A找B）
    COMPLEX_REASONING = "complex_reasoning"  # 复杂推理（A-B可行性分析）
    CROSS_DOMAIN_APPLICATION = "cross_domain_application"  # 跨领域应用推荐
    GENERAL_QUESTION = "general_question"  # 一般性问题


@dataclass
class QueryContext:
    """查询上下文"""
    session_id: Optional[str]
    user_query: str
    intent: QueryIntent
    entities: Dict[str, Any]  # 提取的实体
    constraints: Dict[str, Any]  # 约束条件
    previous_context: Optional[Dict[str, Any]] = None


@dataclass
class ReasoningResult:
    """推理结果"""
    answer: str
    recommendations: List[Dict[str, Any]]
    evidence_chain: List[Dict[str, Any]]
    confidence: float
    reasoning_path: Optional[str] = None


class IntentClassifier:
    """意图识别器"""
    
    def __init__(self):
        self.llm_router = get_llm_router()
    
    def classify(self, user_query: str, context: Optional[Dict] = None) -> QueryContext:
        """
        识别用户查询意图
        
        Args:
            user_query: 用户查询文本
            context: 上下文信息
        
        Returns:
            查询上下文
        """
        prompt = f"""
        分析以下用户查询，识别意图并提取关键实体和约束条件。
        
        用户查询: {user_query}
        
        可能的意图类型：
        1. direct_search - 搜索特定物质（如"找PEG 6000"）
        2. property_matching - 属性匹配（如"找pH响应性聚合物"）
        3. atps_recommendation - ATPS伙伴推荐（如"我有PEG，帮我找能形成ATPS的物质"）
        4. complex_reasoning - 复杂推理（如"PEG和Dextran能形成ATPS吗？"）
        5. cross_domain_application - 跨领域应用（如"这个材料能用于药物递送吗？"）
        6. general_question - 一般性问题（如"什么是ATPS？"）
        
        请返回JSON格式：
        {{
            "intent": "意图类型",
            "entities": {{
                "substances": ["物质名称列表"],
                "properties": ["属性列表"],
                "applications": ["应用场景列表"]
            }},
            "constraints": {{
                "temperature_range": [min, max],
                "ph_range": [min, max],
                "other_requirements": ["其他要求"]
            }},
            "confidence": 0.95
        }}
        """
        
        result = self.llm_router.generate_json(
            prompt=prompt,
            task_type=TaskType.REASONING  # 使用Gemini进行意图识别
        )
        
        # 构建查询上下文
        query_context = QueryContext(
            session_id=context.get('session_id') if context else None,
            user_query=user_query,
            intent=QueryIntent(result['intent']),
            entities=result.get('entities', {}),
            constraints=result.get('constraints', {}),
            previous_context=context
        )
        
        return query_context


class QueryRouter:
    """查询路由器"""
    
    def __init__(self):
        self.direct_searcher = DirectSearchEngine()
        self.property_matcher = PropertyMatcher()
        self.atps_recommender = ATPSRecommender()
        self.reasoning_engine = ReasoningEngine()
    
    def route(self, query_context: QueryContext) -> ReasoningResult:
        """
        根据意图路由到相应的处理引擎
        
        Args:
            query_context: 查询上下文
        
        Returns:
            推理结果
        """
        if query_context.intent == QueryIntent.DIRECT_SEARCH:
            return self.direct_searcher.search(query_context)
        
        elif query_context.intent == QueryIntent.PROPERTY_MATCHING:
            return self.property_matcher.match(query_context)
        
        elif query_context.intent == QueryIntent.ATPS_RECOMMENDATION:
            return self.atps_recommender.recommend(query_context)
        
        elif query_context.intent == QueryIntent.COMPLEX_REASONING:
            return self.reasoning_engine.reason(query_context)
        
        elif query_context.intent == QueryIntent.CROSS_DOMAIN_APPLICATION:
            return self.reasoning_engine.suggest_applications(query_context)
        
        else:  # GENERAL_QUESTION
            return self._answer_general_question(query_context)
    
    def _answer_general_question(self, query_context: QueryContext) -> ReasoningResult:
        """回答一般性问题"""
        llm_router = get_llm_router()
        
        answer = llm_router.generate_text(
            prompt=f"请简明回答以下关于高分子相分离的问题：\n\n{query_context.user_query}",
            task_type=TaskType.REASONING
        )
        
        return ReasoningResult(
            answer=answer,
            recommendations=[],
            evidence_chain=[],
            confidence=0.8
        )


class DirectSearchEngine:
    """直接搜索引擎"""
    
    def search(self, query_context: QueryContext) -> ReasoningResult:
        """搜索特定物质"""
        substance_names = query_context.entities.get('substances', [])
        
        if not substance_names:
            return ReasoningResult(
                answer="未能识别出要搜索的物质名称",
                recommendations=[],
                evidence_chain=[],
                confidence=0.0
            )
        
        results = []
        with get_db_context() as db:
            for name in substance_names:
                # 模糊搜索
                substances = db.query(Substance).filter(
                    Substance.name.ilike(f"%{name}%")
                ).limit(5).all()
                
                for substance in substances:
                    results.append({
                        "id": substance.id,
                        "name": substance.name,
                        "smiles": substance.smiles,
                        "category": substance.category.value,
                        "molecular_weight": float(substance.molecular_weight) if substance.molecular_weight else None
                    })
        
        answer = f"找到{len(results)}个相关物质：" + ", ".join([r['name'] for r in results])
        
        return ReasoningResult(
            answer=answer,
            recommendations=results,
            evidence_chain=[{"type": "database_search", "query": substance_names}],
            confidence=0.9 if results else 0.3
        )


class PropertyMatcher:
    """属性匹配器"""
    
    def match(self, query_context: QueryContext) -> ReasoningResult:
        """匹配具有特定属性的物质"""
        required_properties = query_context.entities.get('properties', [])
        
        if not required_properties:
            return ReasoningResult(
                answer="未能识别出要查询的属性",
                recommendations=[],
                evidence_chain=[],
                confidence=0.0
            )
        
        # 这里应该使用向量相似度搜索，简化版先用关键词匹配
        matched_substances = []
        
        with get_db_context() as db:
            # 查询具有这些属性的物质
            for prop in required_properties:
                properties = db.query(PolymerProperty).filter(
                    PolymerProperty.property_type.ilike(f"%{prop}%")
                ).all()
                
                for p in properties:
                    substance = db.query(Substance).filter(
                        Substance.id == p.substance_id
                    ).first()
                    
                    if substance:
                        matched_substances.append({
                            "id": substance.id,
                            "name": substance.name,
                            "property": p.property_type.value,
                            "property_value": p.property_value,
                            "confidence": float(p.confidence_score) if p.confidence_score else 0.8
                        })
        
        answer = f"找到{len(matched_substances)}个具有所需属性的物质"
        
        return ReasoningResult(
            answer=answer,
            recommendations=matched_substances,
            evidence_chain=[{"type": "property_match", "properties": required_properties}],
            confidence=0.85 if matched_substances else 0.4
        )


class ATPSRecommender:
    """ATPS伙伴推荐器"""
    
    def __init__(self):
        self.llm_router = get_llm_router()
    
    def recommend(self, query_context: QueryContext) -> ReasoningResult:
        """推荐ATPS伙伴物质"""
        substance_a_names = query_context.entities.get('substances', [])
        
        if not substance_a_names:
            return ReasoningResult(
                answer="请提供要查找ATPS伙伴的物质名称",
                recommendations=[],
                evidence_chain=[],
                confidence=0.0
            )
        
        substance_a_name = substance_a_names[0]
        
        # 步骤1: 从数据库查找已知的ATPS伙伴
        known_partners = self._find_known_partners(substance_a_name)
        
        # 步骤2: 如果没有直接记录，使用图推理
        if not known_partners:
            inferred_partners = self._infer_partners_from_graph(substance_a_name)
            known_partners = inferred_partners
        
        # 步骤3: 如果还是没有，使用LLM推理
        if not known_partners:
            llm_suggestions = self._llm_based_recommendation(substance_a_name, query_context)
            known_partners = llm_suggestions
        
        answer = f"为'{substance_a_name}'推荐了{len(known_partners)}个潜在ATPS伙伴"
        
        return ReasoningResult(
            answer=answer,
            recommendations=known_partners,
            evidence_chain=[
                {"type": "database_lookup", "substance": substance_a_name},
                {"type": "graph_inference"},
                {"type": "llm_reasoning"}
            ],
            confidence=0.8 if known_partners else 0.5
        )
    
    def _find_known_partners(self, substance_name: str) -> List[Dict]:
        """从数据库查找已知伙伴"""
        partners = []
        
        with get_db_context() as db:
            # 查找物质A
            substance_a = db.query(Substance).filter(
                Substance.name.ilike(f"%{substance_name}%")
            ).first()
            
            if not substance_a:
                return []
            
            # 查找相图数据
            phase_diagrams = db.query(PhaseDiagram).filter(
                (PhaseDiagram.substance_a_id == substance_a.id) |
                (PhaseDiagram.substance_b_id == substance_a.id)
            ).all()
            
            for pd in phase_diagrams:
                partner_id = pd.substance_b_id if pd.substance_a_id == substance_a.id else pd.substance_a_id
                partner = db.query(Substance).filter(Substance.id == partner_id).first()
                
                if partner:
                    partners.append({
                        "id": partner.id,
                        "name": partner.name,
                        "smiles": partner.smiles,
                        "compatibility_score": 0.95,
                        "evidence": f"已知相图数据（{pd.phase_type.value}）",
                        "recommended_conditions": {
                            "temperature": float(pd.temperature) if pd.temperature else None,
                            "ph": float(pd.ph_value) if pd.ph_value else None
                        }
                    })
        
        return partners
    
    def _infer_partners_from_graph(self, substance_name: str) -> List[Dict]:
        """从知识图谱推理"""
        # 这里应该使用Neo4j进行图推理
        # 简化实现：查询相似物质的ATPS伙伴
        
        try:
            with neo4j_conn.get_session() as session:
                query = """
                MATCH (a:Substance {name: $substance_name})
                MATCH (a)-[:SIMILAR_TO]->(similar:Substance)
                MATCH (similar)-[:FORMS_ATPS_WITH]->(partner:Substance)
                WHERE NOT (a)-[:FORMS_ATPS_WITH]->(partner)
                RETURN partner.name AS name, partner.smiles AS smiles, 
                       COUNT(*) AS evidence_count
                ORDER BY evidence_count DESC
                LIMIT 5
                """
                
                result = session.run(query, substance_name=substance_name)
                
                partners = []
                for record in result:
                    partners.append({
                        "name": record["name"],
                        "smiles": record["smiles"],
                        "compatibility_score": 0.7,
                        "evidence": f"图推理（{record['evidence_count']}个相似物质支持）",
                        "reasoning_path": "A相似于X，X形成ATPS与B，因此A可能与B形成ATPS"
                    })
                
                return partners
        except Exception:
            return []
    
    def _llm_based_recommendation(self, substance_name: str, query_context: QueryContext) -> List[Dict]:
        """基于LLM的推荐"""
        prompt = f"""
        根据高分子相分离领域的知识，为以下物质推荐可能形成ATPS的伙伴物质。
        
        物质: {substance_name}
        
        约束条件:
        {json.dumps(query_context.constraints, indent=2, ensure_ascii=False)}
        
        请推荐3-5个候选物质，返回JSON格式：
        [
            {{
                "name": "物质名称",
                "reasoning": "推荐理由",
                "confidence": 0.7,
                "suggested_conditions": {{"temperature": 25, "ph": 7.0}}
            }}
        ]
        """
        
        recommendations = self.llm_router.generate_json(
            prompt=prompt,
            task_type=TaskType.REASONING  # 使用Gemini推理
        )
        
        # 转换格式
        formatted = []
        for rec in recommendations:
            formatted.append({
                "name": rec['name'],
                "compatibility_score": rec.get('confidence', 0.6),
                "evidence": rec.get('reasoning', ''),
                "recommended_conditions": rec.get('suggested_conditions', {})
            })
        
        return formatted


class ReasoningEngine:
    """推理引擎 - 处理复杂推理任务"""
    
    def __init__(self):
        self.llm_router = get_llm_router()
    
    def reason(self, query_context: QueryContext) -> ReasoningResult:
        """复杂推理（如A-B可行性分析）"""
        substances = query_context.entities.get('substances', [])
        
        if len(substances) < 2:
            return ReasoningResult(
                answer="复杂推理需要至少两个物质",
                recommendations=[],
                evidence_chain=[],
                confidence=0.0
            )
        
        substance_a = substances[0]
        substance_b = substances[1]
        
        # 构建证据链
        evidence_chain = []
        
        # 1. 查询数据库是否有直接记录
        direct_evidence = self._check_direct_evidence(substance_a, substance_b)
        if direct_evidence:
            evidence_chain.append(direct_evidence)
        
        # 2. 图推理
        graph_evidence = self._graph_reasoning(substance_a, substance_b)
        if graph_evidence:
            evidence_chain.append(graph_evidence)
        
        # 3. LLM推理
        llm_reasoning = self._llm_reasoning(substance_a, substance_b, query_context)
        evidence_chain.append(llm_reasoning)
        
        # 综合评分
        confidence = self._calculate_confidence(evidence_chain)
        
        # 生成答案
        answer = self._generate_answer(substance_a, substance_b, evidence_chain, confidence)
        
        return ReasoningResult(
            answer=answer,
            recommendations=[],
            evidence_chain=evidence_chain,
            confidence=confidence,
            reasoning_path=self._format_reasoning_path(evidence_chain)
        )
    
    def _check_direct_evidence(self, substance_a: str, substance_b: str) -> Optional[Dict]:
        """检查直接证据"""
        with get_db_context() as db:
            # 查找两个物质
            sub_a = db.query(Substance).filter(Substance.name.ilike(f"%{substance_a}%")).first()
            sub_b = db.query(Substance).filter(Substance.name.ilike(f"%{substance_b}%")).first()
            
            if not (sub_a and sub_b):
                return None
            
            # 查找相图数据
            pd = db.query(PhaseDiagram).filter(
                ((PhaseDiagram.substance_a_id == sub_a.id) & (PhaseDiagram.substance_b_id == sub_b.id)) |
                ((PhaseDiagram.substance_a_id == sub_b.id) & (PhaseDiagram.substance_b_id == sub_a.id))
            ).first()
            
            if pd:
                return {
                    "type": "direct_evidence",
                    "result": f"数据库中有直接记录：{pd.phase_type.value}",
                    "confidence": 0.95,
                    "details": {
                        "temperature": float(pd.temperature) if pd.temperature else None,
                        "ph": float(pd.ph_value) if pd.ph_value else None
                    }
                }
        
        return None
    
    def _graph_reasoning(self, substance_a: str, substance_b: str) -> Optional[Dict]:
        """图推理"""
        # 简化实现
        return {
            "type": "graph_reasoning",
            "result": "图推理：未找到间接路径",
            "confidence": 0.5
        }
    
    def _llm_reasoning(self, substance_a: str, substance_b: str, query_context: QueryContext) -> Dict:
        """LLM推理"""
        prompt = f"""
        分析以下两种物质能否形成水性两相系统（ATPS）。
        
        物质A: {substance_a}
        物质B: {substance_b}
        
        约束条件: {json.dumps(query_context.constraints, ensure_ascii=False)}
        
        请基于高分子化学知识进行推理，返回JSON格式：
        {{
            "feasibility": "可行/不可行/需要进一步实验验证",
            "reasoning": "推理过程",
            "confidence": 0.7,
            "suggested_conditions": {{"temperature": 25, "ph": 7.0}},
            "warnings": ["警告或注意事项"]
        }}
        """
        
        result = self.llm_router.generate_json(
            prompt=prompt,
            task_type=TaskType.REASONING
        )
        
        return {
            "type": "llm_reasoning",
            "result": result['reasoning'],
            "confidence": result.get('confidence', 0.6),
            "details": result
        }
    
    def _calculate_confidence(self, evidence_chain: List[Dict]) -> float:
        """计算综合置信度"""
        if not evidence_chain:
            return 0.0
        
        max_confidence = max(e.get('confidence', 0.5) for e in evidence_chain)
        return max_confidence
    
    def _generate_answer(self, substance_a: str, substance_b: str, evidence_chain: List[Dict], confidence: float) -> str:
        """生成答案"""
        if confidence > 0.8:
            return f"{substance_a}和{substance_b}很可能可以形成ATPS（置信度: {confidence:.2%}）"
        elif confidence > 0.5:
            return f"{substance_a}和{substance_b}可能可以形成ATPS，需要进一步实验验证（置信度: {confidence:.2%}）"
        else:
            return f"根据现有数据，{substance_a}和{substance_b}形成ATPS的可能性较低（置信度: {confidence:.2%}）"
    
    def _format_reasoning_path(self, evidence_chain: List[Dict]) -> str:
        """格式化推理路径"""
        steps = []
        for i, evidence in enumerate(evidence_chain, 1):
            steps.append(f"{i}. {evidence['type']}: {evidence['result']}")
        return "\n".join(steps)
    
    def suggest_applications(self, query_context: QueryContext) -> ReasoningResult:
        """跨领域应用推荐"""
        # 简化实现
        return ReasoningResult(
            answer="跨领域应用推荐功能开发中",
            recommendations=[],
            evidence_chain=[],
            confidence=0.5
        )


class ChatAgent:
    """对话Agent主类"""
    
    def __init__(self):
        self.intent_classifier = IntentClassifier()
        self.query_router = QueryRouter()
    
    def process_query(
        self,
        user_query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> ReasoningResult:
        """
        处理用户查询
        
        Args:
            user_query: 用户查询文本
            context: 对话上下文
        
        Returns:
            推理结果
        """
        # 步骤1: 意图识别
        query_context = self.intent_classifier.classify(user_query, context)
        
        # 步骤2: 查询路由
        result = self.query_router.route(query_context)
        
        return result

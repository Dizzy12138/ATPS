"""
Pydantic Schema定义
用于API请求和响应的数据验证
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from src.models.database import SubstanceCategory, PropertyType, PhaseType


# ===========================================
# 基础Schema
# ===========================================

class SubstanceBase(BaseModel):
    """物质基础Schema"""
    name: str = Field(..., description="物质名称")
    smiles: Optional[str] = Field(None, description="SMILES化学式")
    pubchem_id: Optional[str] = Field(None, description="PubChem ID")
    cas_number: Optional[str] = Field(None, description="CAS号")
    molecular_weight: Optional[float] = Field(None, description="分子量")
    category: SubstanceCategory = Field(..., description="物质类别")
    synonyms: List[str] = Field(default_factory=list, description="同义词列表")
    manufacturer: Optional[str] = Field(None, description="生产商")


class SubstanceCreate(SubstanceBase):
    """创建物质请求"""
    pass


class SubstanceResponse(SubstanceBase):
    """物质响应"""
    id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class PropertyBase(BaseModel):
    """属性基础Schema"""
    property_type: PropertyType = Field(..., description="属性类型")
    property_value: Dict[str, Any] = Field(..., description="属性值（JSON）")
    confidence_score: Optional[float] = Field(None, ge=0, le=1, description="置信度")
    evidence_text: Optional[str] = Field(None, description="证据文本")


class PropertyCreate(PropertyBase):
    """创建属性请求"""
    substance_id: int
    source_paper_id: Optional[int] = None


class PropertyResponse(PropertyBase):
    """属性响应"""
    id: int
    substance_id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class PaperBase(BaseModel):
    """文献基础Schema"""
    doi: Optional[str] = Field(None, description="DOI")
    title: str = Field(..., description="标题")
    authors: List[str] = Field(default_factory=list, description="作者列表")
    journal: Optional[str] = Field(None, description="期刊")
    year: Optional[int] = Field(None, ge=1900, le=2100, description="年份")
    subdomain: Optional[str] = Field(None, description="子领域")


class PaperCreate(PaperBase):
    """创建文献请求"""
    pass


class PaperResponse(PaperBase):
    """文献响应"""
    id: int
    processing_status: str
    pdf_path: Optional[str]
    markdown_path: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class PhaseDiagramBase(BaseModel):
    """相图基础Schema"""
    concentration_a: float = Field(..., ge=0, le=100, description="物质A浓度")
    concentration_b: float = Field(..., ge=0, le=100, description="物质B浓度")
    concentration_unit: str = Field(default="wt%", description="浓度单位")
    temperature: Optional[float] = Field(None, description="温度")
    temperature_unit: str = Field(default="celsius", description="温度单位")
    ph_value: Optional[float] = Field(None, ge=0, le=14, description="pH值")
    phase_type: PhaseType = Field(..., description="相态类型")
    top_phase_composition: Optional[Dict[str, Any]] = Field(None, description="上层相组成")
    bottom_phase_composition: Optional[Dict[str, Any]] = Field(None, description="下层相组成")
    data_source: Optional[str] = Field(None, description="数据来源")
    figure_reference: Optional[str] = Field(None, description="图表引用")
    extraction_confidence: Optional[float] = Field(None, ge=0, le=1, description="提取置信度")


class PhaseDiagramCreate(PhaseDiagramBase):
    """创建相图请求"""
    experiment_id: int
    substance_a_id: int
    substance_b_id: int


class PhaseDiagramResponse(PhaseDiagramBase):
    """相图响应"""
    id: int
    experiment_id: int
    substance_a_id: int
    substance_b_id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ===========================================
# 对话Agent Schema
# ===========================================

class ChatQueryRequest(BaseModel):
    """对话查询请求"""
    session_id: Optional[str] = Field(None, description="会话ID")
    query: str = Field(..., description="用户查询")
    context: Optional[Dict[str, Any]] = Field(None, description="上下文信息")


class RecommendationResult(BaseModel):
    """推荐结果"""
    substance_id: int
    substance_name: str
    smiles: Optional[str]
    compatibility_score: float = Field(..., ge=0, le=1)
    reasoning: str
    recommended_conditions: Dict[str, Any]
    evidence_chain: List[Dict[str, Any]]
    confidence: float = Field(..., ge=0, le=1)
    warning: Optional[str] = None


class ChatQueryResponse(BaseModel):
    """对话查询响应"""
    query_id: str
    intent: str
    results: List[RecommendationResult]
    execution_time_ms: Optional[int] = None


# ===========================================
# 文件上传Schema
# ===========================================

class PaperUploadMetadata(BaseModel):
    """文献上传元数据"""
    title: Optional[str] = None
    authors: Optional[List[str]] = None
    year: Optional[int] = None
    doi: Optional[str] = None
    subdomain: Optional[str] = "phase_separation"


class PaperUploadResponse(BaseModel):
    """文献上传响应"""
    paper_id: str
    status: str
    estimated_time: int
    message: str


class ProcessingStatusResponse(BaseModel):
    """处理状态响应"""
    paper_id: str
    status: str
    progress: Dict[str, str]
    results: Optional[Dict[str, int]] = None
    error: Optional[str] = None


# ===========================================
# 搜索Schema
# ===========================================

class SubstanceSearchRequest(BaseModel):
    """物质搜索请求"""
    q: str = Field(..., description="搜索关键词")
    category: Optional[SubstanceCategory] = Field(None, description="物质类别")
    limit: int = Field(default=20, ge=1, le=100, description="返回数量")


class SubstanceSearchResponse(BaseModel):
    """物质搜索响应"""
    total: int
    results: List[SubstanceResponse]


# ===========================================
# 多属性查询Schema
# ===========================================

class PropertyConstraint(BaseModel):
    """属性约束"""
    property: str
    constraint: Dict[str, Any]


class MultiAttributeSearchRequest(BaseModel):
    """多属性交叉查询请求"""
    requirements: List[PropertyConstraint]
    combination_mode: str = Field(default="and", description="组合模式: and/or")
    top_k: int = Field(default=20, ge=1, le=100)


class MaterialMatch(BaseModel):
    """材料匹配结果"""
    id: int
    name: str
    match_score: float
    matched_properties: List[Dict[str, Any]]
    missing_properties: List[str]
    suggested_combinations: Optional[List[Dict[str, str]]] = None


class MultiAttributeSearchResponse(BaseModel):
    """多属性查询响应"""
    matched_substances: List[MaterialMatch]
    total_matches: int


# ===========================================
# 知识图谱Schema
# ===========================================

class GraphNode(BaseModel):
    """图节点"""
    id: str
    label: str
    type: str
    properties: Dict[str, Any]


class GraphEdge(BaseModel):
    """图边"""
    source: str
    target: str
    type: str
    properties: Dict[str, Any]


class GraphVisualizationResponse(BaseModel):
    """图谱可视化响应"""
    nodes: List[GraphNode]
    edges: List[GraphEdge]


class PathFindingRequest(BaseModel):
    """路径发现请求"""
    source_id: str
    target_id: str
    max_depth: int = Field(default=3, ge=1, le=5)
    relation_types: Optional[List[str]] = None


class PathResult(BaseModel):
    """路径结果"""
    length: int
    nodes: List[str]
    relations: List[str]
    confidence: float
    explanation: str


class PathFindingResponse(BaseModel):
    """路径发现响应"""
    paths: List[PathResult]


# ===========================================
# 用户认证Schema
# ===========================================

class UserLogin(BaseModel):
    """用户登录"""
    username: str
    password: str


class UserRegister(BaseModel):
    """用户注册"""
    username: str
    email: str
    password: str


class Token(BaseModel):
    """访问令牌"""
    access_token: str
    refresh_token: str
    expires_in: int
    token_type: str = "bearer"


class UserInfo(BaseModel):
    """用户信息"""
    user_id: int
    name: str
    role: str
    permissions: List[str]


# ===========================================
# 错误Schema
# ===========================================

class ErrorDetail(BaseModel):
    """错误详情"""
    field: Optional[str] = None
    provided: Optional[Any] = None
    expected: Optional[str] = None


class ErrorResponse(BaseModel):
    """错误响应"""
    code: str
    message: str
    details: Optional[ErrorDetail] = None
    request_id: str
    timestamp: datetime


# ===========================================
# 健康检查Schema
# ===========================================

class HealthCheckResponse(BaseModel):
    """健康检查响应"""
    status: str
    version: str
    services: Dict[str, bool]
    timestamp: datetime

"""
数据库模型定义
使用SQLAlchemy ORM
"""

from datetime import datetime
from typing import List, Optional
from sqlalchemy import (
    Column, Integer, String, Text, DECIMAL, TIMESTAMP, Boolean,
    ARRAY, ForeignKey, CheckConstraint, Index, Enum as SQLEnum
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import enum

Base = declarative_base()


# ===========================================
# 枚举类型
# ===========================================

class SubstanceCategory(str, enum.Enum):
    """物质类别"""
    POLYMER = "polymer"
    SALT = "salt"
    SOLVENT = "solvent"
    MICROBE = "microbe"
    ALGAE = "algae"
    PROTEIN = "protein"
    OTHER = "other"


class PropertyType(str, enum.Enum):
    """属性类型"""
    PH_RESPONSIVE = "ph_responsive"
    TEMPERATURE_RESPONSIVE = "temperature_responsive"
    REDOX_RESPONSIVE = "redox_responsive"
    ENZYME_RESPONSIVE = "enzyme_responsive"
    TARGETING = "targeting"
    BIODEGRADABLE = "biodegradable"
    BIOCOMPATIBLE = "biocompatible"
    AMPHIPHILIC = "amphiphilic"
    BARRIER_PROPERTY = "barrier_property"


class PhaseType(str, enum.Enum):
    """相态类型"""
    TWO_PHASE = "two-phase"
    SINGLE_PHASE = "single-phase"
    BOUNDARY = "boundary"


# ===========================================
# 模型定义
# ===========================================

class Paper(Base):
    """文献表"""
    __tablename__ = "papers"
    
    id = Column(Integer, primary_key=True, index=True)
    doi = Column(String(255), unique=True, index=True)
    title = Column(Text, nullable=False)
    authors = Column(ARRAY(Text))
    journal = Column(String(255))
    year = Column(Integer, CheckConstraint('year >= 1900 AND year <= 2100'))
    pdf_path = Column(Text)
    markdown_path = Column(Text)
    subdomain = Column(String(100), index=True)
    processing_status = Column(String(50), default='pending')
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    experiments = relationship("Experiment", back_populates="paper", cascade="all, delete-orphan")
    annotations = relationship("AnnotationRecord", back_populates="paper", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Paper(id={self.id}, title='{self.title[:30]}...')>"


class Substance(Base):
    """物质实体表"""
    __tablename__ = "substances"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    smiles = Column(Text, unique=True, index=True)
    pubchem_id = Column(String(50))
    cas_number = Column(String(50))
    molecular_weight = Column(DECIMAL)
    category = Column(SQLEnum(SubstanceCategory), nullable=False, index=True)
    synonyms = Column(ARRAY(Text))
    manufacturer = Column(String(255))
    # embedding = Column(Vector(512))  # 需要pgvector扩展
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    properties = relationship("PolymerProperty", back_populates="substance", cascade="all, delete-orphan")
    phase_diagrams_a = relationship("PhaseDiagram", foreign_keys="PhaseDiagram.substance_a_id", back_populates="substance_a")
    phase_diagrams_b = relationship("PhaseDiagram", foreign_keys="PhaseDiagram.substance_b_id", back_populates="substance_b")
    applications = relationship("SubstanceApplication", back_populates="substance", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Substance(id={self.id}, name='{self.name}', category={self.category})>"


class PolymerProperty(Base):
    """高分子功能属性表"""
    __tablename__ = "polymer_properties"
    
    id = Column(Integer, primary_key=True, index=True)
    substance_id = Column(Integer, ForeignKey('substances.id', ondelete='CASCADE'), nullable=False)
    property_type = Column(SQLEnum(PropertyType), nullable=False, index=True)
    property_value = Column(JSONB, nullable=False)
    confidence_score = Column(DECIMAL(3, 2), CheckConstraint('confidence_score >= 0 AND confidence_score <= 1'))
    source_paper_id = Column(Integer, ForeignKey('papers.id'))
    evidence_text = Column(Text)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    
    # 关系
    substance = relationship("Substance", back_populates="properties")
    source_paper = relationship("Paper")
    
    # 索引
    __table_args__ = (
        Index('idx_property_value', property_value, postgresql_using='gin'),
    )
    
    def __repr__(self):
        return f"<PolymerProperty(id={self.id}, type={self.property_type})>"


class Experiment(Base):
    """实验记录表"""
    __tablename__ = "experiments"
    
    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, ForeignKey('papers.id', ondelete='CASCADE'), nullable=False, index=True)
    experiment_type = Column(String(50), nullable=False, index=True)
    conditions = Column(JSONB)
    success = Column(Boolean)
    notes = Column(Text)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    
    # 关系
    paper = relationship("Paper", back_populates="experiments")
    phase_diagrams = relationship("PhaseDiagram", back_populates="experiment", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Experiment(id={self.id}, type='{self.experiment_type}')>"


class PhaseDiagram(Base):
    """相图数据表"""
    __tablename__ = "phase_diagrams"
    
    id = Column(Integer, primary_key=True, index=True)
    experiment_id = Column(Integer, ForeignKey('experiments.id', ondelete='CASCADE'), nullable=False)
    substance_a_id = Column(Integer, ForeignKey('substances.id', ondelete='CASCADE'), nullable=False)
    substance_b_id = Column(Integer, ForeignKey('substances.id', ondelete='CASCADE'), nullable=False)
    concentration_a = Column(DECIMAL, nullable=False, CheckConstraint('concentration_a >= 0 AND concentration_a <= 100'))
    concentration_b = Column(DECIMAL, nullable=False, CheckConstraint('concentration_b >= 0 AND concentration_b <= 100'))
    concentration_unit = Column(String(20), default='wt%')
    temperature = Column(DECIMAL)
    temperature_unit = Column(String(20), default='celsius')
    ph_value = Column(DECIMAL, CheckConstraint('ph_value >= 0 AND ph_value <= 14'))
    phase_type = Column(SQLEnum(PhaseType), nullable=False, index=True)
    top_phase_composition = Column(JSONB)
    bottom_phase_composition = Column(JSONB)
    data_source = Column(String(50))
    figure_reference = Column(String(100))
    extraction_confidence = Column(DECIMAL(3, 2))
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    
    # 关系
    experiment = relationship("Experiment", back_populates="phase_diagrams")
    substance_a = relationship("Substance", foreign_keys=[substance_a_id], back_populates="phase_diagrams_a")
    substance_b = relationship("Substance", foreign_keys=[substance_b_id], back_populates="phase_diagrams_b")
    boundaries = relationship("PhaseBoundary", back_populates="phase_diagram", cascade="all, delete-orphan")
    
    # 复合索引
    __table_args__ = (
        Index('idx_phase_diagrams_substances', substance_a_id, substance_b_id),
    )
    
    def __repr__(self):
        return f"<PhaseDiagram(id={self.id}, phase={self.phase_type})>"


class PhaseBoundary(Base):
    """相图边界曲线表"""
    __tablename__ = "phase_boundaries"
    
    id = Column(Integer, primary_key=True, index=True)
    phase_diagram_id = Column(Integer, ForeignKey('phase_diagrams.id', ondelete='CASCADE'), nullable=False)
    curve_type = Column(String(50))
    equation = Column(Text)
    data_points = Column(JSONB, nullable=False)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    
    # 关系
    phase_diagram = relationship("PhaseDiagram", back_populates="boundaries")
    
    def __repr__(self):
        return f"<PhaseBoundary(id={self.id}, type='{self.curve_type}')>"


class Application(Base):
    """应用场景表"""
    __tablename__ = "applications"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True)
    description = Column(Text)
    category = Column(String(100), index=True)
    requirements = Column(JSONB)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    
    # 关系
    substances = relationship("SubstanceApplication", back_populates="application", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Application(id={self.id}, name='{self.name}')>"


class SubstanceApplication(Base):
    """物质-应用关联表"""
    __tablename__ = "substance_applications"
    
    id = Column(Integer, primary_key=True, index=True)
    substance_id = Column(Integer, ForeignKey('substances.id', ondelete='CASCADE'), nullable=False)
    application_id = Column(Integer, ForeignKey('applications.id', ondelete='CASCADE'), nullable=False)
    success_score = Column(DECIMAL(3, 2), CheckConstraint('success_score >= 0 AND success_score <= 1'))
    evidence_count = Column(Integer, default=1)
    source_papers = Column(ARRAY(Integer))
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    
    # 关系
    substance = relationship("Substance", back_populates="applications")
    application = relationship("Application", back_populates="substances")
    
    # 唯一约束
    __table_args__ = (
        Index('idx_substance_application_unique', substance_id, application_id, unique=True),
    )
    
    def __repr__(self):
        return f"<SubstanceApplication(substance_id={self.substance_id}, application_id={self.application_id})>"


class User(Base):
    """用户表"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), default='researcher')
    permissions = Column(ARRAY(Text))
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    last_login = Column(TIMESTAMP)
    
    # 关系
    queries = relationship("QueryHistory", back_populates="user")
    annotations = relationship("AnnotationRecord", foreign_keys="AnnotationRecord.annotator_id")
    reviews = relationship("AnnotationRecord", foreign_keys="AnnotationRecord.reviewer_id")
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}')>"


class QueryHistory(Base):
    """查询历史表"""
    __tablename__ = "query_history"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    query_type = Column(String(50))
    query_params = Column(JSONB)
    results_count = Column(Integer)
    execution_time_ms = Column(Integer)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    
    # 关系
    user = relationship("User", back_populates="queries")
    
    def __repr__(self):
        return f"<QueryHistory(id={self.id}, type='{self.query_type}')>"


class AnnotationRecord(Base):
    """数据标注记录表"""
    __tablename__ = "annotation_records"
    
    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, ForeignKey('papers.id', ondelete='CASCADE'), nullable=False)
    annotator_id = Column(Integer, ForeignKey('users.id'))
    annotation_data = Column(JSONB, nullable=False)
    quality_score = Column(DECIMAL(3, 2))
    review_status = Column(String(50), default='pending')
    reviewer_id = Column(Integer, ForeignKey('users.id'))
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    reviewed_at = Column(TIMESTAMP)
    
    # 关系
    paper = relationship("Paper", back_populates="annotations")
    annotator = relationship("User", foreign_keys=[annotator_id])
    reviewer = relationship("User", foreign_keys=[reviewer_id])
    
    def __repr__(self):
        return f"<AnnotationRecord(id={self.id}, paper_id={self.paper_id}, status='{self.review_status}')>"

"""
物质管理API路由
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.database import get_db
from src.models.database import Substance, PolymerProperty
from src.models.schema import (
    SubstanceCreate,
    SubstanceResponse,
    SubstanceSearchRequest,
    SubstanceSearchResponse,
    PropertyCreate,
    PropertyResponse
)

router = APIRouter()


@router.post("/", response_model=SubstanceResponse, status_code=status.HTTP_201_CREATED)
async def create_substance(
    substance: SubstanceCreate,
    db: Session = Depends(get_db)
):
    """
    创建新物质
    
    - **name**: 物质名称
    - **smiles**: SMILES化学式（唯一）
    - **category**: 物质类别
    """
    # 检查SMILES是否已存在
    if substance.smiles:
        existing = db.query(Substance).filter(
            Substance.smiles == substance.smiles
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"SMILES '{substance.smiles}' 已存在 (ID: {existing.id})"
            )
    
    # 创建新物质
    db_substance = Substance(**substance.model_dump())
    db.add(db_substance)
    db.commit()
    db.refresh(db_substance)
    
    return db_substance


@router.get("/{substance_id}", response_model=SubstanceResponse)
async def get_substance(
    substance_id: int,
    db: Session = Depends(get_db)
):
    """获取物质详情"""
    substance = db.query(Substance).filter(Substance.id == substance_id).first()
    
    if not substance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"物质 ID {substance_id} 不存在"
        )
    
    return substance


@router.get("/search/", response_model=SubstanceSearchResponse)
async def search_substances(
    q: str,
    category: str = None,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """
    搜索物质
    
    - **q**: 搜索关键词（匹配名称或同义词）
    - **category**: 可选，过滤物质类别
    - **limit**: 返回结果数量（默认20）
    """
    query = db.query(Substance)
    
    # 关键词搜索（使用LIKE，生产环境应使用全文搜索）
    query = query.filter(
        (Substance.name.ilike(f"%{q}%")) |
        (Substance.smiles.ilike(f"%{q}%"))
    )
    
    # 类别过滤
    if category:
        query = query.filter(Substance.category == category)
    
    # 获取总数
    total = query.count()
    
    # 分页
    results = query.limit(limit).all()
    
    return SubstanceSearchResponse(
        total=total,
        results=results
    )


@router.post("/{substance_id}/properties", response_model=PropertyResponse)
async def add_property(
    substance_id: int,
    property_data: PropertyCreate,
    db: Session = Depends(get_db)
):
    """为物质添加功能属性"""
    # 验证物质存在
    substance = db.query(Substance).filter(Substance.id == substance_id).first()
    if not substance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"物质 ID {substance_id} 不存在"
        )
    
    # 创建属性
    db_property = PolymerProperty(
        substance_id=substance_id,
        **property_data.model_dump(exclude={"substance_id"})
    )
    db.add(db_property)
    db.commit()
    db.refresh(db_property)
    
    return db_property


@router.get("/{substance_id}/properties", response_model=List[PropertyResponse])
async def get_properties(
    substance_id: int,
    db: Session = Depends(get_db)
):
    """获取物质的所有属性"""
    properties = db.query(PolymerProperty).filter(
        PolymerProperty.substance_id == substance_id
    ).all()
    
    return properties

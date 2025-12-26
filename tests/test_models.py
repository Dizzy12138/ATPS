"""
数据库模型测试
"""

import pytest
from src.models.database import (
    Substance, PolymerProperty, Paper, SubstanceCategory, PropertyType
)


class TestSubstanceModel:
    """测试物质模型"""
    
    def test_create_substance(self, db_session):
        """测试创建物质"""
        substance = Substance(
            name="Test Polymer",
            smiles="C(CO)O",
            category=SubstanceCategory.POLYMER,
            molecular_weight=5000
        )
        
        db_session.add(substance)
        db_session.commit()
        
        assert substance.id is not None
        assert substance.name == "Test Polymer"
        assert substance.category == SubstanceCategory.POLYMER
        assert substance.created_at is not None
    
    def test_substance_relationships(self, db_session):
        """测试物质关系"""
        # 创建物质
        substance = Substance(
            name="PEG",
            smiles="C(CO)O",
            category=SubstanceCategory.POLYMER
        )
        db_session.add(substance)
        db_session.commit()
        
        # 添加属性
        prop = PolymerProperty(
            substance_id=substance.id,
            property_type=PropertyType.PH_RESPONSIVE,
            property_value={"range": [6, 8]},
            confidence_score=0.9
        )
        db_session.add(prop)
        db_session.commit()
        
        # 验证关系
        assert len(substance.properties) == 1
        assert substance.properties[0].property_type == PropertyType.PH_RESPONSIVE


class TestPaperModel:
    """测试文献模型"""
    
    def test_create_paper(self, db_session):
        """测试创建文献"""
        paper = Paper(
            title="Test Paper",
            authors=["Author 1", "Author 2"],
            year=2024,
            doi="10.1234/test",
            subdomain="phase_separation"
        )
        
        db_session.add(paper)
        db_session.commit()
        
        assert paper.id is not None
        assert paper.title == "Test Paper"
        assert len(paper.authors) == 2
        assert paper.processing_status == "pending"

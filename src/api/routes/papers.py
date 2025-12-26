"""
文献管理API路由
处理PDF上传、OCR、数据提取等
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session
import os
import uuid
import json

from src.database import get_db
from src.config import settings
from src.models.database import Paper
from src.models.schema import (
    PaperCreate,
    PaperResponse,
    PaperUploadMetadata,
    PaperUploadResponse,
    ProcessingStatusResponse
)

router = APIRouter()


# 存储处理状态（生产环境应使用Redis）
processing_status = {}


@router.post("/upload", response_model=PaperUploadResponse)
async def upload_paper(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    authors: Optional[str] = Form(None),  # JSON字符串
    year: Optional[int] = Form(None),
    doi: Optional[str] = Form(None),
    subdomain: str = Form("phase_separation"),
    db: Session = Depends(get_db)
):
    """
    上传PDF文献并启动处理任务
    
    - **file**: PDF文件
    - **title**: 文献标题（可选）
    - **authors**: 作者列表（JSON字符串，可选）
    - **year**: 发表年份（可选）
    - **doi**: DOI（可选）
    - **subdomain**: 子领域分类（默认: phase_separation）
    """
    # 验证文件类型
    if not file.filename.endswith('.pdf'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="只接受PDF文件"
        )
    
    # 验证文件大小
    file_size = 0
    chunk_size = 1024 * 1024  # 1MB chunks
    max_size = settings.max_upload_size_mb * 1024 * 1024
    
    # 生成唯一文件名
    paper_id = f"p_{uuid.uuid4().hex[:12]}"
    filename = f"{paper_id}_{file.filename}"
    pdf_path = os.path.join(settings.pdf_storage_dir, filename)
    markdown_path = os.path.join(settings.markdown_storage_dir, f"{paper_id}.md")
    
    # 确保目录存在
    os.makedirs(settings.pdf_storage_dir, exist_ok=True)
    os.makedirs(settings.markdown_storage_dir, exist_ok=True)
    
    # 保存文件
    try:
        with open(pdf_path, 'wb') as f:
            while chunk := await file.read(chunk_size):
                file_size += len(chunk)
                if file_size > max_size:
                    os.remove(pdf_path)  # 删除已保存的部分
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"文件大小超过限制({settings.max_upload_size_mb}MB)"
                    )
                f.write(chunk)
    except Exception as e:
        if os.path.exists(pdf_path):
            os.remove(pdf_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"文件保存失败: {str(e)}"
        )
    
    # 解析authors JSON
    authors_list = None
    if authors:
        try:
            authors_list = json.loads(authors)
        except json.JSONDecodeError:
            authors_list = [a.strip() for a in authors.split(',')]
    
    # 创建数据库记录
    db_paper = Paper(
        title=title or file.filename,
        authors=authors_list,
        year=year,
        doi=doi,
        subdomain=subdomain,
        pdf_path=pdf_path,
        markdown_path=markdown_path,
        processing_status='pending'
    )
    
    db.add(db_paper)
    db.commit()
    db.refresh(db_paper)
    
    # 初始化处理状态
    processing_status[paper_id] = {
        'paper_id': paper_id,
        'db_id': db_paper.id,
        'status': 'pending',
        'progress': {
            'ocr': '0%',
            'extraction': '0%',
            'cleaning': '0%'
        }
    }
    
    # 添加后台处理任务
    background_tasks.add_task(
        process_paper_task,
        paper_id=paper_id,
        db_paper_id=db_paper.id,
        pdf_path=pdf_path,
        markdown_path=markdown_path
    )
    
    return PaperUploadResponse(
        paper_id=paper_id,
        status='processing',
        estimated_time=120,  # 估算2分钟
        message=f"文献已上传，正在处理中。使用GET /api/v1/papers/{paper_id}/status查询进度"
    )


@router.get("/{paper_id}/status", response_model=ProcessingStatusResponse)
async def get_processing_status(
    paper_id: str,
    db: Session = Depends(get_db)
):
    """
    查询文献处理状态
    
    - **paper_id**: 文献ID（上传时返回的ID）
    """
    if paper_id not in processing_status:
        # 查询数据库
        db_paper = db.query(Paper).filter(
            Paper.pdf_path.like(f"%{paper_id}%")
        ).first()
        
        if not db_paper:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"文献 {paper_id} 不存在"
            )
        
        # 构造状态响应
        return ProcessingStatusResponse(
            paper_id=paper_id,
            status=db_paper.processing_status,
            progress={
                'ocr': '100%' if db_paper.processing_status == 'completed' else '0%',
                'extraction': '100%' if db_paper.processing_status == 'completed' else '0%',
                'cleaning': '100%' if db_paper.processing_status == 'completed' else '0%'
            }
        )
    
    status_data = processing_status[paper_id]
    
    return ProcessingStatusResponse(
        paper_id=paper_id,
        status=status_data['status'],
        progress=status_data['progress'],
        results=status_data.get('results'),
        error=status_data.get('error')
    )


@router.get("/{paper_id}", response_model=PaperResponse)
async def get_paper(
    paper_id: int,
    db: Session = Depends(get_db)
):
    """获取文献详情"""
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"文献 ID {paper_id} 不存在"
        )
    
    return paper


@router.get("/", response_model=list[PaperResponse])
async def list_papers(
    skip: int = 0,
    limit: int = 20,
    subdomain: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    获取文献列表
    
    - **skip**: 跳过数量
    - **limit**: 返回数量
    - **subdomain**: 过滤子领域
    - **status**: 过滤处理状态
    """
    query = db.query(Paper)
    
    if subdomain:
        query = query.filter(Paper.subdomain == subdomain)
    
    if status:
        query = query.filter(Paper.processing_status == status)
    
    papers = query.order_by(Paper.created_at.desc()).offset(skip).limit(limit).all()
    
    return papers


# ===========================================
# 后台处理任务
# ===========================================

def process_paper_task(
    paper_id: str,
    db_paper_id: int,
    pdf_path: str,
    markdown_path: str
):
    """
    后台任务：处理PDF文献
    
    步骤：
    1. OCR提取文本
    2. 转换为Markdown
    3. 数据提取（可选，在extraction端点触发）
    """
    from src.database import get_db_context
    
    try:
        # 更新状态：OCR中
        processing_status[paper_id]['status'] = 'processing'
        processing_status[paper_id]['progress']['ocr'] = '30%'
        
        # 步骤1: OCR提取
        markdown_text = perform_ocr(pdf_path)
        
        processing_status[paper_id]['progress']['ocr'] = '100%'
        
        # 步骤2: 保存Markdown
        with open(markdown_path, 'w', encoding='utf-8') as f:
            f.write(markdown_text)
        
        processing_status[paper_id]['progress']['extraction'] = '0%'
        processing_status[paper_id]['progress'][' cleaning'] = '0%'
        
        # 更新数据库
        with get_db_context() as db:
            paper = db.query(Paper).filter(Paper.id == db_paper_id).first()
            if paper:
                paper.markdown_path = markdown_path
                paper.processing_status = 'completed'
                db.commit()
        
        # 更新最终状态
        processing_status[paper_id]['status'] = 'completed'
        processing_status[paper_id]['results'] = {
            'markdown_saved': True,
            'text_length': len(markdown_text)
        }
        
    except Exception as e:
        processing_status[paper_id]['status'] = 'failed'
        processing_status[paper_id]['error'] = str(e)
        
        # 更新数据库
        with get_db_context() as db:
            paper = db.query(Paper).filter(Paper.id == db_paper_id).first()
            if paper:
                paper.processing_status = 'failed'
                db.commit()


def perform_ocr(pdf_path: str) -> str:
    """
    使用PaddleOCR执行OCR
    
    Args:
        pdf_path: PDF文件路径
    
    Returns:
        Markdown格式的文本
    """
    try:
        from pdf2image import convert_from_path
        from paddleocr import PaddleOCR
        
        # 初始化OCR
        ocr = PaddleOCR(
            use_angle_cls=True,
            lang=settings.paddleocr_lang,
            show_log=False
        )
        
        # 转换PDF为图片
        images = convert_from_path(pdf_path, dpi=200)
        
        markdown_text = "# OCR提取结果\n\n"
        
        # 对每一页进行OCR
        for page_num, image in enumerate(images, 1):
            markdown_text += f"## Page {page_num}\n\n"
            
            # 保存临时图片
            import tempfile
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                image.save(tmp.name)
                temp_img_path = tmp.name
            
            # OCR识别
            result = ocr.ocr(temp_img_path, cls=True)
            
            # 提取文本
            if result and result[0]:
                for line in result[0]:
                    text = line[1][0]
                    confidence = line[1][1]
                    if confidence > 0.5:  # 置信度阈值
                        markdown_text += text + "\n"
            
            markdown_text += "\n"
            
            # 删除临时文件
            os.remove(temp_img_path)
        
        return markdown_text
        
    except ImportError as e:
        # 如果PaddleOCR未安装，返回简单提取
        return f"# OCR未配置\n\n请安装PaddleOCR: pip install paddleocr pdf2image\n\n错误: {str(e)}"
    except Exception as e:
        raise Exception(f"OCR处理失败: {str(e)}")

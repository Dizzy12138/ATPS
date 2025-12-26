"""
对话查询API路由
处理自然语言查询和智能推理
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import uuid

from src.database import get_db
from src.models.schema import ChatQueryRequest, ChatQueryResponse
from src.agents.chat import ChatAgent


router = APIRouter()


# 全局ChatAgent实例
chat_agent = ChatAgent()


# 会话存储（生产环境应使用Redis）
sessions = {}


@router.post("/query", response_model=ChatQueryResponse)
async def chat_query(
    request: ChatQueryRequest,
    db: Session = Depends(get_db)
):
    """
    处理自然语言查询
    
    - **session_id**: 会话ID（可选，用于上下文连续性）
    - **query**: 用户查询文本
    - **context**: 额外上下文信息（可选）
    
    示例查询：
    - "找PEG 6000"
    - "找pH响应性的聚合物"
    - "我有PEG，帮我找能形成ATPS的物质"
    - "PEG和Dextran能形成ATPS吗？"
    """
    import time
    start_time = time.time()
    
    # 获取或创建会话
    session_id = request.session_id or f"sess_{uuid.uuid4().hex[:12]}"
    
    if session_id not in sessions:
        sessions[session_id] = {
            'history': [],
            'context': request.context or {}
        }
    
    session = sessions[session_id]
    
    # 合并上下文
    merged_context = {**session['context'], **(request.context or {})}
    merged_context['session_id'] = session_id
    
    # 处理查询
    try:
        result = chat_agent.process_query(request.query, merged_context)
        
        # 保存到历史
        session['history'].append({
            'query': request.query,
            'intent': result.evidence_chain[0]['type'] if result.evidence_chain else 'unknown',
            'answer': result.answer
        })
        
        # 转换为响应格式
        recommendations = []
        for rec in result.recommendations:
            recommendations.append({
                'substance_id': rec.get('id', 0),
                'substance_name': rec.get('name', ''),
                'smiles': rec.get('smiles'),
                'compatibility_score': rec.get('compatibility_score', rec.get('confidence', 0.5)),
                'reasoning': rec.get('evidence', rec.get('reasoning', '')),
                'recommended_conditions': rec.get('recommended_conditions', {}),
                'evidence_chain': result.evidence_chain,
                'confidence': result.confidence,
                'warning': rec.get('warning')
            })
        
        execution_time = int((time.time() - start_time) * 1000)
        
        return ChatQueryResponse(
            query_id=f"q_{uuid.uuid4().hex[:12]}",
            intent=result.evidence_chain[0]['type'] if result.evidence_chain else 'unknown',
            results=recommendations,
            execution_time_ms=execution_time
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查询处理失败: {str(e)}"
        )


@router.get("/session/{session_id}/history")
async def get_session_history(session_id: str):
    """
    获取会话历史
    
    - **session_id**: 会话ID
    """
    if session_id not in sessions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"会话 {session_id} 不存在"
        )
    
    return {
        "session_id": session_id,
        "history": sessions[session_id]['history']
    }


@router.delete("/session/{session_id}")
async def clear_session(session_id: str):
    """
    清除会话
    
    - **session_id**: 会话ID
    """
    if session_id in sessions:
        del sessions[session_id]
        return {"message": f"会话 {session_id} 已清除"}
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"会话 {session_id} 不存在"
        )


@router.post("/extract-intent")
async def extract_intent(query: str):
    """
    提取查询意图（调试用）
    
    - **query**: 用户查询文本
    """
    from src.agents.chat import IntentClassifier
    
    classifier = IntentClassifier()
    query_context = classifier.classify(query)
    
    return {
        "query": query,
        "intent": query_context.intent.value,
        "entities": query_context.entities,
        "constraints": query_context.constraints
    }

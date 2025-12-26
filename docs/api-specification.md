# ATPS平台API接口规范

## 版本信息
- **API版本**: v1.0
- **协议**: HTTPS
- **格式**: JSON
- **认证**: JWT Bearer Token

---

## 1. 文献管理模块

### 1.1 上传PDF文献

**端点**: `POST /api/v1/papers/upload`

**请求体**:
```json
{
  "file": "multipart/form-data",
  "metadata": {
    "title": "Phase separation in PEG-Dextran systems",
    "authors": ["Zhang San", "Li Si"],
    "year": 2023,
    "doi": "10.xxxx/xxxxx"
  }
}
```

**响应**:
```json
{
  "paper_id": "p_12345",
  "status": "processing",
  "estimated_time": 120,
  "message": "文献已加入处理队列"
}
```

### 1.2 查询处理状态

**端点**: `GET /api/v1/papers/{paper_id}/status`

**响应**:
```json
{
  "paper_id": "p_12345",
  "status": "completed",
  "progress": {
    "ocr": "100%",
    "extraction": "100%",
    "cleaning": "100%"
  },
  "results": {
    "substances_extracted": 15,
    "experiments_extracted": 8,
    "phase_diagrams_extracted": 3
  }
}
```

### 1.3 获取提取结果

**端点**: `GET /api/v1/papers/{paper_id}/extraction`

**响应**:
```json
{
  "paper_id": "p_12345",
  "subdomain": "polymer_phase_separation",
  "substances": [
    {
      "name": "Polyethylene glycol",
      "smiles": "C(CO)O",
      "synonyms": ["PEG", "PEO"],
      "pubchem_id": "174",
      "confidence": 0.95
    }
  ],
  "experiments": [...],
  "phase_diagrams": [
    {
      "substance_a": "PEG 6000",
      "substance_b": "Dextran T500",
      "conditions": {
        "temperature": 25,
        "ph": 7.0
      },
      "data_points": [
        {"conc_a": 5.0, "conc_b": 10.0, "phase": "two-phase"},
        {"conc_a": 3.0, "conc_b": 8.0, "phase": "single-phase"}
      ]
    }
  ]
}
```

---

## 2. 物质管理模块

### 2.1 搜索物质

**端点**: `GET /api/v1/substances/search`

**查询参数**:
- `q`: 搜索关键词（支持名称、SMILES）
- `category`: 物质类别（polymer/microbe/algae）
- `limit`: 返回数量（默认20）

**示例**: `GET /api/v1/substances/search?q=PEG&category=polymer&limit=10`

**响应**:
```json
{
  "total": 156,
  "results": [
    {
      "id": "s_001",
      "name": "Polyethylene glycol 6000",
      "smiles": "C(CO)O",
      "molecular_weight": 6000,
      "category": "polymer",
      "synonyms": ["PEG 6000", "PEO 6000"]
    }
  ]
}
```

### 2.2 获取物质详情

**端点**: `GET /api/v1/substances/{substance_id}`

**响应**:
```json
{
  "id": "s_001",
  "name": "Polyethylene glycol 6000",
  "smiles": "C(CO)O",
  "properties": [
    {
      "type": "ph_responsive",
      "value": {"range": [6.0, 8.0]},
      "confidence": 0.89,
      "source_papers": ["p_123", "p_456"]
    },
    {
      "type": "temperature_responsive",
      "value": {"transition_temp": 37},
      "confidence": 0.76,
      "source_papers": ["p_789"]
    }
  ],
  "atps_partners": [
    {
      "partner_id": "s_002",
      "partner_name": "Dextran T500",
      "experiment_count": 12,
      "typical_conditions": {
        "temperature": [20, 30],
        "ph": [6.5, 7.5]
      }
    }
  ]
}
```

### 2.3 添加物质属性

**端点**: `POST /api/v1/substances/{substance_id}/properties`

**请求体**:
```json
{
  "property_type": "targeting",
  "property_value": {
    "modification": "folic_acid",
    "targeting_cells": ["cancer_cells"]
  },
  "source_paper_id": "p_999",
  "confidence": 0.92
}
```

**响应**:
```json
{
  "property_id": "prop_12345",
  "message": "属性添加成功"
}
```

---

## 3. 对话推理模块

### 3.1 发起对话查询

**端点**: `POST /api/v1/chat/query`

**请求体**:
```json
{
  "session_id": "session_abc123",
  "query": "我有高分子A（耐酸），帮我找个能形成ATPS的B",
  "context": {
    "substance_a_properties": {
      "acid_resistant": true,
      "ph_stability": [1, 3]
    }
  }
}
```

**响应**:
```json
{
  "query_id": "q_67890",
  "intent": "property_matching",
  "results": [
    {
      "substance_id": "s_045",
      "substance_name": "Dextran T500",
      "compatibility_score": 0.87,
      "reasoning": "基于12篇文献的证据链，Dextran在pH 2-7范围内保持稳定，与耐酸高分子A的环境兼容。已知PEG与Dextran能形成ATPS（文献p_123），而A与PEG的结构相似度为0.76。",
      "recommended_conditions": {
        "concentration_a": "8-12 wt%",
        "concentration_b": "10-15 wt%",
        "temperature": "20-25℃",
        "ph": 2.5
      },
      "evidence_chain": [
        {
          "paper_id": "p_123",
          "doi": "10.xxxx/yyyy",
          "evidence": "PEG + Dextran在pH 2-8范围内形成稳定ATPS"
        },
        {
          "paper_id": "p_456",
          "doi": "10.xxxx/zzzz",
          "evidence": "A的结构指纹与PEG相似（Tanimoto系数=0.76）"
        }
      ],
      "confidence": 0.87,
      "warning": "此为推理结果，建议进行实验验证"
    }
  ]
}
```

### 3.2 WebSocket实时推理

**端点**: `ws://api.atps.com/v1/chat/stream`

**连接参数**:
```json
{
  "token": "Bearer eyJhbGc...",
  "session_id": "session_abc123"
}
```

**客户端消息**:
```json
{
  "type": "query",
  "content": "验证P+D体系的可行性"
}
```

**服务端流式响应**:
```json
{"type": "status", "content": "正在检索P和D的实验记录..."}
{"type": "status", "content": "找到23条相关实验..."}
{"type": "status", "content": "分析相图数据..."}
{
  "type": "result",
  "content": {
    "feasibility": "high",
    "direct_evidence": true,
    "experiment_count": 23,
    "summary": "P+D体系已有充分实验验证..."
  }
}
```

---

## 4. 知识图谱模块

### 4.1 图谱可视化数据

**端点**: `GET /api/v1/graph/visualization`

**查询参数**:
- `center_substance_id`: 中心节点ID
- `depth`: 遍历深度（1-3）
- `relation_type`: 关系类型过滤

**示例**: `GET /api/v1/graph/visualization?center_substance_id=s_001&depth=2&relation_type=FORMS_ATPS_WITH`

**响应**:
```json
{
  "nodes": [
    {
      "id": "s_001",
      "label": "PEG 6000",
      "type": "Substance",
      "properties": {
        "category": "polymer",
        "experiment_count": 45
      }
    },
    {
      "id": "s_002",
      "label": "Dextran T500",
      "type": "Substance",
      "properties": {
        "category": "polymer",
        "experiment_count": 38
      }
    }
  ],
  "edges": [
    {
      "source": "s_001",
      "target": "s_002",
      "type": "FORMS_ATPS_WITH",
      "properties": {
        "experiment_count": 12,
        "avg_temperature": 25,
        "avg_ph": 7.0
      }
    }
  ]
}
```

### 4.2 路径发现

**端点**: `POST /api/v1/graph/find-path`

**请求体**:
```json
{
  "source_id": "s_001",
  "target_id": "s_050",
  "max_depth": 3,
  "relation_types": ["FORMS_ATPS_WITH", "SIMILAR_TO"]
}
```

**响应**:
```json
{
  "paths": [
    {
      "length": 2,
      "nodes": ["s_001", "s_002", "s_050"],
      "relations": ["FORMS_ATPS_WITH", "FORMS_ATPS_WITH"],
      "confidence": 0.82,
      "explanation": "PEG与Dextran形成ATPS，Dextran与目标物质s_050也能形成ATPS"
    }
  ]
}
```

### 4.3 链接预测（岛屿搭桥）

**端点**: `POST /api/v1/graph/predict-links`

**请求体**:
```json
{
  "substance_id": "s_001",
  "prediction_type": "FORMS_ATPS_WITH",
  "top_k": 10,
  "algorithm": "node2vec"
}
```

**响应**:
```json
{
  "predictions": [
    {
      "substance_id": "s_078",
      "substance_name": "Polyvinylpyrrolidone K30",
      "similarity_score": 0.91,
      "reasoning": "基于图结构相似性和共同邻居分析",
      "common_neighbors": ["s_002", "s_015", "s_023"],
      "recommendation": "高概率可形成ATPS，建议实验验证"
    }
  ]
}
```

---

## 5. 创新功能模块

### 5.1 多属性交叉查询

**端点**: `POST /api/v1/advanced/multi-attribute-search`

**请求体**:
```json
{
  "requirements": [
    {
      "property": "ph_responsive",
      "constraint": {"range": [2, 4]}
    },
    {
      "property": "temperature_responsive",
      "constraint": {"below": 40}
    },
    {
      "property": "targeting",
      "constraint": {"modification": "folic_acid"}
    },
    {
      "property": "biodegradable",
      "constraint": true
    }
  ],
  "combination_mode": "and",
  "top_k": 20
}
```

**响应**:
```json
{
  "matched_substances": [
    {
      "id": "s_123",
      "name": "Chitosan-FA conjugate",
      "match_score": 0.94,
      "matched_properties": [
        {
          "property": "ph_responsive",
          "value": {"range": [2, 5]},
          "match": true
        },
        {
          "property": "temperature_responsive",
          "value": {"transition": 37},
          "match": true
        }
      ],
      "missing_properties": [],
      "suggested_combinations": [
        {
          "partner": "PEG-b-PLA",
          "rationale": "增强温度响应性"
        }
      ]
    }
  ],
  "total_matches": 3
}
```

### 5.2 跨领域材料推荐

**端点**: `POST /api/v1/advanced/cross-domain-recommendation`

**请求体**:
```json
{
  "application_scenario": "microbe_delivery",
  "target_microbe": "Lactobacillus rhamnosus",
  "environmental_constraints": {
    "ph": 2.0,
    "temperature": 37,
    "enzymatic_resistance": ["pepsin", "trypsin"]
  }
}
```

**响应**:
```json
{
  "recommendations": [
    {
      "material_id": "s_456",
      "material_name": "Alginate-Chitosan microspheres",
      "suitability_score": 0.89,
      "original_applications": ["drug_delivery", "cell_encapsulation"],
      "new_application_feasibility": {
        "microbe_compatibility": 0.92,
        "ph_stability": 0.95,
        "enzymatic_protection": 0.78
      },
      "innovation_potential": "high",
      "patent_opportunity": true,
      "reasoning": "该材料在药物递送领域已验证耐酸性，与目标菌株的壁材料化学兼容性高，可实现老材料新用途"
    }
  ]
}
```

---

## 6. 数据管理模块

### 6.1 批量导入实验数据

**端点**: `POST /api/v1/data/bulk-import`

**请求体**:
```json
{
  "data_format": "csv",
  "file_url": "https://storage.atps.com/data/experiments_batch_01.csv",
  "mapping": {
    "substance_a": "column_1",
    "substance_b": "column_2",
    "concentration_a": "column_3",
    "concentration_b": "column_4",
    "temperature": "column_5",
    "ph": "column_6"
  },
  "auto_clean": true
}
```

**响应**:
```json
{
  "job_id": "import_789",
  "status": "processing",
  "total_rows": 1500,
  "estimated_completion": "2025-12-26T12:00:00Z"
}
```

### 6.2 数据质量报告

**端点**: `GET /api/v1/data/quality-report`

**响应**:
```json
{
  "generated_at": "2025-12-26T11:00:00Z",
  "statistics": {
    "total_substances": 12000,
    "total_experiments": 45000,
    "total_papers": 3500,
    "duplicate_rate": 0.02,
    "missing_smiles_rate": 0.05
  },
  "quality_issues": [
    {
      "type": "missing_smiles",
      "count": 600,
      "severity": "medium",
      "affected_substances": ["s_001", "s_045", "..."]
    },
    {
      "type": "unit_inconsistency",
      "count": 120,
      "severity": "high",
      "affected_experiments": ["e_789", "e_890"]
    }
  ]
}
```

---

## 7. 认证授权

### 7.1 用户登录

**端点**: `POST /api/v1/auth/login`

**请求体**:
```json
{
  "username": "researcher@university.edu",
  "password": "secure_password"
}
```

**响应**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "expires_in": 3600,
  "user_info": {
    "user_id": "u_001",
    "name": "Zhang San",
    "role": "researcher",
    "permissions": ["read", "write", "query"]
  }
}
```

### 7.2 刷新Token

**端点**: `POST /api/v1/auth/refresh`

**请求体**:
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

---

## 8. 错误处理

### 标准错误响应格式

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "物质ID格式不正确",
    "details": {
      "field": "substance_id",
      "provided": "invalid_id",
      "expected": "格式: s_[0-9]+"
    },
    "request_id": "req_abc123",
    "timestamp": "2025-12-26T11:00:00Z"
  }
}
```

### 常见错误码

| 错误码 | HTTP状态 | 说明 |
|-------|---------|------|
| `VALIDATION_ERROR` | 400 | 请求参数验证失败 |
| `UNAUTHORIZED` | 401 | 未授权或Token过期 |
| `FORBIDDEN` | 403 | 权限不足 |
| `NOT_FOUND` | 404 | 资源不存在 |
| `RATE_LIMIT_EXCEEDED` | 429 | 请求频率超限 |
| `INTERNAL_ERROR` | 500 | 服务器内部错误 |
| `EXTRACTION_FAILED` | 500 | 数据提取失败 |
| `LLM_ERROR` | 503 | LLM服务不可用 |

---

## 9. 速率限制

- **游客**: 10 请求/分钟
- **注册用户**: 100 请求/分钟
- **高级用户**: 1000 请求/分钟
- **API密钥**: 10000 请求/分钟

响应头包含限流信息：
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 87
X-RateLimit-Reset: 1703580000
```

---

## 10. Webhook通知

### 10.1 配置Webhook

**端点**: `POST /api/v1/webhooks/configure`

**请求体**:
```json
{
  "url": "https://your-server.com/webhook",
  "events": ["paper_processed", "extraction_completed", "query_finished"],
  "secret": "your_webhook_secret"
}
```

### 10.2 Webhook Payload示例

```json
{
  "event": "paper_processed",
  "timestamp": "2025-12-26T11:00:00Z",
  "data": {
    "paper_id": "p_12345",
    "status": "completed",
    "substances_extracted": 15
  },
  "signature": "sha256=..."
}
```

---

## OpenAPI规范

完整的OpenAPI 3.0规范文件托管在：
`https://api.atps.com/v1/openapi.yaml`

可使用Swagger UI访问交互式文档：
`https://api.atps.com/docs`

# 混合LLM架构使用指南

## 概述

ATPS平台现已支持混合LLM架构，可以同时使用Gemini API和本地开源模型，根据任务类型智能路由到最合适的模型。

## 架构优势

### 成本优化
- **Gemini API**: 用于高质量、小规模任务（小样本验证、表结构定义、复杂推理）
- **本地模型**: 用于大规模、批量任务（全量数据提取、自动化清洗、嵌入向量生成）

### 任务路由策略

| 任务类型 | 默认模型 | 说明 |
|---------|---------|------|
| 小样本验证 | Gemini Flash | 验证提取结果的准确性 |
| 表结构定义 | Gemini Flash | 分析论文，生成JSON Schema |
| 批量提取 | Ollama (本地) | 从大量文献中提取数据 |
| 数据清洗 | Ollama (本地) | 标准化单位、归一化同义词 |
| 复杂推理 | Gemini Pro | 知识图谱推理、A-B可行性推导 |
| 向量嵌入 | Ollama (本地) | 生成512维嵌入向量（高吞吐） |

---

## 快速开始

### 1. 部署Ollama本地服务

#### 方式A: 使用Docker（推荐）

```bash
# 添加Ollama服务到docker-compose.yml
docker-compose up -d ollama

# 拉取推荐模型（qwen2.5:14b，中文优化）
docker exec -it atps-ollama ollama pull qwen2.5:14b

# 拉取嵌入模型
docker exec -it atps-ollama ollama pull nomic-embed-text

# 验证
curl http://localhost:11434/api/tags
```

#### 方式B: 本地安装

```bash
# macOS
brew install ollama

# 启动服务
ollama serve

# 拉取模型
ollama pull qwen2.5:14b
ollama pull nomic-embed-text
```

### 2. 配置环境变量

编辑`.env`文件：

```bash
# Gemini配置（用于高质量任务）
GEMINI_API_KEY=your_actual_api_key_here

# Ollama配置（用于批量任务）
OLLAMA_ENABLED=true
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL_NAME=qwen2.5:14b
OLLAMA_EMBEDDING_MODEL=nomic-embed-text

# 路由策略
DEFAULT_EXTRACTION_PROVIDER=ollama
DEFAULT_REASONING_PROVIDER=gemini
DEFAULT_EMBEDDING_PROVIDER=ollama
```

### 3. 初始化并测试

```python
from src.services.llm_factory import get_llm_router, TaskType

# 初始化路由器
router = get_llm_router()

# 测试不同任务类型
# 1. 使用Gemini进行小样本验证
validation_result = router.generate_text(
    prompt="验证以下提取结果是否准确...",
    task_type=TaskType.SMALL_SAMPLE_VALIDATION
)

# 2. 使用本地模型进行批量提取
extraction_result = router.generate_json(
    prompt="从以下文本中提取物质实体...",
    task_type=TaskType.BULK_EXTRACTION,
    schema={
        "type": "object",
        "properties": {
            "substances": {"type": "array"}
        }
    }
)

# 3. 使用本地模型生成嵌入
embedding = router.embed_text("Polyethylene glycol")
print(f"Embedding维度: {len(embedding)}")
```

---

## 使用示例

### 示例1: 两阶段数据提取工作流

```python
from src.services.llm_factory import generate_json_for_task, TaskType

# 阶段1: 使用Gemini分析论文，定义提取schema（高质量）
schema_prompt = """
分析以下高分子相分离论文的结构，定义提取所需的JSON schema。
需要包含：物质实体、实验条件、相图数据等字段。

论文摘要：
{abstract_text}
"""

extraction_schema = generate_json_for_task(
    prompt=schema_prompt,
    task_type=TaskType.SCHEMA_DEFINITION  # 使用Gemini
)

print("✓ Schema定义完成（使用Gemini）")
print(f"Schema包含字段: {list(extraction_schema.keys())}")

# 阶段2: 使用本地模型批量提取数据（高吞吐）
papers = load_papers_from_database(limit=1000)

for paper in papers:
    extraction_prompt = f"""
    根据以下schema提取论文中的结构化数据：
    
    Schema: {json.dumps(extraction_schema)}
    
    论文全文：
    {paper.markdown_content}
    """
    
    extracted_data = generate_json_for_task(
        prompt=extraction_prompt,
        task_type=TaskType.BULK_EXTRACTION,  # 使用Ollama
        schema=extraction_schema
    )
    
    save_to_database(extracted_data)

print(f"✓ 批量提取完成，处理了{len(papers)}篇论文（使用Ollama）")
```

### 示例2: 智能降级策略

```python
from src.services.llm import ModelProvider

# 如果首选服务不可用，自动降级
try:
    # 尝试使用Ollama
    result = router.generate_text(
        prompt="提取数据...",
        task_type=TaskType.BULK_EXTRACTION,
        prefer_provider=ModelProvider.OLLAMA
    )
except Exception:
    # Ollama不可用时，自动降级到Gemini
    print("⚠️ Ollama不可用，降级使用Gemini")
    result = router.generate_text(
        prompt="提取数据...",
        task_type=TaskType.BULK_EXTRACTION,
        prefer_provider=ModelProvider.GEMINI
    )
```

### 示例3: 手动指定模型

```python
# 强制使用Gemini Pro进行复杂推理
result = router.generate_text(
    prompt="推理A和B能否形成ATPS...",
    task_type=TaskType.REASONING,
    prefer_provider=ModelProvider.GEMINI,
    use_pro=True  # 使用Pro模型
)

# 强制使用本地模型以降低成本
result = router.generate_text(
    prompt="简单的文本提取...",
    task_type=TaskType.SMALL_SAMPLE_VALIDATION,
    prefer_provider=ModelProvider.OLLAMA  # 覆盖默认策略
)
```

---

## 性能对比

### 推理速度

| 模型 | 平均延迟 | 吞吐量 | 适用场景 |
|------|---------|-------|---------|
| Gemini Flash | ~1-2秒 | 60 req/min | 高质量验证 |
| Gemini Pro | ~3-5秒 | 30 req/min | 复杂推理 |
| Ollama (qwen2.5:14b) | ~3-6秒 | 无限制 | 批量提取 |
| Ollama (qwen2.5:7b) | ~1-2秒 | 无限制 | 快速提取 |

### 成本估算

假设处理1000篇论文：

**方案A: 全部使用Gemini**
- 小样本验证: 10篇 × $0.01 = $0.10
- 批量提取: 1000篇 × $0.05 = $50.00
- **总成本: $50.10**

**方案B: 混合架构（推荐）**
- 小样本验证: 10篇 × $0.01 = $0.10 (Gemini)
- Schema定义: 1次 × $0.01 = $0.01 (Gemini)
- 批量提取: 1000篇 × $0 = $0 (Ollama本地)
- **总成本: $0.11** （节省99.8%）

---

## 推荐的本地模型

### 通用提取模型

| 模型 | 参数量 | 显存需求 | 推荐场景 |
|------|-------|---------|---------|
| qwen2.5:7b | 7B | ~6GB | 快速提取，中等质量 |
| qwen2.5:14b | 14B | ~12GB | 平衡速度与质量 ⭐ |
| qwen2.5:32b | 32B | ~24GB | 高质量提取 |
| deepseek-r1:7b | 7B | ~6GB | 推理能力强 |

### 嵌入模型

| 模型 | 维度 | 性能 | 推荐场景 |
|------|-----|------|---------|
| nomic-embed-text | 768 | 快速 | 通用嵌入 ⭐ |
| bge-m3 | 1024 | 中等 | 跨语言 |
| mxbai-embed-large | 1024 | 慢 | 高精度检索 |

---

## 故障排查

### 问题1: Ollama连接失败

```bash
# 检查Ollama服务状态
curl http://localhost:11434/api/tags

# 如果失败，重启服务
docker-compose restart ollama
# 或
ollama serve
```

### 问题2: 模型未下载

```bash
# 列出本地模型
ollama list

# 如果列表为空，拉取模型
ollama pull qwen2.5:14b
ollama pull nomic-embed-text
```

### 问题3: 显存不足

```bash
# 使用更小的模型
OLLAMA_MODEL_NAME=qwen2.5:7b

# 或者启用量化
ollama pull qwen2.5:14b-q4  # 4-bit量化版本
```

### 问题4: 服务自动降级

如果看到警告"首选服务不可用，降级使用..."：

1. 检查配置文件中的服务是否启用
2. 验证服务URL是否正确
3. 确认模型已下载
4. 查看服务日志排查错误

---

## Docker Compose配置

在`docker-compose.yml`中添加Ollama服务（可选）：

```yaml
  # Ollama 本地LLM服务
  ollama:
    image: ollama/ollama:latest
    container_name: atps-ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    networks:
      - atps-network
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]  # 如果有GPU
    restart: unless-stopped
```

---

## 最佳实践

### 1. 合理分配任务

- **Gemini**: 用于需要高准确性的关键任务（10-50条数据）
- **Ollama**: 用于大规模、可容忍小错误的任务（1000+条数据）

### 2. 批处理优化

```python
# 分批处理，避免内存溢出
batch_size = 100
for i in range(0, len(papers), batch_size):
    batch = papers[i:i+batch_size]
    process_batch_with_ollama(batch)
```

### 3. 错误重试

```python
from tenacity import retry, stop_after_attempt

@retry(stop=stop_after_attempt(3))
def extract_with_fallback(paper):
    try:
        return router.generate_json(..., prefer_provider=ModelProvider.OLLAMA)
    except Exception:
        # 降级到Gemini
        return router.generate_json(..., prefer_provider=ModelProvider.GEMINI)
```

### 4. 缓存结果

```python
from src.database import redis_conn

def extract_cached(paper_id, paper_text):
    # 检查缓存
    cache_key = f"extraction:{paper_id}"
    cached = redis_conn.get(cache_key)
    if cached:
        return json.loads(cached)
    
    # 提取数据
    result = router.generate_json(...)
    
    # 写入缓存
    redis_conn.set(cache_key, json.dumps(result), ex=86400)
    return result
```

---

## 监控和日志

查看LLM调用统计：

```python
# 添加统计中间件
from collections import defaultdict

class LLMStats:
    def __init__(self):
        self.calls = defaultdict(int)
        self.errors = defaultdict(int)
    
    def record_call(self, provider, task_type):
        self.calls[f"{provider}_{task_type}"] += 1
    
    def print_stats(self):
        print("LLM调用统计:")
        for key, count in self.calls.items():
            print(f"  {key}: {count}次")

stats = LLMStats()
```

---

**文档版本**: v1.0  
**更新时间**: 2025-12-26  
**相关文件**: 
- `src/services/llm.py` - LLM服务抽象
- `src/services/llm_factory.py` - 服务工厂
- `src/config.py` - 配置管理

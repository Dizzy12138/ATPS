# 远程模型API配置指南

## 概述

ATPS平台支持配置多个远程模型API端点，您可以在其他设备上部署模型服务器，通过网络调用。

---

## 配置示例

### 场景1: 单个远程Ollama服务器

假设您在`192.168.1.100`上部署了Ollama：

**.env配置**:
```bash
OLLAMA_ENABLED=true
OLLAMA_BASE_URL=http://192.168.1.100:11434
OLLAMA_MODEL_NAME=qwen2.5:14b
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
```

### 场景2: 多个远程服务器（负载均衡）

提取任务使用服务器A，嵌入任务使用服务器B：

**.env配置**:
```bash
# 主服务器（用于通用任务）
OLLAMA_BASE_URL=http://192.168.1.100:11434

# 额外端点配置
EXTRA_MODEL_ENDPOINTS=embedding=http://192.168.1.101:11434,extraction=http://192.168.1.102:11434
```

### 场景3: 混合部署（Gemini + 远程Ollama + 远程vLLM）

**.env配置**:
```bash
# Gemini（用于高质量任务）
GEMINI_API_KEY=your_api_key

# 远程Ollama（用于批量提取）
OLLAMA_ENABLED=true
OLLAMA_BASE_URL=http://192.168.1.100:11434
OLLAMA_MODEL_NAME=qwen2.5:14b

# 远程vLLM（用于高并发推理）
VLLM_ENABLED=true
VLLM_BASE_URL=http://192.168.1.103:8000
VLLM_MODEL_NAME=Qwen/Qwen2.5-32B-Instruct

# 路由策略
DEFAULT_EXTRACTION_PROVIDER=ollama
DEFAULT_REASONING_PROVIDER=gemini
DEFAULT_EMBEDDING_PROVIDER=vllm
```

---

## 远程服务器部署

### 在远程服务器上部署Ollama

**服务器A (192.168.1.100)**:
```bash
# 安装Ollama
curl -fsSL https://ollama.com/install.sh | sh

# 启动服务（监听所有网络接口）
OLLAMA_HOST=0.0.0.0:11434 ollama serve

# 拉取模型
ollama pull qwen2.5:14b
ollama pull nomic-embed-text
```

**防火墙配置**:
```bash
# Ubuntu/Debian
sudo ufw allow 11434/tcp

# CentOS/RHEL
sudo firewall-cmd --permanent --add-port=11434/tcp
sudo firewall-cmd --reload
```

### 在远程服务器上部署vLLM

**服务器B (192.168.1.103)**:
```bash
# 安装vLLM
pip install vllm

# 启动服务器
python -m vllm.entrypoints.openai.api_server \
    --model Qwen/Qwen2.5-14B-Instruct \
    --host 0.0.0.0 \
    --port 8000 \
    --tensor-parallel-size 1
```

---

## 网络配置

### 局域网访问（推荐）

- 确保ATPS平台服务器和模型服务器在同一网络
- 使用内网IP配置（如`192.168.x.x`）
- 低延迟、高带宽

### 公网访问（需要安全配置）

**方案1: Nginx反向代理 + SSL**

在远程服务器上配置Nginx：
```nginx
server {
    listen 443 ssl;
    server_name model-api.yourdomain.com;
    
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    location / {
        proxy_pass http://localhost:11434;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

**.env配置**:
```bash
OLLAMA_BASE_URL=https://model-api.yourdomain.com
```

**方案2: Tailscale/ZeroTier（VPN）**

使用VPN将所有设备连接到虚拟局域网：
```bash
# 安装Tailscale
curl -fsSL https://tailscale.com/install.sh | sh

# 启动
sudo tailscale up

# 获取虚拟IP (如100.x.x.x)
tailscale ip -4
```

**.env配置**:
```bash
OLLAMA_BASE_URL=http://100.x.x.x:11434
```

---

## 性能优化

### 连接池配置

修改`src/services/llm.py`中的`OllamaService.__init__`：

```python
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

class OllamaService(BaseLLMService):
    def __init__(self, config: Dict[str, Any]):
        super().__init__(ModelProvider.OLLAMA, config)
        
        # 创建会话with连接池
        self.session = requests.Session()
        
        # 配置重试策略
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504]
        )
        
        # 配置连接池
        adapter = HTTPAdapter(
            pool_connections=10,
            pool_maxsize=20,
            max_retries=retry_strategy
        )
        
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        self.base_url = config.get('base_url')
        self.model_name = config.get('model_name')
```

### 批量请求优化

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def batch_extract(papers: List[Paper], max_workers: int = 5):
    """并发处理多篇论文"""
    router = get_llm_router()
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(
                router.generate_json,
                prompt=f"Extract: {paper.text}",
                task_type=TaskType.BULK_EXTRACTION
            ): paper for paper in papers
        }
        
        for future in as_completed(futures):
            paper = futures[future]
            try:
                result = future.result(timeout=120)
                save_result(paper.id, result)
            except Exception as e:
                print(f"Error processing {paper.id}: {e}")
```

---

## 测试连接

### 手动测试远程API

**测试Ollama**:
```bash
# 测试连接
curl http://192.168.1.100:11434/api/tags

# 测试生成
curl http://192.168.1.100:11434/api/generate -d '{
  "model": "qwen2.5:14b",
  "prompt": "你好",
  "stream": false
}'
```

**测试vLLM**:
```bash
curl http://192.168.1.103:8000/v1/models

curl http://192.168.1.103:8000/v1/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen2.5-14B-Instruct",
    "prompt": "你好",
    "max_tokens": 100
  }'
```

### 程序化测试

```python
from src.services.llm_factory import get_llm_router

# 初始化路由器
router = get_llm_router()

# 测试Ollama服务
try:
    result = router.generate_text(
        prompt="测试连接",
        task_type=TaskType.BULK_EXTRACTION
    )
    print(f"✓ Ollama连接成功: {result[:50]}...")
except Exception as e:
    print(f"✗ Ollama连接失败: {e}")

# 测试嵌入
try:
    embedding = router.embed_text("测试文本")
    print(f"✓ 嵌入服务正常，维度: {len(embedding)}")
except Exception as e:
    print(f"✗ 嵌入服务失败: {e}")
```

---

## 监控和日志

### 请求日志

在`src/services/llm.py`中添加日志：

```python
import logging

logger = logging.getLogger(__name__)

class OllamaService(BaseLLMService):
    def generate_text(self, prompt: str, **kwargs) -> str:
        start_time = time.time()
        
        try:
            response = requests.post(...)
            elapsed = time.time() - start_time
            
            logger.info(
                f"Ollama请求成功: {self.base_url} "
                f"耗时{elapsed:.2f}s "
                f"模型{self.model_name}"
            )
            
            return response.json()['response']
        except Exception as e:
            logger.error(f"Ollama请求失败: {e}")
            raise
```

### 性能监控

```python
from prometheus_client import Counter, Histogram

# 定义指标
llm_requests = Counter(
    'llm_requests_total',
    'Total LLM requests',
    ['provider', 'model', 'task_type']
)

llm_latency = Histogram(
    'llm_request_duration_seconds',
    'LLM request latency',
    ['provider']
)

# 在请求时记录
with llm_latency.labels(provider='ollama').time():
    result = router.generate_text(...)
    llm_requests.labels(
        provider='ollama',
        model='qwen2.5:14b',
        task_type='extraction'
    ).inc()
```

---

## 故障排查

### 连接超时

```bash
# 检查网络连通性
ping 192.168.1.100

# 检查端口
telnet 192.168.1.100 11434
# 或
nc -zv 192.168.1.100 11434
```

### 模型未加载

```bash
# SSH到远程服务器
ssh user@192.168.1.100

# 检查模型列表
ollama list

# 如果缺失，拉取模型
ollama pull qwen2.5:14b
```

### 性能问题

**检查服务器资源**:
```bash
# CPU/内存使用
htop

# GPU使用（如果有）
nvidia-smi

# 网络带宽
iftop
```

**优化建议**:
- 使用更小的模型（7B而非14B）
- 启用模型量化（q4, q6）
- 增加服务器硬件资源
- 使用vLLM提高吞吐量

---

## 安全建议

1. **不要将模型API暴露到公网**，除非有必要
2. 如需公网访问，使用**VPN或反向代理+SSL**
3. 配置**API认证**（如API Key、JWT）
4. 使用**防火墙**限制访问IP
5. 定期**更新模型服务器**软件

---

**更新时间**: 2025-12-26  
**相关文件**: `src/config.py`, `.env.example`, `docker-compose.yml`

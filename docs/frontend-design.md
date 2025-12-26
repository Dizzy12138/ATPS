# ATPS平台前端界面原型设计

## 设计理念

- **专业性**：符合科研人员审美，简洁专业
- **沉浸式体验**：深色主题为主，减少视觉疲劳
- **数据可视化优先**：知识图谱、相图、属性雷达图等
- **响应式设计**：支持桌面端、平板、移动端

---

## 1. 整体布局架构

```
┌─────────────────────────────────────────────────────────┐
│  顶部导航栏                                                │
├───────┬─────────────────────────────────────────────────┤
│       │                                                 │
│  侧   │                                                 │
│  边   │         主内容区                                 │
│  栏   │                                                 │
│       │                                                 │
│       │                                                 │
└───────┴─────────────────────────────────────────────────┘
```

### 1.1 顶部导航栏

**组件**: `TopNavigation.tsx`

```tsx
<NavigationBar>
  <Logo>ATPS Platform</Logo>
  <SearchBar placeholder="搜索物质、文献、实验..." />
  <NavItems>
    <NavLink to="/knowledge-graph">知识图谱</NavLink>
    <NavLink to="/chat">智能对话</NavLink>
    <NavLink to="/papers">文献库</NavLink>
    <NavLink to="/experiments">实验数据</NavLink>
  </NavItems>
  <UserMenu>
    <Avatar />
    <Dropdown>
      <MenuItem>个人设置</MenuItem>
      <MenuItem>数据统计</MenuItem>
      <MenuItem>退出登录</MenuItem>
    </Dropdown>
  </UserMenu>
</NavigationBar>
```

**设计要点**:
- 半透明玻璃态效果（glassmorphism）
- 毛玻璃背景：`backdrop-filter: blur(10px)`
- 高度：`64px`
- 颜色：`background: rgba(15, 23, 42, 0.8)`

---

## 2. 核心页面设计

### 2.1 知识图谱可视化页面

**路由**: `/knowledge-graph`

#### 界面布局

```
┌────────────────────────┬──────────────────────────┐
│   控制面板（左侧）      │                          │
│  ┌──────────────────┐  │                          │
│  │  图谱设置        │  │                          │
│  ├──────────────────┤  │      3D知识图谱          │
│  │ [] 显示属性节点  │  │      可视化区域          │
│  │ [] 显示实验节点  │  │                          │
│  │ 关系类型过滤:    │  │                          │
│  │ ☑ FORMS_ATPS     │  │                          │
│  │ ☑ SIMILAR_TO     │  │                          │
│  ├──────────────────┤  │                          │
│  │  布局算法:       │  │                          │
│  │  ○ 力导向       │  │                          │
│  │  ● 层次布局     │  │                          │
│  └──────────────────┘  │                          │
│                        │                          │
│   节点详情面板（底部）  │                          │
│  ┌──────────────────┐  │                          │
│  │ PEG 6000         │  │                          │
│  │ SMILES: C(CO)O   │  │                          │
│  │ 实验记录: 45条   │  │                          │
│  └──────────────────┘  │                          │
└────────────────────────┴──────────────────────────┘
```

#### 核心组件

**1. 3D图谱渲染组件**

**技术栈**: Three.js + React Three Fiber

```tsx
import { Canvas } from '@react-three/fiber';
import { OrbitControls } from '@react-three/drei';

<Canvas camera={{ position: [0, 0, 50] }}>
  <ambientLight intensity={0.5} />
  <pointLight position={[10, 10, 10]} />
  
  {/* 节点渲染 */}
  {nodes.map(node => (
    <Sphere
      key={node.id}
      position={node.position}
      color={getNodeColor(node.type)}
      onClick={() => handleNodeClick(node)}
    />
  ))}
  
  {/* 边渲染 */}
  {edges.map(edge => (
    <Line
      key={edge.id}
      points={[edge.source.position, edge.target.position]}
      color="#4ade80"
      lineWidth={2}
    />
  ))}
  
  <OrbitControls />
</Canvas>
```

**2. 节点样式定义**

| 节点类型 | 颜色 | 大小 | 形状 |
|---------|------|------|------|
| Substance | `#3b82f6` (蓝色) | 根据实验数量 | 球体 |
| Property | `#f59e0b` (橙色) | 固定 | 立方体 |
| Experiment | `#10b981` (绿色) | 固定 | 圆柱 |
| Application | `#8b5cf6` (紫色) | 固定 | 锥体 |

**3. 交互功能**

- **悬停显示Tooltip**: 显示节点名称和基本信息
- **点击节点**: 在底部面板显示详细信息
- **双击节点**: 展开该节点的邻居（递归加载）
- **右键菜单**: 
  - 查看详情
  - 添加到对比列表
  - 导出子图
  - 隐藏节点

**4. 高级功能**

```tsx
// 路径高亮功能
const highlightPath = (sourceId: string, targetId: string) => {
  const path = findShortestPath(sourceId, targetId);
  path.nodes.forEach(node => node.highlight = true);
  path.edges.forEach(edge => edge.highlight = true);
};

// 聚类可视化
const clusterNodes = () => {
  const clusters = performClustering(nodes);
  clusters.forEach((cluster, index) => {
    cluster.nodes.forEach(node => {
      node.clusterColor = CLUSTER_COLORS[index];
    });
  });
};
```

---

### 2.2 智能对话页面

**路由**: `/chat`

#### 界面布局

```
┌───────────────────────────────────────────────────┐
│  对话历史                                          │
│  ┌─────────────────────────────────────────────┐  │
│  │ [用户] 我有高分子A（耐酸），帮我找个能形成   │  │
│  │        ATPS的B                               │  │
│  │                                              │  │
│  │ [系统] 正在检索A的实验记录... ⏳             │  │
│  │        找到12条A-X体系的实验数据             │  │
│  │        正在分析A的环境属性...                │  │
│  │        为您找到3个候选物质：                 │  │
│  │                                              │  │
│  │  ┌────────────────────────────────────┐     │  │
│  │  │ 1. Dextran T500                    │     │  │
│  │  │    兼容性评分: ⭐⭐⭐⭐⭐ (0.89)      │     │  │
│  │  │    推荐浓度: 10-15 wt%             │     │  │
│  │  │    推荐pH: 2.5-3.5                 │     │  │
│  │  │    [查看证据链] [添加到实验清单]    │     │  │
│  │  └────────────────────────────────────┘     │  │
│  │                                              │  │
│  │  ┌────────────────────────────────────┐     │  │
│  │  │ 2. Polyvinylpyrrolidone K30        │     │  │
│  │  │    兼容性评分: ⭐⭐⭐⭐ (0.76)        │     │  │
│  │  │    ...                              │     │  │
│  │  └────────────────────────────────────┘     │  │
│  └─────────────────────────────────────────────┘  │
│                                                   │
│  输入框                                            │
│  ┌─────────────────────────────────────────────┐  │
│  │ 输入您的问题或需求...              [发送]   │  │
│  └─────────────────────────────────────────────┘  │
│  [📎附加文件] [🎯快速模板] [📊查看分析报告]       │
└───────────────────────────────────────────────────┘
```

#### 核心组件

**1. 消息组件**

```tsx
interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string | RecommendationResult;
  timestamp: Date;
  type: 'text' | 'recommendation' | 'phase_diagram';
}

const MessageBubble: React.FC<{ message: Message }> = ({ message }) => {
  if (message.type === 'recommendation') {
    return <RecommendationCard data={message.content} />;
  }
  
  return (
    <div className={`message ${message.role}`}>
      <Avatar role={message.role} />
      <div className="content">
        <ReactMarkdown>{message.content}</ReactMarkdown>
        <Timestamp>{formatTime(message.timestamp)}</Timestamp>
      </div>
    </div>
  );
};
```

**2. 推荐卡片组件**

```tsx
const RecommendationCard: React.FC<{ data: Recommendation }> = ({ data }) => (
  <Card className="recommendation-card">
    <CardHeader>
      <h3>{data.substance_name}</h3>
      <Badge>SMILES: {data.smiles}</Badge>
    </CardHeader>
    
    <CardBody>
      <ScoreBar value={data.compatibility_score} />
      
      <PropertyGrid>
        <Property label="推荐浓度">
          {data.recommended_conditions.concentration}
        </Property>
        <Property label="推荐pH">
          {data.recommended_conditions.ph}
        </Property>
        <Property label="推荐温度">
          {data.recommended_conditions.temperature}
        </Property>
      </PropertyGrid>
      
      <ReasoningSection>
        <h4>推理过程</h4>
        <p>{data.reasoning}</p>
      </ReasoningSection>
      
      <EvidenceChain evidence={data.evidence_chain} />
    </CardBody>
    
    <CardFooter>
      <Button onClick={() => viewEvidenceChain(data)}>
        查看证据链
      </Button>
      <Button onClick={() => addToExperimentList(data)}>
        添加到实验清单
      </Button>
      <Button onClick={() => exportReport(data)}>
        导出报告
      </Button>
    </CardFooter>
  </Card>
);
```

**3. 证据链可视化**

点击"查看证据链"后弹出的Modal：

```tsx
const EvidenceChainModal: React.FC<{ evidence: Evidence[] }> = ({ evidence }) => (
  <Modal>
    <Timeline>
      {evidence.map((item, index) => (
        <TimelineItem key={index}>
          <TimelineMarker>{index + 1}</TimelineMarker>
          <TimelineContent>
            <Paper>
              <PaperTitle>{item.paper_title}</PaperTitle>
              <DOI>{item.doi}</DOI>
              <Evidence>{item.evidence}</Evidence>
              <ConfidenceScore value={item.confidence} />
            </Paper>
          </TimelineContent>
        </TimelineItem>
      ))}
    </Timeline>
    
    {/* 可视化路径图 */}
    <PathDiagram>
      <Node>物质A</Node>
      <Arrow label="相似度0.76" />
      <Node>PEG</Node>
      <Arrow label="已知形成ATPS" />
      <Node>Dextran</Node>
    </PathDiagram>
  </Modal>
);
```

**4. 快速模板**

```tsx
const QuickTemplates = [
  {
    label: "验证ATPS体系",
    template: "验证{物质A}和{物质B}能否形成ATPS体系"
  },
  {
    label: "寻找ATPS伙伴",
    template: "我有高分子{名称}（{特性}），帮我找个能形成ATPS的伙伴"
  },
  {
    label: "筛选功能材料",
    template: "我需要一个{功能1}且{功能2}的材料，用于{应用场景}"
  },
  {
    label: "跨领域推荐",
    template: "推荐可用于{新应用}的现有{材料类别}材料"
  }
];
```

---

### 2.3 论文管理页面

**路由**: `/papers`

#### 界面布局

```
┌─────────────────────────────────────────────────────┐
│  [+ 上传PDF]  [批量导入]  [导出数据]                 │
├─────────────────────────────────────────────────────┤
│                                                     │
│  ┌─────────────────────────────────────────────┐   │
│  │ 🔍 搜索: _________________________  [搜索] │   │
│  │                                             │   │
│  │ 筛选:                                       │   │
│  │ 子领域: [全部 ▾]  年份: [2020-2025 ▾]      │   │
│  │ 状态: ☑已处理 ☑处理中 □失败                │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  ┌─────────────────────────────────────────────┐   │
│  │ 📄 Phase separation in PEG-Dextran systems  │   │
│  │    作者: Zhang San, Li Si                   │   │
│  │    期刊: Polymer Science | 2023             │   │
│  │    DOI: 10.xxxx/xxxxx                       │   │
│  │    状态: ✅ 已处理 | 提取: 15物质, 8实验    │   │
│  │    [查看详情] [下载PDF] [查看提取结果]      │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  ┌─────────────────────────────────────────────┐   │
│  │ 📄 Thermodynamic modeling of ATPS...        │   │
│  │    ...                                      │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  [← 上一页]  1 2 3 ... 142  [下一页 →]             │
└─────────────────────────────────────────────────────┘
```

#### 上传流程组件

```tsx
const PaperUploadFlow: React.FC = () => {
  const [uploadState, setUploadState] = useState('idle');
  
  return (
    <UploadModal>
      {/* 步骤1: 文件选择 */}
      <StepIndicator current={1} total={4} />
      <FileDropZone
        accept=".pdf"
        onDrop={handleFileDrop}
      />
      
      {/* 步骤2: 元数据填写 */}
      <Form>
        <Input label="标题" name="title" />
        <Input label="作者" name="authors" />
        <Input label="DOI" name="doi" />
        <Select label="子领域" name="subdomain">
          <Option value="phase_separation">相分离</Option>
          <Option value="drug_delivery">药物递送</Option>
          <Option value="microencapsulation">微胶囊</Option>
        </Select>
      </Form>
      
      {/* 步骤3: 上传中 */}
      <ProgressBar value={uploadProgress} />
      <StatusText>正在上传... {uploadProgress}%</StatusText>
      
      {/* 步骤4: 处理中 */}
      <ProcessingStatus>
        <Step status="completed">OCR提取 ✅</Step>
        <Step status="running">实体提取中 ⏳</Step>
        <Step status="pending">数据清洗</Step>
        <Step status="pending">入库</Step>
      </ProcessingStatus>
    </UploadModal>
  );
};
```

---

### 2.4 实验数据浏览页面

**路由**: `/experiments`

#### 相图可视化组件

```tsx
import { Scatter } from 'react-chartjs-2';

const PhaseDiagramViewer: React.FC<{ data: PhaseDiagram }> = ({ data }) => {
  const chartData = {
    datasets: [
      {
        label: '两相区',
        data: data.two_phase_points,
        backgroundColor: 'rgba(239, 68, 68, 0.6)',
        pointRadius: 6
      },
      {
        label: '单相区',
        data: data.single_phase_points,
        backgroundColor: 'rgba(34, 197, 94, 0.6)',
        pointRadius: 6
      },
      {
        label: '相边界',
        data: data.boundary_curve,
        type: 'line',
        borderColor: '#3b82f6',
        fill: false
      }
    ]
  };
  
  return (
    <Card>
      <CardHeader>
        <h3>{data.substance_a} - {data.substance_b} 相图</h3>
        <Conditions>
          温度: {data.temperature}℃ | pH: {data.ph}
        </Conditions>
      </CardHeader>
      
      <CardBody>
        <Scatter
          data={chartData}
          options={{
            scales: {
              x: { title: { text: `${data.substance_a} 浓度 (wt%)` } },
              y: { title: { text: `${data.substance_b} 浓度 (wt%)` } }
            }
          }}
        />
      </CardBody>
      
      <CardFooter>
        <Button>导出数据</Button>
        <Button>Compare with...</Button>
        <Button>添加到报告</Button>
      </CardFooter>
    </Card>
  );
};
```

---

### 2.5 物质详情页面

**路由**: `/substances/:id`

#### 布局结构

```
┌─────────────────────────────────────────────────────┐
│  Polyethylene Glycol 6000                           │
│  SMILES: C(CO)O         PubChem: 174                │
├─────────────────────────────────────────────────────┤
│                                                     │
│  ┌── 基本信息 ──────────────────────────────────┐  │
│  │ 分子量: 6000 g/mol                           │  │
│  │ 类别: 聚合物                                 │  │
│  │ 同义词: PEG 6000, PEO 6000                   │  │
│  └──────────────────────────────────────────────┘  │
│                                                     │
│  ┌── 功能属性雷达图 ───────────────────────────┐  │
│  │         pH响应                               │  │
│  │          ╱│╲                                 │  │
│  │   温度──    ──靶向性                         │  │
│  │         ╲│╱                                  │  │
│  │        生物降解                              │  │
│  └──────────────────────────────────────────────┘  │
│                                                     │
│  ┌── ATPS伙伴关系图 ───────────────────────────┐  │
│  │  [PEG] ──12条实验── [Dextran]                │  │
│  │    └───8条实验──── [Salt]                    │  │
│  │                                              │  │
│  │  [查看完整图谱]                              │  │
│  └──────────────────────────────────────────────┘  │
│                                                     │
│  ┌── 相关文献 (23篇) ──────────────────────────┐  │
│  │  • Phase separation in PEG-Dextran... 2023  │  │
│  │  • Thermodynamic modeling of...      2022  │  │
│  │  [查看全部]                                  │  │
│  └──────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

---

## 3. 视觉设计规范

### 3.1 色彩系统

**主色调（深色主题）**:
```css
:root {
  /* 背景色 */
  --bg-primary: #0f172a;      /* 主背景 */
  --bg-secondary: #1e293b;    /* 卡片背景 */
  --bg-tertiary: #334155;     /* 悬停背景 */
  
  /* 文字色 */
  --text-primary: #f8fafc;    /* 主文字 */
  --text-secondary: #cbd5e1;  /* 次要文字 */
  --text-tertiary: #94a3b8;   /* 辅助文字 */
  
  /* 强调色 */
  --accent-blue: #3b82f6;     /* 物质节点、主按钮 */
  --accent-green: #10b981;    /* 成功状态 */
  --accent-orange: #f59e0b;   /* 警告、属性节点 */
  --accent-purple: #8b5cf6;   /* 应用场景 */
  --accent-red: #ef4444;      /* 错误、两相区 */
  
  /* 边框色 */
  --border-color: #475569;
}
```

**浅色主题（可选）**:
```css
.light-theme {
  --bg-primary: #ffffff;
  --bg-secondary: #f8fafc;
  --text-primary: #0f172a;
  /* ... */
}
```

### 3.2 排版规范

```css
/* 字体 */
font-family: 'Inter', 'Noto Sans SC', sans-serif;

/* 标题 */
h1 { font-size: 2.25rem; font-weight: 700; } /* 36px */
h2 { font-size: 1.875rem; font-weight: 600; } /* 30px */
h3 { font-size: 1.5rem; font-weight: 600; }   /* 24px */
h4 { font-size: 1.25rem; font-weight: 500; }  /* 20px */

/* 正文 */
body { font-size: 1rem; line-height: 1.5; }   /* 16px */
small { font-size: 0.875rem; }                /* 14px */
```

### 3.3 间距系统

```css
/* 基于8px网格 */
--spacing-1: 0.5rem;  /* 8px */
--spacing-2: 1rem;    /* 16px */
--spacing-3: 1.5rem;  /* 24px */
--spacing-4: 2rem;    /* 32px */
--spacing-6: 3rem;    /* 48px */
--spacing-8: 4rem;    /* 64px */
```

### 3.4 阴影与圆角

```css
/* 阴影 */
--shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.05);
--shadow-md: 0 4px 6px rgba(0, 0, 0, 0.1);
--shadow-lg: 0 10px 15px rgba(0, 0, 0, 0.2);

/* 圆角 */
--radius-sm: 0.375rem;  /* 6px */
--radius-md: 0.5rem;    /* 8px */
--radius-lg: 0.75rem;   /* 12px */
--radius-xl: 1rem;      /* 16px */
```

---

## 4. 组件库

### 4.1 基础组件

#### Button组件

```tsx
interface ButtonProps {
  variant: 'primary' | 'secondary' | 'outline' | 'ghost';
  size: 'sm' | 'md' | 'lg';
  icon?: ReactNode;
  loading?: boolean;
}

const Button: React.FC<ButtonProps> = ({ 
  variant, size, icon, loading, children, ...props 
}) => (
  <button
    className={`btn btn-${variant} btn-${size}`}
    disabled={loading}
    {...props}
  >
    {loading && <Spinner />}
    {icon && <Icon>{icon}</Icon>}
    {children}
  </button>
);
```

**样式**:
```css
.btn {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  border-radius: var(--radius-md);
  font-weight: 500;
  transition: all 0.2s;
}

.btn-primary {
  background: var(--accent-blue);
  color: white;
}

.btn-primary:hover {
  background: #2563eb;
  transform: translateY(-1px);
  box-shadow: var(--shadow-md);
}
```

#### Card组件

```tsx
const Card: React.FC = ({ children, ...props }) => (
  <div className="card" {...props}>
    {children}
  </div>
);

const CardHeader: React.FC = ({ children }) => (
  <div className="card-header">{children}</div>
);
```

**样式**:
```css
.card {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: var(--spacing-4);
  box-shadow: var(--shadow-md);
  transition: transform 0.2s;
}

.card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-lg);
}
```

---

## 5. 动画与交互

### 5.1 页面过渡动画

```tsx
import { motion } from 'framer-motion';

const PageTransition: React.FC = ({ children }) => (
  <motion.div
    initial={{ opacity: 0, y: 20 }}
    animate={{ opacity: 1, y: 0 }}
    exit={{ opacity: 0, y: -20 }}
    transition={{ duration: 0.3 }}
  >
    {children}
  </motion.div>
);
```

### 5.2 加载状态

```tsx
const SkeletonLoader: React.FC = () => (
  <div className="skeleton-container">
    <div className="skeleton skeleton-title" />
    <div className="skeleton skeleton-text" />
    <div className="skeleton skeleton-text" />
  </div>
);
```

```css
.skeleton {
  background: linear-gradient(
    90deg,
    var(--bg-secondary) 25%,
    var(--bg-tertiary) 50%,
    var(--bg-secondary) 75%
  );
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s infinite;
}

@keyframes skeleton-loading {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
```

---

## 6. 响应式设计

### 断点定义

```css
/* 移动端 */
@media (max-width: 640px) { /* sm */ }

/* 平板 */
@media (min-width: 768px) { /* md */ }

/* 桌面端 */
@media (min-width: 1024px) { /* lg */ }

/* 大屏 */
@media (min-width: 1280px) { /* xl */ }
```

### 移动端适配示例

```tsx
const KnowledgeGraphPage: React.FC = () => {
  const isMobile = useMediaQuery('(max-width: 768px)');
  
  return (
    <Layout>
      {!isMobile && <ControlPanel />}
      <GraphCanvas />
      {isMobile && <BottomSheet><ControlPanel /></BottomSheet>}
    </Layout>
  );
};
```

---

## 7. 无障碍设计

- **键盘导航**: 所有交互元素支持Tab导航
- **ARIA标签**: 为图表、图谱等复杂组件添加`aria-label`
- **对比度**: 确保文字与背景对比度≥4.5:1
- **焦点指示**: 明确的`:focus`样式

```css
*:focus {
  outline: 2px solid var(--accent-blue);
  outline-offset: 2px;
}
```

---

## 8. 性能优化

### 虚拟滚动

对于大量论文列表，使用react-window:

```tsx
import { FixedSizeList } from 'react-window';

const PaperList: React.FC = ({ papers }) => (
  <FixedSizeList
    height={600}
    itemCount={papers.length}
    itemSize={120}
  >
    {({ index, style }) => (
      <div style={style}>
        <PaperCard paper={papers[index]} />
      </div>
    )}
  </FixedSizeList>
);
```

### 图片懒加载

```tsx
<img
  src={imageUrl}
  loading="lazy"
  alt="相图"
/>
```

---

## 9. 设计交付物

### 9.1 Figma原型

**链接**: `https://figma.com/atps-platform-design`（待创建）

包含：
- 完整页面流程
- 交互原型
- 组件库
- 设计规范手册

### 9.2 设计 tokens文件

导出为JSON格式供开发使用：

```json
{
  "colors": {
    "bg": {
      "primary": "#0f172a",
      "secondary": "#1e293b"
    }
  },
  "spacing": {
    "1": "0.5rem",
    "2": "1rem"
  }
}
```

---

## 10. 下一步行动

1. ✅ 完成设计规范文档
2. ⏳ 使用generate_image工具生成关键页面mockup
3. ⏳ 创建交互式Figma原型
4. ⏳ 开发组件库Storybook

---

**文档版本**: 1.0  
**最后更新**: 2025-12-26  
**设计负责人**: ATPS Platform Team

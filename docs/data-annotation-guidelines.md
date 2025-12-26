# ATPS平台数据标注规范

## 文档目的

本规范旨在指导标注人员从高分子相分离领域的PDF文献中准确提取实体、属性、关系和相图数据，确保数据质量和一致性。

---

## 1. 实体标注规范

### 1.1 物质实体（Substance）

#### 定义
聚合物、盐、溶剂、微生物、藻类等参与ATPS实验的化学物质。

#### 标注要求

**必须字段**:
- `name`: 物质名称（优先使用全称）
- `category`: 物质类别
- `synonyms`: 同义词列表

**可选字段**:
- `smiles`: SMILES化学式
- `cas_number`: CAS号
- `molecular_weight`: 分子量
- `manufacturer`: 生产商（如有）

#### 标注示例

```json
{
  "entity_type": "substance",
  "name": "Polyethylene glycol 6000",
  "category": "polymer",
  "synonyms": ["PEG 6000", "PEO 6000", "Polyethylene oxide 6000"],
  "smiles": "C(CO)O",
  "cas_number": "25322-68-3",
  "molecular_weight": 6000,
  "manufacturer": "Sigma-Aldrich"
}
```

#### 标注难点与处理方法

**难点1: 同义词识别**

❌ **错误做法**: 将"PEG"和"PEG 6000"标注为不同实体

✅ **正确做法**: 识别为同一实体的不同表达
```json
{
  "name": "Polyethylene glycol 6000",
  "synonyms": ["PEG 6000", "PEG-6000", "PEG6000"]
}
```

**难点2: 模糊分子量**

文献中出现"PEG (Mw ~6000)"：

```json
{
  "name": "Polyethylene glycol",
  "molecular_weight": 6000,
  "molecular_weight_note": "approximate"
}
```

**难点3: 混合物料**

文献提到"Dextran T500 (Pharmacia)"：
```json
{
  "name": "Dextran T500",
  "category": "polymer",
  "manufacturer": "Pharmacia",
  "variant": "T500"
}
```

#### 物质类别定义

| 类别 | 说明 | 示例 |
|-----|------|------|
| `polymer` | 聚合物 | PEG, Dextran, Chitosan |
| `salt` | 无机盐 | NaCl, KH₂PO₄ |
| `solvent` | 溶剂 | Water, Ethanol |
| `microbe` | 微生物 | E. coli, Lactobacillus |
| `algae` | 藻类 | Chlorella, Spirulina |
| `protein` | 蛋白质 | BSA, Lysozyme |
| `other` | 其他 | - |

---

### 1.2 实验条件实体（Experimental Condition）

#### 标注要求

**温度**:
```json
{
  "parameter": "temperature",
  "value": 25,
  "unit": "celsius",
  "raw_text": "25°C"
}
```

**pH值**:
```json
{
  "parameter": "ph",
  "value": 7.0,
  "buffer": "phosphate buffer",
  "raw_text": "pH 7.0 (PBS)"
}
```

**浓度**:
```json
{
  "parameter": "concentration",
  "substance": "PEG 6000",
  "value": 10.0,
  "unit": "wt%",
  "raw_text": "10% (w/w) PEG 6000"
}
```

#### 单位标准化规则

| 原始单位 | 标准化单位 | 转换方法 |
|---------|----------|---------|
| w/w, w/w%, wt% | `wt%` | 直接使用数值 |
| v/v, v/v% | `vol%` | 直接使用数值 |
| g/L | `wt%` | 除以10（假设密度≈1g/mL） |
| mol/L, M | `mol/L` | 直接使用数值 |
| mg/mL | `wt%` | 除以10 |

**示例**:
- "15 g/L PEG" → `{"value": 1.5, "unit": "wt%"}`
- "0.2 M NaCl" → `{"value": 0.2, "unit": "mol/L"}`

---

## 2. 关系标注规范

### 2.1 FORMS_ATPS_WITH关系

#### 定义
两种物质在特定条件下能够形成水性两相系统。

#### 标注模板

```json
{
  "relation_type": "FORMS_ATPS_WITH",
  "substance_a": "PEG 6000",
  "substance_b": "Dextran T500",
  "conditions": {
    "temperature": 25,
    "ph": 7.0
  },
  "evidence_text": "PEG 6000 and Dextran T500 formed a two-phase system at 25°C and pH 7.0",
  "confidence": "high"
}
```

#### 置信度判定

| 置信度 | 判定标准 |
|-------|---------|
| `high` | 文献明确描述相分离现象，提供实验数据 |
| `medium` | 文献提及能形成ATPS，但缺少详细数据 |
| `low` | 基于其他实验的推测或理论预测 |

---

### 2.2 HAS_PROPERTY关系

#### 功能属性类型

**pH响应性**:
```json
{
  "relation_type": "HAS_PROPERTY",
  "substance": "Chitosan",
  "property_type": "ph_responsive",
  "property_value": {
    "responsive_range": [4.0, 6.5],
    "mechanism": "protonation of amine groups"
  },
  "evidence_text": "Chitosan exhibits pH-responsive behavior in the range of 4.0-6.5..."
}
```

**温度响应性**:
```json
{
  "property_type": "temperature_responsive",
  "property_value": {
    "transition_temperature": 32,
    "unit": "celsius",
    "type": "LCST"
  }
}
```

**靶向性**:
```json
{
  "property_type": "targeting",
  "property_value": {
    "modification": "folic_acid",
    "target_cells": ["cancer cells", "KB cells"],
    "binding_affinity": "high"
  }
}
```

**生物降解性**:
```json
{
  "property_type": "biodegradable",
  "property_value": {
    "degradable": true,
    "degradation_rate": "slow",
    "enzymes": ["lipase", "esterase"]
  }
}
```

#### 完整属性类型列表

1. `ph_responsive` - pH响应
2. `temperature_responsive` - 温度响应
3. `redox_responsive` - 氧化还原响应
4. `enzyme_responsive` - 酶响应
5. `targeting` - 靶向性
6. `biodegradable` - 生物降解
7. `biocompatible` - 生物相容性
8. `amphiphilic` - 两亲性
9. `barrier_property` - 屏障性能（耐酸、耐酶等）

---

### 2.3 SUITABLE_FOR关系

#### 定义
物质适用于特定应用场景。

#### 标注示例

```json
{
  "relation_type": "SUITABLE_FOR",
  "substance": "Alginate-Chitosan microspheres",
  "application": "microbe_delivery",
  "specific_use": "probiotic encapsulation",
  "evidence": {
    "text": "The microspheres successfully protected Lactobacillus in acidic conditions",
    "survival_rate": 85,
    "ph_protection": 2.0
  }
}
```

#### 应用场景分类

- `drug_delivery` - 药物递送
- `microbe_delivery` - 微生物递送
- `protein_purification` - 蛋白纯化
- `cell_encapsulation` - 细胞包封
- `biosensor` - 生物传感器
- `tissue_engineering` - 组织工程
- `functional_food` - 功能食品

---

## 3. 相图数据标注规范

### 3.1 数据点标注

#### 来源类型

**类型A: 表格数据**

原始表格：
```
PEG (wt%)  | Dextran (wt%)  | Phase
-----------|----------------|-------
5.0        | 10.0           | Two-phase
3.0        | 8.0            | Single-phase
```

标注结果：
```json
{
  "data_source": "table",
  "table_number": "Table 2",
  "data_points": [
    {
      "concentration_a": 5.0,
      "concentration_b": 10.0,
      "phase_type": "two-phase"
    },
    {
      "concentration_a": 3.0,
      "concentration_b": 8.0,
      "phase_type": "single-phase"
    }
  ]
}
```

**类型B: 图片数据**

从相图图片中提取：
```json
{
  "data_source": "figure",
  "figure_number": "Figure 3",
  "extraction_method": "manual_digitization",
  "accuracy_note": "approximate values from graph",
  "data_points": [
    {"concentration_a": 8.5, "concentration_b": 12.3, "phase_type": "two-phase"}
  ]
}
```

**类型C: 文本描述**

原文："Phase separation was observed when PEG concentration exceeded 8 wt% in the presence of 12 wt% Dextran."

```json
{
  "data_source": "text",
  "phase_boundary_info": {
    "substance_a_threshold": 8.0,
    "substance_b_concentration": 12.0,
    "description": "Phase separation threshold"
  }
}
```

---

### 3.2 完整相图记录模板

```json
{
  "phase_diagram_id": "pd_001",
  "paper_id": "p_12345",
  "figure_reference": "Figure 2",
  
  "substances": {
    "substance_a": {
      "name": "PEG 6000",
      "smiles": "C(CO)O"
    },
    "substance_b": {
      "name": "Dextran T500",
      "smiles": "..."
    }
  },
  
  "experimental_conditions": {
    "temperature": 25,
    "temperature_unit": "celsius",
    "ph": 7.0,
    "ionic_strength": 0.15,
    "buffer": "phosphate buffer"
  },
  
  "data_points": [
    {
      "point_id": "pt_001",
      "concentration_a": 5.0,
      "concentration_b": 10.0,
      "concentration_unit": "wt%",
      "phase_type": "two-phase",
      "top_phase_composition": {
        "peg_enriched": true,
        "peg_concentration": 18.5,
        "dextran_concentration": 2.3
      },
      "bottom_phase_composition": {
        "dextran_enriched": true,
        "peg_concentration": 1.2,
        "dextran_concentration": 28.7
      }
    }
  ],
  
  "phase_boundary": {
    "curve_type": "polynomial",
    "equation": "y = 2.5x^2 - 3.2x + 8.1",
    "data_points": [
      {"x": 5.0, "y": 9.8},
      {"x": 7.0, "y": 12.3}
    ]
  },
  
  "quality_metrics": {
    "data_completeness": 0.95,
    "extraction_confidence": "high",
    "reviewer_notes": "Clear table data, high reliability"
  }
}
```

---

## 4. 数据质量控制

### 4.1 标注流程

```mermaid
graph LR
    A[分配文献] --> B[初标]
    B --> C[自检]
    C --> D{质检}
    D -->|通过| E[入库]
    D -->|不通过| F[反馈修改]
    F --> B
    E --> G[二次抽検]
```

### 4.2 质量检查清单

#### 必检项

- [ ] 所有物质实体都有`name`和`category`
- [ ] SMILES格式合法（使用RDKit验证）
- [ ] 数值单位已标准化
- [ ] 浓度范围在合理区间（0-100%）
- [ ] 温度范围在合理区间（-20~200℃）
- [ ] pH范围在0-14
- [ ] 关系两端的实体都已标注
- [ ] 每条数据都关联到具体文献位置

#### 常见错误

| 错误类型 | 示例 | 正确做法 |
|---------|------|---------|
| 单位未转换 | `"10 g/L"` | `{"value": 1.0, "unit": "wt%"}` |
| 同义词未合并 | PEG和PEO分开标注 | 合并为一个实体 |
| 缺少必填字段 | 物质无category | 补充完整 |
| 数值超出合理范围 | pH=15 | 检查原文，可能是提取错误 |

---

### 4.3 标注一致性准则

**准则1: 名称规范**

优先使用IUPAC标准命名或广泛认可的通用名：
- ✅ "Polyethylene glycol 6000"
- ❌ "PEG-6K"（非标准缩写）

**准则2: 数值精度**

保持原文精度，不随意增减：
- 原文"10%"→ `10.0`
- 原文"10.25%"→ `10.25`
- 原文"about 10%"→ `{"value": 10.0, "approximate": true}`

**准则3: 属性赋值**

仅标注文献explicitly提到的属性，不推测：
- ❌ 错误: 文献未提pH响应，但因为是Chitosan就标注
- ✅ 正确: 只有文献明确描述时才标注

---

## 5. 标注工具与平台

### 5.1 推荐工具

**实体标注**: [Label Studio](https://labelstud.io/)

配置文件示例：
```xml
<View>
  <Labels name="entity" toName="text">
    <Label value="SUBSTANCE" background="#3b82f6"/>
    <Label value="CONDITION" background="#f59e0b"/>
    <Label value="VALUE" background="#10b981"/>
  </Labels>
  <Text name="text" value="$text"/>
</View>
```

**关系标注**: [BRAT](https://brat.nlplab.org/)

**相图数字化**: [WebPlotDigitizer](https://automeris.io/WebPlotDigitizer/)

---

### 5.2 标注数据格式

#### 输出格式: JSON Lines

每篇文献的标注结果存储为一个JSON对象：

```jsonl
{"paper_id": "p_001", "substances": [...], "relations": [...], "phase_diagrams": [...]}
{"paper_id": "p_002", "substances": [...], "relations": [...], "phase_diagrams": [...]}
```

#### 文件命名规范

```
annotations/
├── batch_001/
│   ├── polymer_phase_separation/
│   │   ├── p_001_annotations.json
│   │   ├── p_002_annotations.json
│   └── drug_delivery/
│       ├── p_100_annotations.json
└── batch_002/
```

---

## 6. 标注人员培训

### 6.1 培训流程

1. **理论学习**（2小时）
   - 阅读本规范文档
   - 了解ATPS基础知识
   - 熟悉化学实体表示方法（SMILES、CAS号）

2. **实操练习**（4小时）
   - 标注10篇示例文献
   - 与金标准对比
   - 讨论常见问题

3. **考核测试**（1小时）
   - 独立标注3篇文献
   - 准确率≥85%通过

### 6.2 参考资源

- **SMILES教程**: https://www.daylight.com/dayhtml/doc/theory/theory.smiles.html
- **PubChem数据库**: https://pubchem.ncbi.nlm.nih.gov/
- **IUPAC命名**: https://iupac.org/what-we-do/nomenclature/
- **ATPS综述论文**: [待添加]

---

## 7. 数据验证脚本

### 7.1 Python验证工具

```python
from rdkit import Chem
import json

def validate_annotation(annotation: dict) -> list:
    """验证标注数据的合法性"""
    errors = []
    
    # 验证物质
    for substance in annotation.get('substances', []):
        # 必填字段检查
        if 'name' not in substance:
            errors.append(f"Substance missing 'name': {substance}")
        
        # SMILES合法性
        if 'smiles' in substance:
            mol = Chem.MolFromSmiles(substance['smiles'])
            if mol is None:
                errors.append(f"Invalid SMILES: {substance['smiles']}")
        
        # 浓度范围检查
        if 'concentration' in substance:
            conc = substance['concentration']['value']
            if not (0 <= conc <= 100):
                errors.append(f"Concentration out of range: {conc}")
    
    # 验证关系
    for relation in annotation.get('relations', []):
        if relation['type'] == 'FORMS_ATPS_WITH':
            # 检查两端实体是否都存在
            substance_names = [s['name'] for s in annotation['substances']]
            if relation['substance_a'] not in substance_names:
                errors.append(f"Unknown substance: {relation['substance_a']}")
    
    return errors

# 使用示例
with open('annotations.jsonl') as f:
    for line in f:
        annotation = json.loads(line)
        errors = validate_annotation(annotation)
        if errors:
            print(f"Errors in {annotation['paper_id']}:")
            for error in errors:
                print(f"  - {error}")
```

---

## 8. 绩效评估指标

### 8.1 标注质量KPI

| 指标 | 目标值 | 说明 |
|-----|-------|------|
| 实体识别准确率 | ≥90% | |
| 关系标注准确率 | ≥85% | |
| 单位标准化正确率 | ≥95% | |
| SMILES格式错误率 | ≤5% | |
| 标注完整度 | ≥90% | 必填字段完整性 |

### 8.2 效率KPI

| 指标 | 目标值 |
|-----|-------|
| 平均标注速度 | 2-3篇/天（初级） |
| 平均标注速度 | 4-6篇/天（高级） |
| 质检通过率 | ≥80%（首次） |

---

## 9. 附录

### 9.1 金标准数据集

提供20篇已完成高质量标注的文献作为参考：

```
gold_standard/
├── README.md
├── p_gold_001_full.json
├── p_gold_002_full.json
└── ...
```

### 9.2 常见问题FAQ

**Q: 文献中出现"~"符号怎么处理？**

A: 使用approximate字段标记：
```json
{"value": 10.0, "approximate": true, "raw_text": "~10%"}
```

**Q: 图片中的相图曲线如何提取？**

A: 使用WebPlotDigitizer工具数字化，至少提取10个点。

**Q: 同一物质在文献中有多个分子量，如何处理？**

A: 标注为不同实体：
```json
[
  {"name": "PEG 4000", "molecular_weight": 4000},
  {"name": "PEG 6000", "molecular_weight": 6000}
]
```

---

**规范版本**: v1.0  
**发布日期**: 2025-12-26  
**维护负责人**: ATPS Data Team  
**联系邮箱**: data@atps-platform.org

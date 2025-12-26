// ATPS Platform Neo4j 初始化脚本
// 创建节点标签、关系类型和索引

// ===========================================
// 1. 创建约束（Constraints）
// ===========================================

// 物质节点的SMILES唯一性约束
CREATE CONSTRAINT substance_smiles_unique IF NOT EXISTS
FOR (s:Substance) REQUIRE s.smiles IS UNIQUE;

// 物质节点的ID唯一性
CREATE CONSTRAINT substance_id_unique IF NOT EXISTS
FOR (s:Substance) REQUIRE s.id IS UNIQUE;

// 属性节点的唯一性
CREATE CONSTRAINT property_name_unique IF NOT EXISTS
FOR (p:Property) REQUIRE p.name IS UNIQUE;

// 应用节点的唯一性
CREATE CONSTRAINT application_name_unique IF NOT EXISTS
FOR (a:Application) REQUIRE a.name IS UNIQUE;

// ===========================================
// 2. 创建索引（Indexes）
// ===========================================

// 物质名称索引（用于快速查找）
CREATE INDEX substance_name_index IF NOT EXISTS
FOR (s:Substance) ON (s.name);

// 物质类别索引
CREATE INDEX substance_category_index IF NOT EXISTS
FOR (s:Substance) ON (s.category);

// 属性类型索引
CREATE INDEX property_type_index IF NOT EXISTS
FOR (p:Property) ON (p.type);

// 实验ID索引
CREATE INDEX experiment_id_index IF NOT EXISTS
FOR (e:Experiment) ON (e.id);

// ===========================================
// 3. 创建初始节点
// ===========================================

// 创建常见属性节点
MERGE (p1:Property {name: 'pH响应性', type: 'ph_responsive'})
MERGE (p2:Property {name: '温度响应性', type: 'temperature_responsive'})
MERGE (p3:Property {name: '氧化还原响应', type: 'redox_responsive'})
MERGE (p4:Property {name: '酶响应性', type: 'enzyme_responsive'})
MERGE (p5:Property {name: '靶向性', type: 'targeting'})
MERGE (p6:Property {name: '生物降解性', type: 'biodegradable'})
MERGE (p7:Property {name: '生物相容性', type: 'biocompatible'})
MERGE (p8:Property {name: '两亲性', type: 'amphiphilic'})
MERGE (p9:Property {name: '屏障性能', type: 'barrier_property'});

// 创建应用场景节点
MERGE (a1:Application {
    name: '药物递送',
    category: 'drug_delivery',
    description: '用于药物的靶向递送和控制释放'
})
MERGE (a2:Application {
    name: '微生物递送',
    category: 'microbe_delivery', 
    description: '用于益生菌等活体微生物的保护和递送'
})
MERGE (a3:Application {
    name: '蛋白纯化',
    category: 'protein_purification',
    description: '用于蛋白质的分离和纯化'
})
MERGE (a4:Application {
    name: '细胞包封',
    category: 'cell_encapsulation',
    description: '用于细胞的包埋和保护'
})
MERGE (a5:Application {
    name: '功能食品',
    category: 'functional_food',
    description: '用于功能性食品添加剂'
});

// 创建示例物质节点（用于测试）
MERGE (s1:Substance {
    id: 1,
    name: 'Polyethylene glycol 6000',
    smiles: 'C(CO)O',
    category: 'polymer',
    molecular_weight: 6000,
    synonyms: ['PEG 6000', 'PEO 6000']
})
MERGE (s2:Substance {
    id: 2,
    name: 'Dextran T500',
    smiles: 'C(C1C(C(C(C(O1)OC2C(C(C(C(O2)CO)O)O)O)CO)O)O)O',
    category: 'polymer',
    molecular_weight: 500000,
    synonyms: ['Dextran 500', 'T500']
})
MERGE (s3:Substance {
    id: 3,
    name: 'Chitosan',
    smiles: 'C(C1C(C(C(C(O1)O)N)O)O)O',
    category: 'polymer',
    molecular_weight: 150000,
    synonyms: ['Deacetylated chitin']
})
MERGE (s4:Substance {
    id: 4,
    name: 'Sodium alginate',
    smiles: 'C(C1C(C(C(C(O1)OC(=O)CC(C(=O)[O-])O)O)O)O)[O-].[Na+].[Na+]',
    category: 'polymer',
    molecular_weight: 200000,
    synonyms: ['Alginate', 'Alginic acid sodium salt']
});

// ===========================================
// 4. 创建示例关系
// ===========================================

// PEG 与 Dextran 形成 ATPS
MERGE (s1)-[r1:FORMS_ATPS_WITH {
    experiment_count: 12,
    avg_temperature: 25,
    avg_ph: 7.0,
    confidence: 0.95,
    conditions: [
        {temperature: 25, ph: 7.0, conc_a: 10, conc_b: 12},
        {temperature: 20, ph: 7.5, conc_a: 8, conc_b: 15}
    ]
}]->(s2);

// 反向关系（对称）
MERGE (s2)-[r2:FORMS_ATPS_WITH {
    experiment_count: 12,
    avg_temperature: 25,
    avg_ph: 7.0,
    confidence: 0.95
}]->(s1);

// Chitosan 具有 pH响应性
MERGE (s3)-[r3:HAS_PROPERTY {
    value: {responsive_range: [4.0, 6.5]},
    confidence: 0.92,
    source_papers: ['DOI:10.1234/example1']
}]->(p1);

// Chitosan 具有生物降解性
MERGE (s3)-[r4:HAS_PROPERTY {
    value: {degradable: true, rate: 'moderate'},
    confidence: 0.88
}]->(p6);

// Alginate-Chitosan 复合物适用于微生物递送
MERGE (s4)-[r5:SUITABLE_FOR {
    success_score: 0.89,
    evidence_count: 15,
    specific_use: '益生菌包封'
}]->(a2);

// Chitosan 也适用于药物递送
MERGE (s3)-[r6:SUITABLE_FOR {
    success_score: 0.85,
    evidence_count: 78,
    specific_use: 'pH响应性药物释放'
}]->(a1);

// ===========================================
// 5. 示例查询（用于验证）
// ===========================================

// 查询所有物质
// MATCH (s:Substance) RETURN s LIMIT 10;

// 查询PEG的ATPS伙伴
// MATCH (peg:Substance {name: 'Polyethylene glycol 6000'})-[:FORMS_ATPS_WITH]->(partner)
// RETURN partner.name, partner.smiles;

// 查询具有pH响应性的物质
// MATCH (s:Substance)-[r:HAS_PROPERTY]->(p:Property {type: 'ph_responsive'})
// RETURN s.name, r.value;

// 查询适用于微生物递送的材料
// MATCH (s:Substance)-[r:SUITABLE_FOR]->(a:Application {category: 'microbe_delivery'})
// RETURN s.name, r.success_score, r.specific_use
// ORDER BY r.success_score DESC;

// ===========================================
// 6. 图数据科学（GDS）配置
// ===========================================

// 创建图投影（用于Node2Vec等算法）
// 注意：这个在Java堆内存中运行，需要足够内存

// 投影ATPS伙伴关系图
CALL gds.graph.project.cypher(
    'atps-partnership-graph',
    'MATCH (s:Substance) RETURN id(s) AS id, labels(s) AS labels',
    'MATCH (s1:Substance)-[r:FORMS_ATPS_WITH]->(s2:Substance) 
     RETURN id(s1) AS source, id(s2) AS target, r.experiment_count AS weight, type(r) AS type'
) YIELD graphName, nodeCount, relationshipCount;

// ===========================================
// 完成提示
// ===========================================

RETURN 'Neo4j initialization completed!' AS message,
       'Constraints: 4' AS constraints,
       'Indexes: 4' AS indexes,
       'Sample substances: 4' AS sample_nodes,
       'Sample relationships: 6' AS sample_relationships,
       'Graph projection: atps-partnership-graph' AS graph_projection;

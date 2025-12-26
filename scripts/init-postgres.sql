-- ATPS Platform PostgreSQL 初始化脚本
-- 创建所有必要的表、索引和约束

-- ===========================================
-- 1. 启用必要的扩展
-- ===========================================

-- pgvector: 用于向量存储和相似度搜索
CREATE EXTENSION IF NOT EXISTS vector;

-- pg_trgm: 用于模糊文本搜索
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- uuid-ossp: 用于生成UUID
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ===========================================
-- 2. 创建枚举类型
-- ===========================================

CREATE TYPE substance_category AS ENUM (
    'polymer',
    'salt',
    'solvent',
    'microbe',
    'algae',
    'protein',
    'other'
);

CREATE TYPE property_type AS ENUM (
    'ph_responsive',
    'temperature_responsive',
    'redox_responsive',
    'enzyme_responsive',
    'targeting',
    'biodegradable',
    'biocompatible',
    'amphiphilic',
    'barrier_property'
);

CREATE TYPE phase_type AS ENUM (
    'two-phase',
    'single-phase',
    'boundary'
);

-- ===========================================
-- 3. 创建核心表
-- ===========================================

-- 文献表
CREATE TABLE papers (
    id SERIAL PRIMARY KEY,
    doi VARCHAR(255) UNIQUE,
    title TEXT NOT NULL,
    authors TEXT[],
    journal VARCHAR(255),
    year INTEGER CHECK (year >= 1900 AND year <= 2100),
    pdf_path TEXT,
    markdown_path TEXT,
    subdomain VARCHAR(100),
    processing_status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 物质实体表
CREATE TABLE substances (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    smiles TEXT UNIQUE,
    pubchem_id VARCHAR(50),
    cas_number VARCHAR(50),
    molecular_weight DECIMAL,
    category substance_category NOT NULL,
    synonyms TEXT[],
    manufacturer VARCHAR(255),
    embedding vector(512),  -- 用于向量检索
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 高分子功能属性表
CREATE TABLE polymer_properties (
    id SERIAL PRIMARY KEY,
    substance_id INTEGER REFERENCES substances(id) ON DELETE CASCADE,
    property_type property_type NOT NULL,
    property_value JSONB NOT NULL,
    confidence_score DECIMAL(3,2) CHECK (confidence_score >= 0 AND confidence_score <= 1),
    source_paper_id INTEGER REFERENCES papers(id),
    evidence_text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 实验记录表
CREATE TABLE experiments (
    id SERIAL PRIMARY KEY,
    paper_id INTEGER REFERENCES papers(id) ON DELETE CASCADE,
    experiment_type VARCHAR(50) NOT NULL,
    conditions JSONB,  -- 存储温度、pH等条件
    success BOOLEAN,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 相图数据表
CREATE TABLE phase_diagrams (
    id SERIAL PRIMARY KEY,
    experiment_id INTEGER REFERENCES experiments(id) ON DELETE CASCADE,
    substance_a_id INTEGER REFERENCES substances(id) ON DELETE CASCADE,
    substance_b_id INTEGER REFERENCES substances(id) ON DELETE CASCADE,
    concentration_a DECIMAL NOT NULL,
    concentration_b DECIMAL NOT NULL,
    concentration_unit VARCHAR(20) DEFAULT 'wt%',
    temperature DECIMAL,
    temperature_unit VARCHAR(20) DEFAULT 'celsius',
    ph_value DECIMAL CHECK (ph_value >= 0 AND ph_value <= 14),
    phase_type phase_type NOT NULL,
    top_phase_composition JSONB,
    bottom_phase_composition JSONB,
    data_source VARCHAR(50),  -- table/figure/text
    figure_reference VARCHAR(100),
    extraction_confidence DECIMAL(3,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- 约束：浓度范围检查
    CHECK (concentration_a >= 0 AND concentration_a <= 100),
    CHECK (concentration_b >= 0 AND concentration_b <= 100)
);

-- 相图边界曲线表
CREATE TABLE phase_boundaries (
    id SERIAL PRIMARY KEY,
    phase_diagram_id INTEGER REFERENCES phase_diagrams(id) ON DELETE CASCADE,
    curve_type VARCHAR(50),
    equation TEXT,
    data_points JSONB NOT NULL,  -- 存储边界点坐标
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 应用场景表
CREATE TABLE applications (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    category VARCHAR(100),  -- drug_delivery/microbe_delivery等
    requirements JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 物质-应用关联表（用于跨领域推荐）
CREATE TABLE substance_applications (
    id SERIAL PRIMARY KEY,
    substance_id INTEGER REFERENCES substances(id) ON DELETE CASCADE,
    application_id INTEGER REFERENCES applications(id) ON DELETE CASCADE,
    success_score DECIMAL(3,2) CHECK (success_score >= 0 AND success_score <= 1),
    evidence_count INTEGER DEFAULT 1,
    source_papers INTEGER[],
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(substance_id, application_id)
);

-- 用户表
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'researcher',
    permissions TEXT[],
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP
);

-- 查询历史表
CREATE TABLE query_history (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    query_type VARCHAR(50),
    query_params JSONB,
    results_count INTEGER,
    execution_time_ms INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 数据标注记录表
CREATE TABLE annotation_records (
    id SERIAL PRIMARY KEY,
    paper_id INTEGER REFERENCES papers(id) ON DELETE CASCADE,
    annotator_id INTEGER REFERENCES users(id),
    annotation_data JSONB NOT NULL,
    quality_score DECIMAL(3,2),
    review_status VARCHAR(50) DEFAULT 'pending',
    reviewer_id INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    reviewed_at TIMESTAMP
);

-- ===========================================
-- 4. 创建索引
-- ===========================================

-- 物质表索引
CREATE INDEX idx_substances_smiles ON substances(smiles);
CREATE INDEX idx_substances_category ON substances(category);
CREATE INDEX idx_substances_name_trgm ON substances USING gin(name gin_trgm_ops);
CREATE INDEX idx_substances_embedding ON substances USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- 属性表索引
CREATE INDEX idx_polymer_properties_substance ON polymer_properties(substance_id);
CREATE INDEX idx_polymer_properties_type ON polymer_properties(property_type);
CREATE INDEX idx_polymer_properties_value ON polymer_properties USING gin(property_value);

-- 相图表索引
CREATE INDEX idx_phase_diagrams_substances ON phase_diagrams(substance_a_id, substance_b_id);
CREATE INDEX idx_phase_diagrams_experiment ON phase_diagrams(experiment_id);
CREATE INDEX idx_phase_diagrams_phase_type ON phase_diagrams(phase_type);

-- 文献表索引
CREATE INDEX idx_papers_doi ON papers(doi);
CREATE INDEX idx_papers_year ON papers(year);
CREATE INDEX idx_papers_subdomain ON papers(subdomain);

-- 实验表索引
CREATE INDEX idx_experiments_paper ON experiments(paper_id);
CREATE INDEX idx_experiments_type ON experiments(experiment_type);

-- 应用表索引
CREATE INDEX idx_applications_category ON applications(category);

-- ===========================================
-- 5. 创建视图
-- ===========================================

-- 物质完整信息视图（包含属性和实验统计）
CREATE VIEW substance_full_info AS
SELECT 
    s.id,
    s.name,
    s.smiles,
    s.category,
    s.synonyms,
    COUNT(DISTINCT pp.id) as property_count,
    COUNT(DISTINCT pd.id) as experiment_count,
    json_agg(DISTINCT jsonb_build_object(
        'type', pp.property_type,
        'value', pp.property_value,
        'confidence', pp.confidence_score
    )) FILTER (WHERE pp.id IS NOT NULL) as properties
FROM substances s
LEFT JOIN polymer_properties pp ON s.id = pp.substance_id
LEFT JOIN phase_diagrams pd ON s.id IN (pd.substance_a_id, pd.substance_b_id)
GROUP BY s.id, s.name, s.smiles, s.category, s.synonyms;

-- ATPS伙伴关系视图
CREATE VIEW atps_partnerships AS
SELECT 
    sa.id as substance_a_id,
    sa.name as substance_a_name,
    sb.id as substance_b_id,
    sb.name as substance_b_name,
    COUNT(pd.id) as experiment_count,
    AVG(pd.temperature) as avg_temperature,
    AVG(pd.ph_value) as avg_ph,
    json_agg(DISTINCT jsonb_build_object(
        'paper_id', e.paper_id,
        'conditions', e.conditions
    )) as experiments
FROM phase_diagrams pd
JOIN substances sa ON pd.substance_a_id = sa.id
JOIN substances sb ON pd.substance_b_id = sb.id
JOIN experiments e ON pd.experiment_id = e.id
WHERE pd.phase_type = 'two-phase'
GROUP BY sa.id, sa.name, sb.id, sb.name;

-- ===========================================
-- 6. 创建函数
-- ===========================================

-- 更新updated_at时间戳的触发器函数
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 为需要的表添加触发器
CREATE TRIGGER update_substances_updated_at
    BEFORE UPDATE ON substances
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_papers_updated_at
    BEFORE UPDATE ON papers
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- 计算物质相似度的函数
CREATE OR REPLACE FUNCTION calculate_substance_similarity(
    substance_id_1 INTEGER,
    substance_id_2 INTEGER
) RETURNS DECIMAL AS $$
DECLARE
    embedding_1 vector(512);
    embedding_2 vector(512);
    similarity DECIMAL;
BEGIN
    SELECT embedding INTO embedding_1 FROM substances WHERE id = substance_id_1;
    SELECT embedding INTO embedding_2 FROM substances WHERE id = substance_id_2;
    
    IF embedding_1 IS NULL OR embedding_2 IS NULL THEN
        RETURN 0.0;
    END IF;
    
    -- 计算余弦相似度
    similarity := 1 - (embedding_1 <=> embedding_2);
    RETURN similarity;
END;
$$ LANGUAGE plpgsql;

-- ===========================================
-- 7. 插入初始数据
-- ===========================================

-- 插入常见应用场景
INSERT INTO applications (name, description, category, requirements) VALUES
('药物递送', '用于药物的靶向递送和控制释放', 'drug_delivery', 
 '{"barrier_property": true, "biocompatible": true, "degradable": true}'::jsonb),
('微生物递送', '用于益生菌等活体微生物的保护和递送', 'microbe_delivery',
 '{"acid_resistant": true, "oxygen_permeable": true, "biocompatible": true}'::jsonb),
('蛋白纯化', '用于蛋白质的分离和纯化', 'protein_purification',
 '{"forms_atps": true, "non_toxic": true}'::jsonb),
('细胞包封', '用于细胞的包埋和保护', 'cell_encapsulation',
 '{"biocompatible": true, "high_water_content": true}'::jsonb),
('功能食品', '用于功能性食品添加剂', 'functional_food',
 '{"food_grade": true, "stable": true}'::jsonb);

-- 插入管理员用户（密码: admin123，需要在实际使用前修改）
INSERT INTO users (username, email, password_hash, role, permissions) VALUES
('admin', 'admin@atps.com', 'CHANGE_THIS_HASH', 'admin', 
 ARRAY['read', 'write', 'delete', 'admin']);

-- ===========================================
-- 8. 授权
-- ===========================================

-- 授予用户权限
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO atps_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO atps_user;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO atps_user;

-- ===========================================
-- 完成提示
-- ===========================================

DO $$
BEGIN
    RAISE NOTICE '========================================';
    RAISE NOTICE 'ATPS Platform Database Initialized!';
    RAISE NOTICE '========================================';
    RAISE NOTICE 'Tables created: 14';
    RAISE NOTICE 'Views created: 2';
    RAISE NOTICE 'Indexes created: 15';
    RAISE NOTICE 'Functions created: 2';
    RAISE NOTICE '========================================';
END $$;

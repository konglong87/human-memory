-- 版本：v1.3.0
-- 目标：检索优化支持（向量存储+聚类抑制）

-- 1. episodes表添加embedding字段
ALTER TABLE episodes ADD COLUMN embedding BLOB;

-- 2. 添加索引加速embedding状态查询
CREATE INDEX idx_episodes_embedding_status
ON episodes(embedding IS NULL);

-- 3. lessons表添加embedding字段
ALTER TABLE lessons ADD COLUMN embedding BLOB;

-- 4. 添加索引
CREATE INDEX idx_lessons_embedding_status
ON lessons(embedding IS NULL);

-- 5. world_knowledge表添加embedding字段
ALTER TABLE world_knowledge ADD COLUMN embedding BLOB;

-- 6. 添加索引
CREATE INDEX idx_world_knowledge_embedding_status
ON world_knowledge(embedding IS NULL);
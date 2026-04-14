-- 牛顿冷却算法Schema迁移
-- Version: 1.1.0
-- Date: 2026-04-14
-- Description: 添加牛顿冷却遗忘机制支持字段

-- ============================================
-- 第一阶段：修改 episodes 表
-- ============================================

-- 1. 添加冷却速率类型字段
ALTER TABLE episodes ADD COLUMN cooling_rate_type TEXT DEFAULT 'EPISODIC';

-- 2. 添加有效访问次数字段（用于用进废退）
ALTER TABLE episodes ADD COLUMN valid_access_count REAL DEFAULT 1.0;

-- 3. 添加最后访问时间字段（用于衰减计算）
ALTER TABLE episodes ADD COLUMN last_access_time TEXT;

-- 4. 创建冷却速率索引（优化按类型查询）
CREATE INDEX IF NOT EXISTS idx_episodes_cooling_rate ON episodes(cooling_rate_type);

-- 5. 创建有效访问次数索引（优化高频访问记忆查询）
CREATE INDEX IF NOT EXISTS idx_episodes_valid_access ON episodes(valid_access_count);

-- ============================================
-- 第二阶段：修改 lessons 表
-- ============================================

-- 1. 添加冷却速率类型字段（教训默认极慢衰减）
ALTER TABLE lessons ADD COLUMN cooling_rate_type TEXT DEFAULT 'LESSON';

-- 2. 添加有效访问次数字段
ALTER TABLE lessons ADD COLUMN valid_access_count REAL DEFAULT 1.0;

-- 3. 添加最后访问时间字段
ALTER TABLE lessons ADD COLUMN last_access_time TEXT;

-- 4. 创建冷却速率索引
CREATE INDEX IF NOT EXISTS idx_lessons_cooling_rate ON lessons(cooling_rate_type);

-- 5. 创建有效访问次数索引
CREATE INDEX IF NOT EXISTS idx_lessons_valid_access ON lessons(valid_access_count);

-- ============================================
-- 第三阶段：修改 world_knowledge 表
-- ============================================

-- 1. 添加冷却速率类型字段（世界知识默认长期记忆）
ALTER TABLE world_knowledge ADD COLUMN cooling_rate_type TEXT DEFAULT 'LONG_TERM';

-- 2. 添加有效访问次数字段
ALTER TABLE world_knowledge ADD COLUMN valid_access_count REAL DEFAULT 1.0;

-- 3. 添加最后访问时间字段
ALTER TABLE world_knowledge ADD COLUMN last_access_time TEXT;

-- 4. 创建冷却速率索引
CREATE INDEX IF NOT EXISTS idx_world_knowledge_cooling_rate ON world_knowledge(cooling_rate_type);

-- ============================================
-- 第四阶段：数据迁移
-- ============================================

-- 1. 将现有episodes的last_trigger_time复制到last_access_time
UPDATE episodes
SET last_access_time = COALESCE(last_trigger_time, created_at),
    valid_access_count = 1.0 + trigger_count * 0.1  -- 基于触发次数估算初始访问计数
WHERE last_access_time IS NULL;

-- 2. 将现有lessons的created_at复制到last_access_time（lessons表没有trigger字段）
UPDATE lessons
SET last_access_time = COALESCE(created_at, datetime('now')),
    valid_access_count = 1.0
WHERE last_access_time IS NULL;

-- 3. 为world_knowledge设置初始访问时间
UPDATE world_knowledge
SET last_access_time = COALESCE(created_at, datetime('now')),
    valid_access_count = 1.0
WHERE last_access_time IS NULL;

-- ============================================
-- 第五阶段：创建系统元数据表（如果不存在）
-- ============================================

CREATE TABLE IF NOT EXISTS system_metadata (
    key TEXT PRIMARY KEY,
    value TEXT,
    created_at TEXT
);

INSERT OR IGNORE INTO system_metadata (key, value, created_at)
VALUES ('schema_version', '1.1.0', datetime('now'));

INSERT OR IGNORE INTO system_metadata (key, value, created_at)
VALUES ('migration_001_newton_cooling', 'completed', datetime('now'));
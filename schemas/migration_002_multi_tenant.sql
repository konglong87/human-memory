-- 多租户安全隔离Schema迁移（简化版）
-- Version: 1.2.0
-- Date: 2026-04-14
-- Description: 为world_knowledge添加user_id字段，创建索引

-- ============================================
-- 为world_knowledge添加user_id字段
-- ============================================

ALTER TABLE world_knowledge ADD COLUMN user_id TEXT NOT NULL DEFAULT 'default_user';

-- ============================================
-- 创建user_id索引（优化用户过滤查询）
-- ============================================

CREATE INDEX IF NOT EXISTS idx_episodes_user ON episodes(user_id);
CREATE INDEX IF NOT EXISTS idx_lessons_user ON lessons(user_id);
CREATE INDEX IF NOT EXISTS idx_world_knowledge_user ON world_knowledge(user_id);
CREATE INDEX IF NOT EXISTS idx_entities_user ON entities(user_id);
CREATE INDEX IF NOT EXISTS idx_relations_user ON relations(user_id);

-- ============================================
-- 更新Schema版本
-- ============================================

UPDATE system_metadata
SET value = '1.2.0'
WHERE key = 'schema_version';

INSERT OR IGNORE INTO system_metadata (key, value, created_at)
VALUES ('migration_002_multi_tenant', 'completed', datetime('now'));

-- ============================================
-- 验证迁移
-- ============================================

-- 验证world_knowledge表结构
PRAGMA table_info(world_knowledge);

-- 验证所有索引创建
SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%_user';

-- 统计迁移效果
SELECT
    'world_knowledge' as table_name,
    COUNT(*) as total_records,
    SUM(CASE WHEN user_id IS NOT NULL THEN 1 ELSE 0 END) as migrated_records
FROM world_knowledge;
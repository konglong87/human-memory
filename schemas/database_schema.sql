-- 仿生记忆系统数据库Schema
-- Version: 1.0.0
-- Date: 2026-03-18

-- 1. 实体表
CREATE TABLE IF NOT EXISTS entities (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,               -- 实体类型：location, person, object, event, action, weather
    name TEXT NOT NULL,               -- 实体名称
    tags TEXT,                        -- 标签JSON数组：["#地点", "#寒冷"]
    properties TEXT,                  -- 属性JSON对象：{"temperature": -50}
    importance REAL DEFAULT 0,        -- 重要性分数
    created_at TEXT,                  -- 创建时间
    updated_at TEXT                   -- 更新时间
);

CREATE INDEX IF NOT EXISTS idx_entities_type ON entities(type);
CREATE INDEX IF NOT EXISTS idx_entities_name ON entities(name);
CREATE INDEX IF NOT EXISTS idx_entities_importance ON entities(importance);

-- 2. 关系表（图结构：邻接表）
CREATE TABLE IF NOT EXISTS relations (
    id TEXT PRIMARY KEY,
    from_entity_id TEXT NOT NULL,     -- 起始实体ID
    relation_type TEXT NOT NULL,      -- 关系类型：farthest, coldest, located_at, caused_by
    to_entity_id TEXT,                -- 目标实体ID（可为空）
    to_value TEXT,                    -- 目标值（如-50°C）
    properties TEXT,                  -- 关系属性JSON
    importance REAL DEFAULT 0,        -- 关系重要性
    created_at TEXT,

    FOREIGN KEY (from_entity_id) REFERENCES entities(id) ON DELETE CASCADE,
    FOREIGN KEY (to_entity_id) REFERENCES entities(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_relations_from ON relations(from_entity_id);
CREATE INDEX IF NOT EXISTS idx_relations_to ON relations(to_entity_id);
CREATE INDEX IF NOT EXISTS idx_relations_type ON relations(relation_type);

-- 3. 情节记忆表
CREATE TABLE IF NOT EXISTS episodes (
    id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,          -- 发生时间
    location TEXT,                    -- 地点
    weather TEXT,                     -- 天气
    persons TEXT,                     -- 人物JSON数组
    event TEXT NOT NULL,              -- 发生的事件
    cause TEXT,                       -- 原因
    content TEXT,                     -- 详细内容
    importance_initial REAL,          -- 初始重要性
    importance_current REAL,          -- 当前重要性
    importance_nature TEXT,           -- 正负性质：positive, negative
    impact_intensity REAL,            -- 影响强度
    impact_duration REAL,             -- 影响时长
    impact_danger REAL,               -- 危险程度
    impact_scarcity REAL,             -- 稀缺性
    clarity REAL DEFAULT 1.0,         -- 当前清晰度
    last_trigger_time TEXT,           -- 最近触发时间
    trigger_count INTEGER DEFAULT 0,  -- 触发次数
    manual_override TEXT,             -- 人工干预JSON
    created_at TEXT,                  -- 创建时间
    updated_at TEXT                   -- 更新时间
);

CREATE INDEX IF NOT EXISTS idx_episodes_timestamp ON episodes(timestamp);
CREATE INDEX IF NOT EXISTS idx_episodes_importance ON episodes(importance_current);
CREATE INDEX IF NOT EXISTS idx_episodes_clarity ON episodes(clarity);
CREATE INDEX IF NOT EXISTS idx_episodes_importance_time ON episodes(importance_current, timestamp);

-- 4. 经验教训表
CREATE TABLE IF NOT EXISTS lessons (
    id TEXT PRIMARY KEY,
    source_episode_id TEXT,           -- 来源情节ID
    rule_condition TEXT NOT NULL,     -- 触发条件JSON：{"weather": "rain", "action": "driving"}
    rule_action TEXT NOT NULL,        -- 预警建议
    importance REAL NOT NULL,         -- 重要性
    trigger_count INTEGER DEFAULT 0,  -- 触发次数
    last_trigger_time TEXT,           -- 最近触发时间
    permanent BOOLEAN DEFAULT 1,      -- 是否永久保留
    created_at TEXT,

    FOREIGN KEY (source_episode_id) REFERENCES episodes(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_lessons_conditions ON lessons(rule_condition);
CREATE INDEX IF NOT EXISTS idx_lessons_importance ON lessons(importance);
CREATE INDEX IF NOT EXISTS idx_lessons_priority ON lessons(importance, trigger_count);

-- 5. 世界知识表
CREATE TABLE IF NOT EXISTS world_knowledge (
    id TEXT PRIMARY KEY,
    category TEXT NOT NULL,           -- 类别：physics, safety, computer-it, construction
    industry TEXT,                    -- 行业（如果是行业知识）
    title TEXT NOT NULL,              -- 标题
    content TEXT NOT NULL,            -- 内容
    keywords TEXT,                    -- 关键词JSON数组
    importance REAL DEFAULT 5.0,      -- 重要性
    danger_level TEXT,                -- 危险等级：critical, high, medium, low
    created_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_world_knowledge_category ON world_knowledge(category);
CREATE INDEX IF NOT EXISTS idx_world_knowledge_industry ON world_knowledge(industry);

-- 6. 标签索引表（倒排索引）
CREATE TABLE IF NOT EXISTS tag_index (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tag TEXT NOT NULL,                -- 标签
    entity_id TEXT,                   -- 关联实体ID
    episode_id TEXT,                  -- 关联情节ID
    lesson_id TEXT,                   -- 关联教训ID

    FOREIGN KEY (entity_id) REFERENCES entities(id) ON DELETE CASCADE,
    FOREIGN KEY (episode_id) REFERENCES episodes(id) ON DELETE CASCADE,
    FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_tag_index_tag ON tag_index(tag);
CREATE INDEX IF NOT EXISTS idx_tag_index_entity ON tag_index(entity_id);
CREATE INDEX IF NOT EXISTS idx_tag_index_episode ON tag_index(episode_id);
CREATE INDEX IF NOT EXISTS idx_tag_index_lesson ON tag_index(lesson_id);

-- 7. 修改历史表
CREATE TABLE IF NOT EXISTS modification_history (
    id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    memory_type TEXT NOT NULL,        -- episode, lesson, entity
    memory_id TEXT NOT NULL,
    action TEXT NOT NULL,             -- create, update_importance, adjust_dimension
    before_value TEXT,
    after_value TEXT,
    user_note TEXT,
    created_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_modification_history_memory ON modification_history(memory_id);
CREATE INDEX IF NOT EXISTS idx_modification_history_time ON modification_history(timestamp);

-- 触发器：自动更新updated_at字段
CREATE TRIGGER IF NOT EXISTS update_entities_timestamp
AFTER UPDATE ON entities
BEGIN
    UPDATE entities SET updated_at = datetime('now') WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS update_episodes_timestamp
AFTER UPDATE ON episodes
BEGIN
    UPDATE episodes SET updated_at = datetime('now') WHERE id = NEW.id;
END;

-- 初始化完成标记
CREATE TABLE IF NOT EXISTS system_metadata (
    key TEXT PRIMARY KEY,
    value TEXT,
    created_at TEXT
);

INSERT OR IGNORE INTO system_metadata (key, value, created_at)
VALUES ('schema_version', '1.0.0', datetime('now'));
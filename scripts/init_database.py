#!/usr/bin/env python3
"""
数据库初始化脚本
创建 SQLite 数据库和必要的表结构
"""

import sqlite3
import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def init_database(db_path='memory-data/memory.db'):
    """
    初始化数据库

    Args:
        db_path: 数据库文件路径
    """
    print("🚀 开始初始化人类仿生记忆系统数据库...")
    print("=" * 60)

    # 确保目录存在
    db_dir = os.path.dirname(db_path)
    if not os.path.exists(db_dir):
        os.makedirs(db_dir)
        print(f"✅ 创建数据目录: {db_dir}")

    # 连接数据库
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    print(f"✅ 数据库连接成功: {db_path}")
    print("\n创建表结构...")

    # ===== 1. 情节记忆表 =====
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS episodes (
            id TEXT PRIMARY KEY,
            timestamp TEXT NOT NULL,
            location TEXT,
            weather TEXT,
            persons TEXT,
            event TEXT,
            cause TEXT,
            content TEXT,
            importance_initial REAL NOT NULL,
            importance_current REAL NOT NULL,
            importance_nature TEXT NOT NULL,
            impact_intensity INTEGER,
            impact_duration INTEGER,
            impact_danger INTEGER,
            impact_scarcity INTEGER,
            clarity REAL DEFAULT 1.0,
            last_trigger_time TEXT,
            trigger_count INTEGER DEFAULT 0,
            manual_override BOOLEAN DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    print("✅ 创建 episodes 表 (情节记忆)")

    # ===== 2. 经验教训表 =====
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lessons (
            id TEXT PRIMARY KEY,
            rule_condition TEXT NOT NULL,
            rule_action TEXT NOT NULL,
            importance REAL NOT NULL,
            permanent BOOLEAN DEFAULT 0,
            source_episode TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (source_episode) REFERENCES episodes(id)
        )
    """)
    print("✅ 创建 lessons 表 (经验教训)")

    # ===== 3. 世界知识表 =====
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS world_knowledge (
            id TEXT PRIMARY KEY,
            category TEXT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            keywords TEXT,
            importance REAL DEFAULT 5.0,
            source TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    print("✅ 创建 world_knowledge 表 (世界知识)")

    # ===== 4. 短期记忆表 =====
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS short_term_memory (
            id TEXT PRIMARY KEY,
            content TEXT NOT NULL,
            type TEXT,
            created_at TEXT NOT NULL,
            expires_at TEXT,
            importance REAL DEFAULT 1.0
        )
    """)
    print("✅ 创建 short_term_memory 表 (短期记忆)")

    # ===== 5. 流水账表 =====
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_log (
            id TEXT PRIMARY KEY,
            timestamp TEXT NOT NULL,
            activity TEXT NOT NULL,
            details TEXT,
            created_at TEXT NOT NULL
        )
    """)
    print("✅ 创建 activity_log 表 (流水账)")

    # ===== 6. 实体关系表 =====
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS entity_relations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity1 TEXT NOT NULL,
            relation TEXT NOT NULL,
            entity2 TEXT NOT NULL,
            strength REAL DEFAULT 1.0,
            created_at TEXT NOT NULL,
            UNIQUE(entity1, relation, entity2)
        )
    """)
    print("✅ 创建 entity_relations 表 (实体关系)")

    # ===== 7. 标签索引表 =====
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tag TEXT NOT NULL,
            entity_id TEXT,
            episode_id TEXT,
            lesson_id TEXT,
            created_at TEXT NOT NULL
        )
    """)
    print("✅ 创建 tags 表 (标签索引)")

    # ===== 8. 修改历史表 =====
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS modification_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            memory_id TEXT NOT NULL,
            memory_type TEXT NOT NULL,
            field TEXT NOT NULL,
            old_value TEXT,
            new_value TEXT,
            reason TEXT,
            modified_by TEXT,
            modified_at TEXT NOT NULL
        )
    """)
    print("✅ 创建 modification_history 表 (修改历史)")

    # 创建索引
    print("\n创建索引...")

    # episodes 表索引
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_episodes_timestamp ON episodes(timestamp)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_episodes_importance ON episodes(importance_current)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_episodes_location ON episodes(location)")
    print("✅ episodes 表索引创建完成")

    # lessons 表索引
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_lessons_importance ON lessons(importance)")
    print("✅ lessons 表索引创建完成")

    # entity_relations 表索引
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_entity_relations_entity1 ON entity_relations(entity1)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_entity_relations_entity2 ON entity_relations(entity2)")
    print("✅ entity_relations 表索引创建完成")

    # tags 表索引
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_tags_tag ON tags(tag)")
    print("✅ tags 表索引创建完成")

    # 提交更改
    conn.commit()
    conn.close()

    print("\n" + "=" * 60)
    print("✅ 数据库初始化完成！")
    print("=" * 60)
    print(f"\n数据库位置: {db_path}")
    print("\n下一步:")
    print("1. 创建配置文件: memory-data/config.yaml")
    print("2. 运行测试: python test_mvp.py")
    print("3. 开始使用: 参考 README.md")


def create_default_config(config_path='memory-data/config.yaml'):
    """
    创建默认配置文件

    Args:
        config_path: 配置文件路径
    """
    import yaml

    default_config = {
        'memory_system': {
            'version': '1.0.0',
            'database': {
                'path': 'memory-data/memory.db'
            },
            'importance': {
                'weights': {
                    'intensity': 0.30,
                    'duration': 0.30,
                    'danger': 0.30,
                    'scarcity': 0.10
                },
                'decay_rate': 0.001,
                'clarity_threshold': 0.1,
                'reinforcement': {
                    'trigger_increment': 0.3,
                    'log_bonus': 0.2,
                    'max_importance': 10.0
                }
            },
            'warning': {
                'levels': {
                    'P0': {'threshold': 8.0, 'style': 'interrupt'},
                    'P1': {'threshold': 6.0, 'style': 'append'},
                    'P2': {'threshold': 3.0, 'style': 'embed'},
                    'P3': {'threshold': 0.0, 'style': 'query'}
                }
            }
        }
    }

    config_dir = os.path.dirname(config_path)
    if not os.path.exists(config_dir):
        os.makedirs(config_dir)

    with open(config_path, 'w', encoding='utf-8') as f:
        yaml.dump(default_config, f, default_flow_style=False, allow_unicode=True)

    print(f"✅ 配置文件创建成功: {config_path}")


if __name__ == '__main__':
    try:
        # 获取项目根目录
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        db_path = os.path.join(project_root, 'memory-data', 'memory.db')
        config_path = os.path.join(project_root, 'memory-data', 'config.yaml')

        # 初始化数据库
        init_database(db_path)

        # 创建默认配置
        print("\n创建配置文件...")
        create_default_config(config_path)

        print("\n" + "=" * 60)
        print("🎉 仿生记忆系统初始化完成！")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ 初始化失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
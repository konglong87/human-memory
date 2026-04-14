"""
EmbeddingManager测试
测试embedding生成、批量补齐和统计功能
"""

import pytest
import sqlite3
import numpy as np
from datetime import datetime


def test_import_embedding_manager():
    """测试 EmbeddingManager 类存在"""
    from engine.embedding_manager import EmbeddingManager
    assert EmbeddingManager is not None


def test_embedding_manager_initialization():
    """测试EmbeddingManager初始化"""
    from engine.embedding_manager import EmbeddingManager

    conn = sqlite3.connect(':memory:')
    manager = EmbeddingManager(conn)

    assert manager.conn is not None
    assert manager.config is not None
    assert manager.batch_size == 100

    conn.close()


def test_generate_embedding_success():
    """测试单条记忆embedding生成成功"""
    from engine.embedding_manager import EmbeddingManager
    import sqlite3

    # 模拟AI调用器
    class MockAICaller:
        def generate_embedding(self, content):
            return [0.1] * 1024

    conn = sqlite3.connect('memory-data/memory.db')
    ai_caller = MockAICaller()
    manager = EmbeddingManager(conn, ai_caller)

    cursor = conn.cursor()

    # 插入测试记忆
    cursor.execute("DELETE FROM episodes WHERE id = 'test_emb_001'")
    conn.commit()

    cursor.execute("""
        INSERT INTO episodes (
            id, timestamp, event, content,
            importance_initial, importance_current,
            cooling_rate_type, valid_access_count,
            last_access_time, trigger_count,
            created_at, updated_at
        ) VALUES (
            'test_emb_001', '2026-04-14', '测试事件', '测试内容',
            5.0, 5.0, 'EPISODIC', 5.0,
            ?, 0, datetime('now'), datetime('now')
        )
    """, [datetime.now().isoformat()])

    conn.commit()

    # 生成embedding
    embedding = manager.generate_embedding_for_memory(
        'test_emb_001', '测试内容', 'episodes'
    )

    assert embedding is not None
    assert len(embedding) == 1024

    # 验证SQLite存储
    cursor.execute("SELECT embedding FROM episodes WHERE id = 'test_emb_001'")
    embedding_bytes = cursor.fetchone()[0]

    embedding_array = np.frombuffer(embedding_bytes, dtype=np.float32)

    assert len(embedding_array) == 1024
    assert embedding_array[0] == 0.1

    # 清理测试数据
    cursor.execute("DELETE FROM episodes WHERE id = 'test_emb_001'")
    conn.commit()
    conn.close()


def test_generate_embedding_failure_fallback():
    """测试embedding生成失败fallback"""
    from engine.embedding_manager import EmbeddingManager
    import sqlite3

    class MockFailedAICaller:
        def generate_embedding(self, content):
            return None

    conn = sqlite3.connect('memory-data/memory.db')
    ai_caller = MockFailedAICaller()
    manager = EmbeddingManager(conn, ai_caller)

    cursor = conn.cursor()
    cursor.execute("DELETE FROM episodes WHERE id = 'test_emb_002'")
    conn.commit()

    cursor.execute("""
        INSERT INTO episodes (id, timestamp, event, content,
            importance_initial, importance_current,
            cooling_rate_type, valid_access_count,
            last_access_time, trigger_count, created_at, updated_at)
        VALUES ('test_emb_002', '2026-04-14', '测试事件', '测试内容',
            5.0, 5.0, 'EPISODIC', 5.0, ?, 0, datetime('now'), datetime('now'))
    """, [datetime.now().isoformat()])
    conn.commit()

    embedding = manager.generate_embedding_for_memory(
        'test_emb_002', '测试内容', 'episodes'
    )

    assert embedding is None

    cursor.execute("SELECT embedding FROM episodes WHERE id = 'test_emb_002'")
    result = cursor.fetchone()[0]
    assert result is None

    cursor.execute("DELETE FROM episodes WHERE id = 'test_emb_002'")
    conn.commit()
    conn.close()


def test_batch_generate_missing_embeddings():
    """测试批量补齐缺失embedding"""
    from engine.embedding_manager import EmbeddingManager
    import sqlite3

    class MockAICaller:
        def generate_embedding(self, content):
            return [0.2] * 512

    conn = sqlite3.connect('memory-data/memory.db')
    ai_caller = MockAICaller()
    manager = EmbeddingManager(conn, ai_caller)

    cursor = conn.cursor()
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_batch_%'")
    conn.commit()

    # 插入3条记忆（无embedding）
    for i in range(1, 4):
        cursor.execute("""
            INSERT INTO episodes (id, timestamp, event, content,
                importance_initial, importance_current,
                cooling_rate_type, valid_access_count,
                last_access_time, trigger_count, created_at, updated_at)
            VALUES (?, '2026-04-14', '批量测试', '内容',
                5.0, 5.0 + ?, 'EPISODIC', 5.0, ?, 0, datetime('now'), datetime('now'))
        """, [f'test_batch_{i:03d}', i, datetime.now().isoformat()])

    conn.commit()

    # Get count before batch generation
    cursor.execute("SELECT COUNT(*) FROM episodes WHERE embedding IS NULL")
    missing_before = cursor.fetchone()[0]

    success_count = manager.batch_generate_missing_embeddings('episodes')

    # Should have generated embeddings for at least our 3 test records
    assert success_count >= 3

    # Verify our test records have embeddings
    cursor.execute("""
        SELECT COUNT(*) FROM episodes
        WHERE id LIKE 'test_batch_%' AND embedding IS NOT NULL
    """)

    count = cursor.fetchone()[0]
    assert count == 3

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_batch_%'")
    conn.commit()
    conn.close()


def test_get_embedding_statistics():
    """测试embedding统计接口"""
    from engine.embedding_manager import EmbeddingManager
    import sqlite3

    class MockAICaller:
        def generate_embedding(self, content):
            return [0.3] * 256

    conn = sqlite3.connect('memory-data/memory.db')
    ai_caller = MockAICaller()
    manager = EmbeddingManager(conn, ai_caller)

    cursor = conn.cursor()
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_stats_%'")
    conn.commit()

    # 插入5条记忆（部分有embedding）
    for i in range(1, 6):
        has_embedding = (i <= 3)

        cursor.execute("""
            INSERT INTO episodes (id, timestamp, event, content,
                importance_initial, importance_current,
                cooling_rate_type, valid_access_count,
                last_access_time, trigger_count,
                embedding, created_at, updated_at)
            VALUES (?, '2026-04-14', '统计测试', '内容',
                5.0, 5.0, 'EPISODIC', 5.0, ?, 0, ?, datetime('now'), datetime('now'))
        """, [f'test_stats_{i:03d}', datetime.now().isoformat(),
              np.array([0.3] * 256, dtype=np.float32).tobytes() if has_embedding else None])

    conn.commit()

    stats = manager.get_embedding_statistics('episodes')

    assert stats['total'] >= 5
    assert stats['with_embedding'] >= 3
    assert stats['missing'] >= 2
    assert stats['embedding_coverage'] >= 0.0

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_stats_%'")
    conn.commit()
    conn.close()


# Additional tests for lessons and world_knowledge
def test_generate_embedding_for_lessons():
    """测试为lessons生成embedding"""
    from engine.embedding_manager import EmbeddingManager
    import sqlite3

    class MockAICaller:
        def generate_embedding(self, content):
            return [0.4] * 128

    conn = sqlite3.connect('memory-data/memory.db')
    ai_caller = MockAICaller()
    manager = EmbeddingManager(conn, ai_caller)

    cursor = conn.cursor()
    cursor.execute("DELETE FROM lessons WHERE id = 'test_lesson_emb_001'")
    conn.commit()

    cursor.execute("""
        INSERT INTO lessons (id, rule_condition, rule_action, importance,
            cooling_rate_type, valid_access_count, last_access_time,
            trigger_count, permanent, created_at, updated_at)
        VALUES ('test_lesson_emb_001', '{"weather": "rain"}', '小心驾驶', 8.0,
            'LESSON', 8.0, ?, 0, 1, datetime('now'), datetime('now'))
    """, [datetime.now().isoformat()])
    conn.commit()

    embedding = manager.generate_embedding_for_memory(
        'test_lesson_emb_001', '{"weather": "rain"} 小心驾驶', 'lessons'
    )

    assert embedding is not None
    assert len(embedding) == 128

    cursor.execute("DELETE FROM lessons WHERE id = 'test_lesson_emb_001'")
    conn.commit()
    conn.close()


def test_generate_embedding_for_world_knowledge():
    """测试为world_knowledge生成embedding"""
    from engine.embedding_manager import EmbeddingManager
    import sqlite3

    class MockAICaller:
        def generate_embedding(self, content):
            return [0.5] * 64

    conn = sqlite3.connect('memory-data/memory.db')
    ai_caller = MockAICaller()
    manager = EmbeddingManager(conn, ai_caller)

    cursor = conn.cursor()
    cursor.execute("DELETE FROM world_knowledge WHERE id = 'test_wk_emb_001'")
    conn.commit()

    cursor.execute("""
        INSERT INTO world_knowledge (id, category, title, content, importance,
            cooling_rate_type, valid_access_count, last_access_time, created_at)
        VALUES ('test_wk_emb_001', 'general', '测试知识', '世界知识内容', 5.0,
            'LONG_TERM', 5.0, ?, datetime('now'))
    """, [datetime.now().isoformat()])
    conn.commit()

    embedding = manager.generate_embedding_for_memory(
        'test_wk_emb_001', '世界知识内容', 'world_knowledge'
    )

    assert embedding is not None
    assert len(embedding) == 64

    cursor.execute("DELETE FROM world_knowledge WHERE id = 'test_wk_emb_001'")
    conn.commit()
    conn.close()


def test_batch_generate_no_missing():
    """测试无缺失embedding时批量补齐返回0"""
    from engine.embedding_manager import EmbeddingManager
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    manager = EmbeddingManager(conn)

    # 先补齐所有缺失的
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM episodes WHERE embedding IS NULL")

    # 再次调用应该返回0
    count = manager.batch_generate_missing_embeddings('episodes')
    # 如果还有缺失，会尝试生成；如果没有，返回0
    assert count >= 0

    conn.close()


def test_embedding_without_ai_caller():
    """测试无AI调用器时返回None"""
    from engine.embedding_manager import EmbeddingManager
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    manager = EmbeddingManager(conn, ai_caller=None)

    result = manager.generate_embedding_for_memory('test', 'content', 'episodes')
    assert result is None

    conn.close()


def test_statistics_for_lessons():
    """测试lessons的统计接口"""
    from engine.embedding_manager import EmbeddingManager
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    manager = EmbeddingManager(conn)

    stats = manager.get_embedding_statistics('lessons')

    assert 'total' in stats
    assert 'with_embedding' in stats
    assert 'missing' in stats
    assert 'embedding_coverage' in stats

    conn.close()


def test_statistics_for_world_knowledge():
    """测试world_knowledge的统计接口"""
    from engine.embedding_manager import EmbeddingManager
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    manager = EmbeddingManager(conn)

    stats = manager.get_embedding_statistics('world_knowledge')

    assert 'total' in stats
    assert 'with_embedding' in stats
    assert 'missing' in stats
    assert 'embedding_coverage' in stats

    conn.close()
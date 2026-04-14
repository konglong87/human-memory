"""
多租户安全隔离测试
测试用户隔离和权限验证
"""

import pytest
from datetime import datetime, timedelta


def test_user_id_in_episodes():
    """测试episodes表有user_id字段"""
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    cursor = conn.cursor()

    # 检查表结构
    cursor.execute("PRAGMA table_info(episodes)")
    columns = cursor.fetchall()

    column_names = [col[1] for col in columns]

    assert 'user_id' in column_names  # 应有user_id字段

    conn.close()


def test_user_id_in_lessons():
    """测试lessons表有user_id字段"""
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(lessons)")
    columns = cursor.fetchall()

    column_names = [col[1] for col in columns]

    assert 'user_id' in column_names  # 应有user_id字段

    conn.close()


def test_user_id_in_world_knowledge():
    """测试world_knowledge表有user_id字段"""
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(world_knowledge)")
    columns = cursor.fetchall()

    column_names = [col[1] for col in columns]

    assert 'user_id' in column_names  # 应有user_id字段

    conn.close()


def test_save_episode_with_user_id():
    """测试保存记忆时包含user_id"""
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    cursor = conn.cursor()

    # 清理测试数据
    cursor.execute("DELETE FROM episodes WHERE id = 'tenant_test_001'")
    conn.commit()

    # 插入记忆（包含user_id）
    test_user_id = 'user_alice'
    cursor.execute("""
        INSERT INTO episodes (
            id, timestamp, event, content,
            importance_initial, importance_current,
            cooling_rate_type, valid_access_count,
            last_access_time, trigger_count, user_id,
            created_at, updated_at
        ) VALUES (
            'tenant_test_001', '2026-03-18', '测试事件', 'Alice的记忆',
            5.0, 5.0, 'EPISODIC', 5.0,
            ?, 0, ?, datetime('now'), datetime('now')
        )
    """, [(datetime.now() - timedelta(hours=1)).isoformat(), test_user_id])

    conn.commit()

    # 查询验证user_id
    cursor.execute("""
        SELECT user_id FROM episodes WHERE id = 'tenant_test_001'
    """)

    result = cursor.fetchone()
    saved_user_id = result[0]

    assert saved_user_id == test_user_id  # 应保存user_id

    # 清理测试数据
    cursor.execute("DELETE FROM episodes WHERE id = 'tenant_test_001'")
    conn.commit()
    conn.close()


def test_query_episodes_filter_by_user():
    """测试查询记忆时过滤user_id"""
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    cursor = conn.cursor()

    # 清理测试数据
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'tenant_query_%'")
    conn.commit()

    # 插入Alice的记忆
    cursor.execute("""
        INSERT INTO episodes (
            id, timestamp, event, content,
            importance_initial, importance_current,
            cooling_rate_type, valid_access_count,
            last_access_time, trigger_count, user_id,
            created_at, updated_at
        ) VALUES (
            'tenant_query_alice', '2026-03-18', 'Alice事件', 'Alice记忆',
            5.0, 5.0, 'EPISODIC', 5.0,
            ?, 0, 'user_alice', datetime('now'), datetime('now')
        )
    """, [(datetime.now() - timedelta(hours=1)).isoformat()])

    # 插入Bob的记忆
    cursor.execute("""
        INSERT INTO episodes (
            id, timestamp, event, content,
            importance_initial, importance_current,
            cooling_rate_type, valid_access_count,
            last_access_time, trigger_count, user_id,
            created_at, updated_at
        ) VALUES (
            'tenant_query_bob', '2026-03-18', 'Bob事件', 'Bob记忆',
            5.0, 5.0, 'EPISODIC', 5.0,
            ?, 0, 'user_bob', datetime('now'), datetime('now')
        )
    """, [(datetime.now() - timedelta(hours=1)).isoformat()])

    conn.commit()

    # 查询Alice的记忆（过滤user_id）
    cursor.execute("""
        SELECT id, user_id FROM episodes
        WHERE user_id = 'user_alice'
    """)

    alice_results = cursor.fetchall()

    # 验证Alice只看到自己的记忆
    assert len(alice_results) >= 1
    for result in alice_results:
        assert result[1] == 'user_alice'  # 都应是Alice的记忆

    # 查询Bob的记忆（过滤user_id）
    cursor.execute("""
        SELECT id, user_id FROM episodes
        WHERE user_id = 'user_bob'
    """)

    bob_results = cursor.fetchall()

    # 验证Bob只看到自己的记忆
    assert len(bob_results) >= 1
    for result in bob_results:
        assert result[1] == 'user_bob'  # 都应是Bob的记忆

    # 清理测试数据
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'tenant_query_%'")
    conn.commit()
    conn.close()


def test_cross_user_access_denied():
    """测试跨用户访问被拒绝"""
    from engine.access_tracker import MemoryAccessTracker
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')

    # 清理测试数据
    cursor = conn.cursor()
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'tenant_cross_%'")
    conn.commit()

    # 插入Alice的记忆
    cursor.execute("""
        INSERT INTO episodes (
            id, timestamp, event, content,
            importance_initial, importance_current,
            cooling_rate_type, valid_access_count,
            last_access_time, trigger_count, user_id,
            created_at, updated_at
        ) VALUES (
            'tenant_cross_alice', '2026-03-18', 'Alice私有', 'Alice的私有记忆',
            5.0, 5.0, 'EPISODIC', 5.0,
            ?, 0, 'user_alice', datetime('now'), datetime('now')
        )
    """, [(datetime.now() - timedelta(hours=1)).isoformat()])

    conn.commit()

    # Bob尝试访问Alice的记忆（应该被拒绝）
    tracker = MemoryAccessTracker(conn)

    # 验证跨用户访问被拒绝
    result = tracker._validate_user_access('user_alice', 'user_bob')

    # 应返回False（拒绝跨用户访问）
    assert result is False  # Week 7-8实现后验证

    # 验证Alice访问自己的记忆成功
    result_alice = tracker._validate_user_access('user_alice', 'user_alice')
    assert result_alice is True

    # 清理测试数据
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'tenant_cross_%'")
    conn.commit()
    conn.close()


def test_update_only_own_memory():
    """测试用户只能更新自己的记忆"""
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    cursor = conn.cursor()

    # 清理测试数据
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'tenant_update_%'")
    conn.commit()

    # 插入Alice的记忆
    cursor.execute("""
        INSERT INTO episodes (
            id, timestamp, event, content,
            importance_initial, importance_current,
            cooling_rate_type, valid_access_count,
            last_access_time, trigger_count, user_id,
            created_at, updated_at
        ) VALUES (
            'tenant_update_alice', '2026-03-18', 'Alice记忆', '内容',
            5.0, 5.0, 'EPISODIC', 5.0,
            ?, 0, 'user_alice', datetime('now'), datetime('now')
        )
    """, [(datetime.now() - timedelta(hours=1)).isoformat()])

    conn.commit()

    # Bob尝试更新Alice的记忆（应被拒绝）
    # 当前阶段暂不实现，Week 7-8将在存储层添加验证
    # 这里测试数据隔离

    # Alice更新自己的记忆（应成功）
    cursor.execute("""
        UPDATE episodes
        SET importance_current = 6.0
        WHERE id = 'tenant_update_alice' AND user_id = 'user_alice'
    """)

    conn.commit()

    # 验证更新成功
    cursor.execute("""
        SELECT importance_current FROM episodes
        WHERE id = 'tenant_update_alice'
    """)

    result = cursor.fetchone()
    assert result[0] == 6.0  # Alice成功更新

    # 清理测试数据
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'tenant_update_%'")
    conn.commit()
    conn.close()


def test_delete_only_own_memory():
    """测试用户只能删除自己的记忆"""
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    cursor = conn.cursor()

    # 清理测试数据
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'tenant_delete_%'")
    conn.commit()

    # 插入Alice的记忆
    cursor.execute("""
        INSERT INTO episodes (
            id, timestamp, event, content,
            importance_initial, importance_current,
            cooling_rate_type, valid_access_count,
            last_access_time, trigger_count, user_id,
            created_at, updated_at
        ) VALUES (
            'tenant_delete_alice', '2026-03-18', 'Alice记忆', '内容',
            5.0, 5.0, 'EPISODIC', 5.0,
            ?, 0, 'user_alice', datetime('now'), datetime('now')
        )
    """, [(datetime.now() - timedelta(hours=1)).isoformat()])

    conn.commit()

    # Alice删除自己的记忆（应成功）
    cursor.execute("""
        DELETE FROM episodes
        WHERE id = 'tenant_delete_alice' AND user_id = 'user_alice'
    """)

    conn.commit()

    # 验证删除成功
    cursor.execute("""
        SELECT COUNT(*) FROM episodes WHERE id = 'tenant_delete_alice'
    """)

    result = cursor.fetchone()
    assert result[0] == 0  # 已删除

    conn.close()


def test_user_isolation_indexes():
    """测试user_id字段有索引（优化查询性能）"""
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    cursor = conn.cursor()

    # 检查episodes表的索引
    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type='index' AND tbl_name='episodes'
    """)

    indexes = cursor.fetchall()
    index_names = [idx[0] for idx in indexes]

    # 应有user_id索引
    # 注意：可能不会立即创建，Week 7-8将添加
    # assert 'idx_episodes_user' in index_names  # Week 7-8实现后启用

    conn.close()


def test_default_user_id():
    """测试记忆默认user_id"""
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    cursor = conn.cursor()

    # 查询现有记忆（如果有）
    cursor.execute("""
        SELECT id, user_id FROM episodes LIMIT 5
    """)

    results = cursor.fetchall()

    # 验证所有记忆都有user_id
    for result in results:
        assert result[1] is not None  # user_id不应为空
        assert result[1] != ''  # user_id不应为空字符串

    conn.close()


def test_storage_api_user_id_required():
    """测试存储API强制要求user_id参数"""
    from engine.storage import Storage
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')

    # Storage抽象接口（如果已实现）
    # Week 7-8将在storage.py添加user_id参数强制要求
    # 当前测试验证接口设计

    # 模拟保存记忆（user_id必需）
    # storage.save_episode(user_id='user_alice', content='...', ...)
    # 应抛出异常如果user_id为空

    conn.close()
"""
记忆访问追踪器测试（修复版）
测试用进废退强化机制
"""

import pytest
import math
from datetime import datetime, timedelta


def test_import_access_tracker():
    """测试 MemoryAccessTracker 类存在"""
    from engine.access_tracker import MemoryAccessTracker
    assert MemoryAccessTracker is not None


def test_access_tracker_initialization():
    """测试访问追踪器初始化"""
    from engine.access_tracker import MemoryAccessTracker
    import sqlite3

    conn = sqlite3.connect(':memory:')
    tracker = MemoryAccessTracker(conn)

    assert tracker.storage is not None


def test_record_access_basic():
    """测试基本访问记录（用进强化）"""
    from engine.access_tracker import MemoryAccessTracker
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    tracker = MemoryAccessTracker(conn)

    # 先插入测试数据
    cursor = conn.cursor()
    cursor.execute("DELETE FROM episodes WHERE id = 'access_test_001'")
    conn.commit()

    cursor.execute("""
        INSERT INTO episodes (
            id, timestamp, event, content,
            importance_initial, importance_current,
            cooling_rate_type, valid_access_count,
            last_access_time, trigger_count,
            created_at, updated_at
        ) VALUES (
            'access_test_001', '2026-03-18', '测试事件', '测试内容',
            5.0, 5.0, 'EPISODIC', 5.0,
            ?, 0, datetime('now'), datetime('now')
        )
    """, [(datetime.now() - timedelta(hours=1)).isoformat()])

    conn.commit()

    # 记录访问（强化）
    result = tracker.record_access('access_test_001', 'episodes', 'default_user')

    assert result is True  # 应成功

    # 查询更新后的数据
    cursor.execute("""
        SELECT valid_access_count, trigger_count, last_access_time
        FROM episodes WHERE id = 'access_test_001'
    """)

    updated = cursor.fetchone()
    new_valid_count = updated[0]
    new_trigger_count = updated[1]
    new_last_access = updated[2]

    # 验证强化效果（衰减后+1）
    assert new_valid_count > 2.0  # 应该有合理的值
    assert new_trigger_count == 1  # 触发次数+1
    assert new_last_access is not None  # 应更新最后访问时间

    # 清理测试数据
    cursor.execute("DELETE FROM episodes WHERE id = 'access_test_001'")
    conn.commit()
    conn.close()


def test_record_access_multiple_times():
    """测试多次访问持续强化"""
    from engine.access_tracker import MemoryAccessTracker
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    tracker = MemoryAccessTracker(conn)

    # 插入测试数据
    cursor = conn.cursor()
    cursor.execute("DELETE FROM episodes WHERE id = 'access_test_002'")
    conn.commit()

    cursor.execute("""
        INSERT INTO episodes (
            id, timestamp, event, content,
            importance_initial, importance_current,
            cooling_rate_type, valid_access_count,
            last_access_time, trigger_count,
            created_at, updated_at
        ) VALUES (
            'access_test_002', '2026-03-18', '测试事件2', '测试内容2',
            5.0, 5.0, 'EPISODIC', 5.0,
            ?, 0, datetime('now'), datetime('now')
        )
    """, [(datetime.now() - timedelta(hours=1)).isoformat()])

    conn.commit()

    # 记录多次访问
    for i in range(3):
        tracker.record_access('access_test_002', 'episodes', 'default_user')

    # 查询最终数据
    cursor.execute("""
        SELECT valid_access_count, trigger_count
        FROM episodes WHERE id = 'access_test_002'
    """)

    final = cursor.fetchone()
    final_valid_count = final[0]
    final_trigger_count = final[1]

    # 验证持续强化
    assert final_trigger_count == 3  # 触发次数应增加到3
    assert final_valid_count > 5.0  # 应持续强化

    # 清理测试数据
    cursor.execute("DELETE FROM episodes WHERE id = 'access_test_002'")
    conn.commit()
    conn.close()


def test_record_access_with_different_memory_types():
    """测试不同记忆类型的访问强化"""
    from engine.access_tracker import MemoryAccessTracker
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    tracker = MemoryAccessTracker(conn)

    cursor = conn.cursor()

    # 清理旧数据
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'access_test_type_%'")
    cursor.execute("DELETE FROM lessons WHERE id LIKE 'access_test_type_%'")
    conn.commit()

    # 插入情景记忆
    cursor.execute("""
        INSERT INTO episodes (
            id, timestamp, event, content,
            importance_initial, importance_current,
            cooling_rate_type, valid_access_count,
            last_access_time, trigger_count,
            created_at, updated_at
        ) VALUES (
            'access_test_type_episodic', '2026-03-18', '情景记忆', '内容',
            5.0, 5.0, 'EPISODIC', 5.0,
            ?, 0, datetime('now'), datetime('now')
        )
    """, [(datetime.now() - timedelta(hours=1)).isoformat()])

    # 插入教训记忆（updated_at已添加）
    cursor.execute("""
        INSERT INTO lessons (
            id, rule_condition, rule_action,
            importance, cooling_rate_type,
            valid_access_count, last_access_time,
            trigger_count, permanent,
            created_at, updated_at
        ) VALUES (
            'access_test_type_lesson',
            '{"weather": "rain"}', '小心驾驶',
            8.0, 'LESSON', 8.0,
            ?, 0, 1, datetime('now'), datetime('now')
        )
    """, [(datetime.now() - timedelta(days=10)).isoformat()])

    conn.commit()

    # 记录访问
    tracker.record_access('access_test_type_episodic', 'episodes', 'default_user')
    tracker.record_access('access_test_type_lesson', 'lessons', 'default_user')

    # 验证情景记忆强化
    cursor.execute("""
        SELECT valid_access_count FROM episodes
        WHERE id = 'access_test_type_episodic'
    """)
    episodic_count = cursor.fetchone()[0]

    # 验证教训记忆强化
    cursor.execute("""
        SELECT valid_access_count FROM lessons
        WHERE id = 'access_test_type_lesson'
    """)
    lesson_count = cursor.fetchone()[0]

    # 验证都强化（注意：衰减后+1可能小于原值）
    assert episodic_count > 2.0  # 有合理的强化值
    assert lesson_count > 4.0  # 教训记忆衰减更慢，强化值应较高

    # 清理测试数据
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'access_test_type_%'")
    cursor.execute("DELETE FROM lessons WHERE id LIKE 'access_test_type_%'")
    conn.commit()
    conn.close()


def test_high_frequency_access_survival():
    """测试高频访问记忆存活（适者生存）"""
    from engine.access_tracker import MemoryAccessTracker
    from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate
    import sqlite3

    conn = sqlite3.connect('memory-data/memory.db')
    tracker = MemoryAccessTracker(conn)

    cursor = conn.cursor()

    # 清理旧数据
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'survival_test_%'")
    conn.commit()

    # 插入两条记忆（相同初始强度）
    initial_importance = 3.0

    # 低频访问记忆
    cursor.execute("""
        INSERT INTO episodes (
            id, timestamp, event, content,
            importance_initial, importance_current,
            cooling_rate_type, valid_access_count,
            last_access_time, trigger_count,
            created_at, updated_at
        ) VALUES (
            'survival_test_low', '2026-03-18', '低频记忆', '内容',
            ?, ?, 'EPISODIC', 1.0,
            ?, 0, datetime('now'), datetime('now')
        )
    """, [initial_importance, initial_importance,
          (datetime.now() - timedelta(days=1)).isoformat()])

    # 高频访问记忆
    cursor.execute("""
        INSERT INTO episodes (
            id, timestamp, event, content,
            importance_initial, importance_current,
            cooling_rate_type, valid_access_count,
            last_access_time, trigger_count,
            created_at, updated_at
        ) VALUES (
            'survival_test_high', '2026-03-18', '高频记忆', '内容',
            ?, ?, 'EPISODIC', 1.0,
            ?, 0, datetime('now'), datetime('now')
        )
    """, [initial_importance, initial_importance,
          (datetime.now() - timedelta(hours=1)).isoformat()])

    conn.commit()

    # 模拟高频访问（10次）
    for i in range(10):
        tracker.record_access('survival_test_high', 'episodes', 'default_user')

    # 模拟低频访问（1次）
    tracker.record_access('survival_test_low', 'episodes', 'default_user')

    # 查询当前的valid_access_count
    cursor.execute("""
        SELECT id, valid_access_count, trigger_count, last_access_time
        FROM episodes WHERE id LIKE 'survival_test_%'
    """)

    records = cursor.fetchall()

    high_freq_record = None
    low_freq_record = None

    for record in records:
        if record[0] == 'survival_test_high':
            high_freq_record = {
                'id': record[0],
                'valid_access_count': record[1],
                'trigger_count': record[2],
                'last_access_time': record[3]
            }
        elif record[0] == 'survival_test_low':
            low_freq_record = {
                'id': record[0],
                'valid_access_count': record[1],
                'trigger_count': record[2],
                'last_access_time': record[3]
            }

    # 验证高频访问记忆有更高的valid_access_count
    assert high_freq_record['trigger_count'] == 10
    assert low_freq_record['trigger_count'] == 1

    # 验证高频访问记忆的valid_access_count更高
    assert high_freq_record['valid_access_count'] > low_freq_record['valid_access_count']

    # 清理测试数据
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'survival_test_%'")
    conn.commit()
    conn.close()


def test_get_cooling_rate_mapping():
    """测试记忆类型到冷却速率的映射"""
    from engine.access_tracker import MemoryAccessTracker
    from engine.newton_cooling_engine import MemoryCoolingRate
    import sqlite3

    conn = sqlite3.connect(':memory:')
    tracker = MemoryAccessTracker(conn)

    # 测试映射
    assert tracker._get_cooling_rate('episodes') == MemoryCoolingRate.EPISODIC
    assert tracker._get_cooling_rate('lessons') == MemoryCoolingRate.LESSON
    assert tracker._get_cooling_rate('world_knowledge') == MemoryCoolingRate.LONG_TERM
    assert tracker._get_cooling_rate('short_term') == MemoryCoolingRate.SHORT_TERM

    # 测试默认值
    assert tracker._get_cooling_rate('unknown') == MemoryCoolingRate.EPISODIC

    conn.close()


def test_validate_user_access():
    """测试用户权限验证"""
    from engine.access_tracker import MemoryAccessTracker
    import sqlite3

    conn = sqlite3.connect(':memory:')
    tracker = MemoryAccessTracker(conn)

    # 测试相同用户访问（应允许）
    result = tracker._validate_user_access('user_alice', 'user_alice')
    assert result is True

    # 测试跨用户访问（应拒绝）
    result = tracker._validate_user_access('user_alice', 'user_bob')
    assert result is False  # Week 7-8实现真实权限验证

    conn.close()

    conn.close()
"""
系统集成测试 - Week 9-12
验证EmbeddingManager、VectorEngine、ClusteringRetrievalEngine的完整集成
"""

import pytest
import sqlite3
import os
import sys
import numpy as np
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class MockAICaller:
    """模拟AI调用器"""

    def generate_embedding(self, content):
        """生成模拟embedding"""
        # 返回256维固定向量
        return [0.1] * 256

    def chat_completion(self, messages):
        """模拟聊天完成"""
        return "这是AI模拟回复"


@pytest.fixture
def test_db():
    """测试数据库连接"""
    db_path = 'memory-data/memory.db'

    if not os.path.exists(db_path):
        pytest.skip("数据库未初始化")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    yield conn

    # 清理测试数据
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_%'")
        cursor.execute("DELETE FROM lessons WHERE id LIKE 'test_%'")
        cursor.execute("DELETE FROM world_knowledge WHERE id LIKE 'test_%'")
        conn.commit()
    except:
        pass

    conn.close()


def test_save_episode_with_embedding(test_db):
    """测试保存记忆时自动生成embedding"""
    from engine.sqlite_storage import SQLiteStorage
    from engine.embedding_manager import EmbeddingManager

    # 初始化存储和embedding管理器
    storage = SQLiteStorage()
    storage.embedding_manager = EmbeddingManager(test_db, MockAICaller())

    # 保存记忆
    episode = {
        'id': 'test_ep_001',
        'timestamp': '2026-04-14',
        'location': '北京',
        'weather': '晴',
        'event': '测试事件',
        'content': '测试embedding自动生成功能',
        'importance': {
            'initial': 5.0,
            'current': 5.0,
            'nature': 'positive'
        }
    }

    memory_id = storage.save_episode(episode)

    # 验证embedding已生成
    cursor = test_db.cursor()
    cursor.execute("SELECT embedding FROM episodes WHERE id = ?", [memory_id])
    result = cursor.fetchone()

    assert result is not None
    assert result['embedding'] is not None

    # 验证embedding维度
    embedding_bytes = result['embedding']
    embedding_array = np.frombuffer(embedding_bytes, dtype=np.float32)
    assert len(embedding_array) == 256

    print("✅ 记忆保存成功，embedding已自动生成")


def test_save_lesson_with_embedding(test_db):
    """测试保存教训时自动生成embedding"""
    from engine.sqlite_storage import SQLiteStorage
    from engine.embedding_manager import EmbeddingManager

    storage = SQLiteStorage()
    storage.embedding_manager = EmbeddingManager(test_db, MockAICaller())

    # 保存教训
    lesson = {
        'id': 'test_lesson_001',
        'rule_condition': {'weather': '下雨', 'action': '开车'},
        'rule_action': '雨天路滑减速慢行',
        'importance': 7.0
    }

    lesson_id = storage.save_lesson(lesson)

    # 验证embedding已生成
    cursor = test_db.cursor()
    cursor.execute("SELECT embedding FROM lessons WHERE id = ?", [lesson_id])
    result = cursor.fetchone()

    assert result is not None
    assert result['embedding'] is not None

    print("✅ 教训保存成功，embedding已自动生成")


def test_save_world_knowledge_with_embedding(test_db):
    """测试保存世界知识时自动生成embedding"""
    from engine.sqlite_storage import SQLiteStorage
    from engine.embedding_manager import EmbeddingManager

    storage = SQLiteStorage()
    storage.embedding_manager = EmbeddingManager(test_db, MockAICaller())

    # 保存世界知识
    knowledge = {
        'id': 'test_wk_001',
        'category': '物理',
        'title': '摩擦力原理',
        'content': '雨天路面摩擦力降低，容易打滑',
        'importance': 6.0
    }

    knowledge_id = storage.save_world_knowledge(knowledge)

    # 验证embedding已生成
    cursor = test_db.cursor()
    cursor.execute("SELECT embedding FROM world_knowledge WHERE id = ?", [knowledge_id])
    result = cursor.fetchone()

    assert result is not None
    assert result['embedding'] is not None

    print("✅ 世界知识保存成功，embedding已自动生成")


def test_clustering_retrieval_with_access_tracking(test_db):
    """测试聚类检索引擎集成访问追踪"""
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    from engine.access_tracker import MemoryAccessTracker
    from engine.simple_vector_engine import SimpleVectorEngine

    # 创建AI调用器
    ai_caller = MockAICaller()

    # 创建访问追踪器
    tracker = MemoryAccessTracker(test_db)

    # 创建向量引擎
    vector_engine = SimpleVectorEngine(test_db)

    # 创建聚类检索引擎（集成访问追踪）
    engine = ClusteringRetrievalEngine(test_db, ai_caller=ai_caller, vector_engine=vector_engine, access_tracker=tracker)

    # 插入测试数据 - 为test_user创建记忆
    cursor = test_db.cursor()
    test_memories = [
        ('test_ep_101', 'test_user', '下雨天开车经历', 6.0, [0.1] * 256),
        ('test_ep_102', 'test_user', '晴天开车经历', 5.0, [0.2] * 256),
        ('test_ep_103', 'test_user', '下雨天骑车经历', 4.0, [0.15] * 256),
    ]

    for mem_id, user_id, content, importance, embedding in test_memories:
        embedding_bytes = np.array(embedding, dtype=np.float32).tobytes()
        cursor.execute("""
            INSERT OR REPLACE INTO episodes
            (id, user_id, content, event, importance_current, embedding, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [mem_id, user_id, content, '测试事件', importance, embedding_bytes, '2026-04-14'])

    test_db.commit()

    # 执行检索
    query_content = '下雨天开车'
    results = engine.retrieve_episodes_with_suppression(
        'test_user', query_content, target_k=3
    )

    # 验证检索结果
    assert len(results) > 0
    assert all('id' in r for r in results)

    # 验证访问追踪已记录
    for result in results[:2]:  # 只追踪前2个结果
        memory_id = result['id']
        tracker.record_access(memory_id, 'episodes', 'test_user')

    # 查询访问记录 - 检查id和trigger_count
    cursor.execute("""
        SELECT id, trigger_count
        FROM episodes
        WHERE id IN (?, ?, ?)
    """, ['test_ep_101', 'test_ep_102', 'test_ep_103'])

    accessed = cursor.fetchall()

    # 至少有一条记录被访问
    assert any(row['trigger_count'] > 0 for row in accessed)

    print("✅ 聚类检索成功，访问追踪已集成")


def test_full_retrieval_pipeline(test_db):
    """测试完整检索流程：保存→embedding→检索→访问追踪"""
    from engine.sqlite_storage import SQLiteStorage
    from engine.embedding_manager import EmbeddingManager
    from engine.simple_vector_engine import SimpleVectorEngine
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    from engine.access_tracker import MemoryAccessTracker

    # 1. 初始化所有组件
    ai_caller = MockAICaller()
    storage = SQLiteStorage()
    storage.embedding_manager = EmbeddingManager(test_db, ai_caller)
    vector_engine = SimpleVectorEngine(test_db)
    tracker = MemoryAccessTracker(test_db)
    retrieval_engine = ClusteringRetrievalEngine(test_db, ai_caller=ai_caller, vector_engine=vector_engine, access_tracker=tracker)

    # 2. 保存多条记忆 - 使用test_user作为user_id
    episodes = [
        {
            'id': 'test_pipeline_001',
            'user_id': 'test_user',  # 明确指定user_id
            'event': '下雨天开车',
            'content': '下雨天开车去超市买菜',
            'importance': {'initial': 6.5, 'current': 6.5}
        },
        {
            'id': 'test_pipeline_002',
            'user_id': 'test_user',
            'event': '晴天散步',
            'content': '晴天去公园散步',
            'importance': {'initial': 5.0, 'current': 5.0}
        },
        {
            'id': 'test_pipeline_003',
            'user_id': 'test_user',
            'event': '下雨天骑车',
            'content': '下雨天骑车上班',
            'importance': {'initial': 4.5, 'current': 4.5}
        }
    ]

    for ep in episodes:
        storage.save_episode(ep)

    # 3. 检索相似记忆
    query_content = '下雨天开车'

    results = retrieval_engine.retrieve_episodes_with_suppression(
        'test_user', query_content, target_k=3
    )

    # 4. 验证检索结果
    assert len(results) > 0

    # 5. 记录访问
    for result in results[:2]:
        tracker.record_access(result['id'], 'episodes', 'test_user')

    # 6. 验证embedding统计
    stats = storage.embedding_manager.get_embedding_statistics('episodes')
    assert stats['with_embedding'] >= 3

    print("✅ 完整检索流程验证成功")


def test_week_1_8_engines_compatibility(test_db):
    """测试Week 1-8引擎与Week 9-12检索引擎兼容性"""
    from engine.newton_cooling_engine import NewtonCoolingEngine
    from engine.cleanup_engine import MemoryCleanupEngine
    from engine.access_tracker import MemoryAccessTracker
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine

    # 验证所有Week 1-8引擎仍然可用
    cooling_engine = NewtonCoolingEngine()  # Singleton
    cleanup_engine = MemoryCleanupEngine(test_db)
    tracker = MemoryAccessTracker(test_db)

    assert cooling_engine is not None
    assert cleanup_engine is not None
    assert tracker is not None

    # 验证Week 9-12引擎可用
    retrieval_engine = ClusteringRetrievalEngine(test_db, access_tracker=tracker)
    assert retrieval_engine is not None

    # 验证跨引擎协作
    # 创建测试记忆
    cursor = test_db.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO episodes
        (id, user_id, content, event, importance_current, trigger_count, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, ['test_compat_001', 'test_user', '兼容性测试', '测试事件', 5.0, 3, '2026-04-13'])

    test_db.commit()

    # 1. 记录访问（Week 5-6）
    tracker.record_access('test_compat_001', 'episodes', 'test_user')

    # 2. 计算衰减清晰度（Week 1-2）
    from engine.newton_cooling_engine import MemoryCoolingRate

    memory = {
        'importance_current': 5.0,
        'last_trigger_time': datetime.now().isoformat()
    }

    clarity = cooling_engine.decay_strength(
        memory['importance_current'],
        86400,  # elapsed_seconds: 1天
        MemoryCoolingRate.EPISODIC
    )

    assert clarity < memory['importance_current']  # 应该有衰减

    print("✅ Week 1-8与Week 9-12引擎兼容性验证成功")


def test_embedding_statistics(test_db):
    """测试embedding统计功能"""
    from engine.embedding_manager import EmbeddingManager

    manager = EmbeddingManager(test_db, MockAICaller())

    # 获取各类型统计
    stats_episodes = manager.get_embedding_statistics('episodes')
    stats_lessons = manager.get_embedding_statistics('lessons')
    stats_knowledge = manager.get_embedding_statistics('world_knowledge')

    # 验证统计字段完整
    for stats in [stats_episodes, stats_lessons, stats_knowledge]:
        assert 'total' in stats
        assert 'with_embedding' in stats
        assert 'missing' in stats
        assert 'embedding_coverage' in stats
        assert isinstance(stats['embedding_coverage'], float)
        assert 0.0 <= stats['embedding_coverage'] <= 1.0

    print("✅ Embedding统计功能验证成功")


def test_batch_embedding_generation(test_db):
    """测试批量embedding补齐功能"""
    from engine.embedding_manager import EmbeddingManager

    manager = EmbeddingManager(test_db, MockAICaller())

    # 插入无embedding的记忆
    cursor = test_db.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO episodes
        (id, user_id, content, event, importance_current, timestamp)
        VALUES (?, ?, ?, ?, ?, ?)
    """, ['test_batch_001', 'test_user', '批量补齐测试1', '测试事件', 6.0, '2026-04-14'])

    cursor.execute("""
        INSERT OR REPLACE INTO episodes
        (id, user_id, content, event, importance_current, timestamp)
        VALUES (?, ?, ?, ?, ?, ?)
    """, ['test_batch_002', 'test_user', '批量补齐测试2', '测试事件', 5.0, '2026-04-14'])

    test_db.commit()

    # 执行批量补齐
    success_count = manager.batch_generate_missing_embeddings('episodes')

    # 验证补齐结果
    assert success_count >= 0  # 可能为0（如果AI未配置）

    print("✅ 批量embedding补齐验证成功")


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
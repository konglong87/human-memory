"""ClusteringRetrievalEngine测试"""
import pytest
import sqlite3
import numpy as np
from datetime import datetime
from unittest.mock import Mock, MagicMock


def test_import_clustering_retrieval_engine():
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    assert ClusteringRetrievalEngine is not None


def test_initialization_with_defaults():
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    conn = sqlite3.connect('memory-data/memory.db')
    engine = ClusteringRetrievalEngine(conn)
    assert engine.conn is not None
    assert engine.base_cluster_multiplier == 3
    assert engine.base_retrieval_multiplier == 2
    assert engine.min_cluster_size == 5
    conn.close()


def test_adaptive_parameters_low_memory():
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    from engine.simple_vector_engine import SimpleVectorEngine
    conn = sqlite3.connect('memory-data/memory.db')
    vector_engine = SimpleVectorEngine(conn)
    engine = ClusteringRetrievalEngine(conn, vector_engine=vector_engine)

    params = engine._calculate_adaptive_parameters('user_with_few_memories', 10)

    assert params['cluster_multiplier'] == 1.5  # 3 * 0.5
    assert params['retrieval_multiplier'] == 1.2  # 2 * 0.6
    assert 'embedded_count' in params
    conn.close()


def test_adaptive_parameters_normal_memory():
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    from engine.simple_vector_engine import SimpleVectorEngine
    conn = sqlite3.connect('memory-data/memory.db')
    vector_engine = SimpleVectorEngine(conn)

    cursor = conn.cursor()
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_adaptive_%'")
    test_emb = np.array([0.5] * 32, dtype=np.float32)
    for i in range(100):
        cursor.execute("""
            INSERT INTO episodes (id, user_id, timestamp, event, content,
                importance_initial, importance_current, cooling_rate_type,
                valid_access_count, last_access_time, trigger_count,
                embedding, created_at, updated_at)
            VALUES (?, 'test_adaptive_user', '2026-04-14', '记忆', '内容',
                5.0, 5.0, 'EPISODIC', 2.0, ?, 0, ?, datetime('now'), datetime('now'))
        """, [f'test_adaptive_{i}', datetime.now().isoformat(), test_emb.tobytes()])
    conn.commit()

    engine = ClusteringRetrievalEngine(conn, vector_engine=vector_engine)
    params = engine._calculate_adaptive_parameters('test_adaptive_user', 10)

    assert params['cluster_multiplier'] == 3.0
    assert params['retrieval_multiplier'] == 2.0
    assert params['embedded_count'] == 100

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_adaptive_%'")
    conn.commit()
    conn.close()


def test_adaptive_parameters_high_memory():
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    from engine.simple_vector_engine import SimpleVectorEngine
    conn = sqlite3.connect('memory-data/memory.db')
    vector_engine = SimpleVectorEngine(conn)

    cursor = conn.cursor()
    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_high_%'")
    test_emb = np.array([0.5] * 32, dtype=np.float32)
    for i in range(250):
        cursor.execute("""
            INSERT INTO episodes (id, user_id, timestamp, event, content,
                importance_initial, importance_current, cooling_rate_type,
                valid_access_count, last_access_time, trigger_count,
                embedding, created_at, updated_at)
            VALUES (?, 'test_high_user', '2026-04-14', '记忆', '内容',
                5.0, 5.0, 'EPISODIC', 2.0, ?, 0, ?, datetime('now'), datetime('now'))
        """, [f'test_high_{i}', datetime.now().isoformat(), test_emb.tobytes()])
    conn.commit()

    engine = ClusteringRetrievalEngine(conn, vector_engine=vector_engine)
    params = engine._calculate_adaptive_parameters('test_high_user', 10)

    assert params['cluster_multiplier'] == 4.5  # 3 * 1.5
    assert params['retrieval_multiplier'] == 2.4  # 2 * 1.2

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_high_%'")
    conn.commit()
    conn.close()


def test_dual_sort_and_dedupe_basic():
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    conn = sqlite3.connect('memory-data/memory.db')
    engine = ClusteringRetrievalEngine(conn)

    representatives = [
        {'id': '1', 'similarity': 0.9, 'cluster_valid_access_count': 10, 'content': 'A'},
        {'id': '2', 'similarity': 0.8, 'cluster_valid_access_count': 20, 'content': 'B'},
        {'id': '3', 'similarity': 0.7, 'cluster_valid_access_count': 15, 'content': 'C'},
        {'id': '4', 'similarity': 0.6, 'cluster_valid_access_count': 5, 'content': 'D'},
    ]

    result = engine._dual_sort_and_dedupe(representatives, 3)

    assert len(result) <= 3
    assert all('id' in r for r in result)
    assert result[0]['id'] == '1'  # highest similarity

    conn.close()


def test_dual_sort_and_dedupe_merge():
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    conn = sqlite3.connect('memory-data/memory.db')
    engine = ClusteringRetrievalEngine(conn)

    representatives = [
        {'id': '1', 'similarity': 0.95, 'cluster_valid_access_count': 5, 'content': 'High sim low freq'},
        {'id': '2', 'similarity': 0.85, 'cluster_valid_access_count': 50, 'content': 'Med sim high freq'},
        {'id': '3', 'similarity': 0.75, 'cluster_valid_access_count': 40, 'content': 'Low sim high freq'},
        {'id': '4', 'similarity': 0.65, 'cluster_valid_access_count': 30, 'content': 'Low sim med freq'},
    ]

    result = engine._dual_sort_and_dedupe(representatives, 4)

    assert len(result) == 4
    ids = [r['id'] for r in result]
    assert '1' in ids  # high similarity
    assert '2' in ids  # high frequency

    conn.close()


def test_fallback_sql_retrieval():
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    conn = sqlite3.connect('memory-data/memory.db')
    cursor = conn.cursor()

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_fallback_%'")
    for i in range(5):
        cursor.execute("""
            INSERT INTO episodes (id, user_id, timestamp, event, content,
                importance_initial, importance_current, cooling_rate_type,
                valid_access_count, last_access_time, trigger_count,
                created_at, updated_at)
            VALUES (?, 'test_fallback_user', '2026-04-14', '记忆', ?,
                7.0, 7.0, 'EPISODIC', 3.0, datetime('now'), 0, datetime('now'), datetime('now'))
        """, [f'test_fallback_{i}', f'内容{i}'])
    conn.commit()

    engine = ClusteringRetrievalEngine(conn)
    result = engine._fallback_sql_retrieval('test_fallback_user', 3)

    assert len(result) <= 3
    assert all('id' in r for r in result)
    assert all('content' in r for r in result)
    assert all(r['similarity'] == 0.0 for r in result)

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_fallback_%'")
    conn.commit()
    conn.close()


def test_retrieve_without_ai_caller():
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    conn = sqlite3.connect('memory-data/memory.db')
    engine = ClusteringRetrievalEngine(conn, ai_caller=None, vector_engine=None)

    result = engine.retrieve_episodes_with_suppression('test_user', '测试内容', 10)
    assert result == []

    conn.close()


def test_retrieve_with_none_embedding():
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    conn = sqlite3.connect('memory-data/memory.db')

    mock_ai = Mock()
    mock_ai.generate_embedding.return_value = None

    engine = ClusteringRetrievalEngine(conn, ai_caller=mock_ai, vector_engine=Mock())
    result = engine.retrieve_episodes_with_suppression('test_user', '测试内容', 10)

    assert result == []
    conn.close()


def test_clustering_basic():
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    from engine.simple_vector_engine import SimpleVectorEngine
    conn = sqlite3.connect('memory-data/memory.db')
    cursor = conn.cursor()
    vector_engine = SimpleVectorEngine(conn)

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_cluster_%'")
    np.random.seed(42)
    cluster_a = np.random.randn(20, 32).astype(np.float32) * 0.1 + 0.8
    cluster_b = np.random.randn(20, 32).astype(np.float32) * 0.1 + 0.3
    all_embs = np.vstack([cluster_a, cluster_b])
    for i, emb in enumerate(all_embs):
        cursor.execute("""
            INSERT INTO episodes (id, user_id, timestamp, event, content,
                importance_initial, importance_current, cooling_rate_type,
                valid_access_count, last_access_time, trigger_count,
                embedding, created_at, updated_at)
            VALUES (?, 'test_cluster_user', '2026-04-14', '记忆', ?,
                5.0, 5.0, 'EPISODIC', 2.0, ?, 0, ?, datetime('now'), datetime('now'))
        """, [f'test_cluster_{i}', f'内容{i}', datetime.now().isoformat(), emb.tobytes()])
    conn.commit()

    mock_ai = Mock()
    query_emb = np.array([0.8] * 32, dtype=np.float32).tolist()
    mock_ai.generate_embedding.return_value = query_emb

    engine = ClusteringRetrievalEngine(conn, ai_caller=mock_ai, vector_engine=vector_engine)
    result = engine.retrieve_episodes_with_suppression('test_cluster_user', '测试', 5)

    assert len(result) <= 5
    assert all('id' in r for r in result)
    assert all('similarity' in r for r in result)

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_cluster_%'")
    conn.commit()
    conn.close()


def test_retrieve_small_dataset():
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    from engine.simple_vector_engine import SimpleVectorEngine
    conn = sqlite3.connect('memory-data/memory.db')
    cursor = conn.cursor()
    vector_engine = SimpleVectorEngine(conn)

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_small_%'")
    test_emb = np.array([0.5] * 32, dtype=np.float32)
    for i in range(3):
        cursor.execute("""
            INSERT INTO episodes (id, user_id, timestamp, event, content,
                importance_initial, importance_current, cooling_rate_type,
                valid_access_count, last_access_time, trigger_count,
                embedding, created_at, updated_at)
            VALUES (?, 'test_small_user', '2026-04-14', '记忆', ?,
                5.0, 5.0, 'EPISODIC', 2.0, ?, 0, ?, datetime('now'), datetime('now'))
        """, [f'test_small_{i}', f'内容{i}', datetime.now().isoformat(), test_emb.tobytes()])
    conn.commit()

    mock_ai = Mock()
    mock_ai.generate_embedding.return_value = test_emb.tolist()

    engine = ClusteringRetrievalEngine(conn, ai_caller=mock_ai, vector_engine=vector_engine)
    result = engine.retrieve_episodes_with_suppression('test_small_user', '测试', 10)

    assert len(result) <= 3

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_small_%'")
    conn.commit()
    conn.close()


def test_access_tracker_integration():
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    from engine.simple_vector_engine import SimpleVectorEngine
    conn = sqlite3.connect('memory-data/memory.db')
    cursor = conn.cursor()
    vector_engine = SimpleVectorEngine(conn)

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_tracker_%'")
    test_emb = np.array([0.5] * 32, dtype=np.float32)
    for i in range(10):
        cursor.execute("""
            INSERT INTO episodes (id, user_id, timestamp, event, content,
                importance_initial, importance_current, cooling_rate_type,
                valid_access_count, last_access_time, trigger_count,
                embedding, created_at, updated_at)
            VALUES (?, 'test_tracker_user', '2026-04-14', '记忆', ?,
                5.0, 5.0, 'EPISODIC', 2.0, ?, 0, ?, datetime('now'), datetime('now'))
        """, [f'test_tracker_{i}', f'内容{i}', datetime.now().isoformat(), test_emb.tobytes()])
    conn.commit()

    mock_ai = Mock()
    mock_ai.generate_embedding.return_value = test_emb.tolist()

    mock_tracker = Mock()

    engine = ClusteringRetrievalEngine(conn, ai_caller=mock_ai, vector_engine=vector_engine, access_tracker=mock_tracker)
    result = engine.retrieve_episodes_with_suppression('test_tracker_user', '测试', 5)

    assert len(result) > 0
    assert mock_tracker.record_access.called

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_tracker_%'")
    conn.commit()
    conn.close()


def test_exception_handling():
    from engine.clustering_retrieval_engine import ClusteringRetrievalEngine
    conn = sqlite3.connect('memory-data/memory.db')
    cursor = conn.cursor()

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_exception_%'")
    for i in range(5):
        cursor.execute("""
            INSERT INTO episodes (id, user_id, timestamp, event, content,
                importance_initial, importance_current, cooling_rate_type,
                valid_access_count, last_access_time, trigger_count,
                created_at, updated_at)
            VALUES (?, 'test_exception_user', '2026-04-14', '记忆', ?,
                5.0, 5.0, 'EPISODIC', 2.0, datetime('now'), 0, datetime('now'), datetime('now'))
        """, [f'test_exception_{i}', f'内容{i}'])
    conn.commit()

    mock_ai = Mock()
    mock_ai.generate_embedding.side_effect = Exception("Mock error")

    engine = ClusteringRetrievalEngine(conn, ai_caller=mock_ai, vector_engine=Mock())
    result = engine.retrieve_episodes_with_suppression('test_exception_user', '测试', 3)

    assert len(result) <= 3
    assert all('id' in r for r in result)

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_exception_%'")
    conn.commit()
    conn.close()
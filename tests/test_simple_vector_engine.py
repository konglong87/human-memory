"""SimpleVectorEngine测试"""
import pytest
import sqlite3
import numpy as np
from datetime import datetime


def test_import_simple_vector_engine():
    from engine.simple_vector_engine import SimpleVectorEngine
    assert SimpleVectorEngine is not None


def test_query_similar_episodes_basic():
    from engine.simple_vector_engine import SimpleVectorEngine
    conn = sqlite3.connect('memory-data/memory.db')
    engine = SimpleVectorEngine(conn)
    cursor = conn.cursor()

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_vec_%'")
    conn.commit()

    query_emb = np.array([1.0] * 256, dtype=np.float32)
    similar_emb = np.array([0.9] * 256, dtype=np.float32)

    cursor.execute("""
        INSERT INTO episodes (id, user_id, timestamp, event, content,
            importance_initial, importance_current, cooling_rate_type,
            valid_access_count, last_access_time, trigger_count,
            embedding, created_at, updated_at)
        VALUES ('test_vec_001', 'test_user', '2026-04-14', '相似记忆', '内容',
            8.0, 8.0, 'EPISODIC', 5.0, ?, 0, ?, datetime('now'), datetime('now'))
    """, [datetime.now().isoformat(), similar_emb.tobytes()])
    conn.commit()

    results = engine.query_similar_episodes('test_user', query_emb.tolist(), limit=10)
    assert len(results) >= 1
    assert results[0]['id'] == 'test_vec_001'
    assert results[0]['similarity'] > 0.9

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_vec_%'")
    conn.commit()
    conn.close()


def test_cosine_similarity_boundary():
    from engine.simple_vector_engine import SimpleVectorEngine
    conn = sqlite3.connect('memory-data/memory.db')
    engine = SimpleVectorEngine(conn)
    cursor = conn.cursor()

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_cosine_%'")
    conn.commit()

    identical_emb = np.array([1.0] * 128, dtype=np.float32)

    cursor.execute("""
        INSERT INTO episodes (id, user_id, timestamp, event, content,
            importance_initial, importance_current, cooling_rate_type,
            valid_access_count, last_access_time, trigger_count,
            embedding, created_at, updated_at)
        VALUES ('test_cosine_001', 'test_user', '2026-04-14', '完全相似', '内容',
            7.0, 7.0, 'EPISODIC', 4.0, ?, 0, ?, datetime('now'), datetime('now'))
    """, [datetime.now().isoformat(), identical_emb.tobytes()])
    conn.commit()

    results = engine.query_similar_episodes('test_user', identical_emb.tolist(), limit=10)
    assert results[0]['similarity'] > 0.999

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_cosine_%'")
    conn.commit()
    conn.close()


def test_multi_tenant_isolation():
    from engine.simple_vector_engine import SimpleVectorEngine
    conn = sqlite3.connect('memory-data/memory.db')
    engine = SimpleVectorEngine(conn)
    cursor = conn.cursor()

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_tenant_%'")
    conn.commit()

    test_emb = np.array([0.5] * 64, dtype=np.float32)

    for user in ['user_alice', 'user_bob']:
        cursor.execute("""
            INSERT INTO episodes (id, user_id, timestamp, event, content,
                importance_initial, importance_current, cooling_rate_type,
                valid_access_count, last_access_time, trigger_count,
                embedding, created_at, updated_at)
            VALUES (?, ?, '2026-04-14', '记忆', '内容',
                5.0, 5.0, 'EPISODIC', 2.0, ?, 0, ?, datetime('now'), datetime('now'))
        """, [f'test_tenant_{user}', user, datetime.now().isoformat(), test_emb.tobytes()])
    conn.commit()

    alice_results = engine.query_similar_episodes('user_alice', test_emb.tolist(), limit=10)
    assert all(r['id'] == 'test_tenant_user_alice' for r in alice_results)

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_tenant_%'")
    conn.commit()
    conn.close()


def test_embedding_null_handling():
    from engine.simple_vector_engine import SimpleVectorEngine
    conn = sqlite3.connect('memory-data/memory.db')
    engine = SimpleVectorEngine(conn)
    cursor = conn.cursor()

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_null_%'")
    conn.commit()

    test_emb = np.array([0.6] * 32, dtype=np.float32)

    cursor.execute("""
        INSERT INTO episodes (id, user_id, timestamp, event, content,
            importance_initial, importance_current, cooling_rate_type,
            valid_access_count, last_access_time, trigger_count,
            embedding, created_at, updated_at)
        VALUES ('test_null_with', 'test_user', '2026-04-14', '有embedding', '内容',
            5.0, 5.0, 'EPISODIC', 2.0, ?, 0, ?, datetime('now'), datetime('now'))
    """, [datetime.now().isoformat(), test_emb.tobytes()])

    cursor.execute("""
        INSERT INTO episodes (id, user_id, timestamp, event, content,
            importance_initial, importance_current, cooling_rate_type,
            valid_access_count, last_access_time, trigger_count,
            embedding, created_at, updated_at)
        VALUES ('test_null_without', 'test_user', '2026-04-14', '无embedding', '内容',
            5.0, 5.0, 'EPISODIC', 2.0, ?, 0, NULL, datetime('now'), datetime('now'))
    """, [datetime.now().isoformat()])
    conn.commit()

    results = engine.query_similar_episodes('test_user', test_emb.tolist(), limit=10)
    assert all(r['id'] != 'test_null_without' for r in results)

    cursor.execute("DELETE FROM episodes WHERE id LIKE 'test_null_%'")
    conn.commit()
    conn.close()


def test_get_embedding_statistics():
    from engine.simple_vector_engine import SimpleVectorEngine
    conn = sqlite3.connect('memory-data/memory.db')
    engine = SimpleVectorEngine(conn)

    stats = engine.get_embedding_statistics('test_user', 'episodes')
    assert 'total' in stats
    assert 'with_embedding' in stats
    assert 'embedding_coverage' in stats

    conn.close()
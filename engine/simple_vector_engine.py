"""
SimpleVectorEngine - 向量检索引擎
负责SQLite BLOB向量管理和NumPy cosine相似度计算
"""

import sqlite3
import numpy as np
from typing import List, Dict, Optional
from utils.config_loader import ConfigLoader


class SimpleVectorEngine:
    """向量检索引擎"""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.config = ConfigLoader()

    def query_similar_episodes(self, user_id: str, query_embedding: List[float], limit: int = 60) -> List[Dict]:
        """查询相似的情景记忆"""
        cursor = self.conn.cursor()

        cursor.execute("""
            SELECT id, content, importance_current, valid_access_count, embedding
            FROM episodes
            WHERE user_id = ? AND embedding IS NOT NULL
            ORDER BY importance_current DESC
            LIMIT ?
        """, [user_id, limit * 2])

        candidates = cursor.fetchall()
        if not candidates:
            return []

        query_vec = np.array(query_embedding, dtype=np.float32)
        query_norm = np.linalg.norm(query_vec)

        results = []
        for candidate in candidates:
            memory_id, content, importance, access_count, embedding_bytes = candidate

            embedding_vec = np.frombuffer(embedding_bytes, dtype=np.float32)
            embedding_norm = np.linalg.norm(embedding_vec)

            if query_norm > 0 and embedding_norm > 0:
                similarity = np.dot(query_vec, embedding_vec) / (query_norm * embedding_norm)
            else:
                similarity = 0.0

            results.append({
                'id': memory_id,
                'content': content,
                'importance_current': importance,
                'valid_access_count': access_count,
                'similarity': similarity,
                'embedding': embedding_vec
            })

        results.sort(key=lambda x: x['similarity'], reverse=True)
        return results[:limit]

    def get_memory_embedding(self, memory_id: str, memory_type: str = 'episodes') -> Optional[np.ndarray]:
        """获取单条记忆的embedding"""
        cursor = self.conn.cursor()
        cursor.execute(f"SELECT embedding FROM {memory_type} WHERE id = ?", [memory_id])
        result = cursor.fetchone()
        if result and result[0]:
            return np.frombuffer(result[0], dtype=np.float32)
        return None

    def get_embedding_statistics(self, user_id: str = None, memory_type: str = 'episodes') -> Dict:
        """获取embedding统计信息"""
        cursor = self.conn.cursor()

        if user_id:
            cursor.execute(f"""
                SELECT COUNT(*), COUNT(embedding) FROM {memory_type} WHERE user_id = ?
            """, [user_id])
        else:
            cursor.execute(f"SELECT COUNT(*), COUNT(embedding) FROM {memory_type}")

        result = cursor.fetchone()
        total, with_embedding = result
        coverage = with_embedding / total if total > 0 else 0.0

        return {'total': total, 'with_embedding': with_embedding, 'embedding_coverage': coverage}
"""
ClusteringRetrievalEngine - 聚类抑制检索引擎
"""

import sqlite3
import numpy as np
from typing import List, Dict
from sklearn.cluster import KMeans
from utils.config_loader import ConfigLoader


class ClusteringRetrievalEngine:
    """聚类抑制检索引擎"""

    def __init__(self, conn, ai_caller=None, vector_engine=None, access_tracker=None):
        self.conn = conn
        self.ai_caller = ai_caller
        self.vector_engine = vector_engine
        self.access_tracker = access_tracker
        self.config = ConfigLoader()

        self.base_cluster_multiplier = self.config.get('memory_system.retrieval.clustering.base_cluster_multiplier', 3)
        self.base_retrieval_multiplier = self.config.get('memory_system.retrieval.clustering.base_retrieval_multiplier', 2)
        self.min_cluster_size = self.config.get('memory_system.retrieval.clustering.min_cluster_size', 5)
        self.low_memory_threshold = self.config.get('memory_system.retrieval.clustering.adaptive_thresholds.low_memory', 50)
        self.high_memory_threshold = self.config.get('memory_system.retrieval.clustering.adaptive_thresholds.high_memory', 200)

    def retrieve_episodes_with_suppression(self, user_id: str, query_content: str, target_k: int = 10) -> List[Dict]:
        """聚类抑制检索情景记忆"""
        if not self.ai_caller or not self.vector_engine:
            print("⚠️ AI调用器或向量引擎未配置")
            return []

        try:
            query_embedding = self.ai_caller.generate_embedding(query_content)
            if not query_embedding:
                return []

            params = self._calculate_adaptive_parameters(user_id, target_k)
            cluster_multiplier = params['cluster_multiplier']
            retrieval_multiplier = params['retrieval_multiplier']

            total_retrieval = target_k * retrieval_multiplier * cluster_multiplier
            candidates = self.vector_engine.query_similar_episodes(user_id, query_embedding, limit=int(total_retrieval))

            if len(candidates) < self.min_cluster_size:
                return candidates[:target_k]

            cluster_count = max(int(target_k * retrieval_multiplier), self.min_cluster_size)
            embeddings_array = np.array([c['embedding'] for c in candidates])

            kmeans = KMeans(n_clusters=cluster_count, random_state=42)
            labels = kmeans.fit_predict(embeddings_array)

            representatives = []
            for cluster_id in np.unique(labels):
                cluster_indices = np.where(labels == cluster_id)[0]
                cluster_items = [candidates[i] for i in cluster_indices]

                rep = min(cluster_items, key=lambda x: -x['similarity'])
                rep['cluster_valid_access_count'] = sum(item['valid_access_count'] for item in cluster_items)
                representatives.append(rep)

            final = self._dual_sort_and_dedupe(representatives, target_k)

            if self.access_tracker:
                for result in final:
                    self.access_tracker.record_access(result['id'], 'episodes', user_id)

            return final

        except Exception as e:
            print(f"❌ 聚类检索异常: {e}")
            return self._fallback_sql_retrieval(user_id, target_k)

    def _calculate_adaptive_parameters(self, user_id: str, target_k: int) -> Dict:
        """计算自适应参数"""
        stats = self.vector_engine.get_embedding_statistics(user_id, 'episodes')
        embedded_count = stats['with_embedding']

        if embedded_count < self.low_memory_threshold:
            cluster_multiplier = self.base_cluster_multiplier * 0.5
            retrieval_multiplier = self.base_retrieval_multiplier * 0.6
        elif embedded_count > self.high_memory_threshold:
            cluster_multiplier = self.base_cluster_multiplier * 1.5
            retrieval_multiplier = self.base_retrieval_multiplier * 1.2
        else:
            cluster_multiplier = self.base_cluster_multiplier
            retrieval_multiplier = self.base_retrieval_multiplier

        return {'cluster_multiplier': cluster_multiplier, 'retrieval_multiplier': retrieval_multiplier, 'embedded_count': embedded_count}

    def _dual_sort_and_dedupe(self, representatives: List[Dict], target_k: int) -> List[Dict]:
        """双重排序去重"""
        by_similarity = sorted(representatives, key=lambda x: -x['similarity'])[:target_k]
        by_frequency = sorted(representatives, key=lambda x: -x.get('cluster_valid_access_count', 0))[:target_k]

        seen_ids = set()
        final = []

        for item in by_similarity:
            if item['id'] not in seen_ids:
                final.append(item)
                seen_ids.add(item['id'])

        for item in by_frequency:
            if item['id'] not in seen_ids and len(final) < target_k:
                final.append(item)
                seen_ids.add(item['id'])

        return final[:target_k]

    def _fallback_sql_retrieval(self, user_id: str, target_k: int) -> List[Dict]:
        """Fallback SQL检索"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT id, content, importance_current, valid_access_count
            FROM episodes WHERE user_id = ? ORDER BY importance_current DESC LIMIT ?
        """, [user_id, target_k])

        return [{'id': r[0], 'content': r[1], 'importance_current': r[2], 'valid_access_count': r[3],
                 'similarity': 0.0, 'cluster_valid_access_count': r[3]} for r in cursor.fetchall()]
"""
EmbeddingManager - Embedding生成管理器
负责为记忆生成embedding向量并管理批量补齐
"""

import sqlite3
import numpy as np
import time
from datetime import datetime
from typing import Optional, List, Dict
from utils.config_loader import ConfigLoader


class EmbeddingManager:
    """Embedding生成和补齐管理器"""

    def __init__(self, conn: sqlite3.Connection, ai_caller=None):
        """
        初始化Embedding管理器

        Args:
            conn: SQLite数据库连接
            ai_caller: AI调用器(用于生成embedding)
        """
        self.conn = conn
        self.ai_caller = ai_caller
        self.config = ConfigLoader()

        # 加载配置参数(注意:使用完整路径memory_system.retrieval.*)
        self.batch_size = self.config.get('memory_system.retrieval.embedding.batch_size', 100)
        self.retry_interval = self.config.get('memory_system.retrieval.embedding.retry_interval', 3600)
        self.delay_between_calls = self.config.get('memory_system.retrieval.embedding.delay_between_calls', 0.5)

    def generate_embedding_for_memory(self, memory_id: str, content: str, memory_type: str) -> Optional[List[float]]:
        """
        为单条记忆生成embedding

        Args:
            memory_id: 记忆ID
            content: 记忆内容文本
            memory_type: 记忆类型(episodes/lessons/world_knowledge)

        Returns:
            embedding向量列表,失败返回None
        """
        if not self.ai_caller:
            print("⚠️ AI调用器未配置,无法生成embedding")
            return None

        try:
            # 调用AI工具生成embedding
            embedding = self.ai_caller.generate_embedding(content)

            if embedding:
                # 转换为NumPy float32数组
                embedding_array = np.array(embedding, dtype=np.float32)
                embedding_bytes = embedding_array.tobytes()

                # 更新SQLite
                cursor = self.conn.cursor()
                table_name = memory_type  # episodes/lessons/world_knowledge

                cursor.execute(f"""
                    UPDATE {table_name} SET embedding = ? WHERE id = ?
                """, [embedding_bytes, memory_id])

                self.conn.commit()

                print(f"✅ 记忆 {memory_id} embedding已生成(维度={len(embedding)})")
                return embedding
            else:
                print(f"⚠️ 记忆 {memory_id} embedding生成失败,将在后台补齐")
                return None

        except Exception as e:
            print(f"❌ Embedding生成异常: {e}")
            return None

    def batch_generate_missing_embeddings(self, memory_type: str = 'episodes') -> int:
        """
        批量补齐缺失的embedding

        Args:
            memory_type: 记忆类型

        Returns:
            成功生成的embedding数量
        """
        cursor = self.conn.cursor()

        # 查询embedding缺失的记忆(按importance排序)
        if memory_type == 'episodes':
            cursor.execute("""
                SELECT id, content, importance_current
                FROM episodes
                WHERE embedding IS NULL
                ORDER BY importance_current DESC
                LIMIT ?
            """, [self.batch_size])
        elif memory_type == 'lessons':
            cursor.execute("""
                SELECT id, rule_condition, rule_action, importance
                FROM lessons
                WHERE embedding IS NULL
                ORDER BY importance DESC
                LIMIT ?
            """, [self.batch_size])
        elif memory_type == 'world_knowledge':
            cursor.execute("""
                SELECT id, content, importance
                FROM world_knowledge
                WHERE embedding IS NULL
                ORDER BY importance DESC
                LIMIT ?
            """, [self.batch_size])

        missing_memories = cursor.fetchall()

        if not missing_memories:
            print(f"✅ {memory_type} 无缺失embedding")
            return 0

        print(f"🔄 开始补齐 {len(missing_memories)} 条 {memory_type} embedding...")

        success_count = 0

        for memory in missing_memories:
            memory_id = memory[0]

            # 构建内容文本
            if memory_type == 'episodes':
                content = memory[1]
            elif memory_type == 'lessons':
                content = f"{memory[1]} {memory[2]}"
            else:
                content = memory[1]

            # 生成embedding
            embedding = self.generate_embedding_for_memory(memory_id, content, memory_type)

            if embedding:
                success_count += 1

            # 避免AI频率限制
            time.sleep(self.delay_between_calls)

        print(f"✅ 完成 {success_count}/{len(missing_memories)} 条embedding补齐")

        return success_count

    def start_background_generation(self):
        """启动后台embedding补齐任务"""
        import schedule

        # 启动时立即补齐所有记忆类型
        print("🚀 启动embedding批量补齐...")

        for memory_type in ['episodes', 'lessons', 'world_knowledge']:
            self.batch_generate_missing_embeddings(memory_type)

        # 每小时检查缺失embedding
        schedule.every(self.retry_interval).seconds.do(
            lambda: self.batch_generate_missing_embeddings('episodes')
        )

        print("✅ 后台embedding补齐任务已启动")

    def get_embedding_statistics(self, memory_type: str = 'episodes') -> Dict:
        """
        获取embedding统计信息

        Args:
            memory_type: 记忆类型

        Returns:
            统计信息字典
        """
        cursor = self.conn.cursor()

        # 查询总数和embedding数
        if memory_type == 'episodes':
            cursor.execute("""
                SELECT
                    COUNT(*) as total,
                    COUNT(embedding) as with_embedding,
                    COUNT(*) - COUNT(embedding) as missing
                FROM episodes
            """)
        elif memory_type == 'lessons':
            cursor.execute("""
                SELECT
                    COUNT(*) as total,
                    COUNT(embedding) as with_embedding,
                    COUNT(*) - COUNT(embedding) as missing
                FROM lessons
            """)
        else:
            cursor.execute("""
                SELECT
                    COUNT(*) as total,
                    COUNT(embedding) as with_embedding,
                    COUNT(*) - COUNT(embedding) as missing
                FROM world_knowledge
            """)

        result = cursor.fetchone()

        total = result[0]
        with_embedding = result[1]
        missing = result[2]

        coverage = with_embedding / total if total > 0 else 0.0

        return {
            'total': total,
            'with_embedding': with_embedding,
            'missing': missing,
            'embedding_coverage': coverage
        }
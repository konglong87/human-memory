"""
记忆清理引擎
实现自动筛选淘汰过期记忆的机制（适者生存）
"""

import sqlite3
from datetime import datetime
from typing import List, Dict
from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate


class MemoryCleanupEngine:
    """
    记忆清理引擎：筛选淘汰过期记忆

    核心机制：
    1. 计算每条记忆的衰减强度
    2. 低于阈值 → 篮选淘汰
    3. 高于阈值 → 保留存活
    """

    def __init__(self, storage_connection):
        """
        初始化清理引擎

        Args:
            storage_connection: 数据库连接对象（sqlite3.Connection）
        """
        self.storage = storage_connection
        self.running = False

    def cleanup_memory_type(self, table_name: str,
                            cooling_rate: MemoryCoolingRate,
                            threshold: float,
                            extra_filter: str = "") -> List[str]:
        """
        清理指定类型的记忆

        Args:
            table_name: 表名（episodes, lessons, world_knowledge）
            cooling_rate: 冷却速率枚举
            threshold: 清理阈值
            extra_filter: 额外过滤条件（SQL WHERE子句）

        Returns:
            删除的记忆ID列表
        """
        try:
            cursor = self.storage.cursor()

            # 1. 查询所有候选记忆
            query = f"""
            SELECT id, importance_current, last_access_time, valid_access_count
            FROM {table_name}
            WHERE 1=1 {extra_filter}
            """

            cursor.execute(query)
            candidates = cursor.fetchall()

            if not candidates:
                return []

            # 2. 计算衰减强度并筛选
            ids_to_delete = []

            for record in candidates:
                record_dict = {
                    'id': record[0],
                    'importance_current': record[1],
                    'last_access_time': record[2],
                    'valid_access_count': record[3]
                }

                # 计算衰减后的强度
                decayed_strength = self._calculate_decayed_strength(record_dict, cooling_rate)

                # 篮选机制：低于阈值 → 淘汰
                if decayed_strength < threshold:
                    ids_to_delete.append(record[0])

            # 3. 执行删除
            if ids_to_delete:
                delete_query = f"""
                DELETE FROM {table_name}
                WHERE id IN ({','.join(['?' for _ in ids_to_delete])})
                """

                cursor.execute(delete_query, ids_to_delete)
                self.storage.commit()

                print(f"清理完成: {table_name} 删除 {len(ids_to_delete)} 条记忆")

            return ids_to_delete

        except Exception as e:
            print(f"清理失败: {e}")
            return []

    def cleanup_short_term_memories(self) -> List[str]:
        """
        清理短期记忆（阈值=0.582）
        短期记忆不在SQLite数据库中，由ChromaDB管理（预留接口）
        """
        # 短期记忆在ChromaDB中，此方法预留扩展
        print("短期记忆清理预留接口（ChromaDB管理）")
        return []

    def cleanup_episodic_memories(self) -> List[str]:
        """
        清理情景记忆（阈值=0.442）
        """
        threshold = MemoryCoolingRate.EPISODIC.value[0]
        return self.cleanup_memory_type(
            'episodes',
            MemoryCoolingRate.EPISODIC,
            threshold
        )

    def cleanup_long_term_memories(self) -> List[str]:
        """
        清理长期记忆（阈值=0.337）
        """
        threshold = MemoryCoolingRate.LONG_TERM.value[0]
        return self.cleanup_memory_type(
            'episodes',
            MemoryCoolingRate.LONG_TERM,
            threshold,
            extra_filter=" AND cooling_rate_type = 'LONG_TERM'"
        )

    def cleanup_lesson_memories(self) -> List[str]:
        """
        清理教训记忆（阈值=0.211，几乎不清理）
        只清理 permanent = 0 的教训
        """
        threshold = MemoryCoolingRate.LESSON.value[0]
        return self.cleanup_memory_type(
            'lessons',
            MemoryCoolingRate.LESSON,
            threshold,
            extra_filter=" AND permanent = 0"
        )

    def cleanup_world_knowledge(self) -> List[str]:
        """
        清理世界知识（阈值=0.337）
        """
        threshold = MemoryCoolingRate.LONG_TERM.value[0]
        return self.cleanup_memory_type(
            'world_knowledge',
            MemoryCoolingRate.LONG_TERM,
            threshold
        )

    def _calculate_decayed_strength(self, record: Dict,
                                    cooling_rate: MemoryCoolingRate) -> float:
        """
        计算衰减后的强度

        Args:
            record: 记忆记录字典
            cooling_rate: 冷却速率枚举

        Returns:
            衰减后的强度
        """
        initial_strength = record.get('importance_current', 1.0)
        last_access = record.get('last_access_time')

        if not last_access:
            return initial_strength

        # 计算时间差（秒）
        elapsed_seconds = NewtonCoolingEngine.calculate_elapsed_seconds(
            last_access, datetime.now()
        )

        # 牛顿冷却计算
        return NewtonCoolingEngine.decay_strength(
            initial_strength, elapsed_seconds, cooling_rate
        )

    def get_cleanup_statistics(self, table_name: str) -> Dict:
        """
        获取清理统计信息

        Args:
            table_name: 表名

        Returns:
            统计信息字典
        """
        try:
            cursor = self.storage.cursor()

            # 统计总记录数
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            total_count = cursor.fetchone()[0]

            # 统计按冷却速率类型的记录数
            cursor.execute(f"""
                SELECT cooling_rate_type, COUNT(*) as count
                FROM {table_name}
                GROUP BY cooling_rate_type
            """)

            type_counts = {row[0]: row[1] for row in cursor.fetchall()}

            return {
                'total_count': total_count,
                'type_counts': type_counts
            }

        except Exception as e:
            print(f"获取统计失败: {e}")
            return {'total_count': 0, 'type_counts': {}}
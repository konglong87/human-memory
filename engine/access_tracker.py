"""
记忆访问追踪器
实现用进废退强化机制（适者生存）
"""

import sqlite3
from datetime import datetime
from typing import Dict, Optional
from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate


class MemoryAccessTracker:
    """
    记忆访问追踪器：用进废退强化机制

    核心机制：
    1. 每次访问 → 记录访问并强化记忆
    2. 计算衰减后的有效访问次数
    3. 新次数 = 衰减值 + 1（用进强化）
    """

    def __init__(self, storage_connection):
        """
        初始化访问追踪器

        Args:
            storage_connection: 数据库连接对象（sqlite3.Connection）
        """
        self.storage = storage_connection

    def record_access(self, memory_id: str, memory_type: str, user_id: str) -> bool:
        """
        记录记忆访问（用进强化）

        Args:
            memory_id: 记忆ID
            memory_type: 记忆类型（'episodes', 'lessons', 'world_knowledge', 'short_term')
            user_id: 用户ID（用于权限验证）

        Returns:
            是否成功记录访问
        """
        try:
            # 1. 获取现有记忆
            memory = self._get_memory(memory_id, memory_type)

            if not memory:
                print(f"记忆不存在: {memory_id}")
                return False

            # 2. 权限验证（Week 7-8实现多租户隔离）
            if not self._validate_user_access(memory.get('user_id', 'default_user'), user_id):
                print(f"用户 {user_id} 无权访问记忆 {memory_id}")
                return False

            # 3. 计算衰减后的有效访问次数
            cooling_rate = self._get_cooling_rate(memory_type)
            decayed_valid_count = self._calculate_decayed_count(memory, cooling_rate)

            # 4. 用进强化：有效访问次数 + 1
            new_valid_count = decayed_valid_count + 1.0

            # 5. 更新记忆
            update_data = {
                'valid_access_count': new_valid_count,
                'last_access_time': datetime.now().isoformat(),
                'trigger_count': memory.get('trigger_count', 0) + 1
            }

            self._update_memory(memory_id, memory_type, update_data)

            print(f"用进强化: 记忆ID={memory_id}, "
                  f"衰减值={decayed_valid_count:.3f} → 新值={new_valid_count:.3f}")

            return True

        except Exception as e:
            print(f"记录访问失败: {e}")
            return False

    def _get_memory(self, memory_id: str, memory_type: str) -> Optional[Dict]:
        """
        从指定表获取记忆数据

        Args:
            memory_id: 记忆ID
            memory_type: 表名

        Returns:
            记忆数据字典，不存在返回None
        """
        try:
            cursor = self.storage.cursor()

            # 根据不同表查询不同字段 - Week 7-8: 添加user_id字段
            if memory_type == 'episodes':
                query = """
                SELECT id, user_id, importance_current, cooling_rate_type,
                       valid_access_count, last_access_time, trigger_count
                FROM episodes WHERE id = ?
                """

            elif memory_type == 'lessons':
                query = """
                SELECT id, user_id, importance, cooling_rate_type,
                       valid_access_count, last_access_time, trigger_count
                FROM lessons WHERE id = ?
                """

            elif memory_type == 'world_knowledge':
                query = """
                SELECT id, user_id, importance, cooling_rate_type,
                       valid_access_count, last_access_time, trigger_count
                FROM world_knowledge WHERE id = ?
                """

            else:
                # short_term或其他类型，暂不支持
                print(f"不支持的记忆类型: {memory_type}")
                return None

            cursor.execute(query, [memory_id])
            result = cursor.fetchone()

            if not result:
                return None

            # 转换为字典 - Week 7-8: 添加user_id字段
            memory_dict = {
                'id': result[0],
                'user_id': result[1],
                'importance_current': result[2],
                'cooling_rate_type': result[3],
                'valid_access_count': result[4],
                'last_access_time': result[5],
                'trigger_count': result[6]
            }

            return memory_dict

        except Exception as e:
            print(f"获取记忆失败: {e}")
            return None

    def _update_memory(self, memory_id: str, memory_type: str, update_data: Dict):
        """
        更新记忆数据

        Args:
            memory_id: 记忆ID
            memory_type: 表名
            update_data: 更新数据字典
        """
        try:
            cursor = self.storage.cursor()

            if memory_type == 'episodes':
                query = """
                UPDATE episodes
                SET valid_access_count = ?,
                    last_access_time = ?,
                    trigger_count = ?,
                    updated_at = datetime('now')
                WHERE id = ?
                """

                params = [
                    update_data['valid_access_count'],
                    update_data['last_access_time'],
                    update_data['trigger_count'],
                    memory_id
                ]

            elif memory_type == 'lessons':
                query = """
                UPDATE lessons
                SET valid_access_count = ?,
                    last_access_time = ?,
                    trigger_count = ?,
                    updated_at = datetime('now')
                WHERE id = ?
                """

                params = [
                    update_data['valid_access_count'],
                    update_data['last_access_time'],
                    update_data['trigger_count'],
                    memory_id
                ]

            elif memory_type == 'world_knowledge':
                query = """
                UPDATE world_knowledge
                SET valid_access_count = ?,
                    last_access_time = ?,
                    updated_at = datetime('now')
                WHERE id = ?
                """

                params = [
                    update_data['valid_access_count'],
                    update_data['last_access_time'],
                    memory_id
                ]

            else:
                print(f"不支持的记忆类型: {memory_type}")
                return

            cursor.execute(query, params)
            self.storage.commit()

        except Exception as e:
            print(f"更新记忆失败: {e}")

    def _calculate_decayed_count(self, memory: Dict, cooling_rate: MemoryCoolingRate) -> float:
        """
        计算衰减后的有效访问次数

        Args:
            memory: 记忆数据字典
            cooling_rate: 冷却速率枚举

        Returns:
            衰减后的有效访问次数
        """
        initial_count = memory.get('valid_access_count', 1.0)
        last_access = memory.get('last_access_time')

        if not last_access:
            return initial_count

        # 计算时间差（秒）
        elapsed_seconds = NewtonCoolingEngine.calculate_elapsed_seconds(
            last_access, datetime.now()
        )

        # 牛顿冷却计算
        return NewtonCoolingEngine.decay_strength(
            initial_count, elapsed_seconds, cooling_rate
        )

    def _get_cooling_rate(self, memory_type: str) -> MemoryCoolingRate:
        """
        根据记忆类型获取冷却速率

        Args:
            memory_type: 记忆类型

        Returns:
            冷却速率枚举
        """
        rate_mapping = {
            'episodes': MemoryCoolingRate.EPISODIC,
            'lessons': MemoryCoolingRate.LESSON,
            'world_knowledge': MemoryCoolingRate.LONG_TERM,
            'short_term': MemoryCoolingRate.SHORT_TERM
        }

        return rate_mapping.get(memory_type, MemoryCoolingRate.EPISODIC)

    def _validate_user_access(self, record_user_id: str, requesting_user_id: str) -> bool:
        """
        验证用户访问权限

        Args:
            record_user_id: 记录所属用户ID
            requesting_user_id: 请求访问的用户ID

        Returns:
            是否有权限访问
        """
        # 用户ID标准化（去除空格）
        rid = record_user_id.strip() if isinstance(record_user_id, str) else record_user_id
        qid = requesting_user_id.strip() if isinstance(requesting_user_id, str) else requesting_user_id

        # 跨用户访问拒绝
        if rid != qid:
            print(f"⚠️ 用户 {requesting_user_id} 尝试访问用户 {record_user_id} 的记忆，拒绝访问")
            return False

        return True
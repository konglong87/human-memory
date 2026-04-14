"""
SQLite存储实现
实现基于SQLite的存储层
"""

import sqlite3
import json
import os
from datetime import datetime
from typing import List, Dict, Optional

# 避免相对导入问题
try:
    from .storage import Storage
    from ..exceptions import DatabaseError, StorageError
except ImportError:
    # 如果相对导入失败，直接定义异常
    class Storage(Exception):
        pass

    class DatabaseError(Exception):
        pass

    class StorageError(Exception):
        pass


class SQLiteStorage(Storage):
    """SQLite存储实现"""

    def __init__(self, db_path: str = None):
        """
        初始化SQLite存储

        Args:
            db_path: 数据库文件路径，默认为 memory-data/memory.db
        """
        if db_path is None:
            # 查找项目根目录
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(current_dir)  # 只去掉一层目录(engine -> human-memory)
            db_path = os.path.join(project_root, 'memory-data', 'memory.db')

        self.db_path = db_path
        self.conn = None
        self.embedding_manager = None  # Week 9-12: Embedding管理器（将在外部设置）
        self._connect()

    def _connect(self):
        """连接数据库"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row  # 返回字典格式
            print(f"✅ 数据库连接成功: {self.db_path}")
        except sqlite3.Error as e:
            raise DatabaseError(f"数据库连接失败: {e}")

    def _ensure_connection(self):
        """确保数据库连接"""
        if self.conn is None:
            self._connect()

    # ===== 情节记忆 =====
    def save_episode(self, episode: Dict) -> str:
        """
        保存情节记忆

        Args:
            episode: 情节记忆数据

        Returns:
            保存的情节ID
        """
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            # 生成ID
            episode_id = episode.get('id') or f"ep-{datetime.now().strftime('%Y%m%d%H%M%S')}"

            # 准备数据
            now = datetime.now().isoformat()
            importance = episode.get('importance', {})

            cursor.execute("""
                INSERT OR REPLACE INTO episodes (
                    id, user_id, timestamp, location, weather, persons, event, cause, content,
                    importance_initial, importance_current, importance_nature,
                    impact_intensity, impact_duration, impact_danger, impact_scarcity,
                    clarity, last_trigger_time, trigger_count, manual_override,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                episode_id,
                episode.get('user_id', 'default_user'),  # Week 7-8: 多租户支持
                episode.get('timestamp', now[:10]),
                episode.get('location'),
                episode.get('weather'),
                json.dumps(episode.get('persons', []), ensure_ascii=False) if episode.get('persons') else None,
                episode.get('event'),
                episode.get('cause'),
                episode.get('content'),
                importance.get('initial') if isinstance(importance, dict) else importance,
                importance.get('current') if isinstance(importance, dict) else importance,
                importance.get('nature', 'negative') if isinstance(importance, dict) else 'negative',
                episode.get('impact', {}).get('intensity'),
                episode.get('impact', {}).get('duration'),
                episode.get('impact', {}).get('danger'),
                episode.get('impact', {}).get('scarcity'),
                importance.get('clarity', 1.0) if isinstance(importance, dict) else 1.0,
                importance.get('last_trigger', now) if isinstance(importance, dict) else now,
                importance.get('trigger_count', 0) if isinstance(importance, dict) else 0,
                json.dumps(importance.get('manual_override'), ensure_ascii=False) if isinstance(importance, dict) and importance.get('manual_override') else None,
                now,
                now
            ))

            self.conn.commit()
            print(f"✅ 情节记忆已保存: {episode_id}")

            # Week 9-12新增：尝试生成embedding
            if self.embedding_manager and episode.get('content'):
                try:
                    embedding = self.embedding_manager.generate_embedding_for_memory(
                        episode_id, episode.get('content'), 'episodes'
                    )
                    if embedding:
                        print("✅ Embedding已生成")
                    else:
                        print("⚠️ Embedding将在后台补齐")
                except Exception as e:
                    print(f"⚠️ Embedding生成失败: {e}")

            return episode_id

        except sqlite3.Error as e:
            self.conn.rollback()
            raise StorageError(f"保存情节记忆失败: {e}")

    def get_episode(self, episode_id: str) -> Optional[Dict]:
        """获取情节记忆"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            cursor.execute("SELECT * FROM episodes WHERE id = ?", (episode_id,))
            row = cursor.fetchone()

            if row:
                return self._row_to_episode(row)
            return None

        except sqlite3.Error as e:
            raise DatabaseError(f"获取情节记忆失败: {e}")

    def query_episodes(self, filters: Dict = None,
                      order_by: str = 'timestamp',
                      limit: int = 100) -> List[Dict]:
        """查询情节记忆"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            # 构建查询
            sql = "SELECT * FROM episodes"
            params = []

            if filters:
                conditions = []
                if 'importance_min' in filters:
                    conditions.append("ABS(importance_current) >= ?")
                    params.append(filters['importance_min'])

                if 'importance_max' in filters:
                    conditions.append("ABS(importance_current) <= ?")
                    params.append(filters['importance_max'])

                if 'location' in filters:
                    conditions.append("location LIKE ?")
                    params.append(f"%{filters['location']}%")

                if 'weather' in filters:
                    conditions.append("weather = ?")
                    params.append(filters['weather'])

                if 'timestamp_start' in filters:
                    conditions.append("timestamp >= ?")
                    params.append(filters['timestamp_start'])

                if 'timestamp_end' in filters:
                    conditions.append("timestamp <= ?")
                    params.append(filters['timestamp_end'])

                if conditions:
                    sql += " WHERE " + " AND ".join(conditions)

            # 排序
            if order_by == 'importance':
                sql += " ORDER BY ABS(importance_current) DESC"
            elif order_by == 'timestamp':
                sql += " ORDER BY timestamp DESC"
            else:
                sql += f" ORDER BY {order_by}"

            # 限制
            sql += f" LIMIT {limit}"

            cursor.execute(sql, params)
            rows = cursor.fetchall()

            return [self._row_to_episode(row) for row in rows]

        except sqlite3.Error as e:
            raise DatabaseError(f"查询情节记忆失败: {e}")

    def update_episode(self, episode_id: str, updates: Dict) -> bool:
        """更新情节记忆"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            # 构建更新语句
            set_clauses = []
            params = []

            for key, value in updates.items():
                if key in ['importance_initial', 'importance_current', 'importance_nature',
                          'impact_intensity', 'impact_duration', 'impact_danger', 'impact_scarcity',
                          'clarity', 'trigger_count', 'last_trigger_time']:
                    set_clauses.append(f"{key} = ?")
                    params.append(value)

            if not set_clauses:
                return False

            params.append(episode_id)
            sql = f"UPDATE episodes SET {', '.join(set_clauses)}, updated_at = ? WHERE id = ?"
            params.insert(-1, datetime.now().isoformat())

            cursor.execute(sql, params)
            self.conn.commit()

            return cursor.rowcount > 0

        except sqlite3.Error as e:
            self.conn.rollback()
            raise StorageError(f"更新情节记忆失败: {e}")

    def _row_to_episode(self, row) -> Dict:
        """将数据库行转换为情节记忆字典"""
        return {
            'id': row['id'],
            'timestamp': row['timestamp'],
            'location': row['location'],
            'weather': row['weather'],
            'persons': json.loads(row['persons']) if row['persons'] else [],
            'event': row['event'],
            'cause': row['cause'],
            'content': row['content'],
            'importance': {
                'initial': row['importance_initial'],
                'current': row['importance_current'],
                'nature': row['importance_nature'],
                'last_trigger': row['last_trigger_time'],
                'trigger_count': row['trigger_count'],
                'manual_override': json.loads(row['manual_override']) if row['manual_override'] else None
            },
            'impact': {
                'intensity': row['impact_intensity'],
                'duration': row['impact_duration'],
                'danger': row['impact_danger'],
                'scarcity': row['impact_scarcity']
            },
            'clarity': row['clarity'],
            'created_at': row['created_at'],
            'updated_at': row['updated_at']
        }

    # ===== 经验教训 =====
    def save_lesson(self, lesson: Dict) -> str:
        """保存经验教训"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            # 生成ID
            lesson_id = lesson.get('id') or f"lesson-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            now = datetime.now().isoformat()

            cursor.execute("""
                INSERT OR REPLACE INTO lessons (
                    id, user_id, source_episode_id, rule_condition, rule_action,
                    importance, trigger_count, last_trigger_time, permanent,
                    created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                lesson_id,
                lesson.get('user_id', 'default_user'),  # Week 7-8: 多租户支持
                lesson.get('source_episode_id'),
                json.dumps(lesson.get('rule_condition', {}), ensure_ascii=False),
                lesson.get('rule_action'),
                lesson.get('importance', 5.0),
                lesson.get('trigger_count', 0),
                lesson.get('last_trigger_time', now),
                lesson.get('permanent', True),
                now
            ))

            self.conn.commit()
            print(f"✅ 经验教训已保存: {lesson_id}")

            # Week 9-12新增：尝试生成embedding
            if self.embedding_manager:
                try:
                    content = f"{lesson.get('rule_condition', {})} {lesson.get('rule_action', '')}"
                    embedding = self.embedding_manager.generate_embedding_for_memory(
                        lesson_id, content, 'lessons'
                    )
                    if embedding:
                        print("✅ Embedding已生成")
                    else:
                        print("⚠️ Embedding将在后台补齐")
                except Exception as e:
                    print(f"⚠️ Embedding生成失败: {e}")

            return lesson_id

        except sqlite3.Error as e:
            self.conn.rollback()
            raise StorageError(f"保存经验教训失败: {e}")

    def get_lesson(self, lesson_id: str) -> Optional[Dict]:
        """获取经验教训"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            cursor.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,))
            row = cursor.fetchone()

            if row:
                return self._row_to_lesson(row)
            return None

        except sqlite3.Error as e:
            raise DatabaseError(f"获取经验教训失败: {e}")

    def query_lessons(self, filters: Dict = None) -> List[Dict]:
        """查询经验教训"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            sql = "SELECT * FROM lessons"
            params = []

            if filters:
                conditions = []
                if 'importance_min' in filters:
                    conditions.append("ABS(importance) >= ?")
                    params.append(filters['importance_min'])

                if 'source_episode_id' in filters:
                    conditions.append("source_episode_id = ?")
                    params.append(filters['source_episode_id'])

                if conditions:
                    sql += " WHERE " + " AND ".join(conditions)

            sql += " ORDER BY ABS(importance) DESC"

            cursor.execute(sql, params)
            rows = cursor.fetchall()

            return [self._row_to_lesson(row) for row in rows]

        except sqlite3.Error as e:
            raise DatabaseError(f"查询经验教训失败: {e}")

    def match_lessons(self, context: Dict) -> List[Dict]:
        """匹配教训规则"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            # 获取所有教训
            cursor.execute("SELECT * FROM lessons WHERE permanent = 1")
            all_lessons = cursor.fetchall()

            matched = []
            for lesson_row in all_lessons:
                lesson_dict = self._row_to_lesson(lesson_row)
                condition = lesson_dict.get('rule_condition', {})

                # 计算匹配度
                if not condition:
                    continue

                match_score = 0
                total_fields = len(condition)

                for key, value in condition.items():
                    if key in context and context[key] == value:
                        match_score += 1

                if match_score > 0:
                    lesson_dict['match_score'] = match_score / total_fields
                    matched.append(lesson_dict)

            # 按匹配度和重要性排序
            matched.sort(key=lambda x: (x['match_score'], abs(x['importance'])), reverse=True)

            return matched

        except sqlite3.Error as e:
            raise DatabaseError(f"匹配教训规则失败: {e}")

    def _row_to_lesson(self, row) -> Dict:
        """将数据库行转换为教训字典"""
        return {
            'id': row['id'],
            'source_episode_id': row['source_episode_id'],
            'rule_condition': json.loads(row['rule_condition']) if row['rule_condition'] else {},
            'rule_action': row['rule_action'],
            'importance': row['importance'],
            'trigger_count': row['trigger_count'],
            'last_trigger_time': row['last_trigger_time'],
            'permanent': bool(row['permanent']),
            'created_at': row['created_at']
        }

    # ===== 世界知识 =====
    def save_world_knowledge(self, knowledge: Dict) -> str:
        """保存世界知识"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            knowledge_id = knowledge.get('id') or f"wk-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            now = datetime.now().isoformat()

            cursor.execute("""
                INSERT OR REPLACE INTO world_knowledge (
                    id, user_id, category, industry, title, content, keywords,
                    importance, danger_level, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                knowledge_id,
                knowledge.get('user_id', 'default_user'),  # Week 7-8: 多租户支持
                knowledge.get('category'),
                knowledge.get('industry'),
                knowledge.get('title'),
                knowledge.get('content'),
                json.dumps(knowledge.get('keywords', []), ensure_ascii=False) if knowledge.get('keywords') else None,
                knowledge.get('importance', 5.0),
                knowledge.get('danger_level'),
                now
            ))

            self.conn.commit()
            print(f"✅ 世界知识已保存: {knowledge_id}")

            # Week 9-12新增：尝试生成embedding
            if self.embedding_manager and knowledge.get('content'):
                try:
                    embedding = self.embedding_manager.generate_embedding_for_memory(
                        knowledge_id, knowledge.get('content'), 'world_knowledge'
                    )
                    if embedding:
                        print("✅ Embedding已生成")
                    else:
                        print("⚠️ Embedding将在后台补齐")
                except Exception as e:
                    print(f"⚠️ Embedding生成失败: {e}")

            return knowledge_id

        except sqlite3.Error as e:
            self.conn.rollback()
            raise StorageError(f"保存世界知识失败: {e}")

    def query_world_knowledge(self, category: str = None,
                             keywords: List[str] = None) -> List[Dict]:
        """查询世界知识"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            sql = "SELECT * FROM world_knowledge"
            params = []
            conditions = []

            if category:
                conditions.append("category = ?")
                params.append(category)

            if keywords:
                # 关键词匹配（使用LIKE）
                keyword_conditions = []
                for keyword in keywords:
                    keyword_conditions.append("keywords LIKE ?")
                    params.append(f"%{keyword}%")
                conditions.append(f"({' OR '.join(keyword_conditions)})")

            if conditions:
                sql += " WHERE " + " AND ".join(conditions)

            sql += " ORDER BY importance DESC"

            cursor.execute(sql, params)
            rows = cursor.fetchall()

            return [self._row_to_knowledge(row) for row in rows]

        except sqlite3.Error as e:
            raise DatabaseError(f"查询世界知识失败: {e}")

    def _row_to_knowledge(self, row) -> Dict:
        """将数据库行转换为世界知识字典"""
        return {
            'id': row['id'],
            'category': row['category'],
            'industry': row['industry'],
            'title': row['title'],
            'content': row['content'],
            'keywords': json.loads(row['keywords']) if row['keywords'] else [],
            'importance': row['importance'],
            'danger_level': row['danger_level'],
            'created_at': row['created_at']
        }

    # ===== 标签索引 =====
    def add_tag(self, tag: str, entity_id: str = None,
               episode_id: str = None, lesson_id: str = None) -> bool:
        """添加标签索引"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            cursor.execute("""
                INSERT INTO tag_index (tag, entity_id, episode_id, lesson_id)
                VALUES (?, ?, ?, ?)
            """, (tag, entity_id, episode_id, lesson_id))

            self.conn.commit()
            return True

        except sqlite3.Error as e:
            self.conn.rollback()
            print(f"⚠️  添加标签失败: {e}")
            return False

    def query_by_tag(self, tag: str) -> List[Dict]:
        """通过标签查询"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            cursor.execute("""
                SELECT tag, entity_id, episode_id, lesson_id
                FROM tag_index
                WHERE tag = ?
            """, (tag,))

            rows = cursor.fetchall()

            results = []
            for row in rows:
                result = {'tag': row[0]}
                if row[1]:
                    result['entity_id'] = row[1]
                if row[2]:
                    result['episode_id'] = row[2]
                if row[3]:
                    result['lesson_id'] = row[3]
                results.append(result)

            return results

        except sqlite3.Error as e:
            raise DatabaseError(f"通过标签查询失败: {e}")

    # ===== 修改历史 =====
    def record_modification(self, modification: Dict) -> bool:
        """记录修改历史"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            mod_id = f"mod-{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
            now = datetime.now().isoformat()

            cursor.execute("""
                INSERT INTO modification_history (
                    id, timestamp, memory_type, memory_id, action,
                    before_value, after_value, user_note, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                mod_id,
                modification.get('timestamp', now),
                modification.get('memory_type'),
                modification.get('memory_id'),
                modification.get('action'),
                json.dumps(modification.get('before_value'), ensure_ascii=False) if modification.get('before_value') else None,
                json.dumps(modification.get('after_value'), ensure_ascii=False) if modification.get('after_value') else None,
                modification.get('user_note'),
                now
            ))

            self.conn.commit()
            return True

        except sqlite3.Error as e:
            self.conn.rollback()
            print(f"⚠️  记录修改历史失败: {e}")
            return False

    def get_modification_history(self, memory_id: str) -> List[Dict]:
        """获取修改历史"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            cursor.execute("""
                SELECT * FROM modification_history
                WHERE memory_id = ?
                ORDER BY timestamp DESC
            """, (memory_id,))

            rows = cursor.fetchall()

            results = []
            for row in rows:
                results.append({
                    'id': row[0],
                    'timestamp': row[1],
                    'memory_type': row[2],
                    'memory_id': row[3],
                    'action': row[4],
                    'before_value': json.loads(row[5]) if row[5] else None,
                    'after_value': json.loads(row[6]) if row[6] else None,
                    'user_note': row[7],
                    'created_at': row[8]
                })

            return results

        except sqlite3.Error as e:
            raise DatabaseError(f"获取修改历史失败: {e}")

    # ===== 统计信息 =====
    def get_statistics(self) -> Dict:
        """获取记忆系统统计信息"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            # 统计各表记录数
            cursor.execute("SELECT COUNT(*) FROM episodes")
            episode_count = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM lessons")
            lesson_count = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM world_knowledge")
            knowledge_count = cursor.fetchone()[0]

            return {
                'episodes': episode_count,
                'lessons': lesson_count,
                'world_knowledge': knowledge_count,
                'total': episode_count + lesson_count + knowledge_count
            }

        except sqlite3.Error as e:
            raise DatabaseError(f"获取统计信息失败: {e}")

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            self.conn = None
            print("✅ 数据库连接已关闭")

    def __del__(self):
        """析构函数"""
        self.close()
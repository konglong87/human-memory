"""
SQLite图引擎实现
基于SQLite邻接表实现图操作
"""

import sqlite3
import json
import os
from datetime import datetime
from typing import List, Dict, Optional, Any

# 避免相对导入问题
try:
    from .graph_engine import GraphEngine
    from ..exceptions import DatabaseError, GraphTraversalError
except ImportError:
    # 如果相对导入失败，定义基类和异常
    from abc import ABC, abstractmethod

    class GraphEngine(ABC):
        @abstractmethod
        def add_entity(self, entity_id: str, entity_type: str, name: str, properties: Dict = None) -> bool:
            pass

    class DatabaseError(Exception):
        pass

    class GraphTraversalError(Exception):
        pass


class SQLiteGraphEngine(GraphEngine):
    """SQLite邻接表实现图引擎"""

    def __init__(self, db_path: str = None):
        """
        初始化图引擎

        Args:
            db_path: 数据库文件路径，默认为 memory-data/memory.db
        """
        if db_path is None:
            # 查找项目根目录
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
            db_path = os.path.join(project_root, 'memory-data', 'memory.db')

        self.db_path = db_path
        self.conn = None
        self._connect()

    def _connect(self):
        """连接数据库"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row
            print(f"✅ 图引擎数据库连接成功: {self.db_path}")
        except sqlite3.Error as e:
            raise DatabaseError(f"图引擎数据库连接失败: {e}")

    def _ensure_connection(self):
        """确保数据库连接"""
        if self.conn is None:
            self._connect()

    def add_entity(self, entity_id: str, entity_type: str,
                   name: str, properties: Dict = None) -> bool:
        """添加实体节点"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            now = datetime.now().isoformat()

            cursor.execute("""
                INSERT OR REPLACE INTO entities (
                    id, type, name, properties, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (
                entity_id,
                entity_type,
                name,
                json.dumps(properties, ensure_ascii=False) if properties else None,
                now,
                now
            ))

            self.conn.commit()
            print(f"✅ 实体已添加: {entity_id} ({entity_type}: {name})")
            return True

        except sqlite3.Error as e:
            self.conn.rollback()
            raise DatabaseError(f"添加实体失败: {e}")

    def add_relation(self, from_id: str, relation_type: str,
                    to_id: str = None, to_value: Any = None,
                    properties: Dict = None) -> bool:
        """添加关系边"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            relation_id = f"rel-{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
            now = datetime.now().isoformat()

            cursor.execute("""
                INSERT INTO relations (
                    id, from_entity_id, relation_type, to_entity_id,
                    to_value, properties, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                relation_id,
                from_id,
                relation_type,
                to_id,
                str(to_value) if to_value is not None else None,
                json.dumps(properties, ensure_ascii=False) if properties else None,
                now
            ))

            self.conn.commit()
            print(f"✅ 关系已添加: {from_id} --[{relation_type}]--> {to_id or to_value}")
            return True

        except sqlite3.Error as e:
            self.conn.rollback()
            raise DatabaseError(f"添加关系失败: {e}")

    def get_entity(self, entity_id: str) -> Optional[Dict]:
        """获取实体"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            cursor.execute("SELECT * FROM entities WHERE id = ?", (entity_id,))
            row = cursor.fetchone()

            if row:
                return {
                    'id': row['id'],
                    'type': row['type'],
                    'name': row['name'],
                    'tags': json.loads(row['tags']) if row['tags'] else [],
                    'properties': json.loads(row['properties']) if row['properties'] else {},
                    'importance': row['importance'],
                    'created_at': row['created_at'],
                    'updated_at': row['updated_at']
                }
            return None

        except sqlite3.Error as e:
            raise DatabaseError(f"获取实体失败: {e}")

    def get_relations(self, entity_id: str, direction: str = 'both') -> List[Dict]:
        """获取实体的所有关系"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            relations = []

            if direction in ['out', 'both']:
                # 出边
                cursor.execute("""
                    SELECT * FROM relations WHERE from_entity_id = ?
                """, (entity_id,))

                for row in cursor.fetchall():
                    relations.append({
                        'id': row['id'],
                        'from_id': row['from_entity_id'],
                        'relation_type': row['relation_type'],
                        'to_id': row['to_entity_id'],
                        'to_value': row['to_value'],
                        'direction': 'out'
                    })

            if direction in ['in', 'both']:
                # 入边
                cursor.execute("""
                    SELECT * FROM relations WHERE to_entity_id = ?
                """, (entity_id,))

                for row in cursor.fetchall():
                    relations.append({
                        'id': row['id'],
                        'from_id': row['from_entity_id'],
                        'relation_type': row['relation_type'],
                        'to_id': row['to_entity_id'],
                        'to_value': row['to_value'],
                        'direction': 'in'
                    })

            return relations

        except sqlite3.Error as e:
            raise DatabaseError(f"获取关系失败: {e}")

    def find_related_entities(self, entity_id: str,
                             max_depth: int = 2,
                             relation_types: List[str] = None) -> List[Dict]:
        """
        查找关联实体（递归CTE图遍历）

        使用BFS遍历图，找出所有关联实体
        """
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            # 构建关系类型过滤条件
            relation_filter = ""
            params = [entity_id, max_depth]

            if relation_types:
                placeholders = ','.join(['?' for _ in relation_types])
                relation_filter = f"AND relation_type IN ({placeholders})"
                params.extend(relation_types)

            # 递归CTE查询
            query = f"""
            WITH RECURSIVE related_entities(entity_id, depth, path, relation_chain) AS (
                -- 起始节点
                SELECT ?, 0, ?, ''

                UNION

                -- 递归查找关联节点
                SELECT
                    CASE
                        WHEN r.from_entity_id = re.entity_id THEN r.to_entity_id
                        ELSE r.from_entity_id
                    END,
                    re.depth + 1,
                    re.path || ' -> ' ||
                    CASE
                        WHEN r.from_entity_id = re.entity_id THEN r.to_entity_id
                        ELSE r.from_entity_id
                    END,
                    re.relation_chain ||
                    CASE
                        WHEN re.relation_chain = '' THEN ''
                        ELSE ' -> '
                    END ||
                    r.relation_type
                FROM related_entities re
                JOIN relations r ON (
                    r.from_entity_id = re.entity_id
                    OR r.to_entity_id = re.entity_id
                )
                WHERE re.depth < ?
                {relation_filter}
                  AND r.to_entity_id IS NOT NULL
            )
            SELECT DISTINCT
                e.id, e.type, e.name, e.properties, e.importance,
                re.depth, re.path, re.relation_chain
            FROM related_entities re
            JOIN entities e ON e.id = re.entity_id
            WHERE re.depth > 0
            ORDER BY re.depth, ABS(e.importance) DESC
            """

            cursor.execute(query, params)

            results = []
            for row in cursor.fetchall():
                results.append({
                    'id': row[0],
                    'type': row[1],
                    'name': row[2],
                    'properties': json.loads(row[3]) if row[3] else {},
                    'importance': row[4],
                    'depth': row[5],
                    'path': row[6],
                    'relation_chain': row[7]
                })

            print(f"✅ 找到 {len(results)} 个关联实体 (深度≤{max_depth})")
            return results

        except sqlite3.Error as e:
            raise GraphTraversalError(f"图遍历失败: {e}")

    def query_by_pattern(self, pattern: Dict) -> List[Dict]:
        """模式匹配查询"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            # 构建查询条件
            conditions = []
            params = []

            if 'entity_type' in pattern:
                conditions.append("type = ?")
                params.append(pattern['entity_type'])

            if 'name' in pattern:
                conditions.append("name LIKE ?")
                params.append(f"%{pattern['name']}%")

            if 'properties' in pattern:
                for key, value in pattern['properties'].items():
                    conditions.append(f"properties LIKE ?")
                    params.append(f'%"{key}":%"{value}"%')

            # 基础查询
            sql = "SELECT * FROM entities"
            if conditions:
                sql += " WHERE " + " AND ".join(conditions)

            sql += " ORDER BY ABS(importance) DESC"

            cursor.execute(sql, params)
            entities = cursor.fetchall()

            # 如果有关系条件，进一步过滤
            if 'relations' in pattern:
                filtered_entities = []
                for entity in entities:
                    entity_id = entity['id']

                    # 检查是否有指定类型的关系
                    for rel_type in pattern['relations']:
                        cursor.execute("""
                            SELECT COUNT(*) FROM relations
                            WHERE (from_entity_id = ? OR to_entity_id = ?)
                            AND relation_type = ?
                        """, (entity_id, entity_id, rel_type))

                        if cursor.fetchone()[0] > 0:
                            filtered_entities.append({
                                'id': entity['id'],
                                'type': entity['type'],
                                'name': entity['name'],
                                'properties': json.loads(entity['properties']) if entity['properties'] else {},
                                'importance': entity['importance']
                            })
                            break

                return filtered_entities

            return [{
                'id': e['id'],
                'type': e['type'],
                'name': e['name'],
                'properties': json.loads(e['properties']) if e['properties'] else {},
                'importance': e['importance']
            } for e in entities]

        except sqlite3.Error as e:
            raise DatabaseError(f"模式匹配查询失败: {e}")

    def update_importance(self, entity_id: str, importance: float) -> bool:
        """更新实体重要性"""
        try:
            self._ensure_connection()
            cursor = self.conn.cursor()

            cursor.execute("""
                UPDATE entities
                SET importance = ?, updated_at = ?
                WHERE id = ?
            """, (importance, datetime.now().isoformat(), entity_id))

            self.conn.commit()
            return cursor.rowcount > 0

        except sqlite3.Error as e:
            self.conn.rollback()
            raise DatabaseError(f"更新实体重要性失败: {e}")

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            self.conn = None
            print("✅ 图引擎数据库连接已关闭")

    def __del__(self):
        """析构函数"""
        self.close()
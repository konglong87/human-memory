"""
图引擎抽象接口
定义图操作的基本接口
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any


class GraphEngine(ABC):
    """图引擎抽象接口 - 预留扩展点"""

    @abstractmethod
    def add_entity(self, entity_id: str, entity_type: str,
                   name: str, properties: Dict = None) -> bool:
        """
        添加实体节点

        Args:
            entity_id: 实体ID
            entity_type: 实体类型 (location, person, object, event, action, weather)
            name: 实体名称
            properties: 实体属性

        Returns:
            是否添加成功
        """
        pass

    @abstractmethod
    def add_relation(self, from_id: str, relation_type: str,
                    to_id: str = None, to_value: Any = None,
                    properties: Dict = None) -> bool:
        """
        添加关系边

        Args:
            from_id: 起始实体ID
            relation_type: 关系类型 (farthest, coldest, located_at, caused_by等)
            to_id: 目标实体ID (可为空)
            to_value: 目标值 (如-50°C，可为空)
            properties: 关系属性

        Returns:
            是否添加成功
        """
        pass

    @abstractmethod
    def get_entity(self, entity_id: str) -> Optional[Dict]:
        """
        获取实体

        Args:
            entity_id: 实体ID

        Returns:
            实体数据，不存在则返回None
        """
        pass

    @abstractmethod
    def get_relations(self, entity_id: str,
                     direction: str = 'both') -> List[Dict]:
        """
        获取实体的所有关系

        Args:
            entity_id: 实体ID
            direction: 'out' 出边, 'in' 入边, 'both' 双向

        Returns:
            关系列表
        """
        pass

    @abstractmethod
    def find_related_entities(self, entity_id: str,
                             max_depth: int = 2,
                             relation_types: List[str] = None) -> List[Dict]:
        """
        查找关联实体（图遍历）

        Args:
            entity_id: 起始实体ID
            max_depth: 最大遍历深度
            relation_types: 限定关系类型 (可选)

        Returns:
            关联实体列表，包含路径信息
        """
        pass

    @abstractmethod
    def query_by_pattern(self, pattern: Dict) -> List[Dict]:
        """
        模式匹配查询

        Args:
            pattern: 模式条件
                {
                    "entity_type": "location",
                    "relations": ["farthest", "coldest"],
                    "properties": {"country": "中国"}
                }

        Returns:
            匹配的实体列表
        """
        pass

    @abstractmethod
    def update_importance(self, entity_id: str, importance: float) -> bool:
        """
        更新实体重要性

        Args:
            entity_id: 实体ID
            importance: 新的重要性值

        Returns:
            是否更新成功
        """
        pass

    # 预留扩展接口（TODO: 未来版本）
    # def find_shortest_path(self, from_id: str, to_id: str) -> List[str]:
    #     """查找最短路径 - 未来实现"""
    #     pass
    #
    # def community_detection(self) -> List[List[str]]:
    #     """社区发现算法 - 未来实现"""
    #     pass
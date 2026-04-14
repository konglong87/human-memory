"""
存储抽象接口
定义存储层的基本操作接口
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional


class Storage(ABC):
    """存储抽象接口"""

    # ===== 情节记忆 =====
    @abstractmethod
    def save_episode(self, episode: Dict) -> str:
        """
        保存情节记忆

        Args:
            episode: 情节记忆数据

        Returns:
            保存的情节ID
        """
        pass

    @abstractmethod
    def get_episode(self, episode_id: str) -> Optional[Dict]:
        """
        获取情节记忆

        Args:
            episode_id: 情节ID

        Returns:
            情节记忆数据，不存在则返回None
        """
        pass

    @abstractmethod
    def query_episodes(self, filters: Dict = None,
                      order_by: str = 'timestamp',
                      limit: int = 100) -> List[Dict]:
        """
        查询情节记忆

        Args:
            filters: 过滤条件
            order_by: 排序字段
            limit: 返回数量限制

        Returns:
            情节记忆列表
        """
        pass

    @abstractmethod
    def update_episode(self, episode_id: str, updates: Dict) -> bool:
        """
        更新情节记忆

        Args:
            episode_id: 情节ID
            updates: 更新数据

        Returns:
            是否更新成功
        """
        pass

    # ===== 经验教训 =====
    @abstractmethod
    def save_lesson(self, lesson: Dict) -> str:
        """保存经验教训"""
        pass

    @abstractmethod
    def get_lesson(self, lesson_id: str) -> Optional[Dict]:
        """获取经验教训"""
        pass

    @abstractmethod
    def query_lessons(self, filters: Dict = None) -> List[Dict]:
        """查询经验教训"""
        pass

    @abstractmethod
    def match_lessons(self, context: Dict) -> List[Dict]:
        """
        匹配教训规则

        Args:
            context: 当前场景上下文

        Returns:
            匹配的教训列表
        """
        pass

    # ===== 世界知识 =====
    @abstractmethod
    def save_world_knowledge(self, knowledge: Dict) -> str:
        """保存世界知识"""
        pass

    @abstractmethod
    def query_world_knowledge(self, category: str = None,
                             keywords: List[str] = None) -> List[Dict]:
        """查询世界知识"""
        pass

    # ===== 标签索引 =====
    @abstractmethod
    def add_tag(self, tag: str, entity_id: str = None,
               episode_id: str = None, lesson_id: str = None) -> bool:
        """添加标签索引"""
        pass

    @abstractmethod
    def query_by_tag(self, tag: str) -> List[Dict]:
        """通过标签查询"""
        pass

    # ===== 修改历史 =====
    @abstractmethod
    def record_modification(self, modification: Dict) -> bool:
        """记录修改历史"""
        pass

    @abstractmethod
    def get_modification_history(self, memory_id: str) -> List[Dict]:
        """获取修改历史"""
        pass

    # ===== 统计信息 =====
    @abstractmethod
    def get_statistics(self) -> Dict:
        """获取记忆系统统计信息"""
        pass
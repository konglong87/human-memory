"""
人类仿生记忆系统异常定义
定义系统中使用的所有异常类
"""


class MemorySystemError(Exception):
    """记忆系统基础异常"""
    pass


class DatabaseError(MemorySystemError):
    """数据库操作异常"""
    pass


class EntityNotFoundError(MemorySystemError):
    """实体未找到异常"""
    pass


class EpisodeNotFoundError(MemorySystemError):
    """情节记忆未找到异常"""
    pass


class LessonNotFoundError(MemorySystemError):
    """经验教训未找到异常"""
    pass


class LessonExtractionError(MemorySystemError):
    """教训提取异常"""
    pass


class AIExtractionError(MemorySystemError):
    """AI提取失败异常"""
    pass


class GraphTraversalError(MemorySystemError):
    """图遍历异常"""
    pass


class ConfigurationError(MemorySystemError):
    """配置错误异常"""
    pass


class ValidationError(MemorySystemError):
    """数据验证异常"""
    pass


class StorageError(MemorySystemError):
    """存储操作异常"""
    pass


class WarningGenerationError(MemorySystemError):
    """预警生成异常"""
    pass
"""
牛顿冷却遗忘引擎
基于艾宾浩斯遗忘曲线的科学遗忘机制
"""

import math
from enum import Enum
from datetime import datetime


class MemoryCoolingRate(Enum):
    """
    记忆冷却速率配置

    基于艾宾浩斯遗忘曲线实验数据:
    - 20分钟后记忆量 = 58.2%
    - 1小时后记忆量 = 44.2%
    - 1天后记忆量 = 33.7%
    - 31天后记忆量 = 21.1%

    值格式: (最终温度比例, 时间间隔(秒))
    """
    SHORT_TERM = (0.582, 20 * 60)      # 短期记忆: 20分钟快速衰减
    EPISODIC = (0.442, 1 * 60 * 60)    # 情景记忆: 1小时中等衰减
    LONG_TERM = (0.337, 24 * 60 * 60)  # 长期记忆: 1天缓慢衰减
    LESSON = (0.211, 31 * 24 * 60 * 60) # 教训记忆: 31天极慢衰减


class NewtonCoolingEngine:
    """
    牛顿冷却遗忘引擎

    核心公式: T(t) = T₀ × e^(-αt)
    其中 α = -ln(最终温度比) / 时间间隔
    """

    @staticmethod
    def calculate_alpha(cooling_rate: MemoryCoolingRate) -> float:
        """
        计算冷却系数α

        公式: α = -ln(最终温度比) / 时间间隔

        Args:
            cooling_rate: 冷却速率枚举

        Returns:
            冷却系数α (单位: 1/秒)
        """
        final_ratio, time_interval = cooling_rate.value
        return -math.log(final_ratio) / time_interval

    @staticmethod
    def decay_strength(initial_strength: float,
                      elapsed_seconds: float,
                      cooling_rate: MemoryCoolingRate) -> float:
        """
        计算衰减后的强度

        公式: T(t) = T₀ × e^(-αt)

        Args:
            initial_strength: 初始强度
            elapsed_seconds: 经过的时间(秒)
            cooling_rate: 冷却速率枚举

        Returns:
            衰减后的强度
        """
        alpha = NewtonCoolingEngine.calculate_alpha(cooling_rate)
        return initial_strength * math.exp(-alpha * elapsed_seconds)

    @staticmethod
    def get_threshold(cooling_rate: MemoryCoolingRate) -> float:
        """
        获取遗忘阈值

        低于此阈值的记忆将被筛选淘汰

        Args:
            cooling_rate: 冷却速率枚举

        Returns:
            遗忘阈值
        """
        return cooling_rate.value[0]

    @staticmethod
    def calculate_elapsed_seconds(last_access_time, current_time) -> float:
        """
        计算从上次访问到现在的时间差(秒)

        Args:
            last_access_time: 上次访问时间(datetime或ISO字符串)
            current_time: 当前时间(datetime或ISO字符串)

        Returns:
            时间差(秒)
        """
        # 处理字符串格式
        if isinstance(last_access_time, str):
            last_access_time = datetime.fromisoformat(last_access_time.replace('Z', '+00:00'))

        if isinstance(current_time, str):
            current_time = datetime.fromisoformat(current_time.replace('Z', '+00:00'))

        # 计算时间差
        time_delta = current_time - last_access_time
        return time_delta.total_seconds()
"""
重要性评估引擎
实现多维度重要性评分、强化和衰减机制
集成牛顿冷却遗忘算法
"""

import math
from datetime import datetime
from typing import Dict, Optional
import os
import yaml

# 导入牛顿冷却引擎
from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate


class ImportanceEvaluator:
    """重要性评估引擎"""

    def __init__(self):
        """初始化评估器"""
        # 初始化牛顿冷却引擎
        self.newton_engine = NewtonCoolingEngine()

        # 加载配置
        self.config = self._load_config()

        # 加载配置参数
        importance_config = self.config.get('importance', {})
        weights_config = importance_config.get('weights', {})

        self.weights = {
            'intensity': weights_config.get('intensity', 0.30),
            'duration': weights_config.get('duration', 0.30),
            'danger': weights_config.get('danger', 0.30),
            'scarcity': weights_config.get('scarcity', 0.10)
        }

        self.decay_rate = importance_config.get('decay_rate', 0.001)

        reinforcement = importance_config.get('reinforcement', {})
        self.trigger_increment = reinforcement.get('trigger_increment', 0.3)
        self.log_bonus = reinforcement.get('log_bonus', 0.2)
        self.max_importance = reinforcement.get('max_importance', 10.0)

    def _load_config(self) -> Dict:
        """加载配置文件"""
        try:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(current_dir)  # 只去掉一层目录(engine -> human-memory)
            config_path = os.path.join(project_root, 'memory-data', 'config.yaml')

            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                    return config.get('memory_system', {})
        except Exception as e:
            print(f"⚠️  配置加载失败: {e}")

        # 返回默认配置
        return self._default_config()

    def _default_config(self) -> Dict:
        """默认配置"""
        return {
            'importance': {
                'weights': {
                    'intensity': 0.30,
                    'duration': 0.30,
                    'danger': 0.30,
                    'scarcity': 0.10
                },
                'decay_rate': 0.001,
                'reinforcement': {
                    'trigger_increment': 0.3,
                    'log_bonus': 0.2,
                    'max_importance': 10.0
                }
            }
        }

    def evaluate_importance(self, episode: Dict, ai_context=None) -> Dict:
        """
        评估情节记忆的重要性

        Args:
            episode: 情节记忆数据
            ai_context: AI上下文（用于AI评估，可选）

        Returns:
            {
                'importance': 重要性分数 (-10 到 +10),
                'nature': 'positive' 或 'negative',
                'impact': {
                    'intensity': 影响强度,
                    'duration': 影响时长,
                    'danger': 危险程度,
                    'scarcity': 稀缺性
                }
            }
        """
        impact = episode.get('impact', {})

        # 如果没有impact数据，使用默认值
        if not impact:
            impact = {
                'intensity': 5,
                'duration': 5,
                'danger': 5,
                'scarcity': 5
            }

        # 计算基础分
        base_score = (
            impact.get('intensity', 5) * self.weights['intensity'] +
            impact.get('duration', 5) * self.weights['duration'] +
            impact.get('danger', 5) * self.weights['danger'] +
            impact.get('scarcity', 5) * self.weights['scarcity']
        )

        # 确定正负性质
        nature = self._determine_nature(episode)

        # 最终重要性
        importance = base_score * (1 if nature == 'positive' else -1)

        return {
            'importance': round(importance, 2),
            'nature': nature,
            'impact': impact
        }

    def _determine_nature(self, episode: Dict) -> str:
        """
        判断正负性质

        规则：
        1. 危险程度≥7 → negative
        2. 根据事件关键词判断
        3. 默认negative（安全优先）
        """
        # 规则1：高危险等级
        if episode.get('impact', {}).get('danger', 0) >= 7:
            return 'negative'

        # 规则2：关键词判断
        event = episode.get('event', '').lower()
        content = episode.get('content', '').lower()
        text = event + ' ' + content

        negative_keywords = [
            '事故', '受伤', '损失', '失败', '错误', '危险',
            '撞', '摔', '伤', '病', '死', '毁', '坏',
            '删错', '泄露', '攻击', '中毒', '过敏'
        ]

        positive_keywords = [
            '成功', '获奖', '幸运', '进步', '成就', '赢',
            '中奖', '升职', '突破', '创新', '优秀'
        ]

        # 检查负面关键词
        for keyword in negative_keywords:
            if keyword in text:
                return 'negative'

        # 检查正面关键词
        for keyword in positive_keywords:
            if keyword in text:
                return 'positive'

        # 默认负面（安全优先）
        return 'negative'

    def update_importance_on_trigger(self, current_importance: float,
                                      trigger_count: int) -> float:
        """
        触发时更新重要性

        公式：MIN(10, |old| + trigger_count×0.3 + log(trigger_count+1)×0.2)

        Args:
            current_importance: 当前重要性
            trigger_count: 触发次数

        Returns:
            更新后的重要性
        """
        abs_importance = abs(current_importance)
        sign = 1 if current_importance >= 0 else -1

        # 强化计算
        new_importance = min(
            self.max_importance,
            abs_importance +
            trigger_count * self.trigger_increment +
            math.log(trigger_count + 1) * self.log_bonus
        )

        return round(new_importance * sign, 2)

    def calculate_clarity(self, importance_current: float,
                         last_trigger_time: str,
                         current_time: str = None) -> float:
        """
        计算记忆清晰度

        公式：importance_current × e^(-λ×(t - t_last_trigger))

        Args:
            importance_current: 当前重要性
            last_trigger_time: 最近触发时间 (ISO格式)
            current_time: 当前时间 (ISO格式，可选)

        Returns:
            当前清晰度
        """
        if current_time is None:
            current_time = datetime.now().isoformat()

        try:
            # 解析时间
            last = datetime.fromisoformat(last_trigger_time.replace('Z', '+00:00'))
            current = datetime.fromisoformat(current_time.replace('Z', '+00:00'))

            # 计算天数差
            days_passed = (current - last).days

            # 衰减计算
            clarity = abs(importance_current) * math.exp(-self.decay_rate * days_passed)

            return round(clarity, 3)

        except Exception as e:
            print(f"⚠️  时间解析失败: {e}")
            return abs(importance_current)

    def calculate_importance_from_dimensions(self,
                                             intensity: float,
                                             duration: float,
                                             danger: float,
                                             scarcity: float,
                                             nature: str = 'negative') -> float:
        """
        从维度直接计算重要性

        Args:
            intensity: 影响强度 (1-10)
            duration: 影响时长 (1-10)
            danger: 危险程度 (1-10)
            scarcity: 稀缺性 (1-10)
            nature: 'positive' 或 'negative'

        Returns:
            重要性分数
        """
        base_score = (
            intensity * self.weights['intensity'] +
            duration * self.weights['duration'] +
            danger * self.weights['danger'] +
            scarcity * self.weights['scarcity']
        )

        importance = base_score * (1 if nature == 'positive' else -1)

        return round(importance, 2)

    def get_importance_level(self, importance: float) -> str:
        """
        获取重要性等级描述

        Args:
            importance: 重要性分数

        Returns:
            等级描述
        """
        if importance is None:
            return "未知"

        abs_imp = abs(importance)

        if abs_imp >= 9:
            return "极高"
        elif abs_imp >= 7:
            return "高"
        elif abs_imp >= 5:
            return "中"
        elif abs_imp >= 3:
            return "低"
        else:
            return "很低"

    def should_extract_lesson(self, importance: float) -> bool:
        """
        判断是否应该提取教训规则

        Args:
            importance: 重要性分数

        Returns:
            是否应该提取教训
        """
        # 重要性绝对值 >= 3 才提取教训
        return abs(importance) >= 3.0

    def calculate_decay_with_newton_cooling(self, memory: Dict) -> float:
        """
        使用牛顿冷却算法计算记忆衰减后的清晰度

        Args:
            memory: 记忆数据，包含:
                - importance_current: 当前重要性
                - cooling_rate_type: 冷却速率类型（'SHORT_TERM', 'EPISODIC', 'LONG_TERM', 'LESSON'）
                - last_access_time: 最后访问时间（ISO格式字符串）

        Returns:
            衰减后的清晰度
        """
        # 获取当前重要性
        initial_strength = memory.get('importance_current', 1.0)

        # 获取最后访问时间
        last_access_time = memory.get('last_access_time')

        if not last_access_time:
            # 如果没有最后访问时间，返回原值
            return abs(initial_strength)

        # 获取冷却速率类型
        cooling_type = memory.get('cooling_rate_type', 'EPISODIC')

        # 转换为枚举（使用方括号语法匹配枚举名称）
        try:
            cooling_rate = MemoryCoolingRate[cooling_type]
        except KeyError:
            # 无效类型，使用默认值
            cooling_rate = MemoryCoolingRate.EPISODIC

        # 计算时间差（秒）
        current_time = datetime.now()
        elapsed_seconds = NewtonCoolingEngine.calculate_elapsed_seconds(
            last_access_time, current_time
        )

        # 牛顿冷却计算
        decayed_strength = NewtonCoolingEngine.decay_strength(
            initial_strength, elapsed_seconds, cooling_rate
        )

        return round(abs(decayed_strength), 3)

    def should_mark_for_deletion(self, clarity: float, cooling_type: str) -> bool:
        """
        判断记忆是否应该被标记删除（低于遗忘阈值）

        Args:
            clarity: 当前清晰度
            cooling_type: 冷却速率类型

        Returns:
            是否应该标记删除
        """
        # 转换冷却类型为枚举（使用方括号语法匹配枚举名称）
        try:
            cooling_rate = MemoryCoolingRate[cooling_type]
        except KeyError:
            cooling_rate = MemoryCoolingRate.EPISODIC

        # 获取阈值
        threshold = NewtonCoolingEngine.get_threshold(cooling_rate)

        # 低于阈值→筛选淘汰
        return clarity < threshold

    def update_access_count_on_trigger(self, memory: Dict) -> float:
        """
        触发时更新有效访问次数（用进废退机制）

        公式：新有效访问次数 = 衰减后的值 + 1

        Args:
            memory: 记忆数据，包含:
                - valid_access_count: 当前有效访问次数
                - cooling_rate_type: 冷却速率类型
                - last_access_time: 最后访问时间

        Returns:
            更新后的有效访问次数
        """
        # 获取当前有效访问次数
        initial_count = memory.get('valid_access_count', 1.0)

        # 获取最后访问时间
        last_access_time = memory.get('last_access_time')

        if not last_access_time:
            # 没有最后访问时间，直接+1
            return initial_count + 1.0

        # 获取冷却速率类型
        cooling_type = memory.get('cooling_rate_type', 'EPISODIC')

        try:
            cooling_rate = MemoryCoolingRate[cooling_type]
        except KeyError:
            cooling_rate = MemoryCoolingRate.EPISODIC

        # 计算衰减后的有效访问次数
        current_time = datetime.now()
        elapsed_seconds = NewtonCoolingEngine.calculate_elapsed_seconds(
            last_access_time, current_time
        )

        decayed_count = NewtonCoolingEngine.decay_strength(
            initial_count, elapsed_seconds, cooling_rate
        )

        # 用进强化：衰减值 + 1
        new_count = decayed_count + 1.0

        return round(new_count, 3)
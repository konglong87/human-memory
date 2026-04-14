"""
牛顿冷却算法测试
测试 MemoryCoolingRate 枚举和 NewtonCoolingEngine 类
"""

import math
import pytest
from datetime import datetime, timedelta


# 测试导入（如果类不存在会失败）
def test_import_newton_cooling_engine():
    """测试 NewtonCoolingEngine 类存在"""
    from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate
    assert NewtonCoolingEngine is not None
    assert MemoryCoolingRate is not None


# 测试 MemoryCoolingRate 枚举
def test_memory_cooling_rate_enum_values():
    """测试冷却速率枚举值正确"""
    from engine.newton_cooling_engine import MemoryCoolingRate

    # 测试短期记忆（20分钟）
    assert MemoryCoolingRate.SHORT_TERM.value == (0.582, 20 * 60)

    # 测试情景记忆（1小时）
    assert MemoryCoolingRate.EPISODIC.value == (0.442, 1 * 60 * 60)

    # 测试长期记忆（1天）
    assert MemoryCoolingRate.LONG_TERM.value == (0.337, 24 * 60 * 60)

    # 测试教训记忆（31天）
    assert MemoryCoolingRate.LESSON.value == (0.211, 31 * 24 * 60 * 60)


# 测试冷却系数α计算
def test_calculate_alpha():
    """测试冷却系数计算公式: α = -ln(最终温度比) / 时间间隔"""
    from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate

    # 测试短期记忆冷却系数
    alpha_short = NewtonCoolingEngine.calculate_alpha(MemoryCoolingRate.SHORT_TERM)
    final_ratio, time_interval = MemoryCoolingRate.SHORT_TERM.value
    expected_alpha = -math.log(final_ratio) / time_interval

    assert math.isclose(alpha_short, expected_alpha, rel_tol=1e-6)

    # 测试情景记忆冷却系数
    alpha_episodic = NewtonCoolingEngine.calculate_alpha(MemoryCoolingRate.EPISODIC)
    final_ratio, time_interval = MemoryCoolingRate.EPISODIC.value
    expected_alpha = -math.log(final_ratio) / time_interval

    assert math.isclose(alpha_episodic, expected_alpha, rel_tol=1e-6)


# 测试衰减强度计算
def test_decay_strength_short_term():
    """测试短期记忆衰减（20分钟后强度=58.2%）"""
    from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate

    initial_strength = 5.0
    elapsed_seconds = 20 * 60  # 20分钟

    decayed = NewtonCoolingEngine.decay_strength(
        initial_strength, elapsed_seconds, MemoryCoolingRate.SHORT_TERM
    )

    # 验证：5.0 × 0.582 ≈ 2.91
    expected = initial_strength * 0.582

    assert math.isclose(decayed, expected, rel_tol=1e-6)
    assert decayed < initial_strength  # 应该衰减


def test_decay_strength_episodic():
    """测试情景记忆衰减（1小时后强度=44.2%）"""
    from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate

    initial_strength = 5.0
    elapsed_seconds = 1 * 60 * 60  # 1小时

    decayed = NewtonCoolingEngine.decay_strength(
        initial_strength, elapsed_seconds, MemoryCoolingRate.EPISODIC
    )

    # 验证：5.0 × 0.442 ≈ 2.21
    expected = initial_strength * 0.442

    assert math.isclose(decayed, expected, rel_tol=1e-6)
    assert decayed < initial_strength


def test_decay_strength_long_term():
    """测试长期记忆衰减（1天后强度=33.7%）"""
    from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate

    initial_strength = 5.0
    elapsed_seconds = 24 * 60 * 60  # 1天

    decayed = NewtonCoolingEngine.decay_strength(
        initial_strength, elapsed_seconds, MemoryCoolingRate.LONG_TERM
    )

    # 验证：5.0 × 0.337 ≈ 1.685
    expected = initial_strength * 0.337

    assert math.isclose(decayed, expected, rel_tol=1e-6)
    assert decayed < initial_strength


def test_decay_strength_lesson():
    """测试教训记忆衰减（31天后强度=21.1%）"""
    from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate

    initial_strength = 5.0
    elapsed_seconds = 31 * 24 * 60 * 60  # 31天

    decayed = NewtonCoolingEngine.decay_strength(
        initial_strength, elapsed_seconds, MemoryCoolingRate.LESSON
    )

    # 验证：5.0 × 0.211 ≈ 1.055
    expected = initial_strength * 0.211

    assert math.isclose(decayed, expected, rel_tol=1e-6)
    assert decayed < initial_strength


# 测试零时间衰减（应该返回原值）
def test_decay_strength_zero_time():
    """测试零时间衰减（应该返回原值）"""
    from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate

    initial_strength = 5.0
    elapsed_seconds = 0

    decayed = NewtonCoolingEngine.decay_strength(
        initial_strength, elapsed_seconds, MemoryCoolingRate.EPISODIC
    )

    assert math.isclose(decayed, initial_strength, rel_tol=1e-6)


# 测试遗忘阈值
def test_get_threshold():
    """测试获取遗忘阈值"""
    from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate

    # 测试短期记忆阈值
    threshold_short = NewtonCoolingEngine.get_threshold(MemoryCoolingRate.SHORT_TERM)
    assert threshold_short == 0.582

    # 测试情景记忆阈值
    threshold_episodic = NewtonCoolingEngine.get_threshold(MemoryCoolingRate.EPISODIC)
    assert threshold_episodic == 0.442

    # 测试长期记忆阈值
    threshold_long = NewtonCoolingEngine.get_threshold(MemoryCoolingRate.LONG_TERM)
    assert threshold_long == 0.337

    # 测试教训记忆阈值
    threshold_lesson = NewtonCoolingEngine.get_threshold(MemoryCoolingRate.LESSON)
    assert threshold_lesson == 0.211


# 测试时间差计算
def test_calculate_elapsed_seconds():
    """测试计算时间差（秒）"""
    from engine.newton_cooling_engine import NewtonCoolingEngine

    # 测试1小时差
    last_access = datetime.now() - timedelta(hours=1)
    current_time = datetime.now()

    elapsed = NewtonCoolingEngine.calculate_elapsed_seconds(last_access, current_time)

    assert math.isclose(elapsed, 3600, rel_tol=1e-3)

    # 测试1天差
    last_access = datetime.now() - timedelta(days=1)
    current_time = datetime.now()

    elapsed = NewtonCoolingEngine.calculate_elapsed_seconds(last_access, current_time)

    assert math.isclose(elapsed, 86400, rel_tol=1e-3)


# 测试时间差计算（ISO格式字符串）
def test_calculate_elapsed_seconds_iso_string():
    """测试计算时间差（ISO字符串格式）"""
    from engine.newton_cooling_engine import NewtonCoolingEngine

    # 测试ISO字符串格式
    current_time = datetime.now()
    last_access = current_time - timedelta(hours=2)

    elapsed = NewtonCoolingEngine.calculate_elapsed_seconds(
        last_access.isoformat(), current_time.isoformat()
    )

    assert math.isclose(elapsed, 7200, rel_tol=1e-3)


# 测试科学依据验证
def test_forgetting_curve_validation():
    """测试艾宾浩斯遗忘曲线科学依据"""
    from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate

    # 艾宾浩斯遗忘曲线数据：
    # 20分钟 → 记忆量58.2%
    # 1小时 → 记忆量44.2%
    # 1天 → 记忆量33.7%
    # 31天 → 记忆量21.1%

    initial_strength = 10.0

    # 20分钟
    after_20min = NewtonCoolingEngine.decay_strength(
        initial_strength, 20 * 60, MemoryCoolingRate.SHORT_TERM
    )
    assert math.isclose(after_20min / initial_strength, 0.582, rel_tol=1e-6)

    # 1小时
    after_1hour = NewtonCoolingEngine.decay_strength(
        initial_strength, 1 * 60 * 60, MemoryCoolingRate.EPISODIC
    )
    assert math.isclose(after_1hour / initial_strength, 0.442, rel_tol=1e-6)

    # 1天
    after_1day = NewtonCoolingEngine.decay_strength(
        initial_strength, 24 * 60 * 60, MemoryCoolingRate.LONG_TERM
    )
    assert math.isclose(after_1day / initial_strength, 0.337, rel_tol=1e-6)

    # 31天
    after_31days = NewtonCoolingEngine.decay_strength(
        initial_strength, 31 * 24 * 60 * 60, MemoryCoolingRate.LESSON
    )
    assert math.isclose(after_31days / initial_strength, 0.211, rel_tol=1e-6)
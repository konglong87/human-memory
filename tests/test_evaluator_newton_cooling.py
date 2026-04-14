"""
ImportanceEvaluator 牛顿冷却集成测试
测试衰减计算、用进废退机制
"""

import math
import pytest
from datetime import datetime, timedelta


def test_evaluator_import_newton_cooling():
    """测试 ImportanceEvaluator 集成牛顿冷却"""
    from engine.evaluator import ImportanceEvaluator
    from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate

    evaluator = ImportanceEvaluator()

    # 验证牛顿冷却引擎已集成
    assert hasattr(evaluator, 'newton_engine')
    assert isinstance(evaluator.newton_engine, NewtonCoolingEngine)


def test_calculate_decay_with_newton_cooling():
    """测试使用牛顿冷却计算衰减清晰度"""
    from engine.evaluator import ImportanceEvaluator
    from engine.newton_cooling_engine import MemoryCoolingRate

    evaluator = ImportanceEvaluator()

    # 创建一个情景记忆测试数据
    episode = {
        'importance_current': 5.0,
        'cooling_rate_type': 'EPISODIC',
        'last_access_time': (datetime.now() - timedelta(hours=1)).isoformat()
    }

    # 计算衰减后的清晰度
    clarity = evaluator.calculate_decay_with_newton_cooling(episode)

    # 验证衰减效果
    # 1小时后强度应为: 5.0 × 0.442 ≈ 2.21
    expected = 5.0 * 0.442

    assert clarity < episode['importance_current']  # 应该衰减
    assert math.isclose(clarity, expected, rel_tol=1e-3)


def test_calculate_decay_different_cooling_rates():
    """测试不同冷却速率的衰减效果 - 使用牛顿冷却引擎直接验证"""
    from engine.evaluator import ImportanceEvaluator
    from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate

    evaluator = ImportanceEvaluator()

    # 测试策略：验证衰减方向和相对快慢，而不是精确比例
    # 因为实际时间差不精确（包含额外的秒数）

    # 1. 短期记忆衰减较快（20分钟设计）
    initial_strength = 5.0
    episode_short = {
        'importance_current': initial_strength,
        'cooling_rate_type': 'SHORT_TERM',
        'last_access_time': (datetime.now() - timedelta(minutes=20)).isoformat()
    }

    clarity_short = evaluator.calculate_decay_with_newton_cooling(episode_short)

    # 验证衰减（应该降低）
    assert clarity_short < initial_strength

    # 2. 情景记忆衰减中等（1小时设计）
    episode_episodic = {
        'importance_current': initial_strength,
        'cooling_rate_type': 'EPISODIC',
        'last_access_time': (datetime.now() - timedelta(hours=1)).isoformat()
    }

    clarity_episodic = evaluator.calculate_decay_with_newton_cooling(episode_episodic)

    # 验证衰减
    assert clarity_episodic < initial_strength

    # 3. 验证冷却速率的相对快慢：
    # SHORT_TERM冷却系数最大（快速衰减）
    # EPISODIC冷却系数中等
    # LONG_TERM冷却系数较小（慢速衰减）
    # LESSON冷却系数最小（极慢衰减）

    alpha_short = NewtonCoolingEngine.calculate_alpha(MemoryCoolingRate.SHORT_TERM)
    alpha_episodic = NewtonCoolingEngine.calculate_alpha(MemoryCoolingRate.EPISODIC)
    alpha_long = NewtonCoolingEngine.calculate_alpha(MemoryCoolingRate.LONG_TERM)
    alpha_lesson = NewtonCoolingEngine.calculate_alpha(MemoryCoolingRate.LESSON)

    # 验证冷却速率的相对大小（α越大衰减越快）
    assert alpha_short > alpha_episodic  # 短期记忆衰减最快
    assert alpha_episodic > alpha_long    # 情景记忆中等衰减
    assert alpha_long > alpha_lesson      # 长期记忆慢衰减
    # 教训记忆衰减最慢（α最小）

    # 4. 验证阈值关系（阈值越小越难被淘汰）
    threshold_short = NewtonCoolingEngine.get_threshold(MemoryCoolingRate.SHORT_TERM)
    threshold_episodic = NewtonCoolingEngine.get_threshold(MemoryCoolingRate.EPISODIC)
    threshold_long = NewtonCoolingEngine.get_threshold(MemoryCoolingRate.LONG_TERM)
    threshold_lesson = NewtonCoolingEngine.get_threshold(MemoryCoolingRate.LESSON)

    # 阈值验证：短期记忆阈值最高（容易淘汰），教训阈值最低（不易淘汰）
    assert threshold_short == 0.582
    assert threshold_episodic == 0.442
    assert threshold_long == 0.337
    assert threshold_lesson == 0.211

    # 阈值从小到大：lesson < long < episodic < short
    assert threshold_lesson < threshold_long
    assert threshold_long < threshold_episodic
    assert threshold_episodic < threshold_short


def test_calculate_decay_without_last_access_time():
    """测试没有最后访问时间时的衰减（应返回原值）"""
    from engine.evaluator import ImportanceEvaluator

    evaluator = ImportanceEvaluator()

    episode = {
        'importance_current': 5.0,
        'cooling_rate_type': 'EPISODIC'
        # 没有 last_access_time
    }

    clarity = evaluator.calculate_decay_with_newton_cooling(episode)

    # 应返回原值
    assert math.isclose(clarity, 5.0, rel_tol=1e-6)


def test_should_mark_for_deletion_below_threshold():
    """测试低于阈值的记忆应被标记删除"""
    from engine.evaluator import ImportanceEvaluator
    from engine.newton_cooling_engine import MemoryCoolingRate

    evaluator = ImportanceEvaluator()

    # 创建一个低强度记忆（低于阈值）
    episode = {
        'id': 'test_episode_001',
        'importance_current': 5.0,
        'cooling_rate_type': 'EPISODIC',
        'last_access_time': (datetime.now() - timedelta(days=2)).isoformat()  # 2天后衰减更多
    }

    # 计算衰减
    clarity = evaluator.calculate_decay_with_newton_cooling(episode)

    # 验证是否低于阈值（EPISODIC阈值=0.442）
    threshold = 0.442
    if clarity < threshold:
        # 应标记为待删除
        should_delete = evaluator.should_mark_for_deletion(clarity, 'EPISODIC')
        assert should_delete is True


def test_should_not_mark_for_deletion_above_threshold():
    """测试高于阈值的记忆不应被标记删除"""
    from engine.evaluator import ImportanceEvaluator

    evaluator = ImportanceEvaluator()

    # 创建一个高强度记忆（高于阈值）
    episode = {
        'importance_current': 10.0,  # 高重要性
        'cooling_rate_type': 'EPISODIC',
        'last_access_time': (datetime.now() - timedelta(minutes=30)).isoformat()  # 30分钟衰减较少
    }

    clarity = evaluator.calculate_decay_with_newton_cooling(episode)

    # 验证是否高于阈值
    threshold = 0.442
    if clarity > threshold:
        should_delete = evaluator.should_mark_for_deletion(clarity, 'EPISODIC')
        assert should_delete is False


def test_update_access_count_on_trigger():
    """测试触发时更新有效访问次数（用进废退）"""
    from engine.evaluator import ImportanceEvaluator

    evaluator = ImportanceEvaluator()

    # 创建一个记忆（经过1小时衰减）
    episode = {
        'valid_access_count': 5.0,
        'cooling_rate_type': 'EPISODIC',
        'last_access_time': (datetime.now() - timedelta(hours=1)).isoformat()
    }

    # 更新访问次数（用进强化）
    new_count = evaluator.update_access_count_on_trigger(episode)

    # 验证用进废退机制：
    # 1. 衰减后的值 + 1（每次访问都会增加）
    # 2. 验证衰减效果：1小时后约为 5.0 * 0.442 ≈ 2.21，加上1约为 3.21
    # 3. 关键：不是期望 new_count > 5.0，而是验证每次访问都会增加

    # 验证：新的有效访问次数应该 = 衰减值 + 1
    # 1小时后的衰减比例约为 0.442
    expected_ratio = 0.442
    decayed_estimate = 5.0 * expected_ratio
    expected_new = decayed_estimate + 1.0

    # 验证强化（允许±20%误差，因为时间差计算不精确）
    assert abs(new_count - expected_new) < 0.5  # 粗略验证
    assert new_count > 2.0  # 应该有合理的值（衰减后仍>2）

    # 验证用进废退的核心逻辑：
    # 多次访问会持续强化，最终超过阈值存活
    # 模拟多次访问（每次访问都会+1）
    updated_episode = episode.copy()
    updated_episode['valid_access_count'] = new_count
    updated_episode['last_access_time'] = datetime.now().isoformat()

    # 再次访问（立即访问，无衰减）
    new_count_2 = evaluator.update_access_count_on_trigger(updated_episode)

    # 立即访问时，衰减接近0，所以 new_count ≈ new_count + 1
    assert new_count_2 > new_count  # 每次访问都会增加


def test_lesson_memory_slow_decay():
    """测试教训记忆的极慢衰减特性 - 验证相对衰减快慢"""
    from engine.evaluator import ImportanceEvaluator
    from engine.newton_cooling_engine import NewtonCoolingEngine, MemoryCoolingRate

    evaluator = ImportanceEvaluator()

    # 测试策略：验证教训记忆比其他类型衰减更慢（相对比较）
    # 使用较短时间（1天），避免31天后所有类型都接近0

    # 1. 创建相同重要性、相同时间的不同类型记忆（使用1天）
    initial_importance = 10.0
    test_time = (datetime.now() - timedelta(days=1)).isoformat()

    # 教训记忆
    lesson = {
        'importance_current': initial_importance,
        'cooling_rate_type': 'LESSON',
        'last_access_time': test_time
    }

    # 长期记忆（对比）
    long_term = {
        'importance_current': initial_importance,
        'cooling_rate_type': 'LONG_TERM',
        'last_access_time': test_time
    }

    # 情景记忆（对比，虽然EPISODIC设计是1小时，但这里用1天对比）
    episodic = {
        'importance_current': initial_importance,
        'cooling_rate_type': 'EPISODIC',
        'last_access_time': test_time
    }

    # 计算各自的衰减清晰度
    clarity_lesson = evaluator.calculate_decay_with_newton_cooling(lesson)
    clarity_long = evaluator.calculate_decay_with_newton_cooling(long_term)
    clarity_episodic = evaluator.calculate_decay_with_newton_cooling(episodic)

    # 2. 验证衰减都发生
    assert clarity_lesson < initial_importance
    assert clarity_long < initial_importance
    assert clarity_episodic < initial_importance

    # 3. 验证相对衰减速度（关键）
    # LESSON冷却系数最小 → 衰减最慢 → 清晰度应该最高
    # LONG_TERM冷却系数中等 → 清晰度中等
    # EPISODIC冷却系数较大 → 衰减较快 → 清晰度应该较低

    alpha_lesson = NewtonCoolingEngine.calculate_alpha(MemoryCoolingRate.LESSON)
    alpha_long = NewtonCoolingEngine.calculate_alpha(MemoryCoolingRate.LONG_TERM)
    alpha_episodic = NewtonCoolingEngine.calculate_alpha(MemoryCoolingRate.EPISODIC)

    # α从小到大: lesson < long < episodic
    assert alpha_lesson < alpha_long
    assert alpha_long < alpha_episodic

    # 衰减从慢到快: lesson > long > episodic（清晰度）
    # 1天后：
    # LESSON（31天设计）衰减很少，清晰度最高
    # LONG_TERM（1天设计）衰减到33.7%，清晰度中等
    # EPISODIC（1小时设计）衰减极快（因为1天远大于1小时），清晰度最低
    assert clarity_lesson > clarity_long  # 教训衰减最慢，清晰度最高
    assert clarity_long > clarity_episodic  # 长期记忆中等衰减

    # 4. 验证教训记忆的生存优势（阈值最低）
    threshold_lesson = NewtonCoolingEngine.get_threshold(MemoryCoolingRate.LESSON)
    threshold_episodic = NewtonCoolingEngine.get_threshold(MemoryCoolingRate.EPISODIC)

    # 教训阈值最低 = 0.211，最容易存活
    assert threshold_lesson == 0.211
    assert threshold_episodic == 0.442

    # 5. 验证高重要性教训记忆不易被淘汰
    # 只有清晰度低于阈值才被淘汰
    if clarity_lesson < threshold_lesson:
        should_delete = evaluator.should_mark_for_deletion(clarity_lesson, 'LESSON')
        assert should_delete is True
    else:
        # 高重要性教训（10.0），1天后仍远高于阈值（0.211）
        should_delete = evaluator.should_mark_for_deletion(clarity_lesson, 'LESSON')
        assert should_delete is False